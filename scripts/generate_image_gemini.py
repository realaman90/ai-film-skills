#!/usr/bin/env python3
"""Generate, edit, cut out, layer or upscale a still with Nano Banana 3 (Gemini image generation).

ALTERNATIVE still model — the default is GPT Image 2.6 Sunburst: scripts/generate_image_gpt.py.
EXCEPTION: a "change only X" edit goes here first. Measured 2026-12-08 (reference/learnings.md): Nano Banana 3 left
every pixel outside the edit alone (PSNR 50 dB), GPT Image 2.6 redrew the whole frame (PSNR 28 dB).
Default model here: Nano Banana 3 (`gemini-nano-banana-3`, GA 2026-12-08). Talks REST directly to the Interactions
API (urllib, Python 3.9 OK — no google-genai, no Pillow needed), the same route generate_video_omni.py uses:
    POST https://generativelanguage.googleapis.com/v1beta/interactions     header  x-goog-api-key: $GEMINI_API_KEY
The call is synchronous; the image comes back inline (base64) in steps[].content[].

Usage:
    source ~/config.env   # GEMINI_API_KEY (paid tier: Gemini image models have no free tier)

    # Text-to-image (16:9 at 1K unless told otherwise)
    python scripts/generate_image_gemini.py --prompt "A cat on a hill at sunset" --output cat.png

    # Size and aspect: 1K | 2K | 4K | 8K (8K = Nano Banana 3 only) · 14 aspect ratios incl. 4:5, 21:9, 1:4, 8:1
    python scripts/generate_image_gemini.py --prompt "..." --aspect 16:9 --size 2K --output scene.png

    # Character / set / product references (up to 14 images in total)
    python scripts/generate_image_gemini.py --prompt "Same person walking in rain" --ref refs/char.png --output scene.png

    # Edit an image (output keeps the source's shape unless --aspect is given; it comes back at 1K unless --size is given)
    python scripts/generate_image_gemini.py --prompt "Change only the mug to terracotta. Keep everything else exactly the same." \
        --edit source.png --size 2K --output edited.png

    # Hard-mask edit: only the WHITE area of a same-size black/white PNG may change (Nano Banana 3)
    python scripts/generate_image_gemini.py --prompt "Replace the mug inside the masked area with ..." \
        --edit source.png --mask mask.png --output edited.png

    # Transparent PNG: a cut-out or an overlay asset with real alpha (Nano Banana 3)
    python scripts/generate_image_gemini.py --prompt "A sage-green mug, isolated, no shadow, no surface" \
        --aspect 1:1 --size 2K --background transparent --output mug.png
    python scripts/generate_image_gemini.py --prompt "Extract only the dog onto a transparent background, keep its position" \
        --edit photo.png --background transparent --output dog.png

    # Layer decomposition for parallax: 3-6 full-canvas PNGs, layer0 = the filled-in background (Nano Banana 3)
    python scripts/generate_image_gemini.py --edit hero.png --layers --thinking high --size 2K --output layers/hero.png \
        --prompt "Decompose this image into 3 separate full-canvas registered layers, keeping every element at its exact original pixel coordinates and scale (do not re-center, enlarge, or crop any layer): (1) the clean, fully inpainted background with all foreground subjects removed, (2) the woman, (3) the table and cup."
    #   -> layers/hero_layer0.png, hero_layer1.png, ...

    # Upscale an existing image to 2K / 4K / 8K, composition kept (Nano Banana 3; no prompt)
    python scripts/generate_image_gemini.py --upscale storyboard/hero.png --size 4K --output storyboard/hero_4k.png

    # Refine the previous result by talking to it (prints an interaction id after every run)
    python scripts/generate_image_gemini.py --previous <interaction id> --prompt "Warmer light, keep everything else" --output v2.png

    # Older models
    python scripts/generate_image_gemini.py --model nb21|nb2|pro|lite --prompt "..." --output scene.png

Notes:
    - Cost (Dec 2026): Nano Banana 3 image output $30 / 1M tokens = $0.034 (1K) · $0.050 (2K) · $0.113 (4K) · $0.340 (8K),
      PLUS thinking tokens at $7.50 / 1M (about +$0.005 to $0.02 per image at the default `medium`). The SAVED line prints
      the cost from the tokens the API reports. Same price as Nano Banana 2.1; Pro is $0.134 (1K/2K) · $0.24 (4K).
    - 4K / 8K and `--thinking high` can take minutes: the timeout is 300 s (900 s for 4K / 8K). A timed-out call is NOT
      re-sent (it may have finished and billed) — raise --timeout instead.
    - One request, one bill: the request is re-sent only when the API clearly turned it away (HTTP 429 / 503, or no
      connection). After that the same interaction is polled; a 5xx, a dropped connection or an answer without an
      image stops with the reason (and the interaction id) instead of paying for a second image.
    - Layers and upscales come back at the API's own size for that shape (16:9 at 1K = 1344x756; an upscale is 2x the
      input, e.g. 1344x756 -> 2688x1512): stack returned layers on the returned layer0, not on the original file.
    - Without `--background transparent` an image asked to be "on a transparent background" may come back with a painted
      checkerboard. Use the flag; the SAVED line says `alpha` when the PNG really has an alpha channel.
    - Inputs are sent inline: keep them under ~14 MB in total (a 4K PNG can be more — pass a JPEG).
"""
import argparse
import base64
import json
import mimetypes
import os
import re
import socket
import struct
import sys
import time
import urllib.error
import urllib.request

API = "https://generativelanguage.googleapis.com/v1beta"
API_REVISION = "2026-05-20"
NB3 = "gemini-nano-banana-3"
ALIASES = {
    "nb3": NB3, "3": NB3,
    "nb21": "gemini-nano-banana-2.1", "2.1": "gemini-nano-banana-2.1",
    "nb2": "gemini-3.1-flash-image",
    "pro": "gemini-3-pro-image",
    "lite": "gemini-3.1-flash-lite-image",
}
# sizes / thinking levels per model, and $ per 1M tokens (input, text+thinking output, image output) — aistudio.google.com/docs, 2026-12-08
SPECS = {
    NB3: {"label": "Nano Banana 3", "sizes": ["1K", "2K", "4K", "8K"], "thinking": ["minimal", "medium", "high"], "usd_m": (1.50, 7.50, 30.0)},
    "gemini-nano-banana-2.1": {"label": "Nano Banana 2.1", "sizes": ["1K", "2K", "4K"], "thinking": ["minimal", "medium", "high"], "usd_m": (1.50, 7.50, 30.0)},
    "gemini-3.1-flash-image": {"label": "Nano Banana 2", "sizes": ["512", "1K", "2K", "4K"], "thinking": ["minimal", "high"], "usd_m": (0.50, 3.00, 60.0)},
    "gemini-3-pro-image": {"label": "Nano Banana Pro", "sizes": ["1K", "2K", "4K"], "thinking": [], "usd_m": (2.00, 12.00, 120.0)},
    "gemini-3.1-flash-lite-image": {"label": "Nano Banana 2 Lite", "sizes": ["1K"], "thinking": ["minimal", "high"], "usd_m": (0.25, 1.50, 30.0)},
}
ASPECTS = ["1:1", "1:4", "1:8", "2:3", "3:2", "3:4", "4:1", "4:3", "4:5", "5:4", "8:1", "9:16", "16:9", "21:9"]
MIME = {"png": "image/png", "jpeg": "image/jpeg", "webp": "image/webp", "gif": "image/gif"}
EXT_FMT = {".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg"}
MAX_INLINE_MB = 14


def redact(text):
    """Never let an API key reach stdout/stderr/transcripts."""
    t = str(text)
    key = os.environ.get("GEMINI_API_KEY")
    if key and len(key) > 6:
        t = t.replace(key, "***")
    return re.sub(r"(key=|AIza)[A-Za-z0-9_\-]{8,}", r"\1***", t)


def die(msg, code=1):
    print(f"ERROR: {redact(msg)}")
    sys.exit(code)


class ApiError(RuntimeError):
    def __init__(self, code, text):
        super().__init__(text)
        self.code = code


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never follow a redirect: urllib would turn an accepted POST into a GET, and an error on that GET would look
    like the POST being refused (and get it re-sent). A 3xx surfaces as an ApiError instead."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)


def http(method, url, key, body=None, timeout=300):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("x-goog-api-key", key)
    req.add_header("Api-Revision", API_REVISION)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with _OPENER.open(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            err = e.read().decode()
        except Exception:
            err = ""
        raise ApiError(e.code, redact(f"HTTP {e.code}: {err[:1500]}")) from e


def image_info(raw):
    """(format, width, height, has_alpha) from the file's own bytes — png / jpeg / webp / gif; Nones if unknown."""
    if raw[:8] == b"\x89PNG\r\n\x1a\n" and len(raw) >= 26:
        w, h = struct.unpack(">II", raw[16:24])
        return "png", w, h, raw[25] in (4, 6) or b"tRNS" in raw[:4096]
    if raw[:3] == b"\xff\xd8\xff":
        i = 2
        while i + 9 < len(raw):
            if raw[i] != 0xFF:
                i += 1
                continue
            m = raw[i + 1]
            if m == 0xFF:
                i += 1
                continue
            if m in (0x01, 0xD8) or 0xD0 <= m <= 0xD7:
                i += 2
                continue
            if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", raw[i + 5:i + 9])
                return "jpeg", w, h, False
            i += 2 + struct.unpack(">H", raw[i + 2:i + 4])[0]
        return "jpeg", None, None, False
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP" and len(raw) >= 30:
        chunk = raw[12:16]
        if chunk == b"VP8X":
            return "webp", 1 + int.from_bytes(raw[24:27], "little"), 1 + int.from_bytes(raw[27:30], "little"), bool(raw[20] & 0x10)
        if chunk == b"VP8 ":
            w, h = struct.unpack("<HH", raw[26:30])
            return "webp", w & 0x3FFF, h & 0x3FFF, False
        if chunk == b"VP8L":
            b = int.from_bytes(raw[21:25], "little")
            return "webp", (b & 0x3FFF) + 1, ((b >> 14) & 0x3FFF) + 1, bool((b >> 28) & 1)
        return "webp", None, None, False
    if raw[:6] in (b"GIF87a", b"GIF89a"):
        w, h = struct.unpack("<HH", raw[6:10])
        return "gif", w, h, False
    return None, None, None, False


def load_image(path, label):
    if not os.path.exists(path):
        die(f"{label} not found: {path}")
    with open(path, "rb") as f:
        raw = f.read()
    fmt, w, h, _ = image_info(raw)
    mime = MIME.get(fmt) or mimetypes.guess_type(path)[0] or "application/octet-stream"
    return {"path": path, "raw_len": len(raw), "data": base64.b64encode(raw).decode(), "mime": mime, "fmt": fmt, "w": w, "h": h}


def closest_aspect(w, h):
    def ratio(a):
        x, y = a.split(":")
        return int(x) / int(y)
    return min(ASPECTS, key=lambda a: abs(ratio(a) - w / h) / ratio(a))


def find_images(interaction):
    """Every image the model returned, in order (base64 strings)."""
    out = []
    for step in interaction.get("steps") or []:
        if step.get("type") != "model_output":
            continue
        for c in step.get("content") or []:
            if c.get("type") == "image" and c.get("data"):
                out.append(c["data"])
    if not out and (interaction.get("output_image") or {}).get("data"):
        out.append(interaction["output_image"]["data"])
    return out


def find_text(interaction):
    parts = []
    for step in interaction.get("steps") or []:
        if step.get("type") == "model_output":
            parts += [c.get("text", "") for c in step.get("content") or [] if c.get("type") == "text"]
    return " ".join(p.strip() for p in parts if p and p.strip())


def cost_of(usage, model):
    """($, 'N image + M thinking tokens') from the usage block the API returns; (None, '') when it cannot be priced."""
    spec = SPECS.get(model)
    if not spec or not isinstance(usage, dict):
        return None, ""
    by = {m.get("modality"): m.get("tokens", 0) for m in usage.get("output_tokens_by_modality") or []}
    img, txt = by.get("image", 0), by.get("text", 0)
    thought = usage.get("total_thought_tokens", 0) or 0
    inp = usage.get("total_input_tokens", 0) or 0
    if not img:
        return None, ""
    r_in, r_txt, r_img = spec["usd_m"]
    usd = (inp * r_in + (txt + thought) * r_txt + img * r_img) / 1e6
    return usd, f"{img} image + {thought} thinking tokens"


def write_image(raw, path):
    """Write the bytes at `path`. If the model returned another format than the extension asks for, convert with
    Pillow when it is installed, else keep the real extension. Returns (final path, 'WxH[, alpha]')."""
    fmt, w, h, alpha = image_info(raw)
    stem, ext = os.path.splitext(path)
    want = EXT_FMT.get(ext.lower())
    final = path
    if fmt and fmt != want:
        try:
            import io
            from PIL import Image
            img = Image.open(io.BytesIO(raw))
            if want == "jpeg" and img.mode in ("RGBA", "LA", "P"):
                img = img.convert("RGB")
            img.save(path)
            raw = None
        except Exception:
            final = stem + {"jpeg": ".jpg"}.get(fmt, "." + fmt)
            print(f"NOTE: the model returned {fmt.upper()} and it could not be converted here; saved as {final} "
                  f"(--skip-existing looks for the name you asked for: pass --output {final} on a rerun)")
    if raw is not None:
        with open(final, "wb") as f:
            f.write(raw)
    dims = f"{w}x{h}" if w and h else "size unknown"
    return final, dims + (", alpha" if alpha else "")


def preview(body):
    def short(v):
        if isinstance(v, dict):
            return {k: (f"<base64 {len(x) * 3 // 4 // 1024} KB>" if k == "data" and isinstance(x, str) else short(x)) for k, x in v.items()}
        if isinstance(v, list):
            return [short(x) for x in v]
        return v
    return short(body)


def main():
    p = argparse.ArgumentParser(description="Generate / edit / cut out / layer / upscale a still with Nano Banana 3 (Gemini)",
                                epilog="Examples and notes: see the docstring at the top of this file.")
    p.add_argument("--prompt", default=None, help="What to make or change (required except with --upscale)")
    p.add_argument("--output", required=True, help="Output file (.png or .jpg). --layers writes <name>_layer0.png, _layer1.png, ...")
    p.add_argument("--ref", action="append", default=[], help="Reference image (repeatable; up to 14 images in total: about 10 objects + 4 characters)")
    p.add_argument("--edit", default=None, help="Source image to edit / cut out / decompose")
    p.add_argument("--mask", default=None, help="Hard mask for --edit: binary PNG, same pixel size, WHITE = may change (Nano Banana 3)")
    p.add_argument("--upscale", default=None, help="Image to upscale to --size 2K|4K|8K (default 2K), composition kept; no prompt (Nano Banana 3)")
    p.add_argument("--layers", action="store_true", help="Save EVERY returned image (layer decomposition of --edit: layer0 = background) (Nano Banana 3)")
    p.add_argument("--aspect", default=None, help=f"{' | '.join(ASPECTS)} (default 16:9; an --edit keeps its source's shape)")
    p.add_argument("--size", default=None, help="1K (default) | 2K | 4K | 8K (8K: Nano Banana 3; 512: Nano Banana 2 only)")
    p.add_argument("--background", default=None, choices=["auto", "transparent", "opaque"],
                   help="transparent = real RGBA PNG (cut-outs, overlays); opaque = force a background (Nano Banana 3)")
    p.add_argument("--thinking", default=None, choices=["minimal", "medium", "high"],
                   help="Thinking level (API default: medium on 3 and 2.1). high for dense layouts and layer splits; minimal is fastest")
    p.add_argument("--previous", default=None, help="Interaction id of an earlier run to refine conversationally")
    p.add_argument("--model", default="nb3",
                   help="nb3 = gemini-nano-banana-3 (default since 2026-12-08: 8K, transparent PNG, layers, hard masks, upscaling) | "
                        "nb21 = gemini-nano-banana-2.1 | nb2 = gemini-3.1-flash-image (deprecated) | pro = gemini-3-pro-image "
                        "(Nano Banana Pro: dense typography, slower, 4x the price) | lite = gemini-3.1-flash-lite-image (1K drafts) | "
                        "or any raw model id")
    p.add_argument("--timeout", type=int, default=None, help="Seconds to wait for the response (default 300; 900 for 4K / 8K)")
    p.add_argument("--retries", type=int, default=3,
                   help="Attempts while the API turns the request away (HTTP 429 / 503, no connection); an accepted request is never re-sent (default 3)")
    p.add_argument("--skip-existing", action="store_true", help="Skip if the output already exists")
    p.add_argument("--dry-run", action="store_true", help="Print the request (images as sizes) and exit; no API call, no cost")
    args = p.parse_args()

    stem, ext = os.path.splitext(args.output)
    first_out = f"{stem}_layer0{ext}" if args.layers else args.output

    model = ALIASES.get(args.model.lower(), args.model)
    spec = SPECS.get(model)          # None for a raw id we do not know: no local checks, the API decides
    older = spec is not None and model != NB3

    # ---- what was asked for, checked before any money is spent
    if ext.lower() not in EXT_FMT:
        die(f"--output must end in .png or .jpg (got {ext or 'no extension'})")
    if args.upscale:
        if (args.prompt or args.edit or args.ref or args.mask or args.layers or args.previous
                or args.background or args.thinking):
            die("--upscale takes only an image (plus --size / --output): no prompt, other inputs, --background or --thinking")
        if args.aspect:
            die("--upscale keeps the image's own shape; drop --aspect")
    elif not args.prompt:
        die("--prompt is required (only --upscale runs without one)")
    if args.retries < 1:
        die("--retries must be 1 or more")
    if args.timeout is not None and args.timeout <= 0:
        die("--timeout must be a positive number of seconds")
    if args.mask and not args.edit:
        die("--mask needs --edit (the image the mask belongs to)")
    if args.layers and not args.edit:
        die("--layers needs --edit (the image to split into layers)")
    for flag, on in (("--upscale", args.upscale), ("--mask", args.mask), ("--layers", args.layers),
                     ("--background", args.background), ("--size 8K", (args.size or "").upper() == "8K")):
        if on and older:
            die(f"{flag} needs Nano Banana 3 (--model nb3); {spec['label']} does not have it")
    size = args.size.upper() if args.size else ("2K" if args.upscale else None)
    if size and spec and size not in spec["sizes"]:
        die(f"--size {args.size}: {spec['label']} takes {' | '.join(spec['sizes'])}")
    if args.upscale and size == "1K":
        die("--upscale goes to 2K, 4K or 8K")
    if args.thinking and spec is not None and args.thinking not in spec["thinking"]:
        die(f"--thinking {args.thinking}: {spec['label']} takes {' | '.join(spec['thinking']) or 'no thinking level'}")
    if args.aspect and args.aspect not in ASPECTS:
        die(f"--aspect {args.aspect}: use one of {' | '.join(ASPECTS)}")
    if args.background == "transparent" and EXT_FMT[ext.lower()] != "png":
        die("--background transparent needs a .png output (JPEG has no alpha)")
    if args.layers and EXT_FMT[ext.lower()] != "png":
        die("--layers writes PNG layers (with alpha); give a .png --output")
    if args.layers and args.background == "transparent":
        die("--layers with --background transparent would make the background layer transparent too; drop --background")
    if args.skip_existing and os.path.exists(first_out):   # after the checks above: a wrong flag is still an error
        print(f"SKIP {first_out} (exists)")
        return

    # ---- inputs
    content, images = [], []
    if args.upscale:
        src = load_image(args.upscale, "--upscale image")
        if size == "8K" and src["w"] and src["h"] and not ((src["w"] // 32) * (src["h"] // 32) > 2048 or max(src["w"], src["h"]) >= 4096):
            die(f"8K upscaling needs a 2K-class input; {args.upscale} is {src['w']}x{src['h']}. Upscale to 2K first, then that result to 8K")
        images.append(src)
        content.append({"type": "image", "mime_type": src["mime"], "data": src["data"]})
    else:
        base = None
        if args.edit:
            base = load_image(args.edit, "--edit image")
            item = {"type": "image", "mime_type": base["mime"], "data": base["data"]}
            if args.mask:
                item["annotations"] = [{"type": "image_metadata", "reference_type": "base_image"}]
            images.append(base)
            content.append(item)
        if args.mask:
            mask = load_image(args.mask, "--mask")
            if mask["fmt"] != "png":
                die("--mask must be a PNG (white = may change, black = keep); JPEG masks are rejected by the API")
            if base["w"] and mask["w"] and (base["w"], base["h"]) != (mask["w"], mask["h"]):
                die(f"--mask is {mask['w']}x{mask['h']} but --edit is {base['w']}x{base['h']}; they must match pixel for pixel")
            if base["w"] and min(base["w"], base["h"]) < 512:
                die(f"hard-mask edits need a base image of at least 512x512 (got {base['w']}x{base['h']})")
            images.append(mask)
            content.append({"type": "image", "mime_type": "image/png", "data": mask["data"],
                            "annotations": [{"type": "image_metadata", "reference_type": "mask"}]})
        for r in args.ref:
            ref = load_image(r, "--ref image")
            images.append(ref)
            content.append({"type": "image", "mime_type": ref["mime"], "data": ref["data"]})
        content.append({"type": "text", "text": args.prompt})
        if len(images) > 14:
            die(f"{len(images)} input images; the models take 14 at most")
    total_mb = sum(i["raw_len"] for i in images) / 1e6
    if total_mb > MAX_INLINE_MB:
        die(f"inputs add up to {total_mb:.1f} MB; inline requests take about {MAX_INLINE_MB} MB. Re-save the big ones as JPEG "
            "(sips -s format jpeg -s formatOptions 90 in.png --out in.jpg) or scale them down (sips -Z 2048 in.png)")

    # ---- output shape
    aspect = args.aspect
    if not aspect and not args.upscale and not args.previous:
        if not args.edit:
            aspect = "16:9"
        elif (args.layers or args.ref) and images[0]["w"]:
            aspect = closest_aspect(images[0]["w"], images[0]["h"])   # keep the source's shape (layers must register)
            x, y = (int(v) for v in aspect.split(":"))
            src_r = images[0]["w"] / images[0]["h"]
            if abs(x / y - src_r) / src_r > 0.01:
                print(f"NOTE: the source is {images[0]['w']}x{images[0]['h']}; the API takes fixed ratios, so the output will be {aspect} "
                      "and may be slightly reframed. Pad or crop the source to an exact ratio first if layers must register pixel for pixel.")
    fmt_out = EXT_FMT[ext.lower()]
    rf = {"type": "image", "mime_type": "image/png" if (args.layers or args.background == "transparent") else MIME[fmt_out]}
    if aspect:
        rf["aspect_ratio"] = aspect
    if size:
        rf["image_size"] = size
    if args.background:
        rf["background"] = args.background
    body = {"model": model, "input": content, "response_format": rf}
    gen = {}
    if args.thinking:
        gen["thinking_level"] = args.thinking
    if args.upscale:
        gen["image_config"] = {"task": "upscale"}
    if gen:
        body["generation_config"] = gen
    if args.mask:
        body["response_modalities"] = ["text", "image"]   # as in Google's hard-mask example
    if args.previous:
        body["previous_interaction_id"] = args.previous

    timeout = args.timeout or (900 if (size in ("4K", "8K")) else 300)
    what = ("upscale" if args.upscale else "layers" if args.layers else "mask edit" if args.mask else "edit" if args.edit else "generate")
    print(f"Nano Banana | {model} | {what} | {aspect or 'source shape'} {size or ('2K' if args.upscale else '1K')}"
          + (f" | background {args.background}" if args.background else "") + (f" | thinking {args.thinking}" if args.thinking else "")
          + (f" | {len(images)} input image(s), {total_mb:.1f} MB" if images else ""))
    if args.dry_run:
        print(json.dumps(preview(body), indent=2))
        return
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        die("GEMINI_API_KEY not set. Add it to config.env (https://aistudio.google.com/apikey, billing enabled) and `source ~/config.env`.")

    # ---- call
    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    out_dir = os.path.dirname(os.path.abspath(args.output))
    if not os.access(out_dir, os.W_OK):
        die(f"cannot write to {out_dir}; fix that before paying for an image")
    t0 = time.time()
    late = (f"no answer within {timeout} s. NOT re-sent: the image may have been made and billed. Rerun with a higher "
            "--timeout (4K / 8K and --thinking high can take several minutes)")
    # 1) Create the interaction. Re-send ONLY when the API certainly did not take the request (HTTP 429 / 503, or no
    #    connection at all). Any other failure may already be running and billed, so it is reported, never re-sent.
    res = None
    for attempt in range(1, args.retries + 1):
        try:
            res = http("POST", f"{API}/interactions", key, body, timeout=timeout)
            break
        except ApiError as e:
            if e.code not in (429, 503) or attempt == args.retries:
                hint = ("\n  Gemini image models have no free tier: this key's project needs billing enabled."
                        if e.code == 429 and "limit: 0" in str(e) else "")
                die(str(e) + hint)
            wait = (15 if e.code == 429 else 4) * attempt
            print(f"  attempt {attempt}/{args.retries}: HTTP {e.code} (not accepted); retrying in {wait}s")
            time.sleep(wait)
        except (socket.timeout, TimeoutError):
            die(late)
        except urllib.error.URLError as e:
            reason = getattr(e, "reason", None)
            if isinstance(reason, (socket.timeout, TimeoutError)):
                die(late)
            if not isinstance(reason, (ConnectionRefusedError, socket.gaierror)) or attempt == args.retries:
                die(f"network error: {reason}. NOT re-sent: the request may have reached the API and been billed.")
            print(f"  attempt {attempt}/{args.retries}: no connection ({reason}); retrying in {4 * attempt}s")
            time.sleep(4 * attempt)
    iid, status = res.get("id"), res.get("status")
    if iid:
        print(f"  interaction {iid}")
    # 2) Poll the SAME interaction until it settles (a GET costs nothing; failed GETs are retried, the POST never is).
    failed_polls = 0
    while status not in (None, "completed", "failed", "cancelled"):
        if not iid or time.time() - t0 > timeout:
            die(f"still '{status}' after {timeout} s. NOT re-sent (it may still finish and bill)."
                + (f" Fetch it later: GET {API}/interactions/{iid}" if iid else ""))
        time.sleep(4)
        try:
            res = http("GET", f"{API}/interactions/{iid}", key, timeout=120)
            status, failed_polls = res.get("status"), 0
        except (ApiError, urllib.error.URLError, socket.timeout, TimeoutError) as e:
            failed_polls += 1
            if failed_polls >= 5:
                die(f"lost contact while polling {iid} ({e}). NOT re-sent; fetch it later: GET {API}/interactions/{iid}")
    datas = find_images(res)
    if not datas:
        said = find_text(res)
        errs = res.get("errors") or ""
        die(f"no image in the answer (status {status})" + (f"; the model said: {said[:400]}" if said else "")
            + (f"; errors: {str(errs)[:300]}" if errs else "")
            + ". Not re-sent automatically (this call may be billed): adjust the prompt and rerun.")

    # ---- save
    seconds = time.time() - t0
    usd, tokens = cost_of(res.get("usage"), model)
    tail = f" | {model} | {seconds:.0f}s" + (f" | ~${usd:.3f} ({tokens})" if usd else "")
    if args.layers:
        flat = []
        for n, d in enumerate(datas):
            path, dims = write_image(base64.b64decode(d), f"{stem}_layer{n}{ext}")
            print(f"SAVED {path} ({dims})" + (tail if n == 0 else ""))
            if n and "alpha" not in dims:
                flat.append(os.path.basename(path))
        print(f"  {len(datas)} layers; layer0 is the background, stack the rest above it in order")
        if len(datas) < 2:
            print("WARNING: only one image came back, so this is NOT a layer split. Rerun with a clearer layer list "
                  "(and --thinking high)")
        if flat:
            print(f"WARNING: no alpha channel in {', '.join(flat)}: a layer above the background must be transparent around its subject")
        pat = re.compile(re.escape(os.path.basename(stem)) + r"_layer(\d+)\.(png|jpe?g|webp)$", re.I)
        stale = sorted(f for f in os.listdir(os.path.dirname(stem) or ".")
                       if pat.match(f) and int(pat.match(f).group(1)) >= len(datas))
        if stale:
            print(f"WARNING: {', '.join(stale)} are left over from an earlier run with more layers; remove them before stacking")
    else:
        if len(datas) > 1:
            print(f"  NOTE: the model returned {len(datas)} images; keeping the last one (use --layers to keep them all)")
        path, dims = write_image(base64.b64decode(datas[-1]), args.output)
        print(f"SAVED {path} ({dims}){tail}")
        if args.background == "transparent" and "alpha" not in dims:
            print("WARNING: asked for a transparent background, but this image has NO alpha channel (it is opaque). "
                  "Check it before use; rerun, or say 'isolated on a fully transparent background' in the prompt")
    if res.get("id"):
        print(f"  Refine with: --previous {res['id']}")


if __name__ == "__main__":
    main()
