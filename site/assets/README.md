# Swapping the placeholder product visuals for real photography

Every cube on this page is a CSS object standing in for product photography.
There are five of them: hero, meet, build, offer and final.

## The quickest swap

Each one is `<div class="cube cube--lg" data-cube="hero"></div>`. To use a photo
instead, replace that element with an image and give it the same slot name:

```html
<img class="cube cube--lg" data-cube="hero" src="assets/cube-hero.webp"
     width="1200" height="1200" alt="A Sense³ cube in coral with six faces fitted">
```

Then delete the matching entry from the `$$('[data-cube]')` loop in `app.js`, or
leave it: the script skips any `[data-cube]` element that is not a `<div>` it
can paint into. The tilt-toward-cursor effect keeps working either way, because
it is bound to the `[data-tilt]` wrapper, not to the cube.

## What to shoot

| Slot | Shot | Notes |
|---|---|---|
| `hero` | Three-quarter, whole product | The one that has to sell it. Square crop, generous margin |
| `meet` | Three-quarter, slightly closer | The hotspots sit at 16%/14%, 20%/22% and 30%/12%; move them in `styles.css` (`.hot--a/b/c`) to match your shot |
| `build` | Straight on, neutral | Ideally one photo per shell colour, swapped by the configurator |
| `offer` | Packshot on white | This is the product card, so keep it clean |
| `final` | Anything warm | Last thing they see |

Square, 1:1, at least 1200px. Keep the background transparent or very light;
the page draws its own coloured wash behind each shot.

## Per-colour photography

If you shoot every shell colour, name them `assets/cube-<shell-id>.webp` using
the ids from the `PRODUCT.shells` array in `app.js` (`coral`, `marigold`, and so
on), and the configurator can swap the `src` instead of recolouring the CSS.
