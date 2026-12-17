# Deny Everything: The Cat on the Keyboard

![make.fun](https://img.shields.io/badge/make.fun-bounty-7c3aed)
![Python](https://img.shields.io/badge/python-3-stdlib_only-3776ab)
![License: MIT](https://img.shields.io/badge/license-MIT-green)

Entry for the make.fun bounty **Deny Everything: The Cat on the Keyboard**:
https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7

A huge orange cat sits squarely ON the keyboard, one paw planted on the glowing
red ENTER key, the other raised in a shrug, halo tilted, eyes wide with
innocence — while the screen behind it glows with `ASDFGHJKL;;` and a big green
**SENT!** stamp. A popped-off keycap flies through the air. It wasn't him.

## Run

```sh
python3 main.py   # writes /output/entry.png (1024x1024, pure stdlib)
```

The picture is drawn by a small supersampling rasterizer in `main.py`
(scanline ellipses, rounded rects, polygons and a 5x7 bitmap font) — no
third-party packages, no network.
