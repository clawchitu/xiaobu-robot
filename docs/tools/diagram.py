"""很小的框图工具：用 PIL 画方框、箭头、分组。只画工程框图，不画角色。"""
from PIL import Image, ImageDraw, ImageFont

S = 2  # 2x 渲染，字更清楚
FONT = "/System/Library/Fonts/Hiragino Sans GB.ttc"

PALETTE = {
    "pi": ("#E8F0FB", "#3B6FB6"),
    "esp": ("#E6F4EC", "#2E8B57"),
    "power": ("#FDF1DC", "#C07A12"),
    "cloud": ("#F0EAF8", "#7A5AA6"),
    "act": ("#F4F4F2", "#6B6B66"),
    "warn": ("#FCE9E6", "#C0392B"),
    "plain": ("#FFFFFF", "#8A8A85"),
    "ink": "#22262B",
    "muted": "#5F666D",
    "line": "#4A5058",
}


def font(size, bold=False):
    return ImageFont.truetype(FONT, int(size * S), index=2 if bold else 0)


class Diagram:
    def __init__(self, w, h, title=None):
        self.w, self.h = w, h
        self.im = Image.new("RGB", (w * S, h * S), "#FFFFFF")
        self.d = ImageDraw.Draw(self.im)
        if title:
            self.text(24, 18, title, size=20, bold=True, anchor="la")

    def text(self, x, y, s, size=13, bold=False, fill=None, anchor="mm", spacing=5):
        self.d.multiline_text((x * S, y * S), s, font=font(size, bold), fill=fill or PALETTE["ink"],
                              anchor=anchor, align="center" if anchor[0] == "m" else "left", spacing=spacing * S)

    def box(self, x, y, w, h, label, kind="plain", size=13, bold=False, sub=None, sub_size=11, r=8):
        fill, outline = PALETTE[kind]
        self.d.rounded_rectangle([x * S, y * S, (x + w) * S, (y + h) * S], radius=r * S, fill=fill,
                                 outline=outline, width=int(1.5 * S))
        if sub:
            n_main = label.count("\n") + 1
            n_sub = sub.count("\n") + 1
            total = n_main * (size + 5) + n_sub * (sub_size + 4)
            top = y + (h - total) / 2
            self.text(x + w / 2, top + n_main * (size + 5) / 2, label, size=size, bold=bold)
            self.text(x + w / 2, top + n_main * (size + 5) + n_sub * (sub_size + 4) / 2 + 1, sub, size=sub_size,
                      fill=PALETTE["muted"], spacing=4)
        else:
            self.text(x + w / 2, y + h / 2, label, size=size, bold=bold)
        return (x, y, w, h)

    def group(self, x, y, w, h, title, kind="plain", size=13):
        fill, outline = PALETTE[kind]
        self.d.rounded_rectangle([x * S, y * S, (x + w) * S, (y + h) * S], radius=12 * S, fill=None,
                                 outline=outline, width=int(1.5 * S))
        tw = self.d.textlength(title, font=font(size, True)) / S
        self.d.rectangle([(x + 14) * S, (y - 10) * S, (x + 26 + tw) * S, (y + 10) * S], fill="#FFFFFF")
        self.text(x + 20, y, title, size=size, bold=True, fill=outline, anchor="lm")

    def line(self, pts, color=None, width=1.6, dash=False):
        color = color or PALETTE["line"]
        pts = [(px * S, py * S) for px, py in pts]
        if not dash:
            self.d.line(pts, fill=color, width=int(width * S), joint="curve")
        else:
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                L = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
                n = max(1, int(L / (9 * S)))
                for i in range(n):
                    if i % 2 == 0:
                        a, b = i / n, min(1, (i + 1) / n)
                        self.d.line([(x1 + (x2 - x1) * a, y1 + (y2 - y1) * a), (x1 + (x2 - x1) * b, y1 + (y2 - y1) * b)],
                                    fill=color, width=int(width * S))

    def arrow(self, pts, label=None, color=None, both=False, dash=False, label_pos=None, size=11, width=1.6):
        color = color or PALETTE["line"]
        self.line(pts, color, width, dash)
        self._head(pts[-2], pts[-1], color)
        if both:
            self._head(pts[1], pts[0], color)
        if label:
            if label_pos is None:
                i = (len(pts) - 1) // 2
                (x1, y1), (x2, y2) = pts[i], pts[i + 1]
                label_pos = ((x1 + x2) / 2, (y1 + y2) / 2)
            lx, ly = label_pos
            f = font(size)
            lines = label.split("\n")
            tw = max(self.d.textlength(t, font=f) for t in lines) / S
            th = len(lines) * (size + 4)
            self.d.rectangle([(lx - tw / 2 - 3) * S, (ly - th / 2 - 1) * S, (lx + tw / 2 + 3) * S, (ly + th / 2 + 1) * S],
                             fill="#FFFFFF")
            self.text(lx, ly, label, size=size, fill=PALETTE["muted"], spacing=4)

    def _head(self, p1, p2, color):
        import math
        x1, y1 = p1
        x2, y2 = p2
        ang = math.atan2(y2 - y1, x2 - x1)
        L, Wd = 9, 4.2
        pts = [(x2, y2),
               (x2 - L * math.cos(ang) + Wd * math.sin(ang), y2 - L * math.sin(ang) - Wd * math.cos(ang)),
               (x2 - L * math.cos(ang) - Wd * math.sin(ang), y2 - L * math.sin(ang) + Wd * math.cos(ang))]
        self.d.polygon([(px * S, py * S) for px, py in pts], fill=color)

    def circle(self, x, y, r, fill="#FFFFFF", outline=None, width=1.6):
        outline = outline or PALETTE["line"]
        self.d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=fill, outline=outline, width=int(width * S))

    def save(self, path):
        self.im.save(path, optimize=True)
        print("saved", path, self.im.size)
