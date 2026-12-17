"""English copies of product diagrams that carry Korean labels (2026-12-17).

Each Korean label is painted over with the colour around it and, where it carries meaning, redrawn in English.
Output: assets/optimized/<name>-en.webp; scripts/india_nav.py points /en/ pages at it.
Run: python3 scripts/en_diagrams.py deploy/site   (only needed when a source diagram changes)
"""
import os
import sys
from collections import Counter

from PIL import Image, ImageDraw, ImageFont

F = "/usr/share/fonts/truetype/dejavu/"
DARK, GREY = (40, 40, 40), (120, 120, 120)

LAMP = [((135, 63, 268, 82), "Overall length", 13, "c"), ((140, 95, 258, 110), "Arc length", 13, "c"),
        ((70, 170, 172, 201), "Ceramic base", 12, "l"), ((226, 156, 321, 192), "Lamp diameter", 12, "c"),
        ((26, 208, 100, 241), "Lead wire", 12, "l"), ((298, 208, 392, 226), "Electrode", 12, "l")]


def shift(ops, dx, dy):
    return [((a + dx, b + dy, c + dx, d + dy), *rest) for (a, b, c, d), *rest in ops]


def tiny(*boxes):   # small Korean glosses under English words: erase only
    return [(b, None) for b in boxes]


SPEC = {
    "c77ee9ff85ba": LAMP,
    "eecdd735b6b6": shift(LAMP, 0, 10),
    "0e26dec4d851": shift(LAMP, 14, 3),
    "40299160bc58": shift(LAMP, 14, 3),
    "17f43c622925": [((62, 44, 142, 60), "Base", 12, "l"), ((238, 52, 306, 69), "Tube diameter", 12, "c"),
                     ((290, 135, 410, 153), "Arc length", 13, "c"), ((290, 163, 412, 181), "Overall length", 13, "c")],
    "04f71555f0b7": [((198, 47, 250, 65), None), ((360, 47, 476, 66), "Total length", 13, "c"), ((330, 76, 474, 93), "Heated length", 13, "c"),
                     ((534, 76, 582, 93), None), ((108, 183, 172, 198), None), ((415, 194, 490, 211), None),
                     ((185, 336, 570, 356), "① Ceramic base   ② Molybdenum ribbon   ③ Support frame   ④ SiC filament   ⑤ Quartz tube", 11, "c")],
    "26a8372c9a06": [((36, 33, 548, 53), "Electronic ballast: constant-current and constant-power control (for use on land and at sea)", 14, "l")],
    "e2c1977104c7": [((30, 37, 210, 56), "1) Module layout A (in series)", 13, "lb"), ((394, 37, 574, 56), "2) Module layout B (in parallel)", 13, "lb"),
                     ((30, 223, 244, 243), "3) Module layout C (series + parallel)", 13, "lb")],
    "a7c9c0169deb": [((42, 32, 246, 52), '1) MIR drying system: module type "M"', 12, "lb"), ((386, 32, 587, 53), '2) MIR drying system: chamber type "C"', 12, "lb"),
                     ((44, 277, 244, 297), '3) MIR drying system: door type "D"', 12, "lb"), ((330, 277, 643, 297), '4) Hybrid MIR drying system: hybrid type "H"', 12, "lb")]
                    + tiny((57, 110, 99, 119), (401, 113, 441, 122), (126, 174, 162, 182), (469, 178, 504, 187), (66, 354, 101, 362),
                           (225, 343, 260, 351), (66, 415, 101, 424), (204, 415, 240, 424), (446, 371, 479, 380), (491, 424, 525, 433),
                           (353, 377, 376, 385), (621, 377, 647, 385), (69, 459, 99, 469), (204, 459, 232, 469)),
    "76705cc73cfe": [((114, 71, 180, 88), "MIR module", 13, "l"), ((605, 191, 662, 209), "Width (W)", 13, "l"), ((592, 281, 649, 299), "Height (H)", 13, "l"),
                     ((217, 308, 283, 328), "Length (L)", 13, "c"), ((11, 439, 150, 458), "Model selection", 12, "lb"),
                     ((344, 483, 396, 501), "MIR module", 11, "l"), ((344, 500, 433, 517), "Lamp lines", 11, "l"), ((344, 518, 408, 535), "System length", 11, "l"),
                     ((344, 570, 431, 587), "Lamp arrangement", 11, "l"), ((455, 570, 574, 587), ": H (cross), C (along)", 11, "l"),
                     ((344, 588, 406, 605), "System type", 11, "l"), ((455, 588, 594, 605), ": M (module), C (chamber), D (door)", 11, "l"),
                     ((344, 605, 399, 622), "Number of modules", 11, "l")],
    "402502883153": [((15, 21, 259, 42), 'Hybrid MIR drying system: hybrid type "H"', 12, "lb"),
                     ((106, 194, 166, 206), "Cooling (Lc)", 10, "cg"), ((322, 194, 383, 206), "MIR zone (LM)", 10, "cg"), ((541, 194, 599, 206), "Pre-heat (LP)", 10, "cg"),
                     ((304, 210, 373, 223), "Total length (L)", 10, "cg"), ((15, 275, 153, 292), "Model selection", 12, "lb"),
                     ((352, 322, 403, 340), "MIR module", 11, "l"), ((352, 340, 437, 357), "Lamp lines", 11, "l"), ((352, 357, 416, 374), "System length", 11, "l"),
                     ((352, 408, 441, 425), "Lamp arrangement", 11, "l"), ((463, 408, 583, 425), ": H (cross), C (along)", 11, "l"),
                     ((352, 425, 416, 443), "System type", 11, "l"), ((463, 425, 546, 443), ": H (hybrid)", 11, "l"), ((352, 442, 406, 460), "Number of modules", 11, "l")],
    "2f4d31281ba9": [((211, 37, 301, 55), "<Cooling exhaust>", 12, "c"), ((74, 97, 163, 115), "<Module housing>", 12, "c"),
                     ((389, 174, 449, 192), "<Power supply>", 12, "c"), ((534, 199, 603, 218), "<MIR lamp>", 12, "c")],
    "a15dc6dea33d": [((224, 14, 436, 31), "Electromagnetic spectrum (MIR range: 2–6 µm)", 12, "c")],
}


def bg(im, box):
    """Most common colour on the box's border: the label's background."""
    a, b, c, d = box
    px = [im.getpixel((x, y)) for x in range(a, c) for y in (b, d - 1)] + [im.getpixel((x, y)) for y in range(b, d) for x in (a, c - 1)]
    return Counter(px).most_common(1)[0][0]


def make(src, ops, out):
    im = Image.open(src).convert("RGB")
    dr = ImageDraw.Draw(im)
    for box, *rest in ops:
        box = (max(0, box[0]), max(0, box[1]), min(im.width, box[2]), min(im.height, box[3]))
        dr.rectangle((box[0], box[1], box[2] - 1, box[3] - 1), fill=bg(im, box))
        if not rest or rest[0] is None:
            continue
        text, size, mode = rest
        font = ImageFont.truetype(F + ("DejaVuSans-Bold.ttf" if "b" in mode else "DejaVuSansCondensed.ttf" if size <= 11 else "DejaVuSans.ttf"), size)
        w = dr.textlength(text, font=font)
        cy = (box[1] + box[3]) / 2
        x = (box[0] + box[2] - w) / 2 if "c" in mode else box[0] + 2
        dr.text((x, cy), text, font=font, fill=GREY if "g" in mode else DARK, anchor="lm")
    im.save(out, "WEBP", quality=90)


def main(site):
    for name, ops in SPEC.items():
        src = os.path.join(site, "assets", "optimized", name + ".webp")
        make(src, ops, src[:-5] + "-en.webp")
    print(f"English diagrams: {len(SPEC)}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "deploy/site")
