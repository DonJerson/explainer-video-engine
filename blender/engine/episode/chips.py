"""Small 2D overlays in the V1 'ILLUSTRATIVE SCALE' chip style (dark pill, amber tick)."""
from PIL import Image, ImageDraw

from engine.editorial import face

PILL = (9, 19, 31, 203)
AMBER = "#FFBB4C"


def tag_chip(width, text, y=167):
    """Top-right label, e.g. SIMPLIFIED or ILLUSTRATIVE SCALE."""
    s = width / 1080
    q = lambda x: round(x * s)
    layer = Image.new("RGBA", (width, round(width * 16 / 9)))
    d = ImageDraw.Draw(layer)
    f = face(q(24), 730)
    tw = round(f.getlength(text))
    x, y = width - q(72), q(y)
    d.rounded_rectangle((x - tw - q(41), y - q(29), x + q(11), y + q(27)), radius=q(12), fill=PILL)
    d.rounded_rectangle((x - tw - q(26), y - q(11), x - tw - q(19), y + q(11)), radius=q(3), fill=AMBER)
    d.text((x - q(4), y), text, font=f, fill="#EFF5FF", anchor="rm")
    return layer


def counter_chip(width, spec, local):
    """Top-left time-lapse counter. spec = dict(unit, v=(v0, v1), run=(f0, f1), show=(a, b),
    optional meter=(label, m0, m1)). Returns None outside `show`; fades over 6 frames."""
    a, b = spec["show"]
    if not a <= local <= b:
        return None
    s = width / 1080
    q = lambda x: round(x * s)
    layer = Image.new("RGBA", (width, round(width * 16 / 9)))
    d = ImageDraw.Draw(layer)
    fade = min(1, (local - a) / 6, (b - local) / 6)
    u = min(1, max(0, (local - spec["run"][0]) / (spec["run"][1] - spec["run"][0])))
    v0, v1 = spec["v"]
    value = min(v1, max(v0, int(v0 + (v1 - v0) * u + .5 * (u > 0))))
    small, big = face(q(30), 730), face(q(84), 900)
    x, y = q(64), q(150)
    w = q(36) + max(small.getlength(spec["unit"]), big.getlength(str(v1))) + q(40)
    h = q(150)
    if "meter" in spec:
        w, h = max(w, q(340)), q(176)
    d.rounded_rectangle((x, y, x + w, y + h), radius=q(18), fill=PILL)
    d.rounded_rectangle((x + q(18), y + q(22), x + q(25), y + q(44)), radius=q(3), fill=AMBER)
    d.text((x + q(36), y + q(33)), spec["unit"], font=small, fill="#EFF5FF", anchor="lm")
    d.text((x + q(34), y + q(106)), str(value), font=big, fill="#FFEC15", anchor="lm",
           stroke_width=q(3), stroke_fill="#0A0C10")
    if "meter" in spec:
        label, m0, m1 = spec["meter"]
        frac = m0 + (m1 - m0) * u
        bx0, bx1, by = x + q(150), x + w - q(22), y + q(110)
        d.text((bx0, y + q(66)), label, font=face(q(20), 730), fill="#BFD3E6", anchor="lm")
        d.rounded_rectangle((bx0, by - q(9), bx1, by + q(9)), radius=q(9), fill=(255, 255, 255, 46))
        d.rounded_rectangle((bx0, by - q(9), bx0 + max(q(18), (bx1 - bx0) * frac), by + q(9)), radius=q(9), fill="#5FE08A")
    if fade < 1:
        layer.putalpha(layer.getchannel("A").point(lambda p: round(p * fade)))
    return layer
