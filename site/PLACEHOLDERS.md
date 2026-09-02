# Placeholder content, and where to replace it

This is a draft build. Every commercial fact on the page is scaffolding, shaped
after a comparable product so the site reads and behaves like a real shop. None
of it is a verified Sense³ figure.

It lives in exactly two places.

## 1 · `app.js` — the `PRODUCT` and `FACES` blocks

At the top of the file, inside the marked `PLACEHOLDER COMMERCIAL DATA` block.
Change a value here and every place it appears on the page follows, because the
configurator, the six-sides cards and the cube all read from it.

| What | Currently | Where it shows |
|---|---|---|
| `basePrice` | `24.00` | Configurator total, offer card |
| `shells` | 9 colours | Configurator swatches, cube colour |
| `FACES[].name` | Click, Roll, Press, Texture, Glide, Switch | Cube, six-sides cards, configurator slots |
| `FACES[].does` | One line each | Six-sides cards |
| `FACES[].kind` | Sensory category | Six-sides cards |
| `FACES[].best` | When to reach for it | Six-sides cards |

**If the real mechanisms differ, change them here and the whole page updates.**
Adding or removing a face works too, though the copy says "six" in several
places, so grep for it if you change the count.

## 2 · `index.html` — everything marked `data-ph`

Grep for `data-ph` to find all of them at once:

```bash
grep -n 'data-ph=' index.html
```

| Marker | Currently | Note |
|---|---|---|
| `price`, `price-from`, `price-from-2` | `$24` | Keep in step with `PRODUCT.basePrice` |
| `colour-count`, `-2`, `-3` | `14` | Keep in step with `PRODUCT.shells.length` |
| `donated`, `donated-2` | `500+` | **A public claim.** Use a real number or cut the section |
| `material`, `material-2`, `spec-material` | PETG | |
| `spec-dimensions`, `spec-weight`, `spec-finish`, `spec-cleaning`, `spec-age` | Approximations | |
| `free-shipping-threshold`, `badge-*`, `faq-shipping`, `faq-returns` | Shipping and returns terms | **Legally binding once live** |
| `giving-model`, `giving-model-2` | 1:1 donation | **A public claim** |
| `quote-1/2/3` and `-by` | Three quotes | **Currently labelled as placeholders on the page.** Replace with real, attributable customer quotes or delete the section |
| `contact-email`, `contact-social`, `contact-wholesale` | `hello@sensecubed.com`, `@sensecubed` | Not registered |
| `availability` | "provisional" note | Remove once options are final |

## 3 · The team section

`app.js` → the `TEAM` array, at the end of the placeholder block.

Add a person by adding an object. Nothing else needs touching: the cards, the
initials fallback, the profile disclosure and the responsive grid are all
generated from the data.

```js
{
  name:        'Jane Doe',                              // required
  role:        'CRDO',                                  // required, the abbreviation
  fullRole:    'Chief Research & Development Officer',  // required
  email:       'jane@example.com',                      // optional
  affiliation: 'University of Toronto',                 // optional
  department:  'Department of Psychology',              // optional
  photo:       'assets/team/jane.webp',                 // optional, square, 128px+
  profileLink: 'https://example.com/jane',              // optional
  bio:         'One or two sentences.'                  // optional
}
```

Every optional field is independently optional, and the card adapts rather than
showing an empty label:

| Omitted | What happens |
|---|---|
| `photo` | Initials in the group's colour, derived from the name |
| `email` | No email row |
| `affiliation` / `department` | No affiliation block; either can appear alone |
| `bio` and `profileLink` | No "View profile" button at all |
| all of them | A clean name-and-role card, shorter than its neighbours |

**Groups.** Add one by adding an object to `TEAM` with `id`, `title`, optional
`blurb`, an `accent` and an `accentInk` (a dark companion for text on paper).
It gets its own heading and grid. Roles are free text, so `Research Team`,
`Research & Development Team` or anything else works without code changes.

**Placeholder people.** All nine are stand-ins and every address is on
`example.com`, a reserved domain that can never receive mail. Replace them
before launch, and delete anyone you do not have permission to name.

## 4 · Product imagery

Every cube is CSS, drawn from the page's own colour tokens. See
`assets/README.md` for the swap-in convention: the shots sit in named slots and
a real photo drops into each one without touching layout.

## Before this goes live

- Replace or delete the three quotes. They currently say on their face that they
  are placeholders, which is honest in a draft and wrong in production.
- Replace or delete the `500+` donated figure and the 1:1 giving claim.
- Confirm the shipping, returns and free-shipping terms, which become promises.
- Replace the nine placeholder team members and their `example.com` addresses.
- Remove the draft line in the footer (`.foot__draft`).
- Point `Continue to checkout` and `Build Your Cube` at a real cart or form.
  They are currently in-page anchors.
