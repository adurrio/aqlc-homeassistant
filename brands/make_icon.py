"""Generate the AQLC integration brand icon/logo with Pillow (no SVG needed).

Design: an aquarium LED fixture casting four light beams in the device's four
channel colours (White, WFS/amber, Blue, Red) onto water, in a rounded tile.

Outputs (home-assistant/brands sizes):
  icon.png       256x256
  icon@2x.png    512x512
  logo.png       ~ 512x256 wordmark
  logo@2x.png    ~1024x512 wordmark
  icon_preview.png  256 on transparent (same as icon)
"""

from __future__ import annotations

import math

from PIL import Image, ImageDraw, ImageFont, ImageFilter

# Icon beam palette in WRGB order: Warm-white, Red, Green, Blue.
# (Aesthetic for the logo; not the device's actual channel order.)
CH = [(255, 241, 214), (255, 77, 77), (60, 205, 115), (58, 123, 255)]

SS = 4  # supersample factor


def lerp(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(len(a)))


def rounded_mask(size, radius):
    m = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=255)
    return m


def render_icon(out_size: int) -> Image.Image:
    S = out_size * SS
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))

    # --- background vertical gradient (teal -> deep navy) ---
    top = (13, 64, 82)      # #0d4052
    bot = (7, 20, 54)       # #071436
    bg = Image.new("RGBA", (S, S))
    bp = bg.load()
    for y in range(S):
        c = lerp(top, bot, y / (S - 1))
        row = (c[0], c[1], c[2], 255)
        for x in range(S):
            bp[x, y] = row
    img = Image.alpha_composite(img, bg)

    # --- light beams (behind the bar visually, above water) ---
    bar_x0, bar_x1 = 0.17 * S, 0.83 * S
    bar_w = bar_x1 - bar_x0
    y0 = 0.30 * S      # beams start just under the bar
    y1 = 0.82 * S      # beams fade into the water line
    htop = 0.050 * S
    hbot = 0.090 * S
    beams = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    for i, col in enumerate(CH):
        cx = bar_x0 + (i + 0.5) * (bar_w / 4)
        layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        d.polygon(
            [(cx - htop, y0), (cx + htop, y0), (cx + hbot, y1), (cx - hbot, y1)],
            fill=(col[0], col[1], col[2], 255),
        )
        # vertical alpha gradient: bright near lamp, fades downward.
        # The warm-white beam (index 0) reads dim on a dark background,
        # so give it a higher top alpha.
        top_a = 215 if i == 0 else 170
        amask = Image.new("L", (S, S), 0)
        ap = amask.load()
        for y in range(int(y0), int(y1) + 1):
            t = (y - y0) / (y1 - y0)
            a = int(top_a * (1 - t) + 14)
            line = max(0, min(255, a))
            for x in range(S):
                ap[x, y] = line
        layer.putalpha(Image.composite(layer.getchannel("A"), amask, layer.getchannel("A").point(lambda v: 255 if v else 0)))
        beams = Image.alpha_composite(beams, layer)
    beams = beams.filter(ImageFilter.GaussianBlur(radius=S * 0.004))
    img = Image.alpha_composite(img, beams)

    # --- water surface waves near the bottom ---
    wave = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    wd = ImageDraw.Draw(wave)
    for k, (wy, alpha, amp) in enumerate([(0.80, 150, 0.018), (0.875, 90, 0.014)]):
        pts = []
        for xi in range(0, S + 1, max(1, S // 240)):
            x = xi
            y = wy * S + math.sin((xi / S) * math.pi * 4 + k) * amp * S
            pts.append((x, y))
        wd.line(pts, fill=(120, 200, 225, alpha), width=max(2, int(S * 0.006)))
    img = Image.alpha_composite(img, wave)

    # --- LED fixture bar ---
    bar = ImageDraw.Draw(img)
    by0, by1 = 0.235 * S, 0.30 * S
    bar.rounded_rectangle(
        [bar_x0, by0, bar_x1, by1], radius=(by1 - by0) / 2,
        fill=(236, 240, 244, 255),
    )
    # four colour pips on the underside of the bar
    pip_r = 0.021 * S
    for i, col in enumerate(CH):
        cx = bar_x0 + (i + 0.5) * (bar_w / 4)
        cy = by1 - pip_r * 0.5
        bar.ellipse([cx - pip_r, cy - pip_r, cx + pip_r, cy + pip_r],
                    fill=(col[0], col[1], col[2], 255))
    # small hanger line to top
    bar.line([S * 0.5, 0.14 * S, S * 0.5, by0], fill=(236, 240, 244, 200),
             width=max(2, int(S * 0.008)))

    # --- clip to rounded tile ---
    mask = rounded_mask(S, int(S * 0.22))
    img.putalpha(mask)

    # subtle inner border
    bd = ImageDraw.Draw(img)
    bd.rounded_rectangle([1, 1, S - 2, S - 2], radius=int(S * 0.22),
                         outline=(255, 255, 255, 40), width=max(2, int(S * 0.006)))

    return img.resize((out_size, out_size), Image.LANCZOS)


def render_logo(w: int, h: int) -> Image.Image:
    # Render at 2x and downscale so the wordmark (incl. the Q tail) stays crisp.
    s = 2
    W, H = w * s, h * s
    icon = render_icon(H)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    img.alpha_composite(icon, (0, 0))
    d = ImageDraw.Draw(img)
    text = "AQLC"
    size = int(H * 0.5)
    font = None
    for path in [
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/Arial.ttf",
    ]:
        try:
            font = ImageFont.truetype(path, size)
            break
        except OSError:
            continue
    if font is None:
        font = ImageFont.load_default()
    tx = int(H * 1.12)
    bbox = d.textbbox((0, 0), text, font=font)
    ty = (H - (bbox[3] - bbox[1])) // 2 - bbox[1]
    # Medium teal-blue reads on both light and dark backgrounds.
    d.text((tx, ty), text, font=font, fill=(43, 108, 163, 255))
    sub = "Aquarium Light Controller"
    try:
        sfont = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", int(H * 0.14))
    except OSError:
        try:
            sfont = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", int(H * 0.14))
        except OSError:
            sfont = font
    d.text((tx + 4, ty + int(size * 0.95)), sub, font=sfont, fill=(150, 180, 200, 255))
    return img.resize((w, h), Image.LANCZOS)


def main():
    here = __file__.rsplit("\\", 1)[0].rsplit("/", 1)[0]
    base = here
    render_icon(256).save(f"{base}/icon.png")
    render_icon(512).save(f"{base}/icon@2x.png")
    render_logo(760, 256).save(f"{base}/logo.png")
    render_logo(1520, 512).save(f"{base}/logo@2x.png")
    print("wrote icon.png, icon@2x.png, logo.png, logo@2x.png to", base)


if __name__ == "__main__":
    main()
