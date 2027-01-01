"""glasses.png (Blender render) -> assets/glasses.png, assets/app.ico, assets/splash.png"""
import sys
from PIL import Image, ImageDraw, ImageFilter
src = Image.open(sys.argv[1]).convert("RGBA")
g = src.crop(src.getbbox())
g.save("assets/glasses.png")
S = 1024


def tile(pad, grow):
    m = Image.new("L", (S, S), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, S - 1, S - 1), 220, fill=255)
    bg = Image.new("RGBA", (S, S))
    d = ImageDraw.Draw(bg)
    for y in range(S):
        k = y / S
        d.line((0, y, S, y), fill=(int(252 - 34 * k), int(250 - 38 * k), int(248 - 42 * k), 255))
    w = S - pad * 2
    q = g.resize((w, int(w * g.height / g.width * grow)), Image.LANCZOS)
    x, y = pad, (S - q.height) // 2
    sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    sh.paste((60, 10, 6, 120), (x, y + 46), q.getchannel("A"))
    bg.alpha_composite(sh.filter(ImageFilter.GaussianBlur(26)))
    bg.alpha_composite(q, (x, y))
    bg.putalpha(m)
    return bg


big, small = tile(64, 1.0), tile(18, 1.25)
ims = [(small if s <= 32 else big).resize((s, s), Image.LANCZOS) for s in (16, 20, 24, 32, 40, 48, 64, 128, 256)]
ims[-1].save("assets/app.ico", sizes=[i.size for i in ims], append_images=ims[:-1])
big.save("assets/icon.png")
# the glasses are deliberately not on the startup card: the intro reveals them
from PIL import ImageFont
sp = Image.new("RGB", (460, 130), (10, 11, 14))
d = ImageDraw.Draw(sp)
f = ImageFont.truetype("assets/fonts/ChakraPetch-Bold.ttf", 24)
d.text((230, 52), "TERMINATOR POV AI", font=f, fill=(238, 240, 244), anchor="mm")
sp.save("assets/splash.png")
