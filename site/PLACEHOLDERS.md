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

## 3 · Product imagery

Every cube is CSS, drawn from the page's own colour tokens. See
`assets/README.md` for the swap-in convention: the shots sit in named slots and
a real photo drops into each one without touching layout.

## Before this goes live

- Replace or delete the three quotes. They currently say on their face that they
  are placeholders, which is honest in a draft and wrong in production.
- Replace or delete the `500+` donated figure and the 1:1 giving claim.
- Confirm the shipping, returns and free-shipping terms, which become promises.
- Remove the draft line in the footer (`.foot__draft`).
- Point `Continue to checkout` and `Build Your Cube` at a real cart or form.
  They are currently in-page anchors.
