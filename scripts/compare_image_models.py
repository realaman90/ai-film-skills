#!/usr/bin/env python3
"""A/B the GPT Image models on the SAME prompt, refs, size and quality — OpenAI's own migration procedure.

Run this before changing a workflow's default still model (e.g. gpt-image-2.5-sunburst -> gpt-image-2.6-sunburst). Keep
the prompt, references, dimensions and quality identical for the first comparison and leave complexity at the model default;
repeat (--runs 2) to see consistency. Then tune ONE setting at a time (quality OR complexity).

Usage:
    source ~/config.env
    python scripts/compare_image_models.py --prompt "$(cat prompts/scene_03.txt)" \
        --ref refs/character.png --ref refs/set_wide.png --aspect 16:9 --quality medium --runs 2 --out refs/ab/scene_03

    # identity edit chain / label fix
    python scripts/compare_image_models.py --prompt "Change only the label text to 'NORRA'. Keep ..." \
        --edit storyboard/product.png --quality high --out refs/ab/label

    # GPT Image 2.6: compare complexity levels on one model at a FIXED quality (OpenAI's "Compare complexity")
    python scripts/compare_image_models.py --prompt "..." --models sunburst --complexity low,medium,high \
        --quality medium --out refs/ab/complexity

Writes <out>/<model>_r<N>.png, results.json (seconds, tokens, $ per image, errors) and compare.html (side by side,
open it in the browser). A model the key cannot access is recorded as an error — no fallback here, on purpose.
xhigh/max exist only on GPT Image 2.5/2.6, so they are refused when gpt-image-2 is in the set (no mixed-quality A/B);
--complexity exists only on 2.6, so it is refused when a 2.5 or 2 model is in the set.
Exit status: 0 if at least one image was produced, 1 otherwise.

Judge each column on: instruction following, identity/product preservation, exact text, unwanted changes, alpha
(transparent assets), then latency and $ per ACCEPTED image. Switch only when quality holds.
"""
import argparse
import html
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate_image_gpt import (COMPLEXITIES, QUALITIES, QUALITIES_25_ONLY, SIZES, aspect_of, generate,  # noqa: E402
                                resolve_model, supports_25_quality, supports_26_features)

DEFAULT_MODELS = "sunburst-2.5,sunburst,flare"  # 2.5 Sunburst baseline vs 2.6 Sunburst vs 2.6 Flare


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--prompt", required=True)
    p.add_argument("--out", required=True, help="Output directory")
    p.add_argument("--models", default=DEFAULT_MODELS, help=f"Comma list (default {DEFAULT_MODELS})")
    p.add_argument("--ref", action="append", default=[])
    p.add_argument("--edit", default=None)
    p.add_argument("--mask", default=None)
    p.add_argument("--aspect", default=None, choices=list(SIZES.keys()),
                   help="default 16:9; with --edit, default = the source image's shape")
    p.add_argument("--size", default="1K")
    p.add_argument("--quality", default="medium", choices=QUALITIES)
    p.add_argument("--complexity", default=None,
                   help="2.6 only. One level or a comma list (low,medium,high) — each level becomes its own column")
    p.add_argument("--transparent", action="store_true")
    p.add_argument("--runs", type=int, default=1, help="Repeats per model (consistency check)")
    p.add_argument("--workers", type=int, default=3, help="Parallel requests (tier-1 limit is 5 images/min)")
    p.add_argument("--force", action="store_true", help="Reuse an --out folder that already holds a run (overwrites it, pays again)")
    args = p.parse_args()

    models = list(dict.fromkeys(resolve_model(m.strip()) for m in args.models.split(",") if m.strip()))
    if not models:
        p.error("--models is empty")
    if args.runs < 1:
        p.error("--runs must be >= 1")
    if args.mask and not (args.edit or args.ref):
        p.error("--mask needs --edit")
    if args.quality in QUALITIES_25_ONLY and not all(supports_25_quality(m) for m in models):
        p.error(f"quality={args.quality} exists only on GPT Image 2.5/2.6; compare at high, or drop gpt-image-2")
    levels = [None]
    if args.complexity:
        levels = list(dict.fromkeys(c.strip() for c in args.complexity.split(",") if c.strip()))
        bad = [c for c in levels if c not in COMPLEXITIES]
        if bad or not levels:
            p.error(f"--complexity: use {','.join(COMPLEXITIES)}")
        if not all(supports_26_features(m) for m in models):
            p.error("--complexity exists only on GPT Image 2.6; drop the 2.5 / 2 models from --models")
    if not os.environ.get("OPENAI_API_KEY"):
        sys.exit("ERROR: OPENAI_API_KEY not set. Run: source ~/config.env")
    old = [f for f in (os.listdir(args.out) if os.path.isdir(args.out) else [])
           if f == "results.json" or re.search(r"_r\d+\.(png|jpe?g|webp)$", f, re.I)]
    if old and not args.force:  # results.json is written last: images alone mean an interrupted (paid) run
        p.error(f"{args.out} already holds a run ({', '.join(sorted(old)[:3])}{' …' if len(old) > 3 else ''}). "
                "Use a new --out, or --force to overwrite it and pay again")
    os.makedirs(args.out, exist_ok=True)
    args.aspect = args.aspect or (aspect_of(args.edit) if args.edit else "16:9")
    size = SIZES[args.aspect].get(args.size.upper(), args.size)
    images = ([args.edit] if args.edit else []) + list(args.ref)
    jobs = [(m, cx, r) for m in models for cx in levels for r in range(1, args.runs + 1)]

    def run(job):
        model, cx, r = job
        tag = model + (f"_cx-{cx}" if cx else "")
        out = os.path.join(args.out, f"{tag}_r{r}.png")
        try:
            res = generate(args.prompt, out, images=images, mask=args.mask, size=size, quality=args.quality,
                           model=model, transparent=args.transparent, retries=2, fallback=False, complexity=cx,
                           log=lambda s, t=tag: print(f"[{t} r{r}] {s}"))
            res.update(run=r, file=os.path.basename(res["files"][0]), error=None)
        except Exception as e:  # one bad job must not lose the other (paid) results
            res = dict(model=model, complexity=cx, run=r, file=None, error=f"{type(e).__name__}: {e}"[:400])
        print(f"[{tag} r{r}] {'ERROR ' + res['error'][:120] if res['error'] else 'done in %ss' % res['seconds']}")
        return res

    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
        results = list(ex.map(run, jobs))

    meta = dict(prompt=args.prompt, refs=images, mask=args.mask, size=size, quality=args.quality,
                complexity=args.complexity, results=results)
    with open(os.path.join(args.out, "results.json"), "w") as f:
        json.dump(meta, f, indent=2)

    cards = []
    for res in results:
        if res["error"]:
            body = f'<div class="err">{html.escape(res["error"])}</div>'
        else:
            usd = f' · ~${res["usd"]:.3f}' if res.get("usd") is not None else ""
            body = (f'<a href="{res["file"]}"><img src="{res["file"]}"></a>'
                    f'<div class="m">{res["seconds"]} s · {res.get("output_tokens")} out tok{usd} · q={res["quality"]}</div>')
        cx = f' · complexity {res["complexity"]}' if res.get("complexity") else ""
        cards.append(f'<figure><figcaption>{html.escape(res["model"] + cx)} · run {res["run"]}</figcaption>{body}</figure>')
    refs = "".join(f'<li>{html.escape(x)}</li>' for x in images) or "<li>none (text-to-image)</li>"
    page = f"""<!doctype html><meta charset="utf-8"><title>GPT Image A/B</title>
<style>body{{font:14px system-ui;margin:24px;background:#f6f6f4;color:#111}}pre{{white-space:pre-wrap;background:#fff;padding:12px;border:1px solid #ddd}}
.g{{display:grid;grid-template-columns:repeat(auto-fill,minmax(360px,1fr));gap:16px}}figure{{margin:0;background:#fff;border:1px solid #ddd;padding:8px}}
img{{width:100%;display:block}}figcaption{{font-weight:600;margin-bottom:6px}}.m{{color:#555;margin-top:6px}}.err{{color:#a00;min-height:120px}}</style>
<h1>GPT Image A/B — {html.escape(size)} · quality {html.escape(args.quality)}</h1>
<p>Judge: instruction following · identity / product preservation · exact text · unwanted changes · alpha · then latency and $ per accepted image.</p>
<details><summary>Prompt + refs</summary><pre>{html.escape(args.prompt)}</pre><ul>{refs}</ul></details>
<div class="g">{''.join(cards)}</div>"""
    with open(os.path.join(args.out, "compare.html"), "w") as f:
        f.write(page)
    ok = sum(1 for r in results if not r["error"])
    print(f"WROTE {args.out}/compare.html + results.json ({ok}/{len(results)} images)")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
