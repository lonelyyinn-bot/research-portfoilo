# Fingerprints

Every site you build with **scrollcraft** gets one row here, appended after it
ships. The registry exists so your next build can prove it is a different page
rather than a re-skin of one you already made.

This file is **yours**. It starts empty on purpose: the gate is about not
repeating *yourself*, so it has nothing to say until you have built something.

The rules and the gate live in the skill's
`references/uniqueness.md`. Short version:

**A new build must differ from EVERY row below on at least 4 of the 6
dimensions.** Four against each row individually, not four on average across the
table. If a planned build fails, change the plan. Never edit a row to make room
for it.

The six dimensions are: **grammar**, **nav treatment**, **hero device**,
**act-sequence shape**, **close pattern**, **signature move**.

Dimension 6 is free, because a signature move is unique by definition. So the
gate really asks for three more out of the remaining five, and a build that
changes only grammar and world will fail it.

---

## The registry

| Build | Grammar | Nav treatment | Hero device | Act-sequence shape | Close pattern | Signature move | World | Port |
|---|---|---|---|---|---|---|---|---|
| sense3 | Live surface | Fixed face index (vertical column on desktop, horizontal strip above a status bar on a phone), clickable, parks the scroll act at the chosen face. Bottom status strip carries live state plus the one action, and the action stands down once the close is on screen | Motionless CSS object on a flow act, pointer-driven only. No pinning, no media, no scroll linkage at all | 6 acts, `flow > pin > flow > pin > pan > pin`, 12.7vh. Peak at act 2 with a 4.2 span against 3.0 for the next largest | Greet-and-hold pinned act carrying a working configurator: six slot controls, a finish choice, a text field and the submit. Footer inside the stage | **Six faces, six laws.** Each face of the cube obeys a different physical rule under the pointer (detents, inertia, damped compression, passive displacement, resisted travel, bistable throw) and the cursor ring changes shape per law | Cool graphite instrument ground, bone ink, one warm amber. CSS-drawn object, declared as such on the page. No photography, no generated imagery | Desktop 1440, phone 390, reduced motion. All three green |

*(one row: the first build. From the second onwards, this table is the
constraint.)*

---

## What is taken

Add a bullet here whenever a build claims something a later build should avoid
reusing: a grammar, a nav treatment, a close pattern, a signature move, an
act-count-and-length band. The shared columns are what the next build inherits
as a constraint, so writing them down is the whole point.

- **Live surface** as a grammar, used for a *physical* product rather than
  software. The next build reusing it needs a different reason than "the page
  behaves like the thing".
- **A face index plus a status strip** as the entire chrome, with no marketing
  bar anywhere.
- **A motionless, pointer-only hero.** "Still when ignored, responsive when
  touched" as the opening act rather than as a detail.
- **A configurator as the close**, with the build code derived live from state
  the visitor set earlier in the page.
- **Per-surface pointer physics** as a signature move. A later build may not
  claim "each element reacts differently to the cursor" as its own bespoke move.
- **The 6-act `flow > pin > flow > pin > pan > pin` shape at ~12.7vh.**
- **Cool graphite with a single warm amber**, on a CSS-drawn object world.

---

## Appending a row

After shipping, add one line to the table and one bullet to **What is taken** if
the build claimed something new. Fill every column. Say what the build shares
with existing rows.

Rows are append-only. A build that has been superseded stays in the table,
because the space it occupies is still occupied.

---

## Worked example

The skill's author kept a registry of twelve builds across eight page grammars.
If you want to see what a filled-in table looks like, and which shapes tend to
collide, read `EXAMPLES.md` in the scrollcraft repository. Treat it as
illustration only: those rows are somebody else's builds and they do **not**
constrain yours.
