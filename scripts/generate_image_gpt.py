#!/usr/bin/env python3
"""Generate / edit images with OpenAI GPT Image (2.6 Sunburst / Flare, 2.5 Sunburst / Flare, gpt-image-2).
Default still-image model family since Sept 2026.

Same CLI shape as the old Gemini script so pipelines swap 1:1:
    --prompt --output [--ref img ...] [--edit img] [--aspect] [--size] [--quality] [--skip-existing]

Models (--model, or GPT_IMAGE_MODEL in ~/config.env to change the default):
    sunburst     = gpt-image-2.6-sunburst       DEFAULT since 2026-11-05 — base model: most detail, most precise edits
    flare        = gpt-image-2.6-flare          small model: fastest (low ≈ 6 s) — previs, storyboard coverage, variants
    sunburst-2.5 = gpt-image-2.5-sunburst       previous default (2026-09-11 → 2026-11-05); first fallback for Sunburst
    flare-2.5    = gpt-image-2.5-flare          previous small model; first fallback for Flare
    gpt-image-2  (alias "2")                    last fallback
  If the key's project has no access to a model (rollout / project model allowlist / org verification), the script steps
  down 2.6 → 2.5 → gpt-image-2 and says so; --no-fallback turns that into an error. 2.6-only options are handled on the
  way down: --complexity is dropped (2.5 rejects it), SVG / GIF never fall back (they would silently change what you
  get), --markup steps down to 2.5 (supported there) but never to gpt-image-2. Before changing a workflow's default model, A/B it: scripts/compare_image_models.py.

New in 2.6 (Image API):
    --complexity low|medium|high   how much the model plans before rendering (omit = model default, high). No extra fee.
                                   low for targeted edits (a background, a sign); high for dense text, layouts and scenes
                                   with many objects. Compare it at a FIXED quality. quality = rendering detail.
    --markup overlay.png           markup-guided edit: a transparent PNG with circles / arrows / sketches, same pixel
                                   size as --edit, describing WHERE to change; the prompt says WHAT. No --mask with it.
    --output x.svg [--svg-model M] vector output (generations only, n=1). The image model draws a reference image, then a
                                   text model authors the SVG (svg.model, default gpt-6.1-terra; gpt-6-astra / gpt-5.5
                                   also valid if the project has them; ~4 min per SVG; --svg-model none omits it for projects without SVG model selection).
                                   --transparent works.
    --output x.gif [--frames N --frame-ms MS]   animated GIF (generations only); frames 2–16 (API cap, verified
                                   2026-11-05 — the guide's "64" is wrong; default 9), 20–2000 ms per frame (default 200).
                                   --size is per frame; default auto.

Usage:
    source ~/config.env   # OPENAI_API_KEY

    # Text-to-image (16:9 default -> 1536x864)
    python scripts/generate_image_gpt.py --prompt "A narrow Kyoto street at dusk, lanterns, light rain" --output scene_01.png

    # With reference images (character sheet + set) -> uses the edits endpoint with all refs attached
    python scripts/generate_image_gpt.py --prompt "Use the attached references. Same face, same room layout. [SCENE]" \
        --ref refs/character.png --ref refs/set_wide.png --output scene_02.png

    # Fast previs on the small model (the default is Sunburst)
    python scripts/generate_image_gpt.py --model flare --quality medium --prompt "..." --ref refs/character.png --output previs.png

    # Edit an existing image: one change, low complexity so nothing else moves
    python scripts/generate_image_gpt.py --prompt "Change only the sky to flat overcast grey. Keep ..." --edit src.png \
        --complexity low --output src_v2.png
    # ... point at the spot with a markup overlay (2.6/2.5) or a mask (transparent = area to change)
    python scripts/generate_image_gpt.py --prompt "Recolor the vase inside the red circle to cobalt blue. Keep everything else. Remove the red circle." \
        --edit kitchen.png --markup circle.png --output kitchen_v2.png
    python scripts/generate_image_gpt.py --prompt "Replace the label text with NORRA" --edit bottle.png --mask label_mask.png --output bottle_v2.png

    # Resolution / quality / transparency / vector / animation
    python scripts/generate_image_gpt.py --prompt "..." --aspect 9:16 --size 4K --quality high --output hero.png
    python scripts/generate_image_gpt.py --prompt "flat logo, white on transparent" --aspect 1:1 --transparent --output logo.png
    python scripts/generate_image_gpt.py --prompt "flat bakery logo, clean vector shapes" --aspect 1:1 --transparent --output logo.svg
    python scripts/generate_image_gpt.py --prompt "<subject + motion + 'return to the starting pose, camera still, loop smoothly'>" \
        --output mascot.gif --size 512x512 --frames 9 --frame-ms 200

Sizes (max edge 3840, multiples of 16, ratio <= 3:1, 655,360-8,294,400 px; above 2560x1440 is experimental):
    --aspect 16:9 -> 1536x864 (1K)  | 2048x1152 (2K) | 3840x2160 (4K)
    --aspect 9:16 -> 864x1536 (1K)  | 1152x2048 (2K) | 2160x3840 (4K)
    --aspect 3:2  -> 1536x1024 (1K) — the pre-2.3 "16:9" default; 2:3 -> 1024x1536
    --aspect 1:1  -> 1024x1024 (1K) | 2048x2048 (2K)
    --aspect 21:9 -> 1536x656 (1K)  | 2048x880 (2K)  | 3840x1648 (4K)
    or pass --size WxH (or auto) directly.

Cost: token-billed, same rates for 2, 2.5 and 2.6 ($5/M text in, $8/M image in, $30/M image out). The script prints tokens
and the estimated $ for every call (SVG adds an authoring model's tokens — treat that estimate as a floor). Text and
typography rendering is a strength — use it for packaging, titles and end cards where Nano Banana garbled letters.
"""
import argparse
import base64
import mimetypes
import os
import sys
import time

SIZES = {
    "16:9": {"1K": "1536x864", "2K": "2048x1152", "4K": "3840x2160"},
    "9:16": {"1K": "864x1536", "2K": "1152x2048", "4K": "2160x3840"},
    "3:2": {"1K": "1536x1024", "2K": "2400x1600", "4K": "3504x2336"},
    "2:3": {"1K": "1024x1536", "2K": "1600x2400", "4K": "2336x3504"},
    "1:1": {"1K": "1024x1024", "2K": "2048x2048", "4K": "2880x2880"},
    "21:9": {"1K": "1536x656", "2K": "2048x880", "4K": "3840x1648"},
    "4:3": {"1K": "1408x1056", "2K": "2048x1536", "4K": "3264x2448"},
    "3:4": {"1K": "1056x1408", "2K": "1536x2048", "4K": "2448x3264"},
}


def aspect_of(path, default="16:9"):
    """The SIZES aspect closest to an image's shape, so an edit keeps its framing instead of gaining bars or a crop
    (verified 2026-11-05: a 1:1 source edited at 16:9 came back letterboxed or recomposed on 2.6)."""
    try:
        from PIL import Image, ImageOps
        with Image.open(path) as im:
            w, h = ImageOps.exif_transpose(im).size
    except Exception:  # no Pillow / unreadable: the edit call reports a bad file itself
        return default
    import math
    r = math.log(w / h)
    return min(SIZES, key=lambda a: abs(math.log(int(a.split(":")[0]) / int(a.split(":")[1])) - r))


MODELS = {
    "2": "gpt-image-2",
    "sunburst": "gpt-image-2.6-sunburst",
    "flare": "gpt-image-2.6-flare",
    "sunburst-2.6": "gpt-image-2.6-sunburst",
    "flare-2.6": "gpt-image-2.6-flare",
    "sunburst-2.5": "gpt-image-2.5-sunburst",
    "flare-2.5": "gpt-image-2.5-flare",
}
# On an access error, step down one rung. Only these exact ids fall back; typos and other ids fail loudly.
FALLBACK_CHAIN = {
    "gpt-image-2.6-sunburst": "gpt-image-2.5-sunburst",
    "gpt-image-2.6-flare": "gpt-image-2.5-flare",
    "gpt-image-2.5-sunburst": "gpt-image-2",
    "gpt-image-2.5-flare": "gpt-image-2",
}
FALLBACK_MODEL = "gpt-image-2"
DEFAULT_MODEL = os.environ.get("GPT_IMAGE_MODEL", "gpt-image-2.6-sunburst")
QUALITIES = ["low", "medium", "high", "xhigh", "max", "auto"]
QUALITIES_25_ONLY = {"xhigh", "max"}  # 2.5 and newer (name kept for callers)
COMPLEXITIES = ["low", "medium", "high"]
SVG_MODEL = os.environ.get("GPT_IMAGE_SVG_MODEL") or "gpt-6.1-terra"  # svg.model (SVG author); rendered live 2026-11-05
# (gpt-5.5 validates but our project has no access to it; gpt-6-astra returned 502s that day).
# 'none' omits the svg object — only for projects WITHOUT SVG model selection (API reference); ours requires svg.model.
VECTOR_OR_ANIMATED = {"svg", "gif"}
# USD per 1M tokens — text in, image in, image out. Only models listed here get a $ estimate.
RATES = {"gpt-image-2": (5.0, 8.0, 30.0), "gpt-image-2.5": (5.0, 8.0, 30.0), "gpt-image-2.6": (5.0, 8.0, 30.0)}


def resolve_model(name):
    return MODELS.get(name, name)


def supports_25_quality(model):
    """xhigh / max quality: GPT Image 2.5 and 2.6."""
    return model.startswith(("gpt-image-2.5", "gpt-image-2.6"))


def supports_26_features(model):
    """complexity, SVG and GIF output: GPT Image 2.6 only (2.5 answers 400 'Complexity ... is not supported')."""
    return model.startswith("gpt-image-2.6")


def supports_markup(model):
    """Markup-guided edits: 2.5 and 2.6 (OpenAI guide; verified live on 2.5 Flare 2026-11-05)."""
    return model.startswith(("gpt-image-2.5", "gpt-image-2.6"))


def is_access_error(e):
    """True only for the API's 'this project cannot use this model' errors (403/404 + model_not_found / verification)."""
    code = getattr(e, "code", None)
    status = getattr(e, "status_code", None)
    msg = str(e)
    return status in (403, 404) and (code == "model_not_found" or "does not have access to model" in msg
                                     or "must be verified to use the model" in msg)


def is_user_error(e):
    """image_generation_user_error / moderation_blocked / 400 invalid_value: the request must change — never retry it."""
    status = getattr(e, "status_code", None)
    body = getattr(e, "body", None)
    etype = body.get("type") if isinstance(body, dict) else None
    code = getattr(e, "code", None)
    return status == 400 or etype == "image_generation_user_error" or code == "moderation_blocked"


def may_resend(e):
    """One request, one bill: True only when the API clearly turned the request away (HTTP 429 / 503) or no
    connection was ever made. A timeout, a dropped connection or any other 5xx may belong to a request that was
    accepted and billed, so it is never sent a second time."""
    if getattr(e, "status_code", None) in (429, 503):
        return True
    seen, c = 0, e
    while c is not None and seen < 6:
        if isinstance(c, ConnectionRefusedError) or type(c).__name__ in ("ConnectError", "ConnectTimeout", "gaierror"):
            return True
        c, seen = (c.__cause__ or c.__context__), seen + 1
    return False


def estimate_usd(model, usage):
    """Estimated $ for one response, or None when the model's price or the usage counters are unknown."""
    try:
        rates = next((r for prefix, r in sorted(RATES.items(), key=lambda kv: -len(kv[0])) if model.startswith(prefix)), None)
        if not rates or usage is None or usage.output_tokens is None or usage.input_tokens is None:
            return None
        details = getattr(usage, "input_tokens_details", None)
        text_in = getattr(details, "text_tokens", None) if details else None
        image_in = getattr(details, "image_tokens", None) if details else None
        if text_in is None:
            text_in, image_in = usage.input_tokens, 0
        return (text_in * rates[0] + (image_in or 0) * rates[1] + usage.output_tokens * rates[2]) / 1e6
    except (TypeError, AttributeError):
        return None


def output_format_for(output, transparent, log=print):
    """(output path, api output_format). Transparency forces png when a .jpg name was given."""
    base, ext = os.path.splitext(output)
    ext = ext.lower().lstrip(".") or "png"   # no extension: PNG bytes under the name given, as before
    known = {"png": "png", "jpg": "jpeg", "jpeg": "jpeg", "webp": "webp", "svg": "svg", "gif": "gif"}
    if ext not in known:
        raise ValueError(f"--output must end in .png, .jpg, .webp, .svg or .gif (got .{ext})")
    fmt = known[ext]
    if transparent and fmt == "jpeg":
        output = base + ".png"
        log(f"NOTE: transparency needs png/webp/svg; writing {output}")
        fmt = "png"
    return output, fmt


def _data_url(path):
    mime = mimetypes.guess_type(path)[0] or "image/png"
    with open(path, "rb") as f:
        return f"data:{mime};base64," + base64.b64encode(f.read()).decode()


def check_markup(markup, first_image):
    """The overlay must be a PNG with transparent pixels and the same size as the first input image (OpenAI guide).
    Checked locally when Pillow is installed, so a wrong file fails before the request instead of after it."""
    if not markup.lower().endswith(".png"):
        raise ValueError("--markup must be a transparent PNG (circles/arrows on transparency), not a flattened image")
    with open(markup, "rb") as f:
        if f.read(8) != b"\x89PNG\r\n\x1a\n":
            raise ValueError("--markup is named .png but its bytes are another format; export it as a real PNG")
    try:
        from PIL import Image, ImageOps
    except ImportError:
        return
    with Image.open(markup) as m, Image.open(first_image) as src:
        msize, ssize = ImageOps.exif_transpose(m).size, ImageOps.exif_transpose(src).size
        if msize != ssize:
            raise ValueError(f"--markup is {msize[0]}x{msize[1]} but --edit is {ssize[0]}x{ssize[1]}; they must match")
        has_alpha = m.mode in ("RGBA", "LA") or (m.mode == "P" and "transparency" in m.info)
        if not has_alpha or m.convert("RGBA").getchannel("A").getextrema()[0] == 255:
            raise ValueError("--markup has no transparent pixels; draw the marks on a transparent layer, do not flatten it")


def markup_needs_26(markup, model):
    """Markup works on 2.5 too, so a markup edit may step down from 2.6 to 2.5 — but never to gpt-image-2."""
    return bool(markup) and not supports_markup(FALLBACK_CHAIN.get(model, ""))


def check_request(fmt, images, mask, markup, n, transparent, complexity, frames, frame_ms):
    """Raise ValueError for combinations the API refuses — before anything is paid for."""
    if fmt in VECTOR_OR_ANIMATED:
        if images or mask or markup:
            raise ValueError(f"{fmt.upper()} output is for generations only (no --edit/--ref/--mask/--markup)")
        if fmt == "svg" and n != 1:
            raise ValueError("SVG output needs --n 1")
        if fmt == "gif" and transparent:
            raise ValueError("--transparent is not documented for GIF output; use .png/.webp/.svg")
    if (frames is not None or frame_ms is not None) and fmt != "gif":
        raise ValueError("--frames / --frame-ms only apply to .gif output")
    if frames is not None and not 2 <= frames <= 16:
        raise ValueError("--frames must be 2-16 (API cap)")
    if frame_ms is not None and not 20 <= frame_ms <= 2000:
        raise ValueError("--frame-ms must be 20-2000")
    if markup and not images:
        raise ValueError("--markup needs --edit (it marks up the first input image)")
    if markup and mask:
        raise ValueError("--markup and --mask cannot be combined")
    if markup:
        check_markup(markup, images[0])
    if complexity is not None and complexity not in COMPLEXITIES:
        raise ValueError(f"--complexity must be one of {COMPLEXITIES}")


def generate(prompt, output, images=(), mask=None, size="1536x864", quality="high", model=DEFAULT_MODEL,
             transparent=False, moderation="auto", n=1, retries=3, fallback=True, log=print,
             complexity=None, markup=None, frames=None, frame_ms=None, svg_model=SVG_MODEL):
    """Generate (no images) or edit (images[0] first) and save to `output` (+ output_2 ... for n > 1).

    Returns dict(model, size, quality, complexity, seconds, input_tokens, output_tokens, usd, files).
    Raises RuntimeError on failure. On an access error it steps down FALLBACK_CHAIN (2.6 → 2.5 → 2) unless fallback=False.
    `retries` counts attempts while the API turns the request away (HTTP 429 / 503, no connection); a request that may
    have been accepted (timeout, dropped connection, other 5xx) is never re-sent.
    """
    if retries < 1:
        raise RuntimeError("retries must be >= 1")
    images = list(images)
    try:
        from openai import OpenAI
        output, fmt = output_format_for(output, transparent, log)
        check_request(fmt, images, mask, markup, n, transparent, complexity, frames, frame_ms)
        # One request, one bill: the SDK's own retries re-send after a timeout, and its HTTP client follows redirects
        # (a redirected POST is a second submit). Both are off; the rule in may_resend() decides instead.
        import httpx
        client = OpenAI(max_retries=0, http_client=httpx.Client(follow_redirects=False, timeout=httpx.Timeout(600.0, connect=10.0)))
        os.makedirs(os.path.dirname(output) or ".", exist_ok=True)
    except Exception as e:  # setup errors are reported like API errors, never as a crash
        raise RuntimeError(f"setup failed: {e}")
    ext = os.path.splitext(output)[1].lstrip(".") or "png"
    mode = "markup-edit" if markup else ("edit" if images else "generate")
    model = resolve_model(model)

    attempt = 0
    while True:
        q, cx = quality, complexity
        if q in QUALITIES_25_ONLY and not supports_25_quality(model):
            log(f"NOTE: quality={q} exists only on GPT Image 2.5/2.6; using high on {model}")
            q = "high"
        if cx is not None and not supports_26_features(model):
            log(f"NOTE: complexity exists only on GPT Image 2.6; sending none to {model}")
            cx = None
        if fmt in VECTOR_OR_ANIMATED and not supports_26_features(model):
            raise RuntimeError(f"{fmt.upper()} output needs GPT Image 2.6; {model} cannot make it")
        if markup and not supports_markup(model):
            raise RuntimeError(f"--markup needs GPT Image 2.5 or 2.6; {model} does not support it")
        common = dict(model=model, prompt=prompt, size=size, quality=q, n=n, output_format=fmt, moderation=moderation)
        if transparent:
            common["background"] = "transparent"
        extra = {}
        if cx is not None:
            extra["complexity"] = cx
        if fmt == "svg" and svg_model and svg_model.lower() != "none":
            extra["svg"] = {"model": svg_model}
        if fmt == "gif":
            if frames is not None:
                extra["frame_count"] = frames
            if frame_ms is not None:
                extra["frame_duration_ms"] = frame_ms
        log(f"GPT Image | {model} | {mode} | {size} | quality={q} | complexity={cx or 'default'} | refs={len(images)}"
            + (f" | {fmt}" if fmt in VECTOR_OR_ANIMATED else ""))
        image_handles, mask_handle = [], None
        try:
            t0 = time.time()
            if mode == "markup-edit":
                # JSON edit request (the SDK has no markup= kwarg yet): images[] + markup as base64 data URLs.
                from openai.types import ImagesResponse
                body = {k: v for k, v in common.items() if k != "moderation"}
                body.update(extra, images=[{"image_url": _data_url(p)} for p in images],
                            markup={"image_url": _data_url(markup)})
                result = client.post("/images/edits", cast_to=ImagesResponse, body=body)
            elif mode == "edit":
                image_handles = [open(pth, "rb") for pth in images]
                kwargs = dict(common, image=list(image_handles) if len(image_handles) > 1 else image_handles[0])
                kwargs.pop("moderation", None)  # images.edit() does not accept moderation
                if mask:
                    mask_handle = open(mask, "rb")
                    kwargs["mask"] = mask_handle
                if extra:
                    kwargs["extra_body"] = extra
                result = client.images.edit(**kwargs)
            else:
                if extra:
                    common["extra_body"] = extra
                result = client.images.generate(**common)
            seconds = time.time() - t0
        except Exception as e:
            if is_access_error(e) and getattr(e, "param", None) == "svg.model":  # the SVG writer, not the image model
                raise RuntimeError(f"this key has no access to the SVG writer model '{svg_model}' (try --svg-model "
                                   f"gpt-6.1-terra or gpt-6-astra): {e}")
            if is_access_error(e):
                nxt = FALLBACK_CHAIN.get(model)
                if fallback and nxt and fmt not in VECTOR_OR_ANIMATED and not markup_needs_26(markup, model):
                    log(f"NOTE: this key has no access to {model} yet ({e}). Falling back to {nxt}. "
                        "Check the project's allowed models / API Organization Verification on platform.openai.com.")
                    model = nxt
                    continue
                raise RuntimeError(f"no access to {model}: {e}")
            if isinstance(e, OSError):  # unreadable ref/mask/markup: retrying cannot help
                raise RuntimeError(f"cannot read input: {e}")
            if is_user_error(e):  # bad value / blocked: change the request, never resend it unchanged
                raise RuntimeError(f"request refused (change the prompt or inputs, do not retry unchanged): {e}")
            if not may_resend(e):  # timeout, dropped connection, 5xx: it may have been accepted and billed
                raise RuntimeError(f"{type(e).__name__}: {e}. NOT re-sent: the request may have been accepted and billed. "
                                   "Check platform.openai.com usage before running it again")
            attempt += 1
            log(f"ERROR (attempt {attempt}/{retries}, not accepted): {e}")
            if attempt >= retries:
                raise RuntimeError(f"failed after {retries} attempts: {e}")
            time.sleep((15 if getattr(e, "status_code", None) == 429 else 4) * attempt)
            continue
        finally:
            for h in image_handles + ([mask_handle] if mask_handle else []):
                try:
                    h.close()
                except Exception:
                    pass

        # Success: save and account outside the retry loop — a bookkeeping error must never trigger a re-generation.
        files = []
        for i, item in enumerate(result.data):
            out = output if i == 0 else f"{os.path.splitext(output)[0]}_{i + 1}.{ext}"
            with open(out, "wb") as f:
                f.write(base64.b64decode(item.b64_json))
            files.append(out)
        usage = getattr(result, "usage", None)
        return dict(model=model, size=size, quality=q, complexity=cx, seconds=round(seconds, 1),
                    input_tokens=getattr(usage, "input_tokens", None),
                    output_tokens=getattr(usage, "output_tokens", None),
                    usd=estimate_usd(model, usage), files=files)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--prompt", required=True)
    p.add_argument("--output", required=True, help="Output file (.png/.jpg/.webp; .svg/.gif on 2.6)")
    p.add_argument("--ref", action="append", default=[], help="Reference image (repeatable). Uses the edits endpoint")
    p.add_argument("--edit", default=None, help="Source image to edit (first image in the edit request)")
    p.add_argument("--mask", default=None, help="PNG mask for --edit (transparent = editable area)")
    p.add_argument("--markup", default=None, help="Transparent PNG overlay (circles/arrows) on --edit, same size (2.5/2.6)")
    p.add_argument("--aspect", default=None, choices=list(SIZES.keys()),
                   help="default 16:9; with --edit, default = the source image's shape")
    p.add_argument("--size", default=None, help="1K | 2K | 4K | WxH | auto (default 1K; GIF default auto = per frame)")
    p.add_argument("--quality", default="high", choices=QUALITIES, help="xhigh/max: GPT Image 2.5 and 2.6")
    p.add_argument("--complexity", default=None, choices=COMPLEXITIES,
                   help="2.6 only: planning effort (default = model default, high). low for targeted edits")
    p.add_argument("--model", default=DEFAULT_MODEL,
                   help=f"sunburst | flare | sunburst-2.5 | flare-2.5 | gpt-image-2 (alias 2) | any full id (default: {DEFAULT_MODEL})")
    p.add_argument("--no-fallback", action="store_true", help="Fail instead of stepping down 2.6 → 2.5 → gpt-image-2")
    p.add_argument("--transparent", action="store_true", help="Transparent background (png/webp/svg)")
    p.add_argument("--moderation", default="auto", choices=["auto", "low"])
    p.add_argument("--n", type=int, default=1, help="Variants (saved as output, output_2, ...)")
    p.add_argument("--frames", type=int, default=None, help="GIF only: frame_count 2-16 (API default 9)")
    p.add_argument("--svg-model", default=SVG_MODEL, help=f"SVG only: model that authors the SVG (default {SVG_MODEL}; 'none' omits it)")
    p.add_argument("--frame-ms", type=int, default=None, help="GIF only: frame_duration_ms 20-2000 (API default 200)")
    p.add_argument("--retries", type=int, default=3,
                   help="Attempts while the API turns the request away (HTTP 429 / 503, no connection); "
                        "a request that may have been accepted is never re-sent (default 3)")
    p.add_argument("--skip-existing", action="store_true")
    args = p.parse_args()
    if args.n < 1:
        p.error("--n must be >= 1")
    if args.retries < 1:
        p.error("--retries must be >= 1")
    if args.mask and not (args.edit or args.ref):
        p.error("--mask needs --edit")
    if args.markup and not args.edit:
        p.error("--markup needs --edit (the image the overlay marks up)")

    try:
        out_path, fmt = output_format_for(args.output, args.transparent, log=lambda *_: None)  # --transparent turns .jpg into .png
    except ValueError as e:
        p.error(str(e))
    stem, dot_ext = os.path.splitext(out_path)
    wanted = [out_path] + [f"{stem}_{i}{dot_ext}" for i in range(2, args.n + 1)]
    if args.skip_existing:
        have = [f for f in wanted if os.path.exists(f)]
        if len(have) == len(wanted):
            print(f"SKIP {out_path} (exists)")
            return
        if have:  # part of an --n batch: skipping would leave it short, running would overwrite what is there
            p.error(f"--skip-existing: {len(have)} of the {len(wanted)} files exist ({', '.join(have)}). "
                    "Use another --output, or drop --skip-existing to regenerate all of them")
    if not os.environ.get("OPENAI_API_KEY"):
        print("ERROR: OPENAI_API_KEY not set. Run: source ~/config.env", file=sys.stderr)
        sys.exit(1)

    aspect_given = args.aspect is not None
    if args.aspect is None:
        args.aspect = aspect_of(args.edit) if args.edit else "16:9"
        if args.edit and not args.size:
            print(f"NOTE: keeping the source's shape ({args.aspect}); pass --aspect to change it")
    size_arg = args.size or ("auto" if fmt == "gif" else "1K")
    size = "auto" if size_arg.lower() == "auto" else SIZES[args.aspect].get(size_arg.upper(), size_arg)
    if aspect_given and size == "auto":
        p.error("--aspect has no effect with --size auto (the API picks the shape" + (", the GIF default" if fmt == "gif" else "")
                + f"). Give a size as well, e.g. --aspect {args.aspect} --size 1K, or drop --aspect and describe the shape in the prompt")
    images = ([args.edit] if args.edit else []) + list(args.ref)
    try:
        r = generate(args.prompt, args.output, images=images, mask=args.mask, size=size, quality=args.quality,
                     model=args.model, transparent=args.transparent, moderation=args.moderation, n=args.n,
                     retries=args.retries, fallback=not args.no_fallback, complexity=args.complexity,
                     markup=args.markup, frames=args.frames, frame_ms=args.frame_ms, svg_model=args.svg_model)
    except RuntimeError as e:
        print(f"FAILED: {e}")
        sys.exit(1)
    tok = f" | tokens in/out {r['input_tokens']}/{r['output_tokens']}" if r["output_tokens"] is not None else ""
    usd = f" | ~${r['usd']:.3f}" if r["usd"] is not None else ""
    cx = f", complexity {r['complexity']}" if r["complexity"] else ""
    print(f"SAVED {', '.join(r['files'])} ({r['size']}, {r['model']}, {r['quality']}{cx}) in {int(r['seconds'])}s{tok}{usd}")


if __name__ == "__main__":
    main()
