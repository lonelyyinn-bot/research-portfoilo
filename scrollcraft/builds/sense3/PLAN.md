# Sense³ · grammar, gate, score

Written after BRIEF.md and before any markup, per SKILL.md step 2.

---

## 1. The grammar: live surface

The page is the device. Its chrome is the device's chrome, its copy is in the
device's idiom, and its ending is a real input rather than a button island.

**Why the other seven lost.**

| Grammar | Why not |
|---|---|
| Filmic one-shot | Carries a burden of proof and does not clear it here. It asks the visitor to be carried, and this product exists to be operated. It also leans on `scrub`, and the brief rules out footage |
| Chaptered editorial | Makes the visitor feel they read something. The brief is explicit: "experience the product before they fully understand it." It also wants a title page with no media above the fold, and the cube has to be the first thing on screen |
| Live surface | **Chosen.** The brief's own signature move is "the website itself should behave like a sensory object," which is this grammar's definition. Its close, an actual input, is exactly "Build Your Cube" |
| Continuous world | Ruled out by the interview: distinct scenes, not one unbroken world. It also requires worldflight and real footage, and there is none |
| Typographic poster | Bans photographic and object grounds and makes type the imagery. Sense³ is an object, not a sentence. The cube cannot be the subject of a page that refuses to show it |
| Gallery / catalog | The closest loss. Six faces as six labelled objects is a real fit, and the parts bin act borrows its label schema. But it forbids a single hero claim, its nav jumps between separate objects, and its close is an inquiry plate. Here the six faces are one object, and the close is a configurator |
| Split stage | Needs a two-sided argument resolved by scroll. There isn't one: nothing in the brief is a comparison |
| Rhythmic cutlist | Bans `pin` and `dwell` and wants a cut a second. Directly contradicts "calm premium baseline... restrained, not overwhelming" |

**What the grammar then decides.** No marketing bar: the navigation is a face
index that really navigates, and a status strip carrying live state plus the one
action. No hero title over media: the hero is the surface already in a state.
No kinetic headline stacks, no `scrub`, no `spotlight`, drift held to two stops.
The close is a real form.

**The honesty rule** (uniqueness.md §2.3) is met: every panel is operable markup
computing from data in the page. The cube is CSS, and the page says so in the
hero caption and the footer. No fake dashboard, no painted surface.

## 2. The signature move: six faces, six laws

One bespoke interaction, in page JS, driven off the act's own progress and the
pointer. The engine is untouched.

Each face of the cube obeys a different physical law, and the pointer ring
answers each one differently:

| Face | Law | What the pointer does | What the ring does |
|---|---|---|---|
| Click | detented rotation | Drags the dial; it snaps to one of eight detents | Tightens hard on each detent |
| Roll | free-spinning inertia | Imparts velocity; the wheel coasts and decays under friction | Swells with speed, settles as it slows |
| Press | damped compression | Holds it down; slow to bottom out, springs back with overshoot | Compresses while held, releases with the rebound |
| Texture | passive texture | Nothing springs or coasts. Ridges displace under the cursor with falloff | Opens slightly. This is the one face that does not push back |
| Glide | resisted travel | Drags a handle that takes 82% of the hand's travel, then seats at one of five rests | Stretches along the drag axis, tightens at each rest |
| Switch | bistable throw | One decisive throw | Snaps small, then releases |

Every one of them is also operable from the keyboard, and the ring is off on
touch and under reduced motion.

## 3. The fingerprint gate

`scrollcraft/FINGERPRINTS.md` is empty: this is the first build in this
workspace, so there is no row to clear and the 4-of-6 rule has nothing to test
against. The row is appended after shipping, and the six dimensions are recorded
there so the next build has a real constraint.

## 4. The feeling curve, then the score

Curve first (it is in BRIEF.md, written before these acts existed), devices
second.

| # | Beat | Feeling | Device family | Span | Why this one |
|---|---|---|---|---|---|
| 1 | Contact | Curiosity | `flow` + bespoke pointer | ~1.0 | The act is motionless until the pointer arrives. That is the brand's whole thesis stated as a device, and it is the authored silence in front of the peak |
| 2 | Vocabulary | Discovery | `pin` + bespoke | 4.2 | **The peak.** A held frame is the only device that lets the object turn face by face while the visitor can still reach into it |
| 3 | Attunement | Recognition | `flow` + `reveal` + real control | ~1.4 | A choice is an input, not a scroll effect. Flow after a long pin is also the contrast that keeps the pin from reading as exhausting |
| 4 | Substance | Trust | `pin` | 2.2 | The frame stops and a panel comes up. Calm is a held frame with information arriving, which is what a pin is for |
| 5 | Parts | Agency | `pan` | 3.0 | Lateral travel reads as breadth, which is what a parts bin is. Vertical would read as an argument |
| 6 | Commitment | Resolve | `pin` + real input | 1.3 | The page stops moving and starts answering |

**Checks.**

- Five device families (`flow`, `pin`, `pan`, `reveal`, pointer), against a floor of four.
- No family twice in a row: flow, pin, flow, pin, pan, pin.
- Zero `scrub` acts, against a ceiling of two. There is no footage and none is faked.
- No two adjacent acts carry the same feeling.
- The peak has the largest span by a clear margin: 4.2 against 3.0 for the next.
- The act before the peak is the quietest on the page.
- Total 12.7 viewport-heights at desktop, inside the 8 to 14 budget and clear of
  the 6-to-7 acts at 13.6-13.8 band that the skill records as a fingerprint.
- `drift` is two stops, which is the live-surface ceiling.
- **No `count` anywhere.** Sense³ is pre-launch, so it has no verified figures,
  so it gets no counters and no statistics. The specification panel is written
  in words for exactly this reason.

## 5. Where the skill's refuse list was overridden, and why

**Custom cursors** are on taste.md's refuse list. The brief asks for one by name,
twice, and builds the signature move on it. taste.md says the list is "category
defaults, not bans on principle" and that "the brief's own words can earn any of
them." They do here. The implementation takes the sting out of the original
objection: the ring is drawn *around* the native cursor rather than replacing it,
so targeting never gets worse, and it is gated off entirely on touch and under
reduced motion.

Nothing else on the list is overridden.
