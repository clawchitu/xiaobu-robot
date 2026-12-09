"""出装配教程的分步图。

用法（在 cad/manual/ 下）：
  PY=~/.tomo/workspace/.venvs/cad/bin/python
  $PY make_images.py track                 第一册（履带小样）全部重出
  $PY make_images.py arm                   第二册（右手臂）全部重出
  $PY make_images.py common                通用页（热熔铜螺母）
  $PY make_images.py change                改模型时的改前改后对比图
  $PY make_images.py track 05 12           只出名字里带 05 或 12 的
  $PY make_images.py track --list          只列出有哪些图
  $PY make_images.py track --build-only    只把场景建出来，不出图（查脚本有没有错）
  $PY make_images.py track --annotate      不重新渲染，只重画箭头和标签（改了标注文字时用，快）

图存到 docs/装配教程/img/<第一册-履带小样 | 第二册-右手臂 | 通用>/。
中间文件放在 --work 指定的目录（默认 /tmp/xiaobu-manual），可以随时删。
要求：build123d、numpy、Pillow；Blender 在 PATH 里（或者用环境变量 BLENDER 指定）。
"""
import importlib
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "stage1"))
IMG = os.path.abspath(os.path.join(HERE, "..", "..", "docs", "装配教程", "img"))
BOOKS = {"track": ("track_steps", "第一册-履带小样"), "arm": ("arm_steps", "第二册-右手臂"), "common": ("common_steps", "通用"),
         "change": ("change_steps", "改动对比")}


def main():
    args = sys.argv[1:]
    if not args or args[0] not in BOOKS:
        print(__doc__)
        return
    mod_name, sub = BOOKS[args[0]]
    work = os.path.join("/tmp/xiaobu-manual", args[0])
    if "--work" in args:
        work = os.path.join(args[args.index("--work") + 1], args[0])
        del args[args.index("--work"):args.index("--work") + 2]
    flags = [a for a in args[1:] if a.startswith("--")]
    filters = [a for a in args[1:] if not a.startswith("--")]
    mod = importlib.import_module(mod_name)
    names = [n for n in mod.SCENES if not filters or any(f in n for f in filters)]
    if "--list" in flags:
        print("\n".join(names))
        return
    os.makedirs(os.path.join(work, "scene"), exist_ok=True)
    os.makedirs(os.path.join(work, "base"), exist_ok=True)
    out = os.path.join(IMG, sub)
    os.makedirs(out, exist_ok=True)
    scenes = []
    for n in names:
        t = time.time()
        sc = mod.SCENES[n]()
        sc.key = n
        sc.dump(os.path.join(work, "scene"))
        scenes.append(sc)
        print("建好 %-40s %.1fs" % (n, time.time() - t), flush=True)
    if "--build-only" in flags:
        return
    if "--annotate" not in flags:
        blender = os.environ.get("BLENDER", "blender")
        cmd = [blender, "-b", "-P", os.path.join(HERE, "blender_render.py"), "--", os.path.join(work, "scene"), os.path.join(work, "base")] + names
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0 or "saved" not in r.stdout:
            print(r.stdout[-3000:], r.stderr[-3000:])
            raise SystemExit("Blender 出图失败")
    for sc in scenes:
        sc.annotate(os.path.join(work, "base", sc.key + ".png"), os.path.join(out, sc.key + ".png"))
        print("->", os.path.join(out, sc.key + ".png"))


if __name__ == "__main__":
    main()
