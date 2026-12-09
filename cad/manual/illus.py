"""装配教程的出图工具：一张分步图 = 一个 Scene。

流程（三步，make_images.py 串起来）：
  1. 这里把每个零件（build123d 实体）变成三角网格，连同颜色、相机写到一个 .npz 加一个 .json；
  2. blender_render.py 在 Blender 里用正交相机出底图（透明背景，带描边）；
  3. 这里再用 PIL 把箭头、编号圈、标签画上去，存成最后的 PNG。

相机是正交的，所以“空间里的一点落在图上哪个像素”这里自己就能算，不用问 Blender。

零件的三种画法（state）：
  new    本步新装的：颜色鲜艳
  ctx    已经装好的：颜色淡化
  ghost  半透明：挡住视线又不能不画的东西
"""
import json
import math
import os
from dataclasses import dataclass, field

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1600, 1120                       # 底图像素
FONT_PATHS = ["/System/Library/Fonts/Hiragino Sans GB.ttc", "/System/Library/Fonts/STHeiti Medium.ttc",
              "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"]

# 每类零件一个底色（鲜艳的）。淡化的颜色由它往浅灰混出来
PALETTE = {
    "orange": (0.96, 0.52, 0.10), "blue": (0.16, 0.50, 0.90), "green": (0.20, 0.66, 0.36), "red": (0.88, 0.22, 0.20),
    "purple": (0.56, 0.36, 0.80), "teal": (0.05, 0.62, 0.66), "yellow": (0.95, 0.76, 0.10), "pink": (0.90, 0.38, 0.62),
    "gray": (0.50, 0.52, 0.56), "dark": (0.24, 0.26, 0.30), "steel": (0.62, 0.66, 0.72), "black": (0.10, 0.10, 0.12),
    "white": (0.93, 0.93, 0.91), "brown": (0.62, 0.42, 0.24), "brass": (0.84, 0.66, 0.22),
}
INK = (28, 32, 40)
ARROW = (214, 40, 40)
ARROW2 = (20, 96, 200)


def font(size, bold=False):
    for p in FONT_PATHS:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size, index=(2 if bold and "Hiragino" in p else 0))
            except Exception:
                return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def fade(rgb, k=0.55):
    """淡化：往浅灰混。"""
    g = (0.86, 0.87, 0.89)
    return tuple(c * (1 - k) + gc * k for c, gc in zip(rgb, g))


_MESH_CACHE = {}


def mesh_of(solid, tol=0.04, ang=0.25):
    """build123d 实体 → (顶点 Nx3, 三角 Mx3)。重复的顶点并掉，这样 Blender 里能平滑着色。"""
    key = id(solid.wrapped) if hasattr(solid, "wrapped") else id(solid)
    if key in _MESH_CACHE:
        return _MESH_CACHE[key][1:]
    vs, fs = solid.tessellate(tol, ang)
    v = np.array([(p.X, p.Y, p.Z) for p in vs], dtype=np.float64)
    f = np.array(fs, dtype=np.int64)
    if len(v) == 0:
        raise ValueError("空网格")
    rv = np.round(v / 1e-4).astype(np.int64)
    _, idx, inv = np.unique(rv, axis=0, return_index=True, return_inverse=True)
    v2 = v[idx]
    f2 = inv.reshape(-1)[f]
    ok = (f2[:, 0] != f2[:, 1]) & (f2[:, 1] != f2[:, 2]) & (f2[:, 0] != f2[:, 2])
    _MESH_CACHE[key] = (solid, v2.astype(np.float32), f2[ok].astype(np.int32))      # 留着 solid，id 才不会被别的对象占用
    return _MESH_CACHE[key][1:]


@dataclass
class Obj:
    name: str
    solid: object
    color: str = "gray"
    state: str = "ctx"
    offset: tuple = (0.0, 0.0, 0.0)
    alpha: float = 1.0
    fit: bool = True                      # 算取景范围时要不要算上它

    def verts(self):
        v, f = mesh_of(self.solid)
        return v + np.array(self.offset, dtype=np.float32), f

    def center(self, final=False):
        v, _ = mesh_of(self.solid)
        c = (v.min(axis=0) + v.max(axis=0)) / 2
        return c if final else c + np.array(self.offset)


@dataclass
class Scene:
    """一张图。view=(方位角, 仰角)：方位角从 +X 往 +Y 量，是“相机在哪边”；仰角是相机抬多高。"""
    key: str                               # 文件名（不带扩展名）
    view: tuple = (55.0, 25.0)
    objs: list = field(default_factory=list)
    arrows: list = field(default_factory=list)      # dict(p0, p1, color, width, label)
    labels: list = field(default_factory=list)      # dict(n, text, at, side)
    notes: list = field(default_factory=list)       # dict(text, at, dx, dy)：贴在图上的小字
    marks: list = field(default_factory=list)       # dict(kind="ok"/"no"/"ring", at)
    lines: list = field(default_factory=list)
    pad: tuple = (0.24, 0.24, 0.07, 0.07)           # 左右上下留白（放标签），占画面的比例
    zoom: float = 1.0
    up: tuple = (0.0, 0.0, 1.0)
    tag: str = ""                                   # 左上角的小标题
    size: tuple = (W, H)
    fit_pts: list = field(default_factory=list)     # 额外要框进画面的点
    shift: tuple = (0.0, 0.0)                       # 整体平移（像素）
    crop: bool = True                               # 出图后把上下多余的白边裁掉

    # ---- 往里加东西 ----
    def add(self, name, solid, color="gray", state="ctx", offset=(0, 0, 0), alpha=1.0, fit=True):
        o = Obj(name, solid, color, state, tuple(float(x) for x in offset), alpha, fit)
        self.objs.append(o)
        return o

    def arrow(self, p0, p1, color=ARROW2, width=13, label=None, curve=0.0, head=None, double=False, px=(0, 0)):
        """箭头，从 p0 指到 p1（空间里的点）。curve 不是 0 画成弧；double 两头都带尖（标尺寸用）；px 整体挪几个像素。"""
        self.arrows.append(dict(p0=tuple(float(v) for v in p0), p1=tuple(float(v) for v in p1), color=color, width=width, label=label,
                                curve=curve, head=head, double=double, px=px))

    def line(self, p0, p1, color=INK, width=3, px0=(0, 0), px1=(0, 0)):
        """细线（尺寸界线之类）。"""
        self.lines.append(dict(p0=tuple(float(v) for v in p0), p1=tuple(float(v) for v in p1), color=color, width=width, px0=px0, px1=px1))

    def move_arrow(self, obj, frac=(0.78, 0.12), shift=(0, 0, 0), **kw):
        """零件从拆开的位置（offset）移到装好的位置：沿这条路画箭头。"""
        c = obj.center(final=True) + np.array(shift)
        d = np.array(obj.offset)
        self.arrow(c + d * frac[0], c + d * frac[1], **kw)

    def label(self, n, text, at, side=None):
        """编号圈 + 文字，摆在左右留白里，用细线指到 at（空间里的点，或者一个 Obj）。"""
        if isinstance(at, Obj):
            at = at.center()
        self.labels.append(dict(n=n, text=text, at=tuple(float(x) for x in at), side=side))

    def note(self, text, at, dx=0, dy=0, color=INK, size=34, box=True):
        if isinstance(at, Obj):
            at = at.center()
        self.notes.append(dict(text=text, at=tuple(float(x) for x in at), dx=dx, dy=dy, color=color, size=size, box=box))

    def mark(self, kind, at, dx=0, dy=0, r=34):
        if isinstance(at, Obj):
            at = at.center()
        self.marks.append(dict(kind=kind, at=tuple(float(x) for x in at), dx=dx, dy=dy, r=r))

    # ---- 相机 ----
    def basis(self):
        """相机的三个方向。up 是画面里“朝上”的那根轴；方位角绕着它转，仰角是相机相对它抬多高。
        up=+Z 时方位角从 +X 往 +Y 量；up=+X 时从 +Y 往 +Z；up=+Y 时从 +Z 往 +X（负的 up 同理，第二根轴反过来）。"""
        az, el = math.radians(self.view[0]), math.radians(self.view[1])
        up = np.array(self.up, dtype=float)
        up /= np.linalg.norm(up)
        k = int(np.argmax(np.abs(up)))
        e1 = np.zeros(3)
        e1[(k + 1) % 3] = 1.0
        e1 = e1 - up * (e1 @ up)
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(up, e1)
        d = math.cos(el) * (math.cos(az) * e1 + math.sin(az) * e2) + math.sin(el) * up       # 从目标指向相机
        right = np.cross(up, d)
        if np.linalg.norm(right) < 1e-6:
            right = e2
        right /= np.linalg.norm(right)
        upv = np.cross(d, right)
        return d, right, upv

    def camera(self):
        """算正交相机：中心、每像素多少毫米。"""
        if hasattr(self, "_cam"):
            return self._cam
        d, right, upv = self.basis()
        pts = [o.verts()[0] for o in self.objs if o.fit]
        extra = [np.array(p, dtype=float) for p in self.fit_pts]
        for a in self.arrows:
            extra += [np.array(a["p0"], dtype=float), np.array(a["p1"], dtype=float)]
        if extra:
            pts.append(np.array(extra))
        P = np.vstack(pts)
        x, y = P @ right, P @ upv
        w, h = self.size
        l, r, t, b = self.pad
        sx = (x.max() - x.min()) / (w * (1 - l - r))
        sy = (y.max() - y.min()) / (h * (1 - t - b))
        mm_per_px = max(sx, sy, 1e-6) / self.zoom
        cx = (x.max() + x.min()) / 2 - (l - r) / 2 * w * mm_per_px - self.shift[0] * mm_per_px
        cy = (y.max() + y.min()) / 2 + (t - b) / 2 * h * mm_per_px + self.shift[1] * mm_per_px
        depth = P @ d
        center = right * cx + upv * cy + d * ((depth.max() + depth.min()) / 2)
        self._cam = dict(center=center, mm_per_px=mm_per_px, d=d, right=right, up=upv, dist=float(depth.max() - depth.min()) + 400.0)
        return self._cam

    def project(self, p):
        c = self.camera()
        q = np.array(p, dtype=float) - c["center"]
        w, h = self.size
        return (w / 2 + (q @ c["right"]) / c["mm_per_px"], h / 2 - (q @ c["up"]) / c["mm_per_px"])

    # ---- 第 1 步：写给 Blender ----
    def dump(self, d):
        c = self.camera()
        arrays, objs = {}, []
        for i, o in enumerate(self.objs):
            v, f = o.verts()
            arrays["v%d" % i], arrays["f%d" % i] = v, f
            base = PALETTE[o.color]
            if o.state == "new":
                rgb, line = base, 2.6
            elif o.state == "ghost":
                rgb, line = fade(base, 0.45), 1.4
            else:
                rgb, line = fade(base), 1.5
            alpha = o.alpha if o.state != "ghost" or o.alpha < 1 else 0.28
            objs.append(dict(name=o.name, key=i, rgb=rgb, alpha=alpha, line=line, state=o.state))
        np.savez(os.path.join(d, self.key + ".npz"), **arrays)
        spec = dict(key=self.key, size=self.size, objs=objs,
                    cam=dict(center=c["center"].tolist(), d=c["d"].tolist(), up=c["up"].tolist(), dist=c["dist"],
                             ortho=c["mm_per_px"] * max(self.size)))
        with open(os.path.join(d, self.key + ".json"), "w") as fh:
            json.dump(spec, fh, ensure_ascii=False)

    # ---- 第 3 步：画标注 ----
    def annotate(self, base_png, out_png):
        w, h = self.size
        S = 2                                                   # 放大一倍画，再缩回去，线条不毛
        img = Image.new("RGBA", (w, h), (255, 255, 255, 255))
        img.alpha_composite(Image.open(base_png).convert("RGBA"))
        img = img.resize((w * S, h * S), Image.LANCZOS)
        dr = ImageDraw.Draw(img)
        pr = lambda p: tuple(v * S for v in self.project(p))    # noqa: E731

        for ln in self.lines:
            (x0, y0), (x1, y1) = pr(ln["p0"]), pr(ln["p1"])
            dr.line([(x0 + ln["px0"][0] * S, y0 + ln["px0"][1] * S), (x1 + ln["px1"][0] * S, y1 + ln["px1"][1] * S)], fill=ln["color"], width=ln["width"] * S)
        for a in self.arrows:
            ox, oy = a["px"][0] * S, a["px"][1] * S
            (x0, y0), (x1, y1) = pr(a["p0"]), pr(a["p1"])
            q0, q1 = (x0 + ox, y0 + oy), (x1 + ox, y1 + oy)
            if a.get("double"):
                mid = ((q0[0] + q1[0]) / 2, (q0[1] + q1[1]) / 2)
                _arrow(dr, mid, q0, a["color"], a["width"] * S, 0.0, a.get("head"))
                _arrow(dr, mid, q1, a["color"], a["width"] * S, 0.0, a.get("head"))
                r = a["width"] * S * 0.5
                dr.ellipse((mid[0] - r, mid[1] - r, mid[0] + r, mid[1] + r), fill=a["color"])
            else:
                _arrow(dr, q0, q1, a["color"], a["width"] * S, a.get("curve", 0.0), a.get("head"))
            if a.get("label"):
                ln = math.hypot(q1[0] - q0[0], q1[1] - q0[1]) or 1.0
                back = 34 * S                                        # 圆牌放在箭尾后面一点，不挡箭头
                _badge(dr, (q0[0] - (q1[0] - q0[0]) / ln * back, q0[1] - (q1[1] - q0[1]) / ln * back), a["label"], a["color"], S)
        for m in self.marks:
            x, y = pr(m["at"])
            _mark(dr, (x + m["dx"] * S, y + m["dy"] * S), m["kind"], m["r"] * S)
        self._labels(dr, pr, S)
        for n in self.notes:
            x, y = pr(n["at"])
            _text_box(dr, (x + n["dx"] * S, y + n["dy"] * S), n["text"], font(n["size"] * S), n["color"], anchor="mm", box=n["box"])
        img = img.resize((w, h), Image.LANCZOS).convert("RGB")
        if self.crop:
            # 上下的白边裁掉（左右不动，标签栏的位置不变）；顶上给小标题留一条
            rows = np.where((np.asarray(img).min(axis=2) < 250).any(axis=1))[0]
            if len(rows):
                img = img.crop((0, max(0, rows[0] - 96), w, min(h, rows[-1] + 30)))
        if self.tag:
            dr = ImageDraw.Draw(img)
            f = font(30, True)
            bb = dr.textbbox((0, 0), self.tag, font=f)
            dr.rounded_rectangle((18, 16, 18 + bb[2] + 28, 66), 10, fill=(40, 46, 56))
            dr.text((32, 41), self.tag, font=f, fill=(255, 255, 255), anchor="lm")
        if img.mode == "RGB":                 # 压成 256 色：文件小到五分之一，看不出差别
            img = img.quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.FLOYDSTEINBERG)
        img.save(out_png, optimize=True)

    def _labels(self, dr, pr, S):
        if not self.labels:
            return
        w, h = self.size[0] * S, self.size[1] * S
        f = font(36 * S)
        fb = font(32 * S, True)
        R = 25 * S
        cols = {"L": [], "R": []}
        for lb in self.labels:
            ax, ay = pr(lb["at"])
            side = lb["side"] or ("L" if ax < w / 2 else "R")
            cols[side].append((ay, ax, lb))
        for side, items in cols.items():
            if not items:
                continue
            items.sort(key=lambda t: t[0])
            n = len(items)
            line_h = 50 * S
            heights = [line_h * (1 + lb["text"].count("\n")) + 34 * S for _, _, lb in items]
            total = sum(heights)
            # 尽量让每个标签和它指的零件一样高，再整体压回画面里，互不重叠
            ys, y_min = [], 78 * S
            for (ay, ax, lb), hh in zip(items, heights):
                y = max(ay - hh / 2, y_min)
                ys.append(y)
                y_min = y + hh
            over = y_min - (h - 24 * S)
            if over > 0:
                ys = [y - over for y in ys]
                for i in range(n):                                   # 压回去以后顶上的可能出界：从上往下再推一遍
                    lo = 78 * S if i == 0 else ys[i - 1] + heights[i - 1]
                    ys[i] = max(ys[i], lo)
            if total > h - 100 * S:
                raise ValueError(self.key + "：一边的标签太多，放不下")
            for phase in (0, 1):                                     # 先画完所有指引线，再画标签框：框不会被别人的线划过
                for (ay, ax, lb), y0, hh in zip(items, ys, heights):
                    cy = y0 + hh / 2
                    lines = lb["text"].split("\n")
                    tw = max(dr.textlength(t, font=f) for t in lines)
                    if side == "L":
                        cx = 22 * S + R
                        tx = cx + R + 12 * S
                        lead = (tx + tw + 12 * S, cy)
                    else:
                        tx = w - 22 * S - tw
                        cx = tx - 12 * S - R
                        lead = (cx - R - 8 * S, cy)
                    if phase == 0:
                        dr.line([lead, (ax, ay)], fill=(255, 255, 255), width=7 * S)
                        dr.line([lead, (ax, ay)], fill=INK, width=3 * S)
                        dr.ellipse((ax - 8 * S, ay - 8 * S, ax + 8 * S, ay + 8 * S), fill=INK, outline=(255, 255, 255), width=2 * S)
                        continue
                    bw = tw + 2 * R + 34 * S
                    bx0 = cx - R - 8 * S
                    dr.rounded_rectangle((bx0, cy - hh / 2 + 5 * S, bx0 + bw, cy + hh / 2 - 5 * S), 14 * S, fill=(255, 255, 255), outline=(190, 196, 204), width=2 * S)
                    dr.ellipse((cx - R, cy - R, cx + R, cy + R), fill=INK)
                    dr.text((cx, cy - 1 * S), str(lb["n"]), font=fb, fill=(255, 255, 255), anchor="mm")
                    ty = cy - (len(lines) - 1) * line_h / 2
                    for t in lines:
                        dr.text((tx, ty), t, font=f, fill=INK, anchor="lm")
                        ty += line_h


def _arrow(dr, p0, p1, color, width, curve=0.0, head=None):
    """粗箭头，外面一圈白边。curve 不是 0 时画成弧（表示“转”）。"""
    x0, y0 = p0
    x1, y1 = p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1:
        return
    hl = head or min(max(width * 2.6, 0.22 * L), width * 3.4)
    hw = hl * 0.62
    if curve:
        # 二次贝塞尔：控制点在中点的垂线上
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        nx, ny = -(y1 - y0) / L, (x1 - x0) / L
        cxp, cyp = mx + nx * curve * L, my + ny * curve * L
        pts = [((1 - t) ** 2 * x0 + 2 * (1 - t) * t * cxp + t * t * x1, (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cyp + t * t * y1) for t in np.linspace(0, 1, 40)]
    else:
        pts = [(x0, y0), (x1, y1)]
    # 箭头朝向：最后一小段
    ax, ay = pts[-1][0] - pts[-2][0] if not curve else pts[-1][0] - pts[-4][0], pts[-1][1] - pts[-2][1] if not curve else pts[-1][1] - pts[-4][1]
    al = math.hypot(ax, ay)
    ux, uy = ax / al, ay / al
    bx_, by_ = x1 - ux * hl, y1 - uy * hl
    tri = [(x1, y1), (bx_ - uy * hw, by_ + ux * hw), (bx_ + uy * hw, by_ - ux * hw)]
    # 身子画到箭头根部为止
    body = [p for p in pts if (p[0] - x1) * ux + (p[1] - y1) * uy < -hl * 0.9] + [(bx_, by_)]
    if len(body) < 2:
        body = [pts[0], (bx_, by_)]
    for col, extra in (((255, 255, 255), width * 0.55), (color, 0)):
        dr.line(body, fill=col, width=int(width + extra), joint="curve")
        r = (width + extra) / 2
        dr.ellipse((body[0][0] - r, body[0][1] - r, body[0][0] + r, body[0][1] + r), fill=col)
        if extra:
            e = extra * 0.9
            cxm, cym = sum(p[0] for p in tri) / 3, sum(p[1] for p in tri) / 3
            big = [(cxm + (px - cxm) * (1 + e / hl), cym + (py - cym) * (1 + e / hl)) for px, py in tri]
            dr.polygon(big, fill=col)
        else:
            dr.polygon(tri, fill=col)


def _text_box(dr, xy, text, f, color, anchor="mm", box=True):
    lines = text.split("\n")
    lh = f.size * 1.32
    tw = max(dr.textlength(t, font=f) for t in lines)
    th = lh * len(lines)
    x, y = xy
    if box:
        padx, pady = f.size * 0.38, f.size * 0.22
        dr.rounded_rectangle((x - tw / 2 - padx, y - th / 2 - pady, x + tw / 2 + padx, y + th / 2 + pady), f.size * 0.3,
                             fill=(255, 255, 255), outline=color, width=max(2, int(f.size * 0.07)))
    yy = y - th / 2 + lh / 2
    for t in lines:
        dr.text((x, yy), t, font=f, fill=color, anchor="mm")
        yy += lh


def _badge(dr, xy, text, color, S):
    """箭头中间的小圆牌（先后顺序 1、2、3，或者 ×4 这样的数量）。"""
    f = font(30 * S, True)
    tw = dr.textlength(text, font=f)
    r = max(24 * S, tw / 2 + 12 * S)
    x, y = xy
    dr.rounded_rectangle((x - r, y - 24 * S, x + r, y + 24 * S), 24 * S, fill=(255, 255, 255), outline=color, width=4 * S)
    dr.text((x, y - 1 * S), text, font=f, fill=color, anchor="mm")


def _mark(dr, xy, kind, r):
    x, y = xy
    if kind == "ring":
        for col, wd in (((255, 255, 255), r * 0.34), ((214, 40, 40), r * 0.2)):
            dr.ellipse((x - r, y - r, x + r, y + r), outline=col, width=int(wd))
        return
    if kind == "ok":
        col = (30, 150, 70)
        dr.ellipse((x - r, y - r, x + r, y + r), fill=col, outline=(255, 255, 255), width=int(r * 0.12))
        dr.line([(x - r * 0.5, y + r * 0.02), (x - r * 0.12, y + r * 0.42), (x + r * 0.52, y - r * 0.38)], fill=(255, 255, 255), width=int(r * 0.24), joint="curve")
    else:
        col = (214, 40, 40)
        dr.ellipse((x - r, y - r, x + r, y + r), fill=col, outline=(255, 255, 255), width=int(r * 0.12))
        k = r * 0.42
        dr.line([(x - k, y - k), (x + k, y + k)], fill=(255, 255, 255), width=int(r * 0.24))
        dr.line([(x - k, y + k), (x + k, y - k)], fill=(255, 255, 255), width=int(r * 0.24))


def add_parts(sc, parts, colors, names, new=(), offsets=None, ghost=(), alpha=None):
    """把一批件加进图里。parts={名字: 实体 或 [实体]}；new 里的高亮，ghost 里的半透明，其余淡化。
    买来的小件（颜色表里是 red）没在 new 里时画成钢色。offsets={名字: (dx, dy, dz)} 是拆开多远。
    返回 {名字: Obj 或 [Obj]}。"""
    offsets = offsets or {}
    out = {}
    for n in names:
        st = "new" if n in new else ("ghost" if n in ghost else "ctx")
        col = colors.get(n, "gray")
        if st != "new" and col == "red":
            col = "steel"
        off = offsets.get(n, (0, 0, 0))
        kw = dict(alpha=alpha) if (alpha is not None and st == "ghost") else {}
        if isinstance(parts[n], (list, tuple)):
            out[n] = [sc.add("%s_%d" % (n, i), s, col, st, off, **kw) for i, s in enumerate(parts[n])]
        else:
            out[n] = sc.add(n, parts[n], col, st, off, **kw)
    return out


def tube(points, r=1.1):
    """沿一串点的圆管（画线用）：一段段圆柱，拐弯的地方垫一个球。"""
    from build123d import Cylinder, Plane, Sphere, Pos
    s = None
    for a, b in zip(points[:-1], points[1:]):
        v = np.array(b, dtype=float) - np.array(a, dtype=float)
        ln = float(np.linalg.norm(v))
        if ln < 1e-6:
            continue
        z = tuple(v / ln)
        x = (1, 0, 0) if abs(z[0]) < 0.9 else (0, 1, 0)
        x = tuple(np.array(x) - np.dot(x, z) * np.array(z))
        seg = Plane(origin=tuple((np.array(a) + np.array(b)) / 2), x_dir=x, z_dir=z).location * Cylinder(r, ln)
        seg = seg + Pos(*b) * Sphere(r)
        s = seg if s is None else s + seg
    return s
