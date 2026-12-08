# Stills prompting — the default brief (every image model)

Every still prompt starts here, whichever model runs it (GPT Image 2.6 Sunburst by default, FLUX 3 Image, Nano Banana 3).
One brief works on all three, so the picker stays a fair comparison. The brief is **natural by default**. When an ask is
short ("a blog image of our team in Stockholm"), fill the gaps with the defaults below. If you leave them unfilled,
each model picks its own defaults: golden hour, a centred subject smiling at a laptop, glossy skin and a postcard view.
That is the "AI look".

Sources (read 2026-10-21, OpenAI re-read for 2.6 on 2026-11-05, paraphrased): OpenAI [image prompting guide](https://developers.openai.com/api/docs/guides/image-prompting)
+ [image generation](https://developers.openai.com/api/docs/guides/image-generation) + [cookbook](https://developers.openai.com/cookbook/examples/multimodal/image-gen-models-prompting-guide);
BFL [prompting summary](https://docs.bfl.ai/guides/prompting_summary), [building](https://docs.bfl.ai/guides/prompting_unified_building),
[style](https://docs.bfl.ai/guides/prompting_unified_style), [technical](https://docs.bfl.ai/guides/prompting_unified_technical),
[editing](https://docs.bfl.ai/guides/prompting_editing_overview), [layout](https://docs.bfl.ai/guides/prompting_layout);
Google [Gemini image generation](https://ai.google.dev/gemini-api/docs/image-generation) +
[prompting blog post](https://developers.googleblog.com/en/how-to-prompt-gemini-2-5-flash-image-generation-for-the-best-results/).
Plus our own tests (a Stockholm blog header, 2026-10-21; a B2B brand film, 2026-09-04).

## 1. The skeleton

All three vendors say the same thing: describe the finished photo in sentences, not as a keyword list. Every sentence
should name something visible. 120–220 words is the sweet spot. Labelled blocks are fine on GPT Image and read as
prose on the other two.

| # | Block | What goes in it | Why (source) |
|---|---|---|---|
| 1 | **Use + medium** | One sentence: what kind of picture and what it is for. *"Unedited candid photo taken on a phone, used as the header of a B2B blog post."* | OpenAI: the stated use sets the level of polish. BFL: medium first. Google: say you want an image. |
| 2 | **Subject + action** | Who is doing what, where each person looks, what the hands hold, how the people relate. Put this BEFORE the setting. | BFL: an environment-first prompt pulls the shot wide. OpenAI: state gaze and object interaction. |
| 3 | **Setting** | Real place, time of day, season, weather. For a landmark, say which one and from where, and keep the view ordinary. | All three: be specific. Grounding (FLUX, Nano Banana 3) gets real places right. |
| 4 | **Light** | Source, direction, quality, colour temperature. | BFL + OpenAI: name the light, not a mood. |
| 5 | **Details** | 3–6 visible, specific imperfections and props (see §2). | OpenAI: ask for real texture by name. BFL: say what a camera would record. |
| 6 | **Camera** | Device or lens, height, distance, depth of field, grain or noise, framing. | All three: camera words steer look and framing; they are not exact physics. |
| 7 | **Keep-out** | One line, written positively (§3). | FLUX has no negative prompt. Google: describe what you want instead. |

Template (copy, then fill every bracket):

```text
[MEDIUM + USE: Unedited candid photo taken on a phone | 35mm film photograph | studio product photograph], used as [the header of a <brand> blog post | a LinkedIn post image | a storyboard still].

[SUBJECT + ACTION: who, doing what, mid-action; gaze toward <object>, not at the camera; hands on/holding <object>; relationship between people].

[SETTING: <place>, <city district>, <time of day>, <season>, <weather>. View: <one landmark>, partly cut by <window frame / reflection / foreground object>; an ordinary view, not a postcard.]

[LIGHT: <flat overcast daylight | soft window light from the left | mixed daylight and a warm desk lamp>].

[DETAILS: 3–6 of: clutter items, worn materials, creased or pilled clothes, loose hair, real skin texture, a half-finished coffee, cables, sticky notes; screens show <a blurred layout with nothing legible | the exact quoted text>].

[CAMERA: <phone camera, 26 mm equivalent | 35 mm lens at f/2.8>, <eye | chest> height, <distance>, horizon slightly tilted, imperfect framing that cuts <an edge object>, slight noise in the shadows, no retouching].

[KEEP-OUT, positive: true-to-life muted colours, ordinary moment, nobody facing the camera, unbranded clothes and cups, <house-style constraint>].
```

## 2. Natural by default — fill these unless the brief says otherwise

| Element | Default (Natural) | The AI tell it prevents |
|---|---|---|
| Light | available light: flat overcast or soft window daylight; indoors, mixed with one warm practical lamp | golden-hour / sunset glow nobody asked for |
| Camera | phone camera (26 mm equiv.) or 35 mm at eye or chest height; horizon a little tilted; framing cuts an object at the edge | perfectly centred, symmetrical "stock" frame |
| People | caught mid-sentence or mid-step; faces partly turned; gaze stated toward an object | smiling at nothing / at the laptop / at the camera |
| Skin and clothes | real skin texture, loose hair, creased linen, pilled knit, damp coat shoulders | glossy retouched skin, ironed perfection |
| Place | ONE landmark, seen from a plausible spot, partly hidden by a frame, reflection or foreground | every landmark lined up like a postcard |
| Surfaces | 3–6 named clutter items | showroom-clean desk |
| Screens and signs | "a blurred social post layout, nothing legible", or the exact text in quotes | invented gibberish text |
| Whiteboards, notes, slides | "too small to read" does NOT hold: Sunburst writes legible headings anyway (it wrote "Q1 2025", the wrong year) and FLUX writes gibberish. Either quote the 3–5 headings you want, with the right year, or keep the board out of focus behind the people | wrong dates, nonsense words |
| Colour | true-to-life, muted; slight noise | HDR saturation, teal-orange grade |
| House style (offices) | Scandinavian: white or black sit-stand desks on black frames, black mesh chairs, white walls, light-grey floor, one plant | brown or oak wood everywhere |

Other modes, only when asked:
- **Polished campaign:** keep the same subject rules but use a named camera ("shot on Sony A7IV, clean and sharp"), controlled
  soft light and a deliberate composition.
- **Product:** "studio product photograph", name the surface and the light setup ("soft window light" or a
  three-point softbox), the angle and the one detail in sharp focus. Prefer `--edit` on the brand-approved packshot.

## 3. Say it positively

FLUX has no negative prompt, and Google says to describe the scene you want. Write the replacement, put it early, and give
it context (BFL). A trailing "Avoid: …" line is fine on GPT Image, but never rely on it alone.

| Instead of… | write… |
|---|---|
| no people | empty, deserted, before opening hours |
| no text | clean, unmarked surfaces; the screen shows a blurred layout with nothing legible |
| not looking at the camera | eyes on the monitor / looking down at the phone |
| no golden hour | flat overcast daylight under a soft white-grey sky |
| not posed / not stock | caught mid-sentence; an ordinary moment; an unedited phone photo |
| no glossy skin | real skin texture, no retouching |
| no brown wood | white desks on black frames, light-grey floor |
| no logos | plain unbranded clothes, cups and laptops |
| no hat / no glasses | loose hair falling to the shoulders / clear, unobstructed eyes |

## 4. Words that make it worse

`masterpiece`, `stunning`, `beautiful`, `iconic`, `8k`, `ultra-detailed`, `hyperrealistic`, `octane`, `concept art`, and, for
natural looks, `cinematic lighting` and `dramatic colour grading`. Vague `professional photo` gives little direction; name the
camera or the moment instead. Use one realism cue, not a stack of them ("unedited phone photo" or "35mm film photograph").
(OpenAI, BFL and Google all agree on this.)

## 5. Per-model switches (same brief)

- **GPT Image 2.6 Sunburst (default):** labelled blocks are fine; this brief carries over from 2.5 unchanged. Use
  `--quality high` for heroes and first frames (same price as 2.5 at high). If a result falls short, try `--quality xhigh`
  before rewriting the prompt (OpenAI's own order). Leave `--complexity` at its default (high) for new stills — with a
  fully specified brief it changes little. For **edits**, one change per turn with `--complexity low` so nothing else
  moves, "change only X" plus the preserve list repeated every turn; to point at the spot, draw a circle on a transparent
  overlay and pass `--markup`. Text: quote it, say "exactly once", spell brand names letter by letter.
  `moderation_blocked` means change the input; never retry it unchanged. Details: [gpt-image.md](gpt-image.md).
- **FLUX 3 Image:** prose, subject first, keep-outs written as positives. It rewrites the prompt, so check
  `expanded_prompt` in the sidecar. Grounding stays on for real places; turn it off (`--no-grounding`) for invented
  brand scenes so web imagery doesn't leak in. Draft at `768sq`/`1K`, final at `2K`. Text: quote + position + type
  treatment, `\n` for line breaks, one layout box per text block. Details: [flux3-image.md](flux3-image.md).
- **Nano Banana 3:** a narrative paragraph opening "A photorealistic … photo of …" (or "Create an image of …"). Shape
  and size come from `--aspect` and `--size` (`1K` `2K` `4K` `8K`, uppercase K; 16:9 at `2K` is 2720×1530). Up to 14
  reference images (about 10 objects + 4 characters). It is the **first choice for "change only X"**: "Change only …
  Change nothing else." left every pixel outside the edit alone in our test, on its own stills and on Sunburst's; pass
  `--size 2K`, or the edit comes back at 1K. Habits from the 2026-12-08 test card: it adds a title or ornaments to a
  poster or menu unless told "No title, no other text, no decoration."; it paints real brand badges and garbled lettering
  on vehicles unless told "No brand logos or badges, no lettering on the vehicle."; an object that must run off the frame
  needs "touching the bottom and right edges of the frame"; people look a little polished, so give documentary cues
  (available light, unposed, mid-task). For a cut-out use `--background transparent` and check the edge on a dark
  backdrop (a faint pale fringe). Details: [nano-banana.md](nano-banana.md).

## 6. Before you show it — the AI-tell check

Look at the image (not the prompt) and count:
- [ ] golden or sunset light the brief didn't ask for
- [ ] someone smiling at nothing, or facing the camera; gaze not where the brief put it
- [ ] glossy skin, perfect hair; wrong hand shape or finger count
- [ ] centred, symmetrical composition; landmarks lined up like a postcard
- [ ] spotless surfaces, no clutter
- [ ] gibberish text on screens, signs or labels
- [ ] impossible geography (e.g. City Hall and the Riddarholmen spire both filling one window)
- [ ] house style broken (brown wood, logos)

0–1 ticks: show it. 2 or more: fix the brief first (the defaults above); re-rolling the same prompt rarely fixes these. Still
wrong after a fixed brief? That is a model mismatch: offer the picker (`generate_image_variants.py`, see
[flux3-image.md](flux3-image.md#not-satisfied--the-picker)).

## 7. Worked example — B2B blog header, Stockholm (2026-10-21)

- **Round 1 (rejected, "less natural"):** golden-hour office, City Hall and the Riddarholmen spire both in frame, a woman
  smiling at her laptop. Sunburst and FLUX both delivered a stock-photo postcard. Five tells.
- **Round 2 (natural):** the same request rewritten with §2:

```text
Unedited candid photo taken on a phone by a colleague, in a real Stockholm office on an ordinary grey October afternoon. It will be the header image of a B2B software company's blog post. Natural and unposed; nothing is staged for the camera.
Two colleagues in their thirties in the middle of a conversation at a desk, seen from slightly behind and to the side. One sits and points at a social post draft on a large monitor; the other leans on the desk holding a coffee. Both look at the screen, faces partly turned away, one of them mid-sentence.
An open-plan office on the fourth floor of an older building in Södermalm. Through the window behind them, slightly out of focus and partly cut by the window frame and a faint reflection, the copper roofs of Gamla Stan and the dark Riddarholmen church spire across grey water — an ordinary view, not a postcard. Flat overcast daylight, the sky a soft white-grey.
White desks on black frames, black mesh chairs, white walls, light-grey floor; a laptop charger, a notebook with scribbles, a water bottle, a jacket over a chair, two sticky notes on the monitor bezel, a slightly messy cable. The monitor shows a blurred social post layout, nothing legible.
Phone camera, 26 mm equivalent, eye level, horizon a little tilted, framing that cuts off the edge of a chair, mixed light (cool window daylight, a warmer desk lamp), real skin texture, a little noise in the shadows, no retouching.
```

Result: Sunburst read as a real phone photo first time (2K high, 31 s, about $0.04). FLUX was cleaner but still a little
posed. That is the expected pattern: FLUX goes polished unless the brief pushes hard toward "ordinary".

**A/B on a new subject (same day):** the one-line ask *"A blog image for <brand> about a marketing team planning next
quarter's campaigns, in Stockholm."* vs the same idea written with this brief (Kungsholmen meeting room, grey November
morning, doorway POV, cinnamon bun, coffee ring). AI-tell count from §6:

| | Short ask | Default brief |
|---|---|---|
| Sunburst | 6 (sun glow, smiling at nothing, postcard view, branded sign + mugs, garbled slide text, wood table) | 1 (legible whiteboard with the wrong year) |
| FLUX 3 | 5 (posed, centred, wood table, gibberish posters, logo card) | 2 (gibberish sticky notes, Apple logos on laptops) |

Both models write their own brand signage into the picture when the brand name appears in a short ask. Keep the brand in
the USE sentence ("used as the header of a <brand> blog post"), never in the scene.

## 8. Example gallery — briefs that worked first time (brand-neutral)

All four: GPT Image 2.5 Sunburst (the default then), `--quality high`, one run each, no re-rolls (2026-10-21, about 31–34 s and $0.04–0.05 each).
The full briefs sit next to the thumbnails in [examples/stills/](examples/stills/). Copy the closest one and change the nouns.

| Use | Settings | Thumbnail | Brief | What makes it work |
|---|---|---|---|---|
| LinkedIn post photo (behind the scenes) | 4:5 → `--size 1088x1360` | [01_linkedin_post.jpg](examples/stills/01_linkedin_post.jpg) | [01_linkedin_post.txt](examples/stills/01_linkedin_post.txt) | an awkward real pose (kneeling on the chair), the helper shown only as a hand at the frame edge, shot from above |
| Product hero (product page) | 1:1, 1K | [02_product_shot.jpg](examples/stills/02_product_shot.jpg) | [02_product_shot.txt](examples/stills/02_product_shot.txt) | the **Product** mode: named surface, diffused window light from one side, one focus point, small flaws (fingerprint, concrete pores) |
| Trade fair recap (exact text) | 3:2, 1K | [03_trade_fair.jpg](examples/stills/03_trade_fair.jpg) | [03_trade_fair.txt](examples/stills/03_trade_fair.txt) | the banner text quoted with "exactly once" and a type spec, "no other text on the stand", a passer-by cutting the frame, motion blur behind |
| Blog header (remote work, winter) | 16:9, 2K | [04_home_office_call.jpg](examples/stills/04_home_office_call.jpg) | [04_home_office_call.txt](examples/stills/04_home_office_call.txt) | a specific hour and season (3 pm in December, snow, a paper star lamp), a doorway point of view, a blurred call grid on the screen |

Every image passed the §6 check with 0–1 tells. In the trade-fair shot the hall added its own "Hall B" sign, which is fine
because it's plausible and not on the stand. In the home office, a readable book title appeared on the shelf; if that
matters, ask for "book spines out of focus".
