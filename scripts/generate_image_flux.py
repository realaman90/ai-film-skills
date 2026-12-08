#!/usr/bin/env python3
"""(ALTERNATIVE — the default still model is GPT Image 2.6 Sunburst: scripts/generate_image_gpt.py)
Generate / edit images with FLUX 3 Image (Black Forest Labs) — docs.bfl.ai/flux_3/flux3_image_overview

One endpoint for text-to-image, edits and multi-reference:
    POST https://api.bfl.ai/v1/flux-3-image      header  x-key: $BFL_API_KEY
Async: submit -> {id, polling_url, cost} -> poll polling_url until "Ready" -> download result.sample (signed URL,
short-lived: the script downloads at once). Writes a sidecar <output>.json with the task id, credits and the
EXPANDED prompt FLUX actually used (result.prompt) — read it when a result surprises you.

Same CLI shape as the other still scripts, so pipelines and generate_image_variants.py swap 1:1:
    --prompt --output [--ref img ...] [--edit img] [--aspect] [--size] [--skip-existing]

Usage:
    source ~/config.env   # BFL_API_KEY (same key as FLUX 3 Video)

    # Text-to-image, 16:9, 2k tier
    python scripts/generate_image_flux.py --prompt "..." --aspect 16:9 --size 2K --output scene.png

    # Edit: the source goes first; aspect defaults to "auto" (keeps the source framing)
    python scripts/generate_image_flux.py --prompt "Change only the sky to dusk. Keep everything else." --edit s.png --output s_dusk.png

    # Multi-reference (up to 10): refer to them by position in the prompt
    python scripts/generate_image_flux.py --prompt "The woman from image 1 sits in the office from image 2 ..." \
        --ref refs/char.png --ref refs/office.png --output scene.png

Notes:
    - Sizes: --size 768sq | 1K | 1.5K | 2K | 4K (equal-area tiers; exact pixels are chosen by the API, recorded in the sidecar).
    - Aspect: auto | 21:9 2:1 16:9 3:2 7:5 4:3 5:4 1:1 4:5 3:4 5:7 2:3 9:16 1:2 9:21.
    - Grounding (web + image search while reasoning) is ON by default — it helps real places and landmarks.
      --no-grounding is faster and keeps the model from pulling in outside imagery.
    - No seed, no negative prompt, no width/height: the API rejects unknown fields (422). Say what you want in prose.
    - Reference images: >= 256x256 and <= 16 MP each. Local files go inline as base64, URLs pass through.
    - Cost: the API quotes credits per request (1 credit ~ $0.01); the settled figure goes to the sidecar.
"""
import argparse
import base64
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

API = "https://api.bfl.ai/v1"
IMAGE_PATH = "/flux-3-image"
MODEL_ID = "flux-3-image"
ASPECTS = ["auto", "21:9", "2:1", "16:9", "3:2", "7:5", "4:3", "5:4", "1:1", "4:5", "3:4", "5:7", "2:3", "9:16", "1:2", "9:21"]
SIZES = {"768sq": "768sq", "768": "768sq", "1k": "1k", "1.5k": "1.5k", "2k": "2k", "4k": "4k"}
WORKING = ("Pending", "Reasoning", "Generating", "Queued", "Processing")
TERMINAL_BAD = ("Error", "Request Moderated", "Content Moderated", "Task not found", "No Card Generated")
# The key is only ever sent to BFL's own hosts (api.bfl.ai, regional api.*.bfl.ai), never to a URL read from a file.
BFL_HOST = re.compile(r"^https://([a-z0-9-]+\.)*bfl\.ai(:443)?(/|$)", re.I)
USD_PER_CREDIT = 0.01
MAX_REFS = 10


def redact(text):
    """Never let an API key reach stdout/stderr/transcripts."""
    t = str(text)
    for k in (os.environ.get("BFL_API_KEY"), os.environ.get("FLUX_API_KEY")):
        if k and len(k) > 6:
            t = t.replace(k, "***")
    return t


def find_key(name):
    """Env first, then the box's shared secrets file (/srv/projects/.secrets/*-shared.env on the servers), then the
    skill's own config.env. Same code on the Mac and on both boxes; each box only has its own *-shared.env."""
    v = os.environ.get(name)
    if v:
        return v
    import glob
    here = os.path.dirname(os.path.abspath(__file__))
    for f in sorted(glob.glob("/srv/projects/.secrets/*-shared.env")) + [os.path.join(here, "..", "config.env")]:
        try:
            for line in open(f):
                s = line.strip()
                s = s[7:] if s.startswith("export ") else s
                if s.startswith(name + "="):
                    val = s.split("=", 1)[1].strip().strip('"').strip("'")
                    if val:
                        return val
        except OSError:
            pass
    return ""


def api_key():
    key = find_key("BFL_API_KEY") or find_key("FLUX_API_KEY")
    if not key:
        raise RuntimeError("BFL_API_KEY not set (env, /srv/projects/.secrets/*-shared.env or the skill's config.env). "
                           "Key from https://dashboard.bfl.ai")
    os.environ.setdefault("BFL_API_KEY", key)  # so redact() also covers a key that came from a file
    return key


class HttpError(RuntimeError):
    def __init__(self, code, body, url):
        self.code, self.body = code, body
        try:
            self.json = json.loads(body)
        except ValueError:
            self.json = None
        super().__init__(redact(f"HTTP {code} {url.split('?')[0]}: {body[:1200]}"))


class _BflOnlyRedirects(urllib.request.HTTPRedirectHandler):
    """urllib copies headers (x-key included) onto redirects: refuse any redirect that leaves *.bfl.ai."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not BFL_HOST.match(newurl):
            raise RuntimeError(f"refusing to follow a redirect off bfl.ai with the API key attached ({newurl.split('?')[0]})")
        if req.get_method() != "GET":
            # urllib would replay a redirected POST as a GET, and an error on that GET would look like the submit
            # being refused (and get it re-sent). Surface the 3xx instead: one request, one bill.
            return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_KEYED = urllib.request.build_opener(_BflOnlyRedirects)


def http(method, url, key=None, body=None, timeout=120, raw=False):
    """JSON request. `key` is sent as x-key, and only to *.bfl.ai (never to the delivery host). Raises HttpError / RuntimeError."""
    if key and not BFL_HOST.match(url):
        raise RuntimeError(f"refusing to send the API key to a non-BFL host ({url.split('?')[0]})")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if key:
        req.add_header("x-key", key)
    req.add_header("Accept", "application/json" if not raw else "*/*")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with (_KEYED.open(req, timeout=timeout) if key else urllib.request.urlopen(req, timeout=timeout)) as r:
            payload = r.read()
            return payload if raw else json.loads(payload.decode())
    except urllib.error.HTTPError as e:
        try:
            err = e.read().decode(errors="replace")
        except Exception:
            err = ""
        raise HttpError(e.code, err, url) from e
    except (urllib.error.URLError, OSError, ValueError) as e:  # DNS/TLS/timeout/bad JSON
        raise RuntimeError(redact(f"{method} {url.split('?')[0]} failed: {e}")) from e


def image_arg(path_or_url, label):
    """http(s) URLs pass through; local files are size-checked and base64-encoded."""
    if re.match(r"^https?://", path_or_url, re.I):
        return path_or_url
    if not os.path.exists(path_or_url):
        raise RuntimeError(f"{label} not found: {path_or_url}")
    try:
        from PIL import Image
        with Image.open(path_or_url) as im:
            w, h = im.size
        if min(w, h) < 256:
            raise RuntimeError(f"{label} is {w}x{h}; FLUX 3 needs >= 256x256")
        if w * h > 16_000_000:
            raise RuntimeError(f"{label} is {w}x{h} ({w * h / 1e6:.1f} MP); FLUX 3 accepts <= 16 MP — downscale it first")
    except ImportError:
        pass  # no Pillow: let the API validate
    with open(path_or_url, "rb") as f:
        return base64.b64encode(f.read()).decode()


def sniff_ext(blob):
    if blob[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if blob[:3] == b"\xff\xd8\xff":
        return "jpg"
    if blob[:4] == b"RIFF" and blob[8:12] == b"WEBP":
        return "webp"
    return None


def save_bytes(blob, output, log=print):
    """Write the image, converting when the API's format differs from the requested extension. Returns the path."""
    want = os.path.splitext(output)[1].lower().lstrip(".") or "png"
    want = "jpg" if want == "jpeg" else want
    got = sniff_ext(blob)
    if got is None or got == want:
        with open(output, "wb") as f:
            f.write(blob)
        return output
    try:
        import io
        from PIL import Image
        im = Image.open(io.BytesIO(blob))
        if want == "jpg" and im.mode not in ("RGB", "L"):
            im = im.convert("RGB")
        im.save(output, quality=95) if want == "jpg" else im.save(output)
        return output
    except ImportError:
        alt = os.path.splitext(output)[0] + "." + got
        log(f"NOTE: FLUX returned {got}; no Pillow to convert, writing {alt} (--skip-existing looks for the name you "
            f"asked for: pass --output {alt} on a rerun)")
        with open(alt, "wb") as f:
            f.write(blob)
        return alt


def dims(path):
    try:
        from PIL import Image
        with Image.open(path) as im:
            return im.size
    except Exception:
        return None


def generate(prompt, output, images=(), aspect="16:9", resolution="1k", safety=2, grounding=True,
             timeout_s=600, retries=2, log=print):
    """Generate (no images) or edit / compose (images in order) and save to `output`.

    Returns dict(model, size, seconds, credits, usd, files, task_id, expanded_prompt).
    Raises RuntimeError on failure (moderation, timeout, bad input).
    """
    key = api_key()
    images = list(images)
    if len(images) > MAX_REFS:
        raise RuntimeError(f"FLUX 3 takes at most {MAX_REFS} images (got {len(images)})")
    if aspect not in ASPECTS:
        raise RuntimeError(f"aspect {aspect} not supported; use one of {', '.join(ASPECTS)}")
    res_tier = SIZES.get(str(resolution).lower())
    if not res_tier:
        raise RuntimeError(f"size {resolution} not supported; use 768sq | 1K | 1.5K | 2K | 4K")
    body = {"prompt": prompt, "aspect_ratio": aspect, "resolution": res_tier,
            "safety_tolerance": int(safety), "grounding": bool(grounding)}
    if images:
        body["images"] = [image_arg(p, f"image {i + 1}") for i, p in enumerate(images)]
    os.makedirs(os.path.dirname(output) or ".", exist_ok=True)
    log(f"FLUX 3 Image | {'edit' if images else 'generate'} | aspect={aspect} | {res_tier} | refs={len(images)} | "
        f"grounding={'on' if grounding else 'off'}")

    t0 = time.time()
    # Submit. One request, one bill: only retry when the API answered and clearly did NOT start a task:
    #   429 (rate limit / active-task cap) and 503 (unavailable).
    # A 502 / 504 gateway answer, a network error or a timeout is never retried: BFL may have accepted (and billed)
    # the task already.
    attempt, res = 0, None
    while res is None:
        try:
            res = http("POST", f"{API}{IMAGE_PATH}", key, body, timeout=180)
        except HttpError as e:
            if e.code == 429 and time.time() - t0 < timeout_s:
                log("  429 from BFL (rate limit / active-task cap) — waiting 10 s for a free slot...")
                time.sleep(10)
                continue
            if e.code == 503 and attempt < retries:
                attempt += 1
                log(f"  submit refused ({e.code}), retry {attempt}/{retries}")
                time.sleep(4 * attempt)
                continue
            if e.code in (500, 502, 504) or 300 <= e.code < 400:
                raise RuntimeError(f"{e} — not retried: the task may have been accepted; check https://dashboard.bfl.ai "
                                   "before running again")
            raise
        except RuntimeError as e:
            raise RuntimeError(f"{e} — not retried: the task may have been accepted; check https://dashboard.bfl.ai "
                               "before running again")
    task_id, poll_url, quoted = res.get("id"), res.get("polling_url"), res.get("cost")
    if not task_id or not poll_url:
        raise RuntimeError(f"no task id / polling_url in response: {json.dumps(res)[:800]}")
    log(f"  task {task_id}" + (f" | quoted {quoted} credits (~${quoted * USD_PER_CREDIT:.3f})"
                               if isinstance(quoted, (int, float)) else ""))

    side = {"provider": "bfl", "model": MODEL_ID, "task_id": task_id, "polling_url": poll_url,
            "quoted_cost_credits": quoted, "aspect_ratio": aspect, "resolution": res_tier,
            "safety_tolerance": int(safety), "grounding": bool(grounding), "prompt": prompt,
            "images": [public_ref(p) for p in images]}
    with open(output + ".json", "w") as f:  # the task id survives even if polling or the download fails
        json.dump(side, f, indent=2)
    return wait_and_save(side, output, key, timeout_s, t0, log)


def public_ref(p):
    """A ref as it may appear in shareable files: local paths absolute, URLs without their (possibly signed) query."""
    if re.match(r"^https?://", p, re.I):
        return p.split("?")[0] + ("?<signed>" if "?" in p else "")
    return os.path.abspath(p)


def wait_and_save(side, output, key, timeout_s, t0=None, log=print):
    """Poll a submitted task until Ready, download result.sample, write the sidecar. Used by generate() and --resume."""
    t0 = t0 or time.time()
    task_id, poll_url, quoted = side["task_id"], side["polling_url"], side.get("quoted_cost_credits")

    def write_side(path):
        with open(path + ".json", "w") as f:
            json.dump(side, f, indent=2)

    last, poll_errors, odd = None, 0, 0
    while True:
        time.sleep(1.5)
        try:
            r = http("GET", poll_url, key, timeout=60)
            poll_errors = 0
        except HttpError as e:
            if isinstance(e.json, dict) and e.json.get("status"):  # failed tasks can answer 503 with a status body
                r = e.json
            elif poll_errors < 5:
                poll_errors += 1
                time.sleep(2 * poll_errors)
                continue
            else:
                raise
        except RuntimeError:
            if poll_errors < 5:
                poll_errors += 1
                time.sleep(2 * poll_errors)
                continue
            raise
        status = r.get("status")
        if status != last:
            log(f"  [{int(time.time() - t0):3d}s] {status}")
            last = status
        if status == "Ready":
            break
        if status in TERMINAL_BAD:
            hint = {"Request Moderated": " — the prompt or an input image was blocked; rephrase (resubmitting unchanged fails again)",
                    "Content Moderated": " — the output was blocked; adjust the prompt and resubmit"}.get(status, "")
            raise RuntimeError(f"{status}{hint}: {json.dumps(r.get('details') or r.get('result') or r)[:800]}")
        if status not in WORKING:  # missing or undocumented status: give it ~30 s, then report instead of waiting blind
            odd += 1
            if odd >= 20:
                raise RuntimeError(f"unexpected status {status!r} for 20 polls (task {task_id}): {json.dumps(r)[:800]}")
        else:
            odd = 0
        if time.time() - t0 > timeout_s:
            raise RuntimeError(f"timed out after {timeout_s}s (task {task_id}); finish it later with "
                               f"--resume {output}.json")

    result = r.get("result") or {}
    url = result.get("sample")
    if not (isinstance(url, str) and url.startswith("http")):
        raise RuntimeError(f"Ready but no result.sample URL (task {task_id}): {json.dumps(result)[:800]}")
    try:
        blob = http("GET", url, None, timeout=300, raw=True)  # signed delivery URL: never send x-key here
    except RuntimeError as e:
        raise RuntimeError(f"download failed (task {task_id} is finished and billed; the URL is short-lived): {e}")
    final = save_bytes(blob, output, log)
    seconds = round(time.time() - t0, 1)
    credits = r.get("cost", quoted)
    wh = dims(final)
    side.update(seconds=seconds, cost_credits=credits, size=f"{wh[0]}x{wh[1]}" if wh else None,
                expanded_prompt=result.get("prompt"), model_seconds=result.get("duration"))
    if final != output and os.path.exists(output + ".json"):
        os.remove(output + ".json")
    write_side(final)
    return dict(model=MODEL_ID, size=side["size"] or side.get("resolution"), seconds=seconds, credits=credits,
                usd=credits * USD_PER_CREDIT if isinstance(credits, (int, float)) else None,
                files=[final], task_id=task_id, expanded_prompt=result.get("prompt"))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--prompt", required=True)
    p.add_argument("--output", required=True, help="Output file (.png/.jpg/.webp)")
    p.add_argument("--ref", action="append", default=[], help="Reference image (repeatable, up to 10 incl. --edit)")
    p.add_argument("--edit", default=None, help="Source image to edit (sent first)")
    p.add_argument("--aspect", default=None, choices=ASPECTS, help="Default 16:9, or auto with --edit")
    p.add_argument("--size", default="1K", help="768sq | 1K | 1.5K | 2K | 4K (default 1K)")
    p.add_argument("--safety", type=int, default=2, choices=range(0, 8), metavar="0-7", help="safety_tolerance (default 2; keep 2 for brand work)")
    p.add_argument("--no-grounding", action="store_true", help="Skip web/image search: faster, no outside imagery")
    p.add_argument("--timeout", type=int, default=600)
    p.add_argument("--retries", type=int, default=1, help="Submit retries on HTTP 503 only (429 waits for a slot; a 500/502/504, network error or timeout is never re-sent)")
    p.add_argument("--resume", metavar="SIDECAR_JSON", help="Finish a submitted task (timed out / download failed) from its <output>.json")
    p.add_argument("--skip-existing", action="store_true")
    if "--resume" in sys.argv:  # --resume needs no prompt/output
        for a in p._actions:
            if a.dest in ("prompt", "output"):
                a.required = False
    args = p.parse_args()
    if args.timeout <= 0 or args.retries < 0:
        p.error("--timeout must be > 0 and --retries >= 0")

    if args.resume:
        try:
            side = json.load(open(args.resume))
            out = args.output or args.resume[:-5]
            r_ = wait_and_save(side, out, api_key(), args.timeout)
        except (RuntimeError, OSError, ValueError, KeyError) as e:
            print(f"FAILED: {redact(e)}")
            sys.exit(1)
        print(f"SAVED {r_['files'][0]} ({r_['size']}, {r_['model']}, resumed task {r_['task_id']})")
        return
    if not args.prompt or not args.output:
        p.error("--prompt and --output are required")
    if args.skip_existing and os.path.exists(args.output):
        print(f"SKIP {args.output} (exists)")
        return
    images = ([args.edit] if args.edit else []) + list(args.ref)
    aspect = args.aspect or ("auto" if args.edit else "16:9")
    try:
        r = generate(args.prompt, args.output, images=images, aspect=aspect, resolution=args.size, safety=args.safety,
                     grounding=not args.no_grounding, timeout_s=args.timeout, retries=args.retries)
    except RuntimeError as e:
        print(f"FAILED: {redact(e)}")
        sys.exit(1)
    usd = f" | {r['credits']} credits (~${r['usd']:.3f})" if r["usd"] is not None else ""
    print(f"SAVED {', '.join(r['files'])} ({r['size']}, {r['model']}, {SIZES[args.size.lower()]}) in {int(r['seconds'])}s{usd}")


if __name__ == "__main__":
    main()
