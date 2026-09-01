# Swapping real product visuals in

Every cube face on this page is drawn in CSS, and the page says so on its face
(the hero caption and the footer both state it). Nothing here is a render
pretending to be a photograph.

When real renders or photography exist, they drop in without touching layout.

## The art slot

Each face carries an empty art layer and a `data-art` attribute:

```html
<div class="face face--click" data-face="0" data-art=""><div class="art"></div></div>
```

`.art` is `position: absolute; inset: 0; background-size: cover` and is hidden
while `data-art` is empty. To use a real image for a face, set the attribute and
the background:

```html
<div class="face face--click" data-face="0" data-art="assets/face-click.webp">
  <div class="art" style="background-image:url('assets/face-click.webp')"></div>
</div>
```

Faces are generated in `site.js` (`buildCube`), so the one edit that covers all
three cubes is in the `FACES` array: add an `art` key and read it there.

## What each file should be

| File | Face | Shape | Notes |
|---|---|---|---|
| `face-click.webp` | Click | square, 1:1 | Straight on, no perspective. The mechanism is drawn over it by CSS, so leave the centre uncluttered |
| `face-roll.webp` | Roll | square, 1:1 | As above |
| `face-press.webp` | Press | square, 1:1 | As above |
| `face-texture.webp` | Texture | square, 1:1 | As above |
| `face-glide.webp` | Glide | square, 1:1 | As above |
| `face-switch.webp` | Switch | square, 1:1 | As above |

Square, shot or rendered flat on, because a face is a face of a cube here and
any baked perspective will fight the CSS transform.

## What must not change

- **The mechanisms stay as markup.** They are interactive: an image of a dial
  cannot be turned. Art goes *behind* the mechanism, as the face's material.
- **No text baked into an image.** Every word on this page is real markup, which
  is what makes it selectable, translatable and sharp.
- **No invented figures.** The specification panel is written in words on
  purpose. When real measurements exist they can replace those words, and only
  then does a number belong on this page.
