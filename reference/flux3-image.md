# FLUX 3 Image (Black Forest Labs) — alternative still model

The default still model stays **GPT Image 2.5 Sunburst** ([gpt-image.md](gpt-image.md)). FLUX 3 Image is the
alternative you offer when someone is not satisfied with a Sunburst still, next to Nano Banana 2.1. The usual way to
offer it is the parallel picker (`generate_image_variants.py`, see "Not satisfied?" below).

Docs: https://docs.bfl.ai/flux_3/flux3_image_overview · API: https://docs.bfl.ai/api-reference/utility/generate-an-image-with-flux-3
Script: `scripts/generate_image_flux.py` (stdlib only, `BFL_API_KEY`, the same key as FLUX 3 Video).

## API in one screen

- `POST https://api.bfl.ai/v1/flux-3-image`, header `x-key`. One endpoint covers text-to-image, edits and multi-reference.
- Body: `prompt` (required) · `images` (1–10, URL or base64; ≥ 256×256, ≤ 16 MP each) · `aspect_ratio`
  (`auto` 21:9 2:1 16:9 3:2 7:5 4:3 5:4 1:1 4:5 3:4 5:7 2:3 9:16 1:2 9:21) · `resolution` (`768sq` `1k` `1.5k` `2k` `4k`)
  · `safety_tolerance` 0–7 (default 2) · `grounding` (default true) · `version` (`latest`).
- **No `seed`, `width`, `height`, `input_image`, `steps`, `guidance`, `output_format` or negative prompt.** Unknown
  fields are a 422. The script only sends documented fields.
- Async: the submit returns `{id, polling_url, cost}`. Poll the returned `polling_url` (it points at the right region;
  don't build it yourself). Status moves `Pending` → `Reasoning` → `Generating` → `Ready`, and the image is in
  `result.sample`. Terminal failures: `Request Moderated` (prompt or input blocked; resubmitting unchanged fails
  again), `Content Moderated` (output blocked), `Error`, `Task not found`.
- `result.sample` is a signed delivery URL with a short life (the docs say 10 min in one place and 1 h in another), so
  the script downloads it immediately and never sends `x-key` to it.
- `result.prompt` holds the **expanded prompt** FLUX actually rendered. The script saves it in `<output>.json` as
  `expanded_prompt`. When a result ignores part of your brief, read that field first.

## Measured on our key (2026-10-21, Stockholm blog header test)

| `--size` | 16:9 output | Wall time | Cost |
|---|---|---|---|
| `1K` | 1360×768 | 57 s (≈ 50 s of it "Reasoning") | 4.8 credits ≈ $0.05 |
| `2K` | 2736×1536 | 71 s | ≈ 10 credits ≈ $0.10 |

- Slower than Sunburst (31 s at 2K high, ≈ $0.04) because it reasons and searches the web first (grounding).
  `--no-grounding` skips the search for faster runs; leave grounding on for real places and landmarks.
- Output arrived as PNG. The script converts it when the `--output` extension differs.

## Where it does well and where it doesn't (first test, one prompt)

- ✅ Landmarks from a text description: City Hall's tower and three crowns, and the Riddarholmen spire, both
  recognisable without references. Grounding helps here.
- ✅ Highest pixel count per tier (2K tier = 4.2 MP vs Sunburst's 2.4 MP at 2K).
- ⚠️ Gaze direction: it turned the subject toward the window although the brief said "eyes on the laptop".
- ⚠️ It invented UI text on a laptop screen although the brief said "no readable text" (`"Cratein Coortam…"`).
  For screens, quote the exact words you want, or ask for an abstract UI and check the result.
- It rewrites prompts heavily (`result.prompt`). Write the brief as prose a colleague could follow: subject,
  setting, light, composition, camera.

## Prompting (BFL's guides, paraphrased 2026-10-21; start from [stills-prompting.md](stills-prompting.md))

Sources: [summary](https://docs.bfl.ai/guides/prompting_summary) · [basics](https://docs.bfl.ai/guides/prompting_unified_basics) ·
[building](https://docs.bfl.ai/guides/prompting_unified_building) · [style](https://docs.bfl.ai/guides/prompting_unified_style) ·
[technical](https://docs.bfl.ai/guides/prompting_unified_technical) · [editing](https://docs.bfl.ai/guides/prompting_editing_overview) ·
[layout](https://docs.bfl.ai/guides/prompting_layout)

- **Order is emphasis.** Put first what matters most. BFL's usual order is: (1) image type / medium in one sentence,
  (2) subject + action, (3) setting, (4) light (source, direction, quality, colour), (5) framing and small details
  (shot size, lens, depth of field). Effects come last. An environment-first prompt pulls the shot wide.
- **Short works, specific works better.** FLUX expands short prompts on its own (so it fills gaps with its defaults).
  Add detail where you need control: several people, a layout, text. Delete any sentence that names nothing visible.
  Don't paste a checklist of components.
- **No negative prompt, seed, guidance or steps** (422). Write the replacement instead of "no X", put it early, and give it
  context ("a deserted quay at dawn, before the first commuters"). The table is in [stills-prompting.md §3](stills-prompting.md#3-say-it-positively).
- **Realism = what a camera records:** name the camera, lens or film stock instead of "professional photo", then say what
  the look does: grain, colour cast, flash, focus. Era vocabulary from BFL's style guide: modern digital ("shot on Sony
  A7IV, clean, sharp, high dynamic range"), 2000s digicam ("early digital camera, slight noise, flash, candid"), 80s
  ("film grain, warm colour cast, soft focus"), analog ("shot on Kodak Portra 400, natural grain, organic colours").
  Prefer a concrete phrase like "the grainy texture of mid-century colour film" over "vintage".
- **One realism cue, one or two effects.** `masterpiece` adds nothing; `ultrarealistic` / `highly detailed` are weak; and
  stacked effects fight each other.
- **Light words that land:** soft window light, overcast daylight, harsh direct flash, practical lighting (visible lamps or
  neon in frame), golden hour (only when asked), blue hour.
- **People:** state position, facing and gaze in full sentences ("sits in the left foreground, facing right, eyes on the
  phone"). Say who is in focus. For background crowds, use "softly blurred passers-by" instead of describing individuals.
  Accessories go positive ("loose hair falling to the shoulders").
- **Text:** quote the exact words with the case and punctuation you want. Give each block its position and type treatment
  (weight, case, colour, serif/sans, a font comparison like "reminiscent of Inter"). Use `\n` inside the quotes for line
  breaks. For posters or packaging with several text blocks, give each block a layout box. Proofread every string.
- **Aspect from the use** (BFL's table): 21:9 / 2:1 for banners and panoramas · 16:9 for web headers, slides and thumbnails ·
  3:2, 7:5, 4:3 for street, documentary, interiors and groups · 5:4, 1:1, 4:5 for products, single portraits and social
  posts · 3:4, 5:7, 2:3 for posters and covers · 9:16 and taller for stories. Make the prompt fill the shape ("the quay
  on the left, the water on the right" for a wide frame).
- **Resolution:** `768sq` for fast drafts, `1K` default (web), `2K` for heroes and crops, `4K` can take minutes. A new
  resolution is a new generation, so the composition changes. Pick the final size before you fall in love with a draft.
- **References:** give each image a role and refer to it by position ("image 1 is the subject, image 2 is the style";
  "turn image 1 into the style of image 2"). For an exact brand colour, tie a hex code to one named object.
  `aspect_ratio: auto` follows image 1; the script defaults to 16:9 unless you pass `--edit`.
- **Edits:** write an instruction ("Remove the cat from the sofa"), naming the target precisely enough that only one
  thing matches. One change per run. There is no mask, so check unchanged regions yourself.
- **Layout boxes (optional):** after the prompt, add a JSON list of elements `{id, bbox, desc}` with
  `bbox = [top, left, bottom, right]` on a 0–1000 grid (y before x, relative per axis), and reference each one in the
  caption as `<person_1>`. Choose the aspect ratio before drawing the boxes. Very small boxes are often ignored. See
  https://docs.bfl.ai/flux_3/flux3_image_layout.
- **Grounding:** on for real places and official designs; off (`--no-grounding`) for invented brand scenes and for speed.
- **No seed, so compare more than one output** before you judge a prompt.

## Not satisfied? — the picker

```bash
# Run all three at once (Sunburst + Nano Banana 2.1 + FLUX 3), then send pick.html (with its folder) for a choice
python scripts/generate_image_variants.py --prompt "$(cat prompts/hero.txt)" --aspect 16:9 --size 2K --out variants/hero
# Keep the rejected Sunburst still as Version A and add only the two alternatives
python scripts/generate_image_variants.py --prompt "..." --keep storyboard/hero.png --models nb21,flux3 --out variants/hero
# Lock in the answer
python scripts/generate_image_variants.py --pick variants/hero B --output storyboard/hero.png
```

Rules: Sunburst first, always. Offer alternatives only after a rejection, or when the person asks to see options.
Never switch a whole workflow's default because one picker went to another model. A/B it first (see
[gpt-image.md](gpt-image.md)).
