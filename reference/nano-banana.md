# Nano Banana 3 -- Complete Image Prompting Guide

> **2026-12-08 — Nano Banana 3 (`gemini-nano-banana-3`, GA) is now the default Gemini image model** (`--model nb3`, or `3`).
> New over 2.1: **8K**, **real transparent PNGs**, **layer decomposition**, **hard-mask edits**, **direct upscaling**, 14 aspect
> ratios, 65,536 output tokens. Same price as 2.1: $0.034 / 1K · $0.050 / 2K · $0.113 / 4K · $0.340 / 8K, plus thinking tokens
> (about +$0.002 to $0.01 at the default `medium`). Verified live 2026-12-08: 1K ~9-14 s (16:9 = 1344x756), 2K ~18-26 s (16:9 = 2720x1530).
> `scripts/generate_image_gemini.py` now talks REST to the **Interactions API** (stdlib only: no `google-genai`, no Pillow), so
> `--size` works on every machine. Gemini image models have NO free tier: a key whose project lacks billing gets
> `429 ... limit: 0` — enable billing, or use GPT Image.

> **Still the ALTERNATIVE.** Default still model is GPT Image 2.6 Sunburst — see `gpt-image.md` and `scripts/generate_image_gpt.py`.
> **Exception, measured 2026-12-08: a "change only X" edit goes to Nano Banana 3 first** (it leaves the rest of the picture
> pixel-stable; GPT Image redraws the frame). Full head-to-head in the next section and in `learnings.md`.

> **Model aliases** (`--model`): `nb3` → `gemini-nano-banana-3` (default) · `nb21` → `gemini-nano-banana-2.1` (default from 2026-10-06
> to 2026-12-07) · `nb2` → `gemini-3.1-flash-image` (Nano Banana 2, **deprecated**; the only one with a `512` size) ·
> `pro` → `gemini-3-pro-image` (Nano Banana Pro: dense or professional typography, 4x the price) · `lite` → `gemini-3.1-flash-lite-image`
> (1K drafts). All five verified on the REST path 2026-12-08. `gemini-2.5-flash-image` shuts down 2027-03-15. Run
> `python scripts/list_models.py --filter image` when in doubt.

Source: Google Cloud Blog "The ultimate Nano Banana prompting guide" + Google DeepMind prompt guide

## Nano Banana 3: when to use it and what we measured (2026-12-08)

Head-to-head against GPT Image 2.6 Sunburst: 11 prompts, six jobs, two runs each, 44 images, 16:9 at 2K
(example images and every score: [examples/nb3-vs-sunburst-2026-12-08/](examples/nb3-vs-sunburst-2026-12-08/README.md);
summary in `learnings.md`).

| Job | Use | What we saw |
|---|---|---|
| Photo with people | **GPT Sunburst** | GPT looks candid (5/5 real); NB3 follows the brief more literally and broke no hands, but group shots look like stock (3/5). |
| Cut-out on transparent | **Nano Banana 3** | Both give true alpha. NB3: 19 s and $0.055 against 35 s and $0.107, crisper fur. NB3 leaves a faint pale fringe that shows only on dark backgrounds; GPT's hard edges are cleaner there. |
| Exact words | Either | 0 wrong characters in all 8 images (ö and en dash included). GPT for chalk / hand lettering; NB3 for clean minimal type. |
| Edit one object | **Nano Banana 3** | NB3: nothing outside the edit moved (PSNR 50 dB); on a GPT-made still 0.2% (PSNR 44 dB). GPT: 24-31% of outside pixels changed (PSNR 28 dB), and 27-41% at `--complexity low`. |
| Brand look from a reference | GPT Sunburst, narrowly | NB3 matches an understated look better, but put a real car-brand badge on a van and garbled small lettering. |
| Layered hero (background + transparent layer) | Either, same model for both steps | Both keep copy space and cut cleanly. NB3 looks more like a photo; one of two layers was not anchored to the frame edge. |

Prompt habits that came out of it (add these lines for Nano Banana 3):

- Text boards and posters: **"No title, no other text, no decoration."** It added a `CAFÉ MENU` heading to a board that asked for exactly six lines.
- Vehicles, devices, packaging: **"No brand logos or badges, no lettering on the vehicle."**
- Overlay layers: **"touching the bottom and right edges of the frame"** (name the edges). "Anchored to the corner" was not enough once.
- People: add the documentary cues from `stills-prompting.md` (candid, available light, unposed). Left alone it casts and lights like a stock shoot.
- A cut-out that will sit on a **dark** background: look at the edge on dark before shipping, or make that one with GPT.

### Flags (all Nano Banana 3 unless noted)

| Want | Flag | Notes |
|---|---|---|
| Size | `--size 1K\|2K\|4K\|8K` | Uppercase K. 1K is the default. 16:9 = 1344x756 / 2720x1530 / 5440x3060 / 10880x6120. 8K is NB3 only; `512` is Nano Banana 2 only. |
| Shape | `--aspect` | 1:1, 1:4, 1:8, 2:3, 3:2, 3:4, 4:1, 4:3, 4:5, 5:4, 8:1, 9:16, 16:9, 21:9. Default 16:9; an `--edit` keeps its source's shape. |
| References | `--ref` (repeatable) | Up to 14 images in total (about 10 objects + 4 characters). |
| Edit | `--edit src.png --size 2K` | Comes back at 1K unless `--size` is given. Say "change only X, keep everything else exactly the same". |
| Hard mask | `--edit src.png --mask mask.png` | Mask = PNG, same pixel size, **white = may change**. Base at least 512x512. Returns the base's size. Measured once: 1.6% of pixels outside the mask changed by more than 8/255. |
| Transparent PNG | `--background transparent` | Real RGBA; the `SAVED` line says `alpha`. Needs a `.png` output. Without the flag a "transparent background" prompt can come back with a painted checkerboard. |
| Cut a subject out | `--edit photo.png --background transparent` | "Extract only the dog onto a transparent background, keep its position." |
| Layers for parallax | `--edit hero.png --layers --thinking high` | Prompt-driven: name each group. Writes `<name>_layer0.png` (inpainted background), `_layer1.png` … Layers come back at the API's size for that shape, so stack them on the returned layer0, not on the original. `.png` only; do not add `--background transparent`. |
| Upscale | `--upscale img.png --size 2K\|4K\|8K` | Image only: no prompt, no aspect (a prompt is a 400). Default 2K. Measured 1344x756 → 2688x1512 in 14 s for $0.050. 8K needs a 2K-class input. |
| Refine by talking | `--previous <interaction id>` | Every run prints its id. Keeps the previous shape. |
| Thinking | `--thinking minimal\|medium\|high` | Always on; default medium; billed at $7.50 / 1M. Measured: 300-1,150 tokens at medium, 3,256 for a layer split at high. |
| Older model | `--model nb21\|nb2\|pro\|lite` | The NB3-only flags are refused locally on these. |

**One request, one bill.** The script re-sends a request only when the API clearly turned it away (HTTP 429 / 503, or no
connection). Once accepted it polls the same interaction; a 5xx, a dropped connection, a timeout or an answer without an
image stops with the reason and the interaction id instead of paying for a second image. Raise `--timeout` for 4K / 8K /
`--thinking high` (default 300 s; 900 s for 4K / 8K).

**Measured cost per image (2026-12-08, tokens the API reported):** 1K $0.036-0.040 · 2K $0.054-0.067 · 2 layers at 1K with
`--thinking high` $0.093 · upscale to 2K $0.050. Nano Banana Pro at 1K: $0.136. Lite at 1K: $0.034.

## Google's current guidance (read 2026-12-08, paraphrased) — start from [stills-prompting.md](stills-prompting.md)

Sources: [Gemini image generation docs](https://aistudio.google.com/docs/image-generation) (the old `ai.google.dev/gemini-api/docs/*`
pages redirect there) ·
[prompting blog post (2.5 era)](https://developers.googleblog.com/en/how-to-prompt-gemini-2-5-flash-image-generation-for-the-best-results/) ·
[Gemini image best practices](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/capabilities/gemini-image-generation-best-practices)

- **Describe the scene, don't list keywords:** a narrative paragraph beats disconnected words. Be specific about materials
  and parts, and say what the image is for ("a header photo for a B2B blog post").
- **Photoreal shape** (Google's template, paraphrased): *A photorealistic [shot type] of [subject], [action / expression],
  in [environment]. Lit by [lighting], giving a [mood] feel. Captured with [camera / lens], showing [textures / details].
  [Aspect ratio] format.* Fill the slots with the natural defaults, not with "golden hour" and "85mm bokeh".
- **Realism steer from Google's own gallery:** say it is a captured photo, not a miniature or a render.
- **Negatives:** there is no negative-prompt field. Describe the positive version ("an empty, deserted street").
- **Text:** quote it, describe the font in words, and add "no other text". Nano Banana 3 got every character right in our
  test; Nano Banana Pro remains Google's pick for dense or professional typography.
- **Edits:** "Using the provided image, change only [element] to [new]. Keep everything else exactly the same, preserving
  the original style, lighting and composition." To combine images: "take [element] from image 1 and place it on
  [element] from image 2", with lighting and shadows adjusted to match. For a region that must not spill, use a hard mask.
- **References:** Nano Banana 3 takes up to 14 images (10 objects + 4 characters). Pro takes 6 objects, 5 characters and
  3 style refs. 14 images is the hard cap.
- **Sizes:** 1K default, 2K, 4K, 8K (NB3), always with an uppercase K ("1k" is rejected). 512 exists only on Nano Banana 2.
  Lite is 1K only.
- **Output format:** the API returns JPEG unless PNG is requested. The script asks for PNG whenever `--output` ends in `.png`
  (and always for transparent and layered output).
- **Nano Banana 3 specifics:** Google says to use it for new projects. Thinking is always on (default `medium`) and is billed.
  Google Search + Image Search grounding exists (not wired into the script). Multi-turn (`--previous`) is Google's
  recommended way to iterate. After many edits features drift: start a fresh turn with the full character description.
  Every output carries SynthID. Batch is supported at half price (not wired).

## Models

| Model | API ID | `--model` | Sizes | Price per image (verified 2026-12-08) | Use it for |
|-------|--------|-----------|-------|----------------------------------------|------------|
| **Nano Banana 3** (default) | `gemini-nano-banana-3` | `nb3` | 1K, 2K, 4K, 8K | $0.034 · $0.050 · $0.113 · $0.340 (+ thinking) | Edits, cut-outs, layers, upscales, general stills |
| Nano Banana 2.1 | `gemini-nano-banana-2.1` | `nb21` | 1K, 2K, 4K | $0.034 · $0.050 · $0.113 (+ thinking) | Only to match stills made before 2026-12-08 |
| Nano Banana Pro | `gemini-3-pro-image` | `pro` | 1K, 2K, 4K | $0.134 (1K / 2K) · $0.24 (4K) | Dense, professional typography |
| Nano Banana 2 Lite | `gemini-3.1-flash-lite-image` | `lite` | 1K | $0.034 | Cheap drafts |
| Nano Banana 2 (deprecated) | `gemini-3.1-flash-image` | `nb2` | 512, 1K, 2K, 4K | $0.045 · $0.067 · $0.101 · $0.151 | Nothing new |

Token prices: Nano Banana 3 and 2.1 input $1.50 / 1M, text + thinking output $7.50 / 1M, image output $30 / 1M (1,120 tokens at 1K,
1,680 at 2K, 3,780 at 4K, 11,340 at 8K). Batch is half price. (An earlier version of this file listed 2.1 at $0.076 for 4K; Google's
model page says $0.113.)

### Tech Specs

| Spec | Nano Banana 3 | Nano Banana 2.1 | Nano Banana Pro |
|------|---------------|-----------------|-----------------|
| Input tokens | 131,072 max | 131,072 max | 65,536 max |
| Output tokens | 65,536 max | 32,768 max | 32,768 max |
| Resolutions | 1K, 2K, 4K, 8K | 1K, 2K, 4K | 1K, 2K, 4K |
| 16:9 pixels at 1K (measured) | 1344x756 | 1376x768 | 1376x768 |
| Aspect ratios | 1:1, 1:4, 1:8, 2:3, 3:2, 3:4, 4:1, 4:3, 4:5, 5:4, 8:1, 9:16, 16:9, 21:9 | same family | 1:1, 2:3, 3:2, 3:4, 4:3, 4:5, 5:4, 9:16, 16:9, 21:9 |
| Input images | Up to 14 (10 objects + 4 characters) | Up to 14 | 6 objects, 5 characters, 3 style |
| Transparent PNG, layers, hard mask, upscale | Yes | No | No |
| Thinking | Always on: minimal / medium / high | Always on | Not selectable |
| Trust & safety | SynthID watermark | SynthID watermark | C2PA + SynthID watermark |

### API Parameters (Interactions API, what the script sends)

```http
POST https://generativelanguage.googleapis.com/v1beta/interactions
x-goog-api-key: $GEMINI_API_KEY
Api-Revision: 2026-05-20
Content-Type: application/json
```
```json
{
  "model": "gemini-nano-banana-3",
  "input": [
    {"type": "image", "mime_type": "image/png", "data": "<base64>"},
    {"type": "text", "text": "Change only the mug to terracotta. Keep everything else exactly the same."}
  ],
  "response_format": {"type": "image", "mime_type": "image/png", "aspect_ratio": "16:9",
                      "image_size": "2K", "background": "transparent"},
  "generation_config": {"thinking_level": "medium"}
}
```
The answer is synchronous: `status: "completed"`, images as base64 in `steps[]` of type `model_output` → `content[]` of type `image`
(a `thought` step can carry draft images: skip it). `usage` reports image and thinking tokens. Hard mask: mark the two inputs with
`"annotations": [{"type": "image_metadata", "reference_type": "base_image" | "mask"}]`. Upscale: image-only input plus
`"generation_config": {"image_config": {"task": "upscale"}}`. Refine: `"previous_interaction_id": "<id>"`.

---

## The Five Prompting Frameworks

Nano Banana uses deep reasoning to understand your prompt before generating. Start with a strong verb that tells the model the primary operation.

### Framework 1: Image Generation

**Text-to-image (no references)**

Formula: `[Subject] + [Action] + [Location/Context] + [Composition/Camera] + [Style]`

Write like briefing a human artist. Full narrative sentences, not keyword lists.

```
[Subject] A striking fashion model wearing a tailored brown dress, sleek boots,
and holding a structured handbag.
[Action] Posing with a confident, statuesque stance, slightly turned.
[Location] A seamless, deep cherry red studio backdrop.
[Composition] Medium-full shot, center-framed.
[Style] Fashion magazine style editorial, shot on medium-format analog film,
pronounced grain, high saturation, cinematic lighting effect.
```

**Multimodal generation (with references)**

Formula: `[Reference images] + [Relationship instruction] + [New scenario]`

```
[References] Using the attached napkin sketch as the structure and the attached
fabric sample as the texture,
[Relationship] transform this into a high-fidelity 3D armchair render.
[New Scenario] Place it in a sun-drenched, minimalist living room.
```

Use this for:
- Character consistency (pass character ref + scene description)
- Product placement (pass product photo + new environment)
- Style merging (pass style reference + content description)
- Set continuity (pass location ref + new camera angle)

### Framework 2: Image Editing

**Conversational editing (without new references)**

Semantic masking (inpainting): Define a "mask" through text. Be explicit about what stays the same.

Template: "Using this image, remove the [specific element]. Keep everything else exactly the same, preserving the original style, lighting, and composition."

For replacement: "Remove the person and replace with a potted plant."

**Composition and style transfer (with new references)**

Adding elements: Upload base image + object image, tell model to combine them.
```
Place the product from the second image onto the table in the first image.
Match the lighting and perspective of the original scene.
```

Style transfer: Upload photo, ask to recreate in different style.
```
Recreate this exact city street scene in the style of a Van Gogh oil painting.
Keep the composition and perspective identical.
```

### Framework 3: Real-Time Web Search

Nano Banana can search the web for current data before generating.

Formula: `[Source/Search request] + [Analytical task] + [Visual translation]`

```
[Search] Search for current weather and date in San Francisco.
[Analyze] Use this data to modify the scene — if raining, make it grey and rainy.
[Visualize] Render this as a miniature city-in-a-cup concept embedded within
a realistic smartphone UI.
```

Use for: localized marketing, current events visualization, educational tools, travel apps.

### Framework 4: Text Rendering & Localization

Rules for sharp, legible text:

1. **Use quotes**: Enclose desired words in quotes — `"Happy Birthday"` or `"URBAN EXPLORER"`
2. **Choose a font**: Describe typography — `"bold, white, sans-serif font"` or `"Century Gothic 12px"`
3. **Specify material**: `"3D block letters with metallic gold texture, soft shadow"`
4. **Translate**: Write prompt in one language, specify target language for output
5. **Text-first hack**: First ask Gemini to generate the text concepts in conversation, THEN ask for image with that text

```
A high-end glossy beauty shot of a sleek face moisturizer jar on warm studio background.
Soft radiant lighting. Render three lines of text with exact styling:
Top line: 'GLOW' in flowing Brush Script font.
Middle: '10% OFF' in heavy Impact font.
Bottom: 'Your First Order' in thin Century Gothic font.
Then translate the text into Korean and Arabic.
```

```
A typographic poster with a solid black background, bold letters spell "New York",
filling the center of the frame. The text acts as a cut-out window.
A photograph of New York skyline is visible ONLY inside the letterforms.
```

### Framework 5: Prompting Like a Creative Director

Stop typing keywords. Start directing the scene.

**1. Design your lighting**

| Technique | Prompt Language |
|-----------|----------------|
| Studio product | "Three-point softbox setup" |
| Dramatic/moody | "Chiaroscuro lighting with harsh, high contrast" |
| Warm/romantic | "Golden hour backlighting creating long shadows" |
| Soft/flattering | "Soft natural light from a north-facing window" |
| Atmospheric | "Tyndall effect — visible light beams through particles" |
| Edge definition | "Rim light from behind, silhouetting the subject" |
| Volumetric | "God rays through dusty atmosphere" |

**2. Choose your camera, lens, and focus**

| Hardware | Effect |
|----------|--------|
| `GoPro` | Immersive, distorted, action feel |
| `Fujifilm` | Authentic color science |
| `cheap disposable camera` | Raw, nostalgic flash aesthetic |
| `medium-format analog film` | Pronounced grain, rich tonality |
| `f/1.8 lens` | Extreme shallow depth of field |
| `wide-angle 10mm` | Vast scale, distortion |
| `macro lens` | Intricate details |

**3. Define color grading and film stock**

| Mood | Prompt Language |
|------|----------------|
| Nostalgic/gritty | "As if on 1980s color film, slightly grainy" |
| Modern moody | "Cinematic color grading with muted teal tones" |
| Warm vintage | "Warm sepia with faded edges, Polaroid aesthetic" |
| Cool cinematic | "Teal-and-orange color grade, blockbuster feel" |
| Vibrant anime | "Vibrant anime palette, high saturation" |

**4. Emphasize materiality and texture**

Don't say generic — say specific:

| Bad | Good |
|-----|------|
| "suit jacket" | "navy blue tweed suit jacket" |
| "armor" | "ornate elven plate armor, etched with silver leaf patterns" |
| "mug" | "minimalist ceramic coffee mug, matte white glaze" |
| "dress" | "flowing emerald silk dress with subtle sheen" |
| "leather" | "worn saddle leather with visible grain and patina" |

---

## Golden Rules

1. **Use natural language, full sentences** — write like briefing a human artist, not keyword soup
2. **Be specific** — concrete details on subject, lighting, composition
3. **Use positive framing** — "empty street" not "no cars"
4. **Control the camera** — "low angle", "f/1.8", "macro lens"
5. **Iterate conversationally** — edit and refine, don't re-roll from scratch
6. **Emphasize materiality** — specific fabrics, surfaces, textures
7. **Start with a strong verb** — tells the model the primary operation

---

## Camera & Shot Types

### Basic Shots
- Close-up, Medium shot, Full shot, Long shot
- Bird's eye view / top-down
- Low-angle view, Eye-level, High-angle
- Full body portrait, Profile portrait

### Creative Shots
- Drone view / top-down drone perspective
- POV (point of view)
- Macro lens, Fisheye lens
- Tilt-shift (miniature style)
- Extreme close-up, Worm's-eye view
- Wide-angle / fisheye (10mm-14mm)
- Dramatic ultra-wide low-angle

---

## Composition

| Technique | Prompt Language |
|-----------|----------------|
| Rule of thirds | `rule of thirds composition` |
| Centered symmetrical | `centered, symmetrical framing` |
| Leading lines | `leading lines draw eye to subject` |
| Framing | `framed through doorway/window` |
| Negative space | `generous negative space around subject` |
| Depth of field | `shallow depth of field, f/1.8, blurred background` |
| Deep focus | `deep focus, f/11, everything sharp` |
| Split composition | `multi-angle product shots` |

---

## Style Keywords

### Artistic Styles
Flat illustration, Impressionist oil painting, Watercolor, Charcoal sketch, Ukiyo-e, Ink wash, Impasto, Manga illustration, Vector art, Pixel art, Voxel art, Post-Impressionism, Doodle/line art, Hand-drawn

### 3D/Digital
3D render, C4D render, Octane render, Claymation style, 3D embossed glossy contour

### Photography & Film
B&W photography, Cinematic, Polaroid, Documentary photography, Photorealistic, Ultra-realistic, Editorial photography, Film grain texture

### Genre Styles
Ghibli style, Cyberpunk, Vaporwave, Norse mythology, Rococo art, Fashion magazine, Retro-futuristic, 1999 hacker aesthetic, Modern minimalist

---

## Quality Keywords

`masterpiece, high quality, incredible details, 8K, ultra-high detail, sharp focus, fine film grain, pixel-perfect, hyper-realistic, professional, award-winning`

---

## Color & Mood

`muted warm tones, pastel palette, teal-tinted fog, vibrant anime palette, cinematic teal-and-orange grade, neon cyan glow, moody ethereal atmosphere, high saturation, cold overcast, dramatic teal and magenta`

---

## Character Consistency

### Identity Locking
Explicitly instruct: **"Keep the person's facial features exactly the same."**

### Reference Image Method (recommended for films)
1. Generate 1:1 reference portrait with neutral background
2. Pass this portrait as first content item in every scene prompt
3. Include identical Character Lock Block text description every time
4. Prepend: "Use the attached reference image. Keep facial features, hair, and build exactly the same."

### Set/Location Consistency
Same technique as characters — generate a location reference image and pass it into every scene at that location:
1. Generate 16:9 wide shot of the full set with clear lighting
2. Generate 16:9 close-up of key surfaces (workbench, desk)
3. Pass these as refs alongside character refs (up to 14 total)
4. Include identical Set Lock Block text description every time

### Multi-Image Storyboarding
- Generate sequential art in a single session
- Maintain character identity/attire across frames
- Vary angles, distances, expressions
- Pass ref images for consistency across sessions

---

## Character Sheet Generation — the canonical prompt

**Who this is for:** anyone building a film or commercial who needs the same character across many scenes. Nano Banana 2 handles this better than third-party "character ID" services **when given the right prompt** — no Soul ID, no proprietary tools required.

**Protocol:**

1. Start with ONE usable reference image of the character (a Seedream generation, a real photo, a Nano Banana t2i you liked).
2. Feed it to Nano Banana 2 via `--ref <ref>` with the canonical sheet prompt below.
3. Output is a single 2K image containing all 7 canonical panels in a 2-row grid.
4. Save as `refs/character_sheets/<name>.png`.
5. For every subsequent scene, attach the sheet as `--ref` alongside the location sheet. Include the character lock block in the text prompt. Every scene now has locked casting.

### Canonical character-sheet prompt (Nano Banana 2)

```
Using the attached reference image as the single source of truth for facial
features, hair, skin tone, and body proportions — generate a professional
character reference sheet for consistent use across a film production.

LAYOUT (strict):
Two horizontal rows against a clean neutral plain background (light grey #E8E8EA).
TOP ROW — four full-body views of the same person in identical wardrobe, identical
pose variations, even spacing:
  Panel 1: front, facing camera, arms relaxed at sides
  Panel 2: left profile, 90° side view
  Panel 3: right profile, 90° side view
  Panel 4: back, facing away
BOTTOM ROW — three head-and-shoulders portraits, neutral expression:
  Panel 5: front, eyes to camera
  Panel 6: left profile head
  Panel 7: right profile head

IDENTITY LOCK: Every panel shows the exact same person from the reference —
identical face shape, identical eye shape and colour, identical nose, identical
mouth, identical hairline and hair colour and hair style, identical skin tone
and freckles and moles, identical body proportions. DO NOT invent new features.
DO NOT stylise. Any drift = failure.

WARDROBE LOCK: Identical outfit across all 7 panels, matching the reference
image exactly. Same garments, same colour, same fit.

LIGHTING: Identical across every panel — soft three-point studio lighting at
5500K. No hard shadows. No coloured gels. Even exposure on face and body.

EXPRESSION: Neutral across all panels — mouth closed, no smile, no frown.
Eyes open. Calm, resting face. No head tilt.

TECHNICAL: Ultra-realistic, print-ready reference sheet. Shot on a Hasselblad
H6D 100C equivalent, sharp focus, clean skin texture with natural pores, no
beauty retouching, no glamour, no makeup that wasn't on the reference. Match
the film stock and colour grade of the reference image.

Do not write text on the image. No subtitles, captions, labels, or numbering.
```

**CLI usage:**

```bash
python scripts/generate_image_gemini.py \
    --prompt "<paste the sheet prompt above>" \
    --ref ~/Desktop/project/refs/char_source.png \
    --aspect 16:9 \
    --output ~/Desktop/project/refs/character_sheets/sofia.png
```

**When to rerun:** if the output drifts on any panel (wrong nose, missing freckles, wardrobe swap), regenerate with the same ref. Nano Banana 2 is stochastic — expect 1-3 attempts to get a sheet where all 7 panels lock.

**Multi-character sheet:** when two or more characters appear together in the film, you can generate a second "pair sheet" — same 7-panel layout but with both characters in each panel, confirming their relative height, proportions, and how they read side-by-side.

---

## Location Sheet Generation — the canonical prompt

**Protocol:**
1. Start with ONE usable reference image of the location.
2. Feed to Nano Banana 2 via `--ref` with the canonical location-sheet prompt.
3. Output is a single 2K image with 4 coverage angles + 3 detail close-ups.
4. Save as `refs/location_sheets/<location>.png`.
5. Attach to every scene prompt in that location.

### Canonical location-sheet prompt (Nano Banana 2)

```
Using the attached reference image as the single source of truth for the
location's architecture, materials, lighting, and colour palette — generate
a professional location reference sheet for consistent use across a film
production.

LAYOUT (strict):
Two horizontal rows against black separators between panels.
TOP ROW — four coverage angles of the same location, same time of day, same
weather, same lighting direction:
  Panel 1: straight-on frontal wide shot, centre of the space
  Panel 2: left-angled wide shot, 30° from frontal
  Panel 3: right-angled wide shot, 30° from frontal
  Panel 4: reverse wide, looking back the other way from the far side
BOTTOM ROW — three detailed close-ups of key environmental elements visible
in the reference:
  Panel 5: [key material or texture — e.g. stone counter, tile, floorboards]
  Panel 6: [key lighting source — e.g. window, lamp, skylight]
  Panel 7: [key prop or fixture — e.g. tap, shelf, chair]

LOCATION LOCK: Every panel shows the exact same location — same architecture,
same walls, same flooring, same ceiling, same fixtures, same props. DO NOT
invent new rooms. DO NOT move windows or doors.

ATMOSPHERE LOCK: Identical across every panel — same time of day, same
weather, same light direction, same shadow length, same colour temperature,
same mood.

LIGHTING: Match the reference exactly. If the reference has cool north-window
light at 5500K, every panel shows the same. No added fill, no studio lights.

PEOPLE: None. No person in any panel. Location only.

TECHNICAL: Ultra-realistic, print-ready location reference sheet. Preserve the
film stock and colour grade of the reference image.

Do not write text on the image. No subtitles, captions, labels, or panel numbers.
```

Replace the bracketed placeholders in Panels 5-7 with the specific props/materials/light sources visible in your reference.

---

## Workflow: Nano Banana sheets → Seedream/Seedance downstream

For projects that need AI-generated video of faces via Seedance:

1. **Nano Banana 2** produces the character sheet (7 panels, highest fidelity).
2. **Seedream 5.0 text-only** — re-prompt the character in-scene using the Nano Banana sheet as conceptual reference (NOT as `image` ref — that pushes Seedream outputs past Seedance's filter threshold). Describe the character verbally, matching the sheet's visual details.
3. **Seedance 2.0** consumes the Seedream scene still as the first-frame reference.

The Nano Banana character sheet never enters the video-gen pipeline directly — it's the human-readable anchor that keeps prompt-writing consistent across scenes. Think of it as the "bible" for the film's casting.

Skip the Seedream step (Nano Banana → Seedance direct) only if you're NOT using Seedance — Seedance's filter will reject Nano Banana photoreal faces. LTX 2.3 and Veo 3.1 accept them directly.

---

## Editing Strategies (Conversational)

1. **Change character** — swap subjects, keep style/setting
2. **Adjust composition** — new angle with perspective-specific details
3. **Alter action** — modify what characters do
4. **Swap setting** — transform environment
5. **Rethink style** — switch between photo/illustration/cartoon
6. **Maintain consistency** — upload refs and assign distinct names
7. **Add elements** — upload base + object, combine them
8. **Transfer style** — recreate content in different artistic style
