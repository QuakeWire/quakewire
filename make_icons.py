"""Generate the QuakeWire PWA app icons into assets/icons/.

Design: dark navy (#10243e, the site header colour) rounded square with a
white seismograph waveform polyline across the middle. Drawn at 4x and
downscaled for crisp edges. Run once (or whenever the design changes);
the PNGs are committed and build.py copies assets/ into dist/ verbatim.

    python3 make_icons.py
"""
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "assets", "icons")

NAVY = (16, 36, 62, 255)        # #10243e
WHITE = (255, 255, 255, 255)
SS = 4                          # supersampling factor

# Seismograph trace in unit space: quiet, a small tremor, the main shock
# cluster, then quiet again.
TRACE = [
    (0.00, 0.50), (0.16, 0.50), (0.22, 0.44), (0.27, 0.57),
    (0.32, 0.50), (0.40, 0.50), (0.45, 0.30), (0.49, 0.68),
    (0.52, 0.16), (0.56, 0.80), (0.59, 0.38), (0.63, 0.55),
    (0.67, 0.50), (0.78, 0.50), (0.84, 0.45), (0.90, 0.53),
    (1.00, 0.50),
]


def draw_icon(size, path, *, bleed=False, span=0.84):
    """span = fraction of the canvas width the waveform spans (maskable
    icons keep the art inside the central safe zone)."""
    s = size * SS
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if bleed:
        d.rectangle([0, 0, s, s], fill=NAVY)
    else:
        inset = round(s * 0.035)
        radius = round(s * 0.19)
        d.rounded_rectangle([inset, inset, s - inset, s - inset],
                            radius=radius, fill=NAVY)
    x0 = s * (1 - span) / 2
    w = s * span
    pts = [(x0 + fx * w, fy * s) for fx, fy in TRACE]
    d.line(pts, fill=WHITE, width=max(2, round(s * 0.042)), joint="curve")
    img = img.resize((size, size), Image.LANCZOS)
    img.save(path, "PNG")
    print("wrote", path, img.size)


def main():
    os.makedirs(OUT, exist_ok=True)
    draw_icon(192, os.path.join(OUT, "icon-192.png"))
    draw_icon(512, os.path.join(OUT, "icon-512.png"))
    # Maskable: full-bleed background, art kept in the safe zone.
    draw_icon(512, os.path.join(OUT, "icon-maskable-512.png"),
              bleed=True, span=0.66)
    # Apple touch icon: full bleed (iOS applies its own corner mask).
    draw_icon(180, os.path.join(OUT, "apple-touch-icon.png"), bleed=True)


if __name__ == "__main__":
    main()
