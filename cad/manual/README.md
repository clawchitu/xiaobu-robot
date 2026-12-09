# 装配教程的出图脚本

`docs/装配教程/img/` 里的分步图都是这里的脚本从 `cad/stage1/` 的模型直接出的。模型改了，重跑一遍图就跟着变。

## 怎么跑

```
cd cad/manual
python make_images.py track                 # 第一册（履带小样），27 张
python make_images.py arm                   # 第二册（右手臂），36 张
python make_images.py common                # 通用页（热熔铜螺母），2 张
python make_images.py change                # 改模型时的改前改后对比图，存到 img/改动对比/
python make_images.py track 05 12           # 只出名字里带 05 或 12 的
python make_images.py arm --list            # 列出有哪些图
python make_images.py arm --build-only      # 只建场景不出图，查脚本有没有错
python make_images.py arm --annotate        # 不重新渲染，只重画箭头和标签（快）
```

要求：build123d、numpy、Pillow；Blender（在 PATH 里，或者用环境变量 `BLENDER` 指定）。渲染用 CPU，一张 20 到 60 秒。中间文件默认放在 `/tmp/xiaobu-manual`，可以用 `--work 目录` 改，随时能删。

## 一张图是怎么出来的

1. 场景脚本（`track_steps.py`、`arm_steps.py`、`common_steps.py`）里每张图一个函数：摆哪些件、哪些高亮、拆开多远、相机从哪边看、箭头和标签指到空间里的哪个点。
2. `illus.py` 把零件切成三角网格存盘，并算好正交相机。
3. `blender_render.py` 在 Blender 里无界面渲染：正交相机、透明背景、带描边。
4. `illus.py` 用同一个相机把空间里的点投到图上，画箭头、编号圈、标签和小字，裁掉多余白边，压成 256 色。

箭头和标签的位置是从模型坐标算出来的，所以模型尺寸变了它们会跟着走。

## 文件

| 文件 | 作用 |
|---|---|
| `make_images.py` | 入口 |
| `illus.py` | `Scene`：加零件、箭头、标签，算相机，画标注 |
| `blender_render.py` | Blender 里跑的渲染脚本 |
| `hardware.py` | 买来的小件的示意模型：螺丝、螺母、垫片、轴承、钢销、铜螺母、电机、联轴器 |
| `track_steps.py` | 第一册的每张图 |
| `arm_parts.py` | 手臂各零件和螺丝在装配里的位置（从 `stage1/arm.py` 推出来） |
| `arm_steps.py` | 第二册的每张图 |
| `common_steps.py` | 通用页的图 |
| `change_steps.py` | 改模型时的改前改后对比图 |

## 加一张图或者改一张图

在对应的场景脚本里加一个带 `@scene("名字")` 的函数，返回一个 `Scene`。常用的：

- `Scene(view=(方位角, 仰角), up=哪根轴朝上, pad=左右上下留白)`
- `add(...)`：加一批件。`new` 里的高亮，其余淡化，`ghost` 半透明；`offsets` 是拆开多远。
- `sc.arrow(起点, 终点, label="1")`：箭头，点是模型坐标。
- `sc.label(编号, "文字", 指到哪)`：编号圈加文字，自动排在左右两边。
- `sc.note(...)`、`sc.mark("ok" | "no" | "ring", ...)`：图上的小字、对勾、叉、红圈。

注意一件容易搞反的事：`up` 是 Z 轴时，相机在 +X+Y 那一侧看过去，+X 在画面**左边**。

买来的件（电机、联轴器、舵机、转接板）是按常见尺寸画的示意，不是实物图纸。
