# Sense³ — build brief

Interviewed, not self-authored. Answers below are the human's own words,
transcribed, not paraphrased into marketing prose.

---

## The eight interview answers, verbatim

### 1. Vibe in three to five words, plus up to three references

> Vibe: tactile, premium, calming, intelligent, playful.
>
> References:
>
> * Braun industrial design — functional, restrained, trustworthy, every detail feels intentional.
> * Teenage Engineering product design — physical controls are playful and satisfying without feeling childish.
> * Apple product films / packaging — strong object-focused presentation, whitespace, precision, and confidence.
>
> Do not copy the visual identity of any of these. Use them only as references
> for restraint, physicality, product focus, and perceived quality.

### 2. The scroll journey, section by section

> I want the visitor to experience the product before they fully understand it.
>
> Opening: A large Sense³ cube is the visual focus. The cursor subtly affects
> its orientation so it feels physically present. Minimal copy introduces the
> idea: "Six sides. Your senses. Your way."
>
> Next: As the visitor scrolls, introduce the six sensory interactions one at a
> time. The cube can rotate to reveal another face while a small amount of copy
> explains what that interaction provides — click, roll, glide, press, texture,
> switch, or whatever final six mechanisms we use.
>
> Then: Show that different people seek different kinds of sensory input. Let
> the visitor explore or select things such as Focus / Calm / Stimulate / Reset,
> and subtly change which cube interactions are emphasized. This should
> communicate customization without making medical claims.
>
> Then: Explain why Sense³ exists: sensory tools do not have to look clinical,
> childish, disposable, or embarrassing to use in public. Introduce the design
> philosophy, materials, durability, portability, and thoughtful construction.
> This section should be calmer and build trust.
>
> Then: Show customization. Let visitors preview different sides or
> configurations and make the cube feel like something personal rather than one
> fixed product.
>
> Close: Return to a clean product-focused composition with the cube, a concise
> statement, and the primary CTA.

### 3. The energy curve

> Calm premium baseline with small interactive peaks throughout. Keep the
> overall experience clean, confident, and trustworthy, then add moments of
> energy when the user interacts with the cursor, hovers over sensory elements,
> rotates the cube, or reaches key scroll sections. Avoid one giant dramatic
> spike or constant high energy. Motion should feel responsive and satisfying,
> not overwhelming.

### 4. How should someone feel while scrolling, and the ONE moment they should remember

Answered inside 2 and 5 rather than as a separate line. The stated intent is
that the visitor **experiences the product before they fully understand it**,
and the one moment is the one named in question 5: the cube's faces each obeying
a different physical law under the visitor's own cursor. The feeling curve and
the peak are written out in full below.

### 5. One thing this site should do that no site they have seen does

> I want the website itself to behave like a sensory object.
>
> Create a digital sensory cube where every face has its own interaction grammar
> rather than simply rotating a generic 3D model. As the cursor crosses onto a
> different face, the cursor and surface should subtly behave differently based
> on that sensory mechanism.
>
> Examples:
>
> * A click face gives controlled magnetic snapping between several positions.
> * A roller face lets the cursor impart momentum to a small wheel that continues briefly with physical-feeling inertia.
> * A press face visibly compresses under pointer pressure/click and rebounds with soft resistance.
> * A texture face produces a restrained tactile-looking displacement/ripple as the cursor moves across it.
> * A slider face lets the user physically drag an element with subtle resistance and snap points.
> * A switch face gives a satisfying state change and micro-feedback.
>
> The important idea is that the cursor is not just controlling an animation —
> moving through the site should simulate different forms of tactile feedback
> visually.
>
> The custom cursor should reinforce this. Keep a small premium cursor
> highlight/ring so users can easily track it, but allow its behavior to subtly
> change depending on the sensory surface it is interacting with. For example,
> it might tighten when something snaps, stretch slightly while dragging, or
> softly compress while pressing.
>
> Keep all effects restrained. Nothing should chase the cursor aggressively,
> create huge glows, shake the screen, or produce constant motion. The site
> should be calm when untouched and become alive only when the visitor chooses
> to interact. Respect reduced-motion preferences and make all important
> interactions usable without hover.

And the principle the human drew out of it, which governs the whole build:

> **Still when ignored. Responsive when touched.**

### 6. How far from premium-minimal

> Premium, tactile, and interactive. Clean and trustworthy at first glance, but
> with subtle playful details that reward exploration. Cursor movement should
> create responsive micro-interactions and make the site feel alive. Use a
> custom/highlighted cursor so users can easily track it. Keep scroll animations
> smooth, restrained, and purposeful — no excessive motion, constant floating
> elements, or distracting effects. The experience should feel polished and
> sophisticated rather than childish or gimmicky.

### 7. One unbroken world, or distinct scenes?

> Distinct scenes

### 8. What assets do they already have?

> I don't have final product photography or footage yet. Build the first version
> using premium typography, CSS/3D-style cube visuals, gradients, subtle
> textures, icons, and interactive cursor effects. Create placeholder product
> visuals that feel polished and realistic enough for prototyping, but do not
> depend on AI-generated photography. Structure the site so real product photos,
> renders, and brand assets can be swapped in easily later.

---

## Step 1: what this is

**What is this, and who is it for?**

> This is Sense³, a premium customizable sensory/fidget cube designed to help
> people regulate focus, stress, restlessness, and sensory needs through tactile
> interaction. Each side of the cube offers a different sensory experience, such
> as clicking, rolling, pressing, sliding, spinning, or textured touch.
>
> The primary audience is neurodivergent people, including people with autism
> and ADHD, but the product should feel inclusive rather than medicalized. It is
> also for students, professionals, parents, and anyone who uses tactile
> stimulation to concentrate, decompress, or self-regulate.
>
> The brand should not feel like a cheap children's fidget-toy company. It
> should feel like a thoughtfully designed product that someone would
> comfortably keep on their desk, carry to school, or use at work.

**What must the visitor believe by the end?**

> This isn't just another fidget toy — it is a thoughtfully designed sensory
> object that I can make fit the way I regulate and focus.

**What does the visitor do next?**

> Build Your Cube.

One label, used everywhere on the page. Not "Shop Now", not "Get Started".

---

## Hard rules taken from the brief

These outrank the skill's own defaults where they conflict.

1. **Still when ignored. Responsive when touched.** Nothing animates on its own
   except what scroll is driving. No ambient float, no idle pulse, no
   attract-loop.
2. **No medical claims.** The four intents describe what a visitor is looking
   for, never what the product treats. No clinical language, no "reduces
   anxiety", no diagnosis words used as marketing.
3. **Inclusive, not medicalized.** Neurodivergent people are the primary
   audience and the page is written for them, not about them.
4. **Every interaction works without hover.** Keyboard and touch reach
   everything the pointer reaches. The pointer layer is enrichment on top of a
   page that already works.
5. **Reduced motion is honoured**, and honoured as "fewer and gentler", not as a
   stripped page.
6. **No invented numbers.** Sense³ is pre-launch, so it has no verified figures,
   so the page carries no counters and no statistics. Materials are described in
   words, not in fabricated specs.
7. **Real renders swap in later.** Every placeholder visual is CSS, addressable,
   and documented in `assets/README.md`.

---

## The feeling curve

Written before the acts existed. One line per act: the emotion, then the thing
on screen that causes it.

```
1  Curiosity     an object sitting still on a dark instrument ground, doing nothing,
                 until the pointer moves and it turns to face it
2  Discovery     the cube turns face by face and each face answers the cursor by a
                 different physical law: detents, inertia, compression, ridges,
                 resistance, a decisive throw          <- THE PEAK
3  Recognition   four plainly named intents, and choosing one visibly re-weights
                 which faces the cube leads with. The visitor sees their own answer
4  Trust         the frame stops moving and a specification panel fills in, one
                 line at a time, in the product's own voice. Quiet, factual, calm
5  Agency        the six mechanisms travel sideways as a parts bin, each one
                 assignable, so the range reads as "yours to arrange"
6  Resolve       the cube the visitor actually configured, its build code, and one
                 field with a cursor in it
```

No two adjacent acts carry the same feeling. Act 1 is the authored silence in
front of the peak; see below.

## The peak

**Act 2, "Six faces, six grammars."** Largest span on the page by a clear margin
(4.2 viewport-heights against 3.0 for the next largest), the whole bespoke
interaction budget, and the quietest act on the page immediately in front of it.

The sentence a visitor would say to a friend:

> The cube turned and my cursor started clicking through detents like a real
> dial, and then it turned again and I was rolling a wheel that kept spinning
> after I let go.

## The tell-someone sentence

> It's the site where you can feel the difference between the six sides of the
> cube with your mouse before you've read a word about what it is.

The signature move and the tell-someone sentence name the same moment, which is
what §3 of feel.md asks for.

## Authored silence

Declared here so the verification pass can tell it from dead scroll:

- **Act 1, the whole act.** The hero is deliberately motionless until the
  pointer arrives. It is not scroll-driven and it will show no scroll-linked
  change. This is the silence in front of the peak and it is the literal
  statement of the brief's governing principle. It is a `flow` act, which the
  harness excludes from dead-scroll checks by design, and it carries
  `data-sc-verify-hold="true"` so the exclusion is declared rather than
  accidental.
- **Act 4, progress 0.86 to 1.0.** The specification panel completes and holds.
  The hold is the calm the act exists to produce, and the panel is fully painted
  throughout it.

Everywhere else, scroll changes something.

---

## The feel check (run after verification, cold, per feel.md §6)

Scrolled top to bottom once at reading pace, one word per act written down
before reopening this file.

| Act | Intended | Felt | Verdict |
|---|---|---|---|
| 1 Contact | Curiosity | Curiosity | matches |
| 2 Vocabulary | Discovery | Discovery | matches, and it is clearly the peak |
| 3 Attunement | Recognition | Mild interest | **disagreed** |
| 4 Substance | Trust | Trust | matches |
| 5 Parts | Agency | Browsing | **disagreed** |
| 6 Commitment | Resolve | Resolve | matches |

**The two disagreements had one cause**, and it was the page's fault, not the
brief's: in both acts the visitor made a choice whose consequence was somewhere
else. Choosing an intent moved a small bar chart and a build code in the status
strip. Assigning a mechanism changed nothing you could see until the close, a
whole act later. Both acts asserted that the cube was being arranged around the
visitor rather than showing it.

**What changed:**

- Act 3 now carries a small preview cube beside the emphasis readout. Choosing
  an intent re-orders the slots, the cube's leading face changes to match, it
  settles with one short camera turn, and a line under it names the mechanism
  the intent leads with.
- Act 5's tiles each carry a live "Fitted: slot nn" readout, so assigning a part
  is visibly a change to a specific slot rather than a button press with a
  delayed effect.

Both were re-checked on the contact sheet afterwards. Act 3 now reads as
recognition, act 5 as agency.

**The three specific checks:**

- **Does the peak read as the peak?** Yes. Act 2 is the largest visual change on
  the sheet, holds the most scroll room by a clear margin (4.2 against 3.0), and
  is the only act where the object is the whole subject.
- **Is there silence in front of it?** Yes, and it is authored: act 1 is a
  motionless object with four text elements, and nothing on it moves until the
  visitor moves the pointer.
- **Does the end resolve?** Yes. The close greets and holds, so the final screen
  carries the configured cube, the slots, the build code and the form. Nothing
  fades to an empty stage.
