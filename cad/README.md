# cad：参数化整机模型

用 Python 的 build123d 写的。尺寸都在 `params.py` 里，改一个数重新生成，整台跟着变。

| 文件 | 作用 |
|---|---|
| `params.py` | 关键尺寸和五个姿势（rest 休息、feed 开门放东西、stretch 伸展、sleep 睡觉、lookup 抬头看人）。手臂姿势写成（大臂角、小臂角、手腕内摆角、夹爪张开） |
| `robot.py` | 建模：底盘和履带、车身、门、手臂、脖子、头，以及内部元件的占位块 |
| `build.py` | 导出文件、导出渲染用网格、算干涉 |
| `render.py` | Blender 渲染脚本 |

## 怎么重新生成

```
PY=~/.tomo/workspace/.venvs/cad/bin/python
cd ~/code/walle/cad
$PY build.py check                 # 干涉和可达性，写到 ../models/v1-preview/检查报告.md（约 2 分钟）
$PY build.py export                # 整机 STEP / STL / 3MF
$PY build.py meshes /tmp/meshes    # 每个姿势、每种颜色一份 STL
blender -b -P render.py -- /tmp/meshes/rest out.png hero
```

`render.py` 的视角：front、side、back、hero（右前 45°）、hero_left、rear34；up（站着的人往下看）；特写有 hand（伸展姿势的右手）、face、top（头顶和胸口按钮）、headback（头后面）、radar（背包和雷达帽）、neck（脖子和球节）。加 `--colorway cream` 换成奶白配薄荷，加 `--xray` 把外壳变半透明并显示内部占位块。

## 坐标

+Y 是前，+X 是机器人自己的右手边，+Z 向上，地面是 Z=0，单位毫米。

现在的代码生成的是 v1 预览（`models/v1-preview/`）。v0 预览的文件留在 `models/v0-preview/`，对应的代码在 git 历史里（commit ce4645f）。

## 这一版（v1 预览）简化了什么

- 外壳是实心的，没有抽壳，没有拆件，没有螺丝柱和卡扣。
- 车身棱边倒了 8 mm 圆角，前角的斜切面和顶前沿的按钮斜面保持利落的棱；其余小件的 3 mm 安全圆角留到拆件那一版做。
- 分缝线、散热孔、螺丝、铭牌只是贴在表面的示意，位置拆件时会按真实的分件和螺丝柱重排。
- 夹爪的平行连杆画了杆和轴的位置，没有画齿轮和舵盘；眼皮只画了外面那一片，舵机在头里用占位块表示。
- 履带链节是简化的板加销，没有画导向齿和花纹；驱动轮没有画齿。
- 内部只有占位块：电池、三块板、舵机、电机、喇叭、屏、树莓派。尺寸按实物外形取的。
- 关节只画了外形，没有画轴承和舵盘。
