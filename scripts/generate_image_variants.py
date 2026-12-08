#!/usr/bin/env python3
"""One brief, several image models IN PARALLEL -> a pick page (Version A / B / C) -> lock in the chosen one.

The default still model stays GPT Image 2.6 Sunburst. Use this when someone is NOT satisfied with a Sunburst still
(or when they ask to "see options"): it runs the same prompt, refs, aspect and size on every model at once, so
nobody waits three times. Default set = Sunburst + Nano Banana 3 + FLUX 3 Image.

Same file in two skills (it detects which scripts sit next to it):
    ai-film-studio      scripts/generate_image_variants.py -> generate_image_gpt.py / generate_image_gemini.py / generate_image_flux.py
    ai-creative-studio  scripts/generate_variants.py       -> generate_openai.py / generate_gemini.py / generate_flux.py
Keys: env, else the box's /srv/projects/.secrets/*-shared.env, else the skill's config.env. A model whose key is
missing is skipped and the page says so.

Usage:
    source ~/config.env   # on the Mac: OPENAI_API_KEY, GEMINI_API_KEY, BFL_API_KEY

    # Three versions side by side
    python scripts/generate_image_variants.py --prompt "$(cat prompts/hero.txt)" --aspect 16:9 --size 2K --out variants/hero

    # Already have a Sunburst still they did not like? Keep it as Version A, add the two alternatives
    python scripts/generate_image_variants.py --prompt "..." --keep storyboard/hero.png --models nb3,flux3 --out variants/hero

    # Gather finalists from earlier rounds into one page (no new generation; PATH=LABEL)
    python scripts/generate_image_variants.py --prompt "Two directions, grey October day" --models none \
        --keep "variants/office/A_sunburst.png=Office · GPT Image 2.6" --keep "variants/street/B_flux3.png=Street · FLUX 3" --out variants/final

    # Lock in the pick (copies the chosen file into place and records it in results.json)
    python scripts/generate_image_variants.py --pick variants/hero B --output storyboard/hero.png

Models (--models, comma list, order = A, B, C ...):
    sunburst  GPT Image 2.6 Sunburst (default model)   flare  GPT Image 2.6 Flare (fast)
    nb3       Nano Banana 3 (Gemini, default set)       pro    Nano Banana Pro
    nb21      Nano Banana 2.1 (the previous Gemini)     flux3  FLUX 3 Image (Black Forest Labs)

Writes <out>/<letter>_<model>.png, results.json (model, seconds, $ where known, size, errors) and pick.html.
Share pick.html with the folder (or open it locally); the person answers with a letter.
Exit status: 0 if at least one image was produced, 1 otherwise.

Fair comparison: same prompt for every model. Write it in plain prose (scene -> subject -> details -> camera ->
constraints); all three models read that well. Quoted text: Sunburst and Nano Banana 3 both got every character
right in the 2026-12-08 test card (reference/learnings.md); FLUX 3 is reliable too.
"""
import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
# Which skill are we in? ai-film-studio has generate_image_gpt.py, ai-creative-studio has generate_openai.py.
FILM = os.path.exists(os.path.join(HERE, "generate_image_gpt.py"))
GPT, GEM, FLUX = (("generate_image_gpt.py", "generate_image_gemini.py", "generate_image_flux.py") if FILM
                  else ("generate_openai.py", "generate_gemini.py", "generate_flux.py"))
# key: (label, script, extra args, env key, flag style)
MODELS = {
    "sunburst": ("GPT Image 2.6 Sunburst", GPT, ["--model", "sunburst"], "OPENAI_API_KEY", "gpt"),
    "flare": ("GPT Image 2.6 Flare", GPT, ["--model", "flare"], "OPENAI_API_KEY", "gpt"),
    "nb3": ("Nano Banana 3", GEM, ["--model", "nb3"], "GEMINI_API_KEY", "gemini"),
    "nb21": ("Nano Banana 2.1", GEM, ["--model", "nb21"], "GEMINI_API_KEY", "gemini"),
    "pro": ("Nano Banana Pro", GEM, ["--model", "pro"], "GEMINI_API_KEY", "gemini"),
    "flux3": ("FLUX 3 Image", FLUX, [], "BFL_API_KEY", "flux"),
}
DEFAULT_MODELS = "sunburst,nb3,flux3"
# aspects every script accepts
ASPECTS = ["16:9", "9:16", "3:2", "2:3", "1:1", "21:9", "4:3", "3:4"]
# GPT Image sizes per aspect (same table as generate_image_gpt.py). ai-creative-studio's generate_openai.py has no
# --aspect flag, so the runner passes WxH from here.
GPT_SIZES = {
    "16:9": {"1K": "1536x864", "2K": "2048x1152", "4K": "3840x2160"},
    "9:16": {"1K": "864x1536", "2K": "1152x2048", "4K": "2160x3840"},
    "3:2": {"1K": "1536x1024", "2K": "2400x1600", "4K": "3504x2336"},
    "2:3": {"1K": "1024x1536", "2K": "1600x2400", "4K": "2336x3504"},
    "1:1": {"1K": "1024x1024", "2K": "2048x2048", "4K": "2880x2880"},
    "21:9": {"1K": "1536x656", "2K": "2048x880", "4K": "3840x1648"},
    "4:3": {"1K": "1408x1056", "2K": "2048x1536", "4K": "3264x2448"},
    "3:4": {"1K": "1056x1408", "2K": "1536x2048", "4K": "2448x3264"},
}
LETTERS = "ABCDEFGHIJ"


def find_key(name):
    """Env, else the box's /srv/projects/.secrets/*-shared.env, else the skill's config.env (same order as the scripts).
    Returns the value (kept in memory and handed to the child's environment; never printed)."""
    if os.environ.get(name):
        return os.environ[name]
    import glob
    for f in sorted(glob.glob("/srv/projects/.secrets/*-shared.env")) + [os.path.join(HERE, "..", "config.env")]:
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


def key_present(env):
    return bool(find_key(env) or (env == "BFL_API_KEY" and find_key("FLUX_API_KEY")))


def child_env():
    """The children's environment: ours plus any key found only in a secrets/config file, so scripts that read
    only os.environ (ai-film-studio's) see the same keys the runner checked."""
    env = dict(os.environ)
    for name in ("OPENAI_API_KEY", "GEMINI_API_KEY", "BFL_API_KEY"):
        if not env.get(name):
            v = find_key(name)
            if v:
                env[name] = v
    return env


def build_cmd(key, out, args):
    """The child command for one model, in that script's own flag dialect."""
    _label, script, extra, _env, style = MODELS[key]
    cmd = [sys.executable, os.path.join(HERE, script), "--prompt", args.prompt, "--output", out] + extra
    refs = list(args.ref)
    if style == "gpt":
        size = GPT_SIZES[args.aspect].get(args.size.upper(), args.size)
        cmd += (["--aspect", args.aspect, "--size", size] if FILM else ["--size", size]) + ["--quality", args.quality]
    elif style == "gemini":
        cmd += ["--aspect", args.aspect, "--size", args.size.upper()]
        if args.edit and not FILM:  # ai-creative-studio's Gemini script has no --edit: the source goes in as image 1
            refs = [args.edit] + refs
    else:  # flux
        cmd += ["--aspect", args.aspect, "--size", args.size, "--timeout", str(args.timeout)]
    if args.edit and not (style == "gemini" and not FILM):
        cmd += ["--edit", args.edit]
    for r in refs:
        cmd += ["--ref", r]
    return cmd


IMG_EXTS = (".png", ".jpg", ".jpeg", ".webp")


def parse_saved(stdout, expected):
    """(path, actual model, $) for a finished child script. The file the child NAMES on its SAVED line wins (it may
    have kept the model's own format, e.g. .jpg for .png); the model id and the $ estimate are read from the text
    after that path, so a folder called `gemini-old` or `~$9` cannot be mistaken for them."""
    line = next((ln for ln in stdout.splitlines() if ln.startswith("SAVED ")), None)
    if line is None:
        return None, None, None
    stem = os.path.splitext(expected)[0]
    rest = line[6:]
    m = re.match(r"\.[A-Za-z0-9]{2,5}", rest[len(stem):]) if rest.startswith(stem) else None
    named = stem + m.group(0) if m else None
    if named:  # the child said where it saved: that file or nothing (never an older file with the same stem)
        path = named if os.path.exists(named) else None
    elif os.path.exists(expected):
        path = expected
    else:
        path = next((stem + ext for ext in IMG_EXTS if os.path.exists(stem + ext)), None)
    meta = rest[len(named):] if named else rest
    actual = re.search(r"\b(gpt-image-[\w.-]+|gemini-[\w.-]+|flux-[\w.-]+)", meta)
    usd = re.search(r"~\$([0-9]+(?:\.[0-9]+)?)", meta)
    return path, actual.group(1) if actual else None, float(usd.group(1)) if usd else None


def public_ref(p):
    """Refs as they may appear in shareable files: URLs lose their (possibly signed) query string."""
    if re.match(r"^https?://", p, re.I):
        return p.split("?")[0] + ("?<signed>" if "?" in p else "")
    return p


def error_summary(text, code):
    """One readable line from a child's output: the API's own message if there is one (scripts often dump a
    multi-line JSON error body, whose last lines are just brackets), else the last meaningful line."""
    m = re.search(r"""["']message["']\s*:\s*["']([^"']{6,300})""", text)
    status = re.search(r"\b(HTTP \d{3}|[45]\d\d [A-Z_]{4,}|API_KEY_INVALID|RESOURCE_EXHAUSTED|PERMISSION_DENIED|"
                       r"Request Moderated|Content Moderated|moderation_blocked)\b", text)
    if m:
        return ((status.group(1) + ": " if status else "") + m.group(1).strip())[:400]
    lines = [ln.strip() for ln in text.splitlines()
             if ln.strip() and "Warning" not in ln and re.search(r"[A-Za-z]{3}", ln)]
    flagged = [ln for ln in lines if re.match(r"(ERROR|FAILED|Error|error)\b", ln)]
    pick = (flagged or lines)[-1:] or [f"exit {code}"]
    return pick[0][:400]


def image_size(path):
    try:
        from PIL import Image
        with Image.open(path) as im:
            return f"{im.size[0]}x{im.size[1]}"
    except Exception:
        return None


def run_job(job, args, images):
    letter, key = job["letter"], job["model"]
    label = MODELS[key][0]
    out = os.path.join(args.out, f"{letter}_{key}.png")
    inputs = {os.path.abspath(x) for x in images}
    for ext in IMG_EXTS:  # only reachable with --force: an older file must never be shown as this run's result
        old = os.path.splitext(out)[0] + ext
        if os.path.abspath(old) in inputs:  # e.g. --edit run/A_nb3.jpg --out run: it is this run's source, keep it
            continue
        try:
            os.remove(old)
        except OSError:
            pass
    cmd = build_cmd(key, out, args)  # FLUX gets --timeout, so the child gives up first and leaves a --resume sidecar
    t0 = time.time()
    # FLUX may still spend up to 300 s downloading after its own polling deadline: give it room so a billed,
    # finished task isn't killed mid-download.
    limit = args.timeout + (420 if key == "flux3" else 90)
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=limit, env=child_env())
        stdout, stderr, code = p.stdout, p.stderr, p.returncode
    except subprocess.TimeoutExpired as e:
        stdout = e.stdout if isinstance(e.stdout, str) else ""
        stderr, code = f"timed out after {limit}s", -1
    seconds = round(time.time() - t0, 1)
    path, actual, usd = parse_saved(stdout, out)
    ok = code == 0 and path and os.path.exists(path)
    res = dict(letter=letter, model=key, label=label, actual_model=actual, seconds=seconds, usd=usd,
               file=os.path.basename(path) if ok else None, size=image_size(path) if ok else None, error=None)
    if not ok:
        res["error"] = error_summary(stdout + "\n" + stderr, code)
    with open(os.path.join(args.out, f"{letter}_{key}.log"), "w") as f:
        f.write(stdout + ("\n--- stderr ---\n" + stderr if stderr.strip() else ""))
    print(f"[{letter} {label}] " + (f"done in {seconds}s" + (f" (~${usd:.3f})" if usd else "") if ok
                                    else f"ERROR {res['error'][:160]}"))
    return res


def write_page(out_dir, meta):
    cards = []
    for r in meta["results"]:
        name = html.escape(r["label"]) + (f" <span class='m'>({html.escape(r['actual_model'])})</span>"
                                          if r.get("actual_model") and r["model"] in ("sunburst", "flare")
                                          and "2.6" not in (r.get("actual_model") or "") else "")
        if r.get("error"):
            body = f"<div class='err'>Not generated: {html.escape(r['error'])}</div>"
        else:
            facts = " · ".join(x for x in [r.get("size"), f"{r['seconds']} s" if r.get("seconds") else None,
                                            f"~${r['usd']:.3f}" if r.get("usd") else None] if x)
            body = (f"<a href='{html.escape(r['file'])}' target='_blank'><img src='{html.escape(r['file'])}' loading='lazy' "
                    f"alt='Version {r['letter']}'></a><div class='m'>{facts}</div>")
        cards.append(f"<figure data-v='{r['letter']}'><figcaption><b>Version {r['letter']}</b> "
                     f"<span class='model'>{name}</span></figcaption>{body}</figure>")
    title = html.escape(meta.get("title") or "Pick a version")
    page = f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<style>
:root{{--bg:#f6f6f4;--card:#fff;--ink:#16161a;--mut:#62626b;--line:#deded8;--acc:#2f5bea;--err:#a3261f}}
@media (prefers-color-scheme:dark){{:root{{--bg:#141416;--card:#1d1d21;--ink:#ececf0;--mut:#9a9aa6;--line:#2e2e35;--acc:#7c9bff;--err:#ff8a80}}}}
body{{margin:0;padding:24px 16px 48px;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,-apple-system,sans-serif}}
main{{max-width:1500px;margin:0 auto}}h1{{font-size:22px;font-weight:600;margin:0 0 4px}}p{{color:var(--mut);margin:0 0 18px}}
.g{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:16px}}
figure{{margin:0;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:10px;cursor:pointer;transition:border-color .15s}}
figure.on{{border-color:var(--acc);box-shadow:0 0 0 2px var(--acc)}}figcaption{{margin:2px 2px 8px;display:flex;gap:8px;align-items:baseline;flex-wrap:wrap}}
.model,.m{{color:var(--mut);font-size:13px}}img{{width:100%;display:block;border-radius:8px}}.m{{margin:6px 2px 0}}.err{{color:var(--err);padding:24px 8px}}
#pick{{margin-top:18px;padding:12px 14px;border:1px dashed var(--line);border-radius:10px;color:var(--mut)}}
details{{margin-top:22px;color:var(--mut)}}pre{{white-space:pre-wrap;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px;color:var(--ink)}}
</style>
<main><h1>{title}</h1><p>Same brief, {len(meta['results'])} versions. Click the one you want and reply with its letter.</p>
<div class="g">{''.join(cards)}</div>
<div id="pick">No version picked yet.</div>
<details><summary>Brief</summary><pre>{html.escape(meta['prompt'])}</pre></details></main>
<script>
document.querySelectorAll('figure').forEach(f=>f.addEventListener('click',e=>{{
  if(e.target.closest('a')&&!e.metaKey&&!e.ctrlKey){{e.preventDefault();}}
  document.querySelectorAll('figure').forEach(x=>x.classList.toggle('on',x===f));
  document.getElementById('pick').textContent='Picked: Version '+f.dataset.v+' — reply "'+f.dataset.v+'" to lock it in.';
}}));
</script></html>"""
    with open(os.path.join(out_dir, "pick.html"), "w") as f:
        f.write(page)


def do_pick(args):
    dir_, letter = args.pick
    letter = letter.upper()
    rpath = os.path.join(dir_, "results.json")
    if not os.path.exists(rpath):
        sys.exit(f"ERROR: no results.json in {dir_}")
    meta = json.load(open(rpath))
    hit = next((r for r in meta["results"] if r["letter"] == letter), None)
    if not hit or not hit.get("file"):
        sys.exit(f"ERROR: version {letter} has no image in {dir_}")
    src = os.path.join(dir_, hit["file"])
    if not args.output:
        print(src)
        return
    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    same = lambda e: {".jpeg": ".jpg"}.get(e.lower(), e.lower())
    src_ext, out_ext = os.path.splitext(src)[1], os.path.splitext(args.output)[1]
    if same(src_ext) == same(out_ext):
        shutil.copy2(src, args.output)
    else:  # never leave JPEG bytes under a .png name: convert, or keep the real extension
        try:
            from PIL import Image
            with Image.open(src) as im:
                if same(out_ext) == ".jpg" and im.mode not in ("RGB", "L"):
                    im = im.convert("RGB")
                im.save(args.output)
            print(f"NOTE: version {letter} is a {src_ext} file; converted it to {args.output}")
        except Exception as e:
            sys.exit(f"ERROR: version {letter} is a {src_ext} file and could not be converted to {out_ext} here ({type(e).__name__}). "
                     f"Nothing was written. Give --output a {src_ext} name, or install Pillow")
    meta["picked"] = dict(letter=letter, model=hit["model"], to=os.path.abspath(args.output), at=time.strftime("%Y-%m-%d %H:%M"))
    meta["picks"] = [x for x in meta.get("picks", []) if x.get("to") != meta["picked"]["to"]] + [meta["picked"]]  # copies, for cost_report
    with open(rpath, "w") as f:
        json.dump(meta, f, indent=2)
    print(f"PICKED Version {letter} ({hit['label']}) -> {args.output}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--prompt")
    p.add_argument("--out", help="Output directory")
    p.add_argument("--models", default=DEFAULT_MODELS, help=f"Comma list, order = A, B, C (default {DEFAULT_MODELS})")
    p.add_argument("--keep", action="append", default=[], metavar="PATH[=LABEL]",
                   help="Existing image to show first (e.g. the rejected Sunburst still). Repeatable; "
                        "with --models none the page only gathers finalists from earlier runs")
    p.add_argument("--ref", action="append", default=[])
    p.add_argument("--edit", default=None)
    p.add_argument("--aspect", default="16:9", choices=ASPECTS)
    p.add_argument("--size", default="2K", type=str.upper, choices=["1K", "2K", "4K"],
                   help="1K | 2K | 4K — a tier every model understands")
    p.add_argument("--force", action="store_true", help="Reuse an --out folder that already holds a run (overwrites it, pays again)")
    p.add_argument("--quality", default="high", choices=["low", "medium", "high", "xhigh", "max", "auto"],
                   help="GPT Image quality (other models ignore it)")
    p.add_argument("--title", default=None, help="Heading on pick.html")
    p.add_argument("--timeout", type=int, default=900, help="Seconds per model")
    p.add_argument("--pick", nargs=2, metavar=("DIR", "LETTER"), help="Lock in a version from an earlier run")
    p.add_argument("--output", help="With --pick: where to copy the chosen image")
    args = p.parse_args()

    if args.pick:
        return do_pick(args)
    if not args.prompt or not args.out:
        p.error("--prompt and --out are required (or use --pick DIR LETTER)")
    keys = [] if args.models.strip().lower() == "none" else \
        list(dict.fromkeys(m.strip() for m in args.models.split(",") if m.strip()))
    bad = [k for k in keys if k not in MODELS]
    if bad:
        p.error(f"unknown model(s) {bad}; choose from {', '.join(MODELS)} (or none)")
    kept = []
    for k in args.keep:
        path, _, label = k.partition("=") if not os.path.exists(k) else (k, "", "")
        if not os.path.exists(path):
            p.error(f"--keep file not found: {path}")
        kept.append((path, label or "Current image"))
    if not keys and not kept:
        p.error("nothing to show: give --models and/or --keep")
    if len(kept) + len(keys) > len(LETTERS):
        p.error(f"at most {len(LETTERS)} versions")
    if args.timeout <= 0:
        p.error("--timeout must be > 0")
    urls = [x for x in ([args.edit] if args.edit else []) + list(args.ref) if re.match(r"^https?://", x, re.I)]
    if urls and keys:
        p.error("--ref/--edit must be local files for a side-by-side run (only FLUX reads URLs); download them first")
    if os.path.exists(os.path.join(args.out, "results.json")) and not args.force:
        p.error(f"{args.out} already holds a run (results.json). Use a new --out, or --force to overwrite it and pay again")
    mine = "|".join(re.escape(k) for k in list(MODELS) + ["kept"])
    old = sorted(f for f in (os.listdir(args.out) if os.path.isdir(args.out) else [])
                 if re.match(rf"^[{LETTERS}]_({mine})\.(png|jpe?g|webp)(\.json)?$", f, re.I))
    if old and not args.force:  # an interrupted run: its images (or a FLUX task) were paid for, results.json never written
        p.error(f"{args.out} already holds files from an earlier, unfinished run ({', '.join(old[:4])}"
                f"{' …' if len(old) > 4 else ''}). Use a new --out, or --force to overwrite them and pay again")
    os.makedirs(args.out, exist_ok=True)
    lock = os.path.join(args.out, ".running")
    try:
        os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644))
    except FileExistsError:
        p.error(f"another run is writing to {args.out} (remove {lock} if that run is dead)")
    try:
        _run(args, keys, kept)
    finally:
        try:
            os.remove(lock)
        except OSError:
            pass


def _run(args, keys, kept):
    results, jobs = [], []
    letters = iter(LETTERS)
    for path, label in kept:
        letter = next(letters)
        dst = os.path.join(args.out, f"{letter}_kept{os.path.splitext(path)[1].lower() or '.png'}")
        if os.path.abspath(dst) != os.path.abspath(path):
            shutil.copy2(path, dst)
        results.append(dict(letter=letter, model="kept", label=label, actual_model=None, seconds=None, usd=None,
                            file=os.path.basename(dst), size=image_size(dst), error=None, source=os.path.abspath(path)))
    for k in keys:
        letter = next(letters)
        if not key_present(MODELS[k][3]):
            print(f"[{letter} {MODELS[k][0]}] SKIPPED: {MODELS[k][3]} not set")
            results.append(dict(letter=letter, model=k, label=MODELS[k][0], actual_model=None, seconds=None, usd=None,
                                file=None, size=None, error=f"{MODELS[k][3]} not set on this machine"))
            continue
        jobs.append(dict(letter=letter, model=k))

    if jobs:
        print(f"Running {len(jobs)} model(s) in parallel: {', '.join(MODELS[j['model']][0] for j in jobs)}")
    images = ([args.edit] if args.edit else []) + list(args.ref)
    with ThreadPoolExecutor(max_workers=max(1, len(jobs))) as ex:
        results += list(ex.map(lambda j: run_job(j, args, images), jobs))
    results.sort(key=lambda r: r["letter"])

    meta = dict(prompt=args.prompt, refs=[public_ref(x) for x in images], aspect=args.aspect, size=args.size, quality=args.quality,
                title=args.title, created=time.strftime("%Y-%m-%d %H:%M"), results=results)
    with open(os.path.join(args.out, "results.json"), "w") as f:
        json.dump(meta, f, indent=2)
    write_page(args.out, meta)
    ok = sum(1 for r in results if r.get("file"))
    print(f"WROTE {os.path.join(args.out, 'pick.html')} + results.json ({ok}/{len(results)} versions)")
    me = os.path.relpath(__file__)
    me = os.path.abspath(__file__) if me.startswith("..") else me
    print(f"Lock in: python3 {me} --pick {args.out} <LETTER> --output <path>")
    if not ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
