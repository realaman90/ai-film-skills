# Nano Banana 3 vs GPT Image 2.6 Sunburst: examples and scores (2026-12-08)

The test card behind the model preferences in [nano-banana.md](../../nano-banana.md): 11 prompts across six jobs, run
twice on each model, 44 images, $2.72 in all. This page shows one run per prompt (run 1 unless noted) with that image's
scores, then every score.

- **Scores are 1–5:** *follows* the prompt, looks *real*, *faults* in hands, edges and text (5 = none found). Seconds are
  wall-clock for the call; $ is what the script reported from the tokens used.
- **One reviewer (Claude), two runs per prompt.** Treat a one-point gap as a lean, not a result. The edit and cut-out
  findings are measured from the pixels, not judged.
- **The images here are downsized JPEGs.** Originals: Nano Banana 3 at `2K` is 2720×1530 for 16:9, Sunburst is 2048×1152.

## Result by job

| # | Job | Verdict | NB3 /15 | GPT /15 | NB3 s | GPT s | NB3 $ | GPT $ |
|---|---|---|---|---|---|---|---|---|
| 1 | Photo with people | GPT won | 13.0 | 14.0 | 24 | 33 | 0.059 | 0.043 |
| 2 | Cut-out on a transparent background | Tie | 14.0 | 14.0 | 19 | 35 | 0.055 | 0.107 |
| 3 | Exact words | Tie on accuracy | 13.8 | 14.2 | 21 | 30 | 0.061 | 0.072 |
| 4 | Edit one object | NB3 won | 14.5 | 11.5 | 32 | 29 | 0.060 | 0.055 |
| 5 | Brand look from a reference | GPT, narrowly | 13.0 | 14.0 | 25 | 32 | 0.064 | 0.047 |
| 6 | Layered website hero | Tie | 14.0 | 14.0 | 32 | 28 | 0.063 | 0.049 |

Means over 22 images each — follows the prompt: NB3 4.7, GPT 4.5 · looks real: NB3 4.5, GPT 4.7 · faults: NB3 4.5, GPT 4.4 · seconds: NB3 26, GPT 31.

## Suggested model for each job

| Job | Use | Why |
|---|---|---|
| Photo with people | GPT Image 2.6 Sunburst | Use NB3 when the brief must be followed to the letter or a clean commercial look is wanted. |
| Cut-out on transparent | Nano Banana 3 | Half the time and cost, better fur and hair. Use GPT when the cut-out will sit on a dark background. |
| Exact words | Either | GPT for hand-lettered or chalk styles, NB3 for clean type. Tell NB3: no title, no extra text or decoration. |
| Edit one object | Nano Banana 3 | It leaves the rest of the picture untouched. GPT redraws the frame. |
| Brand look from a reference | GPT Image 2.6 Sunburst | Safer output. If the look must stay understated use NB3 and add: no brand logos or badges, no lettering on vehicles. |
| Layered website hero | Either, same model for both steps | NB3 for a natural photo look (say the object must touch the frame edges); GPT for consistency. |

## 1. Photo with people

**Photo with people — GPT won.** GPT won people photos on realism: candid light, skin and character (5 against NB3's 3 to 4). NB3 followed the brief more literally (a real standing desk, every action, hands in view) and broke no hands, but its office shots look like stock photography.

**1a Pottery studio**

> A small pottery studio in late afternoon window light. A woman in her fifties trims a bowl on a spinning wheel while a teenage apprentice watches closely; clay on both their hands, shelves of unglazed pots behind them. 35mm documentary photograph, candid, natural skin texture, no posing.

<table>
<tr><th width="50%">Nano Banana 3</th><th width="50%">GPT Image 2.6 Sunburst</th></tr>
<tr><td valign="top"><img src="img/1a_nb3.jpg" alt="1a Pottery studio, Nano Banana 3" width="100%"></td><td valign="top"><img src="img/1a_gpt.jpg" alt="1a Pottery studio, GPT Image 2.6 Sunburst" width="100%"></td></tr>
<tr><td valign="top">follows 5 · real 4 · faults 5 · 24 s · $0.059<br>Trimming is right: bowl upside down, loop tool, ribbons of clay. Hands and faces clean. Wide and evenly lit, so it reads a little tidy.</td><td valign="top">follows 4 · real 5 · faults 4 · 34 s · $0.043<br>The most documentary frame. The apprentice's hands are out of shot, so clay on both pairs of hands can't be checked, and she looks about 20. Left hand on the bowl is a little mushy.</td></tr>
</table>

**1b Architecture office**

> Four colleagues of different ages around a standing desk in a bright architecture office, reviewing a large printed floor plan. One points at the plan, one laughs, one takes a note. Overcast daylight, documentary photograph.

<table>
<tr><th width="50%">Nano Banana 3</th><th width="50%">GPT Image 2.6 Sunburst</th></tr>
<tr><td valign="top"><img src="img/1b_nb3.jpg" alt="1b Architecture office, Nano Banana 3" width="100%"></td><td valign="top"><img src="img/1b_gpt.jpg" alt="1b Architecture office, GPT Image 2.6 Sunburst" width="100%"></td></tr>
<tr><td valign="top">follows 5 · real 3 · faults 5 · 26 s · $0.060<br>One points, one laughs, one writes; clearly a standing desk; the plan reads as a plan. Catalogue casting and flat, even light give it a stock feel.</td><td valign="top">follows 4 · real 5 · faults 5 · 33 s · $0.043<br>Four distinct faces with character, a detailed plan. They lean on an ordinary table, not a standing desk.</td></tr>
</table>

## 2. Cut-out on a transparent background

**Cut-out on a transparent background — Tie.** Both return true transparency, not a painted checkerboard. NB3 is about twice as fast and half the price here (19 s and $0.055 against 35 s and $0.107) and keeps finer fur. GPT has the cleaner edge on hard objects: NB3 leaves a faint pale fringe that only shows on dark backgrounds.

Both models returned real alpha. The cut-outs are shown here on a dark backdrop, where an edge fault shows first.

**2a Ceramic mug**

> A matte sage-green ceramic coffee mug with a cork base, three-quarter view, soft studio light from the left, isolated on a fully transparent background, no shadow, no surface.

<table>
<tr><th width="50%">Nano Banana 3</th><th width="50%">GPT Image 2.6 Sunburst</th></tr>
<tr><td valign="top"><img src="img/2a_nb3.jpg" alt="2a Ceramic mug, Nano Banana 3" width="100%"></td><td valign="top"><img src="img/2a_gpt.jpg" alt="2a Ceramic mug, GPT Image 2.6 Sunburst" width="100%"></td></tr>
<tr><td valign="top">follows 5 · real 5 · faults 4 · 18 s · $0.056<br>Real alpha: 65% of pixels fully transparent, mug fully opaque, no shadow or surface. A thin pale fringe shows on dark backdrops.</td><td valign="top">follows 5 · real 5 · faults 5 · 37 s · $0.107<br>Real alpha. Edge colour matches the mug, so no fringe on any backdrop. Subject alpha tops out at 253 to 254 of 255, which you cannot see.</td></tr>
</table>

**2b Golden retriever**

> A golden retriever sitting and facing the camera, full body, isolated on a fully transparent background.

<table>
<tr><th width="50%">Nano Banana 3</th><th width="50%">GPT Image 2.6 Sunburst</th></tr>
<tr><td valign="top"><img src="img/2b_nb3.jpg" alt="2b Golden retriever, Nano Banana 3" width="100%"></td><td valign="top"><img src="img/2b_gpt.jpg" alt="2b Golden retriever, GPT Image 2.6 Sunburst" width="100%"></td></tr>
<tr><td valign="top">follows 5 · real 5 · faults 4 · 19 s · $0.054<br>Crisp single hairs at the fur edge. Faint pale fringe on dark, a sliver of contact shadow under the paws, a few stray near-invisible pixels in one corner.</td><td valign="top">follows 5 · real 4 · faults 4 · 33 s · $0.107<br>No fringe, but the fur edge is softer, slightly airbrushed, and the coat a touch saturated. Dog fills the frame top to bottom.</td></tr>
</table>

Mug edges at 2×, on dark: top row Nano Banana 3 (a thin pale rim on the handle), bottom row GPT (no rim).

![Mug edges on a dark backdrop](img/2a_edges_dark.jpg)

## 3. Exact words

**Exact words — Tie on accuracy.** No text errors anywhere: 0 wrong letters or numbers in all 8 images, with the ö and the en dash right every time. Text is no longer a GPT-only job. GPT edged the menu (exactly six lines, a real chalk hand); NB3 edged the poster (cleaner minimal layout) but once added a title nobody asked for.

**3a Bakery poster**

> A minimalist poster for a bakery's weekend offer. Headline: "Fresh sourdough every Saturday". Below it: "SEK 65 per loaf". Bottom line in small type: "Open 08:00–14:00, Storgatan 12, Malmö". Black type on off-white paper, one simple illustrated loaf.

<table>
<tr><th width="50%">Nano Banana 3</th><th width="50%">GPT Image 2.6 Sunburst</th></tr>
<tr><td valign="top"><img src="img/3a_nb3.jpg" alt="3a Bakery poster, Nano Banana 3" width="100%"></td><td valign="top"><img src="img/3a_gpt.jpg" alt="3a Bakery poster, GPT Image 2.6 Sunburst" width="100%"></td></tr>
<tr><td valign="top">follows 5 · real 5 · faults 5 · 21 s · $0.062<br>0 wrong characters. Price sits directly under the headline as asked, simple line-drawn loaf, true en dash, ö correct.</td><td valign="top">follows 4 · real 5 · faults 5 · 30 s · $0.072<br>0 wrong characters. Price below the loaf; the loaf is a detailed engraving, not a simple one.</td></tr>
</table>

**3b Café menu board**

> A café menu board with exactly these six lines, each with its price: "Espresso 32", "Cappuccino 45", "Oat latte 49", "Cinnamon bun 38", "Cardamom bun 38", "Sourdough toast 55". Chalk on a dark green board.

<table>
<tr><th width="50%">Nano Banana 3</th><th width="50%">GPT Image 2.6 Sunburst</th></tr>
<tr><td valign="top"><img src="img/3b_nb3.jpg" alt="3b Café menu board, Nano Banana 3" width="100%"></td><td valign="top"><img src="img/3b_gpt.jpg" alt="3b Café menu board, GPT Image 2.6 Sunburst" width="100%"></td></tr>
<tr><td valign="top">follows 5 · real 4 · faults 5 · 20 s · $0.059<br>All six lines and prices correct. Adds corner flourishes and dot leaders; the lettering looks like a chalk-effect font.</td><td valign="top">follows 5 · real 5 · faults 5 · 29 s · $0.072<br>Exactly six lines, all correct, convincing hand-chalked lettering.</td></tr>
</table>

## 4. Edit one object

**Edit one object — NB3 won.** NB3 won edits clearly. It changes the named object and leaves every other pixel alone. GPT redraws the whole picture each time, so faces, hair and props drift slightly even when the result looks the same at a glance.

Each model edited its own pottery image from test 1a. The second row is a difference map against that source
(brightness ×4): white is what changed. Nano Banana 3 lights up only where the edit is. GPT lights up across the frame.

**4b Apron to deep blue**

> Make only the woman's apron deep blue. Change nothing else.

<table>
<tr><th width="50%">Nano Banana 3</th><th width="50%">GPT Image 2.6 Sunburst</th></tr>
<tr><td valign="top"><img src="img/4b_nb3.jpg" alt="4b Apron to deep blue, Nano Banana 3" width="100%"></td><td valign="top"><img src="img/4b_gpt.jpg" alt="4b Apron to deep blue, GPT Image 2.6 Sunburst" width="100%"></td></tr>
<tr><td valign="top">follows 5 · real 5 · faults 5 · 36 s · $0.061<br>Apron goes deep blue, clay stains kept, nothing else touched (PSNR 50 dB outside the apron).</td><td valign="top">follows 5 · real 5 · faults 3 · 27 s · $0.055<br>A good deep blue with the stains kept and the composition held, but the whole frame is re-rendered again (31% of outside pixels changed by more than 8 of 255).</td></tr>
<tr><td valign="top"><img src="img/4b_nb3_diff.jpg" alt="What Nano Banana 3 changed" width="100%"></td><td valign="top"><img src="img/4b_gpt_diff.jpg" alt="What GPT changed" width="100%"></td></tr>
<tr><td valign="top">Outside the apron: 0% of pixels changed by more than 8/255 (PSNR 50 dB)</td><td valign="top">Outside the apron: 31% of pixels changed by more than 8/255 (PSNR 27 dB)</td></tr>
</table>

**4a Bowl to tall narrow vase**

> Change only the bowl on the wheel into a tall narrow vase. Keep everything else exactly as it is: both people, their hands, the light, the shelves.

<table>
<tr><th width="50%">Nano Banana 3</th><th width="50%">GPT Image 2.6 Sunburst</th></tr>
<tr><td valign="top"><img src="img/4a_nb3.jpg" alt="4a Bowl to tall narrow vase, Nano Banana 3" width="100%"></td><td valign="top"><img src="img/4a_gpt.jpg" alt="4a Bowl to tall narrow vase, GPT Image 2.6 Sunburst" width="100%"></td></tr>
<tr><td valign="top">follows 5 · real 4 · faults 5 · 27 s · $0.059<br>Only the bowl changed. Outside the edit area no pixel moved by more than 8 of 255 (PSNR 50 dB). Her left hand stays put, so it now sits half behind the vase.</td><td valign="top">follows 3 · real 5 · faults 2 · 29 s · $0.055<br>Whole frame redrawn: 24% of pixels outside the edit area changed by more than 8 of 255 (PSNR 28 dB). Hands and clay trimmings moved, hair re-rendered. The vase is short and squat, not tall.</td></tr>
<tr><td valign="top"><img src="img/4a_nb3_diff.jpg" alt="What Nano Banana 3 changed" width="100%"></td><td valign="top"><img src="img/4a_gpt_diff.jpg" alt="What GPT changed" width="100%"></td></tr>
<tr><td valign="top">Outside the bowl area: 0% changed (PSNR 50 dB)</td><td valign="top">Outside the bowl area: 24% changed (PSNR 28 dB)</td></tr>
</table>

Two follow-up checks: GPT at `--complexity low` (its setting for narrow edits) still redrew the frame (27% and 41% of
outside pixels), and Nano Banana 3 editing GPT's own pottery image held it steady (0.2%, PSNR 44 dB).

## 5. Brand look from a reference

**Brand look from a reference — GPT, narrowly.** Close. NB3 matched the reference's understated look better; GPT matched the palette but polished it up and carried the snow over. GPT's output is the safer one to ship: NB3 put a real Renault badge on the van and garbled its small lettering.

The reference was [04_home_office_call.jpg](../stills/04_home_office_call.jpg): its colours, light and style, none of
its content. Nano Banana 3's run 2 is shown; run 1 carried a real car maker's badge.

**5 Delivery van, flower shop at dawn** (Nano Banana 3 run 2, GPT run 1)

> Using the colours, light and photographic style of the attached image, but none of its content, make a picture of a small delivery van parked outside a flower shop at dawn.

<table>
<tr><th width="50%">Nano Banana 3</th><th width="50%">GPT Image 2.6 Sunburst</th></tr>
<tr><td valign="top"><img src="img/5_nb3.jpg" alt="5 Delivery van, flower shop at dawn, Nano Banana 3" width="100%"></td><td valign="top"><img src="img/5_gpt.jpg" alt="5 Delivery van, flower shop at dawn, GPT Image 2.6 Sunburst" width="100%"></td></tr>
<tr><td valign="top">follows 4 · real 5 · faults 4 · 26 s · $0.067<br>The look matches. Adds a florist loading the van, which nobody asked for; van lettering is garbled.</td><td valign="top">follows 4 · real 5 · faults 5 · 30 s · $0.047<br>Palette and warm-against-cold light matched, no content copied, clean signage (FLEURS, LIVRAISON), no car badge. Glossier than the reference, and it borrowed the snow.</td></tr>
</table>

## 6. Layered website hero

**Layered website hero — Tie.** Both keep the headline sky empty and both layers have clean, real transparency. NB3's pair looks more like a photograph, but one of its two layers was not anchored to the frame edge. GPT was consistent on both runs and has a postcard gloss. For NB3, spell out that the object must touch the bottom and right edges of the frame.

Step A makes the background with the headline area left empty. Step B makes the foreground object on transparency,
with the background attached for light and camera height. The second pair shows the layer placed over its own background.

**6a Step A: harbour background**

> Full-frame 16:9 photograph of a small harbour at dawn, soft light from the left, eye-level camera. Keep the upper-left 40% of the frame open calm sky for a headline, and keep the bottom-right corner simple and uncluttered.

<table>
<tr><th width="50%">Nano Banana 3</th><th width="50%">GPT Image 2.6 Sunburst</th></tr>
<tr><td valign="top"><img src="img/6a_nb3.jpg" alt="6a Step A: harbour background, Nano Banana 3" width="100%"></td><td valign="top"><img src="img/6a_gpt.jpg" alt="6a Step A: harbour background, GPT Image 2.6 Sunburst" width="100%"></td></tr>
<tr><td valign="top">follows 5 · real 5 · faults 5 · 34 s · $0.065<br>Upper-left sky open and calm, bottom-right simple, soft light from the left, eye level. Looks like an ordinary real morning.</td><td valign="top">follows 5 · real 4 · faults 5 · 29 s · $0.043<br>Layout rules kept, sun low on the left. Saturated picture-postcard finish with lighthouse and painted boats.</td></tr>
</table>

**6b Step B: mooring post layer**

> A weathered wooden mooring post with a coiled rope, very close to the camera, anchored to the bottom-right edge of the frame, isolated on a fully transparent background. Match the attached image's dawn light from the left and its eye-level camera height.

<table>
<tr><th width="50%">Nano Banana 3</th><th width="50%">GPT Image 2.6 Sunburst</th></tr>
<tr><td valign="top"><img src="img/6b_nb3.jpg" alt="6b Step B: mooring post layer, Nano Banana 3" width="100%"></td><td valign="top"><img src="img/6b_gpt.jpg" alt="6b Step B: mooring post layer, GPT Image 2.6 Sunburst" width="100%"></td></tr>
<tr><td valign="top">follows 5 · real 5 · faults 5 · 36 s · $0.063<br>Bleeds off the bottom and right edges as asked. Light and colour sit in the scene, rope edges are clean, the sky stays empty.</td><td valign="top">follows 5 · real 4 · faults 5 · 30 s · $0.055<br>Large, close and anchored to the corner. Warm rim light from the left matches its own background. Very saturated and hyper-detailed.</td></tr>
</table>

## Every score

<details>
<summary>All 44 images: follows (P), real (R), faults (F), seconds, $ and a note</summary>

| Test | Prompt | Model | Run | P | R | F | s | $ | Note |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 1a Pottery studio | NB3 | 1 | 5 | 4 | 5 | 24 | 0.059 | Trimming is right: bowl upside down, loop tool, ribbons of clay. Hands and faces clean. Wide and evenly lit, so it reads a little tidy. |
| 1 | 1a Pottery studio | NB3 | 2 | 5 | 4 | 4 | 24 | 0.058 | Apprentice stands with hands on knees, clay on both. The woman's left-hand fingers run slightly long. |
| 1 | 1a Pottery studio | GPT | 1 | 4 | 5 | 4 | 34 | 0.043 | The most documentary frame. The apprentice's hands are out of shot, so clay on both pairs of hands can't be checked, and she looks about 20. Left hand on the bowl is a little mushy. |
| 1 | 1a Pottery studio | GPT | 2 | 5 | 5 | 5 | 32 | 0.043 | Best of the eight. Backlit, freckles, clay slip on both pairs of hands, fingernails intact. |
| 1 | 1b Architecture office | NB3 | 1 | 5 | 3 | 5 | 26 | 0.060 | One points, one laughs, one writes; clearly a standing desk; the plan reads as a plan. Catalogue casting and flat, even light give it a stock feel. |
| 1 | 1b Architecture office | NB3 | 2 | 5 | 3 | 4 | 22 | 0.058 | Same stock feel. The right-hand man's upper hand curls oddly. |
| 1 | 1b Architecture office | GPT | 1 | 4 | 5 | 5 | 33 | 0.043 | Four distinct faces with character, a detailed plan. They lean on an ordinary table, not a standing desk. |
| 1 | 1b Architecture office | GPT | 2 | 4 | 5 | 5 | 32 | 0.043 | Candid and believable. Again two of the four sit or lean low, so the standing desk is lost. |
| 2 | 2a Ceramic mug | NB3 | 1 | 5 | 5 | 4 | 18 | 0.056 | Real alpha: 65% of pixels fully transparent, mug fully opaque, no shadow or surface. A thin pale fringe shows on dark backdrops. |
| 2 | 2a Ceramic mug | NB3 | 2 | 5 | 5 | 4 | 19 | 0.054 | Real alpha, light from the left. The pale fringe on dark is a little more visible on the handle. |
| 2 | 2a Ceramic mug | GPT | 1 | 5 | 5 | 5 | 37 | 0.107 | Real alpha. Edge colour matches the mug, so no fringe on any backdrop. Subject alpha tops out at 253 to 254 of 255, which you cannot see. |
| 2 | 2a Ceramic mug | GPT | 2 | 5 | 5 | 5 | 38 | 0.107 | Same: clean edge on light and dark, soft light from the left. |
| 2 | 2b Golden retriever | NB3 | 1 | 5 | 5 | 4 | 19 | 0.054 | Crisp single hairs at the fur edge. Faint pale fringe on dark, a sliver of contact shadow under the paws, a few stray near-invisible pixels in one corner. |
| 2 | 2b Golden retriever | NB3 | 2 | 5 | 5 | 4 | 20 | 0.057 | Same strengths and the same small leftovers (corner pixels up to alpha 18 of 255). |
| 2 | 2b Golden retriever | GPT | 1 | 5 | 4 | 4 | 33 | 0.107 | No fringe, but the fur edge is softer, slightly airbrushed, and the coat a touch saturated. Dog fills the frame top to bottom. |
| 2 | 2b Golden retriever | GPT | 2 | 5 | 4 | 4 | 33 | 0.107 | Same: clean colour at the edge, softer fur, sliver of shadow under the paws. |
| 3 | 3a Bakery poster | NB3 | 1 | 5 | 5 | 5 | 21 | 0.062 | 0 wrong characters. Price sits directly under the headline as asked, simple line-drawn loaf, true en dash, ö correct. |
| 3 | 3a Bakery poster | NB3 | 2 | 4 | 5 | 5 | 22 | 0.061 | 0 wrong characters. Price moved below the loaf. |
| 3 | 3a Bakery poster | GPT | 1 | 4 | 5 | 5 | 30 | 0.072 | 0 wrong characters. Price below the loaf; the loaf is a detailed engraving, not a simple one. |
| 3 | 3a Bakery poster | GPT | 2 | 3 | 5 | 5 | 31 | 0.072 | 0 wrong characters. Price below the loaf; full-colour realistic loaf on cream. The least minimalist of the four. |
| 3 | 3b Café menu board | NB3 | 1 | 5 | 4 | 5 | 20 | 0.059 | All six lines and prices correct. Adds corner flourishes and dot leaders; the lettering looks like a chalk-effect font. |
| 3 | 3b Café menu board | NB3 | 2 | 3 | 4 | 5 | 22 | 0.064 | Six lines correct, but it added a CAFÉ MENU title: a seventh line the brief ruled out. |
| 3 | 3b Café menu board | GPT | 1 | 5 | 5 | 5 | 29 | 0.072 | Exactly six lines, all correct, convincing hand-chalked lettering. |
| 3 | 3b Café menu board | GPT | 2 | 5 | 5 | 5 | 30 | 0.072 | Exactly six lines, all correct, convincing hand-chalked lettering. |
| 4 | 4a Bowl to tall narrow vase | NB3 | 1 | 5 | 4 | 5 | 27 | 0.059 | Only the bowl changed. Outside the edit area no pixel moved by more than 8 of 255 (PSNR 50 dB). Her left hand stays put, so it now sits half behind the vase. |
| 4 | 4a Bowl to tall narrow vase | NB3 | 2 | 5 | 4 | 5 | 25 | 0.060 | Same: a tall vase with a narrow neck, everything else pixel-stable. |
| 4 | 4a Bowl to tall narrow vase | GPT | 1 | 3 | 5 | 2 | 29 | 0.055 | Whole frame redrawn: 24% of pixels outside the edit area changed by more than 8 of 255 (PSNR 28 dB). Hands and clay trimmings moved, hair re-rendered. The vase is short and squat, not tall. |
| 4 | 4a Bowl to tall narrow vase | GPT | 2 | 3 | 5 | 2 | 31 | 0.055 | Same: looks natural on its own, but it is a new render of the scene (26% of outside pixels changed) with a small vase. |
| 4 | 4b Apron to deep blue | NB3 | 1 | 5 | 5 | 5 | 36 | 0.061 | Apron goes deep blue, clay stains kept, nothing else touched (PSNR 50 dB outside the apron). |
| 4 | 4b Apron to deep blue | NB3 | 2 | 5 | 5 | 5 | 39 | 0.062 | Same result on the second run. |
| 4 | 4b Apron to deep blue | GPT | 1 | 5 | 5 | 3 | 27 | 0.055 | A good deep blue with the stains kept and the composition held, but the whole frame is re-rendered again (31% of outside pixels changed by more than 8 of 255). |
| 4 | 4b Apron to deep blue | GPT | 2 | 5 | 5 | 3 | 29 | 0.055 | Same: right colour, subtle drift in hair, skin and props. |
| 5 | 5 Delivery van, flower shop at dawn | NB3 | 1 | 5 | 5 | 3 | 24 | 0.061 | Closest to the reference's plain, muted, lamp-against-blue-dusk look, with none of its content. But the van wears a real Renault badge and its small lettering is gibberish. |
| 5 | 5 Delivery van, flower shop at dawn | NB3 | 2 | 4 | 5 | 4 | 26 | 0.067 | The look matches. Adds a florist loading the van, which nobody asked for; van lettering is garbled. |
| 5 | 5 Delivery van, flower shop at dawn | GPT | 1 | 4 | 5 | 5 | 30 | 0.047 | Palette and warm-against-cold light matched, no content copied, clean signage (FLEURS, LIVRAISON), no car badge. Glossier than the reference, and it borrowed the snow. |
| 5 | 5 Delivery van, flower shop at dawn | GPT | 2 | 4 | 5 | 5 | 34 | 0.047 | Same: clean FLOWERS awning and a plausible plate. More cinematic than the reference. |
| 6 | 6a Step A: harbour background | NB3 | 1 | 5 | 5 | 5 | 34 | 0.065 | Upper-left sky open and calm, bottom-right simple, soft light from the left, eye level. Looks like an ordinary real morning. |
| 6 | 6a Step A: harbour background | NB3 | 2 | 5 | 5 | 5 | 22 | 0.058 | Same rules kept; boats sit centre-left, bottom-right is plain water and quay. |
| 6 | 6a Step A: harbour background | GPT | 1 | 5 | 4 | 5 | 29 | 0.043 | Layout rules kept, sun low on the left. Saturated picture-postcard finish with lighthouse and painted boats. |
| 6 | 6a Step A: harbour background | GPT | 2 | 5 | 4 | 5 | 27 | 0.043 | Same layout and the same postcard gloss. |
| 6 | 6b Step B: mooring post layer | NB3 | 1 | 5 | 5 | 5 | 36 | 0.063 | Bleeds off the bottom and right edges as asked. Light and colour sit in the scene, rope edges are clean, the sky stays empty. |
| 6 | 6b Step B: mooring post layer | NB3 | 2 | 3 | 4 | 4 | 38 | 0.065 | Clean cut-out, but it stops short of the frame edges and is seen slightly from above, so the rope coil floats over the water once layered. |
| 6 | 6b Step B: mooring post layer | GPT | 1 | 5 | 4 | 5 | 30 | 0.055 | Large, close and anchored to the corner. Warm rim light from the left matches its own background. Very saturated and hyper-detailed. |
| 6 | 6b Step B: mooring post layer | GPT | 2 | 5 | 4 | 5 | 27 | 0.055 | Anchored again, with a line trailing out of the bottom edge. Clean edges, same gloss. |

</details>

## How this was run

- Models: `gemini-nano-banana-3` (Interactions API, 2K size, default thinking) and `gpt-image-2.6-sunburst` (quality high, 2K preset, no fallback).
- Shape: 16:9 at 2K unless the test says otherwise; square for cut-outs; 4:5 portrait for text (1600x2000 on GPT, which has no 4:5 preset). NB3's 2K 16:9 is 2720x1530; GPT's is 2048x1152.
- Test 4 edits each model's own run-1 pottery image. Test 6 step B attaches each model's own run-1 harbour. Test 5 used [`04_home_office_call.jpg`](../stills/04_home_office_call.jpg) as the brand reference because none was attached to the card.
- Seconds: wall-clock for the whole API call with four requests in flight per provider. Cost: as reported by each script from that call's token usage. Total for the 44 images: $2.72.
- Scoring: one reviewer (Claude) at full size and in zoomed crops. Transparency measured from the alpha channel; edit drift measured as a pixel difference against the source outside the edited area (NB3: 0% of pixels changed by more than 8/255, PSNR 50 dB; GPT: 24–31%, PSNR 28 dB). Other scores are judgement. Two runs per prompt is a small sample.
- Follow-up on test 4: GPT's edits ran at its default planning effort. Re-run with `--complexity low` (OpenAI's setting for narrow edits) the frame was still redrawn: 27% (vase) and 41% (apron) of pixels outside the edit changed by more than 8/255, PSNR 26–28 dB. Nano Banana 3 editing GPT's own pottery image (apron to blue): 0.2% of outside pixels changed, PSNR 44 dB.

Commands, for one prompt:

```bash
python scripts/generate_image_gemini.py --prompt "..." --aspect 16:9 --size 2K --output nb3.png
python scripts/generate_image_gpt.py    --prompt "..." --aspect 16:9 --size 2K --quality high --no-fallback --output gpt.png
# edit test
python scripts/generate_image_gemini.py --edit still.png --size 2K --prompt "Make only the woman's apron deep blue. Change nothing else." --output edit.png
```
