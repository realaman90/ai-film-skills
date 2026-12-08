# GPT Image — Stills (default image model family since 2026-09; 2.6 since 2026-11-05)

OpenAI GPT Image replaces Nano Banana 2 for character sheets, set references, storyboard stills, product shots and
anything with **text/typography** (packaging, titles). Nano Banana stays available as a fallback
(`scripts/generate_image_gemini.py`); Seedream 5 (`generate_image_byteplus.py`) stays for the Seedance face-filter
workaround. Docs: https://developers.openai.com/api/docs/guides/image-generation ·
prompting: https://developers.openai.com/api/docs/guides/image-prompting

Script: `scripts/generate_image_gpt.py` (openai SDK ≥ 2.0, `OPENAI_API_KEY`). Same flags as the old script:
`--prompt --output --ref --edit --aspect --size --skip-existing`, plus `--quality --complexity --mask --markup --transparent --n
--model --no-fallback`, and `--frames --frame-ms` (GIF) / `--svg-model` (SVG).
A/B tool: `scripts/compare_image_models.py`.

**Not satisfied with a Sunburst still?** (added 2026-10-21) Sunburst (now 2.6) stays the default and the first try. After a rejection,
offer Nano Banana 3 or FLUX 3 Image as a retry, or run them side by side with
`scripts/generate_image_variants.py --prompt "<the same prompt>" --keep <rejected.png> --models nb3,flux3 --out variants/x`, which writes a pick page (Version A/B/C).
See [flux3-image.md](flux3-image.md#not-satisfied--the-picker). First test (Stockholm blog header, 2K):
Sunburst followed the brief best (gaze, clean screen, 31 s, ≈ $0.04). FLUX 3 had more pixels and recognisable landmarks
but turned the gaze to the window and invented screen text (71 s, ≈ $0.10).

## Models (updated 2026-11-05 — GPT Image 2.6)

| `--model` | API id | Use it for | Status on our keys (2026-11-05) |
|---|---|---|---|
| **`sunburst` (default)** | `gpt-image-2.6-sunburst` | 2.6 base model: most detail, best consistency across edits at medium/high → hero stills, video first frames, identity edits, label fixes | ✅ all keys since 2026-11-05 (first check 403; live the same day after enabling it in both projects) |
| `flare` | `gpt-image-2.6-flare` | 2.6 small model: fastest (OpenAI: low ≈ 6 s), better layout for posters / product visuals → previs, storyboard coverage, variants | ✅ all keys since 2026-11-05 |
| `sunburst-2.5` | `gpt-image-2.5-sunburst` (`-2026-09-08`) | previous default (2026-09-11 → 11-05); first fallback for Sunburst | ✅ all keys |
| `flare-2.5` | `gpt-image-2.5-flare` (`-2026-09-08`) | previous small model; first fallback for Flare | ✅ all keys |
| `gpt-image-2` / `2` | `gpt-image-2` (`-2026-04-21`) | last fallback / rollback | ✅ all keys |

- Released 2026-11-04 with ChatGPT Images 2.6 ("50 % faster"). Docs: [announcement](https://openai.com/index/introducing-images-2-6/) ·
  [image generation](https://developers.openai.com/api/docs/guides/image-generation) · [2.6 prompting guide](https://developers.openai.com/api/docs/guides/image-prompting) ·
  [API reference](https://developers.openai.com/api/reference/resources/images/methods/generate).
- **Same token rates** as 2 and 2.5 ($5/M text in, $8/M image in, $30/M image out; cached $1.25 / $2). **But 2.6 bills more
  output tokens at `low` (4.2×) and `medium` (3.3×)**; `high`, `xhigh`, `max` are unchanged (OpenAI's calculator source). At
  1536×864: low $0.015 · medium $0.028 · **high $0.032 (same as 2.5)** · xhigh $0.058 · max $0.129. Our default is `high`, so
  hero stills cost the same; drafts at medium cost ~2 cents more each.
- **Fallback chain on an access error:** `2.6 Sunburst → 2.5 Sunburst → gpt-image-2`, `2.6 Flare → 2.5 Flare → gpt-image-2`.
  The script drops `--complexity` on 2.5 (2.5 answers `400 Complexity 'low' is not supported`). SVG / GIF never fall back;
  `--markup` steps down to 2.5 (supported there, verified live) but not to gpt-image-2. `--no-fallback` = fail instead.
- Access rolls out per project and can need API Organization Verification. Free probe (no image is made when access is
  missing): `python scripts/generate_image_gpt.py --model sunburst --no-fallback --quality low --prompt test --output /tmp/t.png`.
  With 2.5 it "flapped" for ~20 min after enabling (200 then `model_not_found` on the same key).
- **Default = `gpt-image-2.6-sunburst` since 2026-11-05** (OpenAI's migration table: a 2.5 Sunburst workflow tests 2.6
  Sunburst first). Override per call with `--model flare` / `--model sunburst-2.5`, or per machine with `GPT_IMAGE_MODEL`.

### What 2.6 adds (Image API)

| Option | Script flag | Rules (guide + API reference, checked live 2026-11-05) |
|---|---|---|
| `complexity` `low`/`medium`/`high` | `--complexity` | How much the model **plans** before rendering; `quality` = rendering detail. Default (omitted) = **high** on both models. No extra fee. 2.6 only. |
| `markup` | `--markup overlay.png` | Edits only. Transparent PNG with circles / arrows / sketches, **same pixel size as `--edit`**, not flattened. Marks the first image; extra `--ref`s stay references. Not with `--mask`. 2.5 + 2.6. Checked locally (PNG, has transparency, same size) when Pillow is installed. Sent as a JSON edit (`images[]` + `markup` data URLs) because SDK 2.48 has no `markup=` kwarg. |
| `output_format: "svg"` | `--output logo.svg` | Generations only, `n=1`, no compression/streaming. The image model draws a reference image, then a text model authors the SVG: **`svg.model` is required on our project** (`400 SVG generation requires 'svg.model'`). Script default **`gpt-6.1-terra`** (rendered live 2026-11-05: 1.4 KB, 3 paths + text, **~4 min**, ~$0.04). `gpt-5.5` and `gpt-6-astra` also validate, but our project has no `gpt-5.5` (404) and `gpt-6-astra` returned 502s that day (`--svg-model`, or `GPT_IMAGE_SVG_MODEL`). `--svg-model none` omits the object — only for a project without SVG model selection. Static vector only, no scripts/raster. `--transparent` works. Cost = reference image + author tokens (`svg_usage`). |
| `output_format: "gif"` | `--output loop.gif --frames 9 --frame-ms 200` | Generations only. **`frame_count` 2–16** (API cap, verified — the guide's "2–64" is wrong), default 9; `frame_duration_ms` 20–2000, default 200. `--size` is per frame, default `auto`; frames × size must fit the pixel budget. |
| `safety_identifier` | — | Replaces the deprecated `user`. Only for apps serving end users; we don't send it. |
| `input_fidelity` | — | **Omit** on 2.6 edits (guide). The script never sends it. |

### Complexity — when to change it (OpenAI 2.6 guide, applied to our work)

- **Leave it at the default (high)** for first comparisons and for scenes where the prompt leaves design decisions open —
  the guide's example: at high the model moved the sign out of the foreground and gave the players the frame.
- **`--complexity low` for targeted edits** (swap a background, fix a sign, recolour one object, change the weather).
  Higher complexity can "introduce unwanted changes" in an edit. Check that everything around the edit stayed put.
  Measured 2026-12-08: it does not stay put at either setting. Sunburst re-renders the whole frame on an edit (24–41% of
  pixels outside the edit changed by more than 8/255, at `low` and at `high`), so **a "change only X" edit goes to Nano
  Banana 3 first** (`generate_image_gemini.py --edit <still> --size 2K`; 0–0.2% changed). Keep Sunburst edits for a
  restage or relight, where a fresh render of the scene is fine.
- **Fully specified prompts** (our default brief fixes layout, text and style) — complexity makes little visible
  difference, so don't spend time on it there.
- **Dense text, diagrams, infographics, many related objects** → keep high; if the layout is right but small text is
  unreadable, raise **quality** (not complexity) at the same complexity.
- Compare levels at a **fixed quality**: `compare_image_models.py --models sunburst --complexity low,medium,high --quality medium`.

### Switching a workflow to 2.6 — OpenAI's migration procedure, applied to films

1. **Baseline set** (keep it in the project: `refs/ab/`): one candid Scandinavian-office still (photoreal), a character
   sheet → scene edit with 2 refs (identity), a product with exact label text, an archival era still, a UI-on-a-screen
   still, a transparent logo. Record model, settings, result.
2. **Corresponding model first:** 2.5 Sunburst workflow → 2.6 Sunburst; 2.5 Flare workflow → 2.6 Flare. If Sunburst passes,
   try Flare with the same prompts, refs, size and quality.
3. **Same prompt, refs, size, quality, output format; complexity at the default** for the first comparison:
   `python scripts/compare_image_models.py --prompt "..." --ref refs/character.png --quality high --runs 2 --out refs/ab/office`
   (default set = `sunburst-2.5,sunburst,flare`).
4. **Judge the whole result:** text, layout, identity, details that must survive an edit; for edit chains judge every step
   AND the final image. Repeat to see consistency.
5. **Tune one setting at a time** — quality OR complexity — then latency and $ per accepted image.
6. Keep 2.5 as the first rollback (the script's fallback) while it is supported.

### Earlier switch (2026-09-11): 2 → 2.5

Same procedure; results in the A/B table below. Kept for the record.

## Endpoints the script uses

| Mode | When | API |
|---|---|---|
| generate | no `--ref` / `--edit` | `client.images.generate(model, prompt, size, quality, output_format, background, moderation, n)` + `extra_body` for `complexity` / `svg` / `frame_count` / `frame_duration_ms` |
| edit | any `--ref` or `--edit` (+ optional `--mask`) | `client.images.edit(model, image=[...], mask, prompt, ...)` — all refs are sent as `image[]`; `--edit` goes first; `complexity` rides along as a form field |
| markup edit | `--edit` + `--markup` | `client.post("/images/edits")` JSON: `images: [{image_url: data-url}, ...]`, `markup: {image_url: data-url}` |

Output is `b64_json` → written as png/jpeg/webp/svg/gif (from the output extension). Transparent backgrounds need png/webp/svg.
Do not send `input_fidelity` to gpt-image-2, 2.5 or 2.6 — inputs are always processed at high fidelity.
`400` / `image_generation_user_error` / `moderation_blocked` are never retried: the request has to change first.
One request, one bill: the script retries only HTTP 429 / 503 and a connection that was never made. A timeout, a dropped
connection or a 500 / 502 / 504 stops with the reason (it may have been accepted and billed), and the SDK's own
retries are off (`OpenAI(max_retries=0)`).
Masks are guidance, not a stencil: "the model uses the mask as guidance, but may not follow its exact shape".
Multi-turn edits in the Responses API (`previous_response_id`) exist; the script instead chains edits by passing the
previous output as `--edit`, which keeps every step on disk.

## Sizes

Max edge 3840 px, multiples of 16, ratio ≤ 3:1, 655,360–8,294,400 pixels; above 2560×1440 is experimental.

| `--aspect` | `--size 1K` | `2K` | `4K` |
|---|---|---|---|
| 16:9 | 1536×864 | 2048×1152 | 3840×2160 |
| 9:16 | 864×1536 | 1152×2048 | 2160×3840 |
| 3:2 / 2:3 | 1536×1024 / 1024×1536 | 2400×1600 | 3504×2336 |
| 1:1 | 1024×1024 | 2048×2048 | 2880×2880 |
| 21:9 | 1536×656 | 2048×880 | 3840×1648 |
| 4:3 / 3:4 | 1408×1056 | 2048×1536 | 3264×2448 |

Before 2.3.0 `--aspect 16:9 --size 1K` produced 1536×1024 (really 3:2) and the 4:3 / 3:4 "4K" presets exceeded the
8.29 MP limit. Use `--aspect 3:2` to reproduce old 1K stills exactly. Or `--size WxH`. For video first frames 1K is plenty (Omni/LTX/Seedance resample anyway); use 2K/4K for print,
packaging close-ups and end cards you will crop.

Cost: token-billed. **2.6 at 1536×864 (calculator, output tokens only): low $0.015 · medium $0.028 · high $0.032 · xhigh $0.058 · max $0.129;** add ~$0.001–0.003 for input (`cost_report.py` uses 0.018 / 0.034 / 0.035 / 0.060 / 0.132).
Measured on 2.5 Sunburst at 1K: low ≈ $0.004–0.006 (~10 s), medium ≈ $0.01–0.02 (~15 s), high ≈ $0.033 (~29 s, ~1.1k output
tokens). GPT Image 2 medium was ≈ $0.03–0.05 and ~30 s. The script prints tokens and estimated $ per call.
Rate limit tier 1 = 5 images/min — parallelize at most 4 stills at a time.

## Prompting GPT Image (2, 2.5 and 2.6 — same fundamentals)

**Start every still from [stills-prompting.md](stills-prompting.md)** (the default brief: skeleton, natural-by-default
values, positive keep-outs, the AI-tell check). Points from OpenAI's **2.6** guide (read 2026-11-05):
- **Fundamentals unchanged:** the 2.6 guide repeats the 2.5 rules (define the result + use, labelled SCENE → SUBJECT →
  DETAILS → CONSTRAINTS for complex asks, "photorealistic"/"real photograph" said explicitly, camera specs as cues, gaze and
  body framing stated, exact text in quotes, "change only X" + preserve list, references by number and role). **Our
  existing prompts carry over unchanged** — test them before rewriting anything.
- **Its candid-photo example** is our brief in miniature: "honest and unposed, real skin texture … no glamorization, no
  heavy retouching", 35mm film, 50mm lens, eye level, soft daylight, subtle grain. Its action-scene example adds:
  "should look like a real photograph someone could have taken, not an overly enhanced or cinematic movie-poster image …
  avoid cinematic lighting, dramatic color grading, or stylized composition".
- **Edits:** (a one-object change goes to Nano Banana 3 first, see `--complexity` above) one change per turn, pass the previous output as the next input, restate the preserve list; use
  `--complexity low` for that kind of narrow edit; for "point at it" edits draw a circle on a transparent overlay and use
  `--markup` ("Recolor the X inside the red circle … Keep … unchanged. Remove the red circle from the finished photo").
- **Exact text:** quote it, say how many times it appears ("render the tagline exactly once"), "no extra text, no
  watermarks"; compare medium vs high for small text. Slides/charts: write the prompt like an artifact spec with the real
  numbers; `--quality high` for small text, legends, axes.
- **Interface previews:** describe the product as if it already exists (layout, hierarchy, spacing, real UI elements);
  avoid concept-art words so it reads as a shipped interface.
- **GIF loops:** give the subject a starting pose to return to and say whether the camera moves ("… then lowers it back
  to its starting pose. Keep the camera still. Make the motion loop smoothly.").
- **Pixel-identical parts:** composite the approved edit into the original — still true on 2.6.
- **Check before use:** every word legible and correct, identities/products/labels intact, only the requested change made,
  alpha really transparent.

Points from OpenAI's 2.5 guide (read 2026-10-21) that the notes below didn't have yet:
- **Quality before rewording:** when a result falls short, test the next quality level up first (`high` → `xhigh`; `max`
  only when it fixes an unmet requirement), then test lower levels to win back latency. Use the same prompt and size.
- **Natural people:** OpenAI's own wording is "honest and unposed", with no glamorization and no heavy retouching. For
  documentary looks it also avoids "cinematic lighting", dramatic colour grading and stylized composition. "iPhone photo"
  and "taken on a real camera" are listed as realism switches.
- **Copy blocks:** put required text in its own labelled block ("Include ONLY this text, verbatim: …") and add "no extra
  text, no watermarks, no unrelated logos". Text can still struggle with exact placement, so check it.
- **Identity edits:** lock face, skin tone, body shape, pose, hairstyle, expression and proportions, then name the one thing
  that changes. For a recurring character, restate its defining details every time ("same facial features, proportions
  and colours; do not redesign"); "same as before" alone drifts.
- **Masks are hints, not stencils:** the model may not follow the mask's exact shape. A mask applies only to the first image,
  must match its size and format, and needs an alpha channel. For pixel-identical regions, composite.
- **`input_fidelity`:** OpenAI says to omit it on gpt-image-2. The 2.5 pages don't mention it, so the script doesn't send it.
  Test before adding it.
- **Blocked:** `moderation_blocked` / `image_generation_user_error` means change the input; never auto-retry it unchanged.
- **Measure an edit chain as a whole**, not step by step, and repeat a request to see how consistent it is.

The 2.5 guide reuses the GPT Image 2 prompts word for word: **our existing prompts carry over unchanged** for the first
comparison. What the guide says, in the order that matters for films:

- **Define the result first:** subject + intended use (storyboard still, product photograph, end card). For complex
  requests use labelled sections: SCENE → SUBJECT → DETAILS → CONSTRAINTS. Any format works (paragraph, JSON-ish, tags) —
  pick the one that is easiest to maintain.
- **Photoreal:** say "photorealistic" / "real photograph". Camera specs are cues for look and framing, not physics. For
  wide, cinematic, low-light, rain or neon scenes name **scale, atmosphere and colour** — mood words alone make the
  model trade mood for surface realism.
- **People:** body framing, relative scale, gaze and object interaction ("full body visible, feet included", "looking
  down at the open book, not at the camera", "hands gripping the handlebars").
- **Text:** copy in quotes, position + typography, **how many times it appears** ("render the tagline exactly once"),
  "no extra text"; spell brand names letter by letter; medium/high for small or dense text. Still check every letter.
- **Edits:** "change only X" + the preserve list (identity, geometry, layout, lighting, labels; for surgical edits also
  saturation, contrast, camera angle, surrounding objects). Repeat the preserve list on every turn.
- **References by number and role:** "Image 1 is the character (keep the face identical), image 2 is the room (keep the
  layout)" and say which element moves where. Up to ~4 refs keeps fidelity high.
- **Iterate one change at a time:** pass the previous output as the next `--edit`, request one change, restate what
  stays. 2.5's headline gain is edit consistency across turns — use chains of small edits of ONE base still (the
  FLUX 3 keyframe trick in `learnings.md`) on Sunburst.
- **Pixel-identical regions:** if something must not move at all (a logo lock-up, a UI plate), composite the approved
  edit into the original with a mask (ffmpeg/PIL) instead of trusting the prompt.
- **Transparency:** `--transparent` + png/webp; ask for "an isolated subject on a fully transparent background, no
  backdrop, no checkerboard, no shadow"; open the file and check the alpha on hair, glass and shadows — a drawn
  checkerboard is not transparency.
- `--quality medium` for storyboard coverage, `high` for hero stills / anything that becomes a first frame.
- `--transparent` for logos and overlays destined for HyperFrames.
- Moderation: `--moderation low` only relaxes borderline filtering; real-person likeness of public figures is refused.

## Verified 2026-09-04 (gpt-image-2)

`--aspect 16:9 --size 1K --quality medium`: 1536×1024 product still with the label text "NORRA" rendered correctly,
38 s, 54 input / 1372 output tokens. Used directly as the Omni first frame — composition preserved.

## A/B 2026-11-05 — 2.5 Sunburst vs 2.6 Sunburst vs 2.6 Flare (same prompt, size, quality)

Run with `compare_image_models.py` on the Fastlane key; sheets in `learning/gpt26_tests/ab/`.

| Test | 2.5 Sunburst | 2.6 Sunburst | 2.6 Flare |
|---|---|---|---|
| Candid office, 16:9, **medium** | 15 s · $0.009 · invented slogan posters + printed mug | 23 s · $0.029 · **best**: every instruction (third person looks out the window), no invented text | 9 s · $0.029 · good, one slogan poster |
| Same, **high** (the script default) | 27 s · **$0.033** · slogan poster, slogan mug, "Brand Strategy" book | 36 s · **$0.033** · candid, no invented text, all imperfections | — |
| Product label "NORRA", 3:4, medium | 14 s · $0.012 · text exact, small line pushed to the bottom | 19 s · $0.038 · text exact, layout as asked | 9 s · $0.038 · text exact, but recoloured the text navy (not asked) |
| Edit "only the mug → cobalt", 1:1, medium, complexity low / medium / high | — | 14 s / 14 s / 23 s · **same $0.036** · all three kept everything else | — |

Verdict: **2.6 Sunburst stays the default.** At `high` it costs exactly what 2.5 did (same 1,078 output tokens at
1536×864) and follows instructions better; at `medium` it is ~3× the 2.5 price, so drafts cost 1–2 cents more.
2.6 Flare = speed only (same price as Sunburst at the same quality). For edits use `--complexity low`: same result,
same price, ~40 % faster.

## A/B 2026-09-11 — GPT Image 2 vs 2.5 Flare vs 2.5 Sunburst on film stills (medium, same prompt/size)

`compare_image_models.py`, 4 cases, one run per cell, Fastlane key (prompts in the session's `ab_suite.sh`):

| Case | gpt-image-2 | 2.5 Flare | 2.5 Sunburst | Verdict |
|---|---|---|---|---|
| Candid Scandinavian office (t2i, 16:9) | 31 s · $0.033 — good, but a Paris-style window | 12 s · $0.009 — Stockholm skyline, post-its on the monitor edge as asked | 15 s · $0.009 — most "real photograph": doorway framing, pinned prints, spire outside | Sunburst > Flare > 2 |
| Product label, exact text (1:1) | 34 s · $0.053 — all 3 lines exact | 9.5 s · $0.014 — exact, italic serif, negative space left as asked | 16 s · $0.014 — exact, cleanest light serif, best label typography | Sunburst ≥ Flare ≥ 2 |
| 1966 archival boardroom (t2i) | 32 s · $0.033 — convincing | 13 s · $0.009 — convincing, Stockholm skyline | 16 s · $0.009 — convincing, City Hall skyline, negative scratches as asked | all usable; 2.5 more specific |
| Edit: same office → evening (`--edit`) | 29 s · $0.043 — layout kept, lamp barely lights her | 13 s · $0.019 — layout + identity kept, warm lamp light on face and desk | 16 s · $0.019 — layout + identity kept, subtler, most natural light | 2.5 > 2 |

Take-aways: both 2.5 models were 2–3.6× faster and ~¼–⅓ of the cost per image (far fewer output tokens at the same
`medium`) with equal or better adherence and identity preservation. **Recommendation:** Flare for previs / storyboard
coverage / variants, Sunburst for hero stills, first frames and label shots — Sunburst costs the same as Flare here and
is only ~3 s slower. Keep gpt-image-2 as rollback. → Aman made Sunburst the default the same day. Access flapped for ~20 min after the models were enabled (the same key got 200 on one call and
`model_not_found` on the next) — the script's fallback covers that window.

## Photorealism stack (learned on the KontentPlus intro, 2026-09-04)

Default output leans "showroom render": symmetrical, spotless, glossy. OpenAI's own prompting guide and our tests
agree on the fix:

1. Say **"photorealistic"** and **"a real photograph taken on a real camera"** explicitly — these words switch modes.
2. Structure the prompt **SCENE → SUBJECT → DETAILS → CONSTRAINTS → USE** (labelled segments debug better than a paragraph).
3. Camera language is for *composition and mood*, not physics: "handheld from the doorway, slightly off-axis, 35mm, f/2,
   ISO 1600, natural available light". Specs are interpreted loosely; the framing intent lands.
4. **Ask for imperfections**: cable clutter, a coffee ring, post-its, uneven frames, dust in the lamp light, pilling
   knitwear, pores. "Documentary commercial look, not a 3D render, not a showroom, not symmetrical."
5. Avoid render vocabulary ("octane", "8k", "concept art", "hyper-detailed") and stock-photo words ("stunning", "beautiful").
6. For people: "honest and unposed, real skin texture, no retouching" and give them something to do or a thought.
   State the gaze ("eyes on the screen, not at the camera").
7. Reference images: name each by index and role ("Image 1 is the set reference photograph — keep every object where it is").
8. Offices (house style): Scandinavian — white or black sit-stand desks on black frames, black mesh chairs, white walls,
   light-grey floor, one plant. No brown wood. `--quality high` for identity-sensitive frames.

Set references made this way stayed consistent across night/day variants and worked as `--ref` inputs.
