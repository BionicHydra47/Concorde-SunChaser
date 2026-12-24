# 协和逐日 · 开场封面资产

[完整透明图](final/straight.png) · [16 位透明图](final/rgba16.png) · [暗底预览](final/dark.jpg) · [浅底预览](final/light.jpg) · [原比例局部](final/edges.png)

使用 [G 镜位](angles-GH.jpg) 和 D10 第 114 帧的 805 组几何，保留 001 原型机的涂装。相机距离 121 米，机体纵轴约上扬 12.3°。在 6144 × 3456 画幅中逐顶点投影，左、右极值来自垂尾与机头空速管，上、下极值来自进气道与另一侧翼片。投影的左右留白均约 316 像素，上下各约 239 像素。

最终帧使用 RTX 5080 重新渲染，每像素采样 510 次。实际遮罩左右各留 316 像素，上下各留 238 像素。抽取的 266,014 个半透明像素中，RGB 三通道均小于 4 的像素数为零。8 位直通图与独立的色彩、遮罩完全一致。16 位透明图由 FFmpeg 解码，遮罩和量化结果也逐像素一致。

## 文件选择

| 文件 | 内容 |
|---|---|
| [straight.png](final/straight.png) | 8 位 RGBA，直通色彩，透明边缘无需先去底 |
| [color.png](final/color.png) 和 [alpha.png](final/alpha.png) | 与直通图逐像素对应的 RGB 和灰度遮罩。灰度代表线性覆盖率，使用时不做伽马转换 |
| [rgba16.png](final/rgba16.png) 和 [alpha16.png](final/alpha16.png) | 16 位 RGBA 和 16 位灰度。适合支持 16 位的合成工具 |
| [receipt.json](final/receipt.json) 和 [checks.json](final/checks.json) | 光学参数、源文件和成图的 SHA-256、覆盖分布、解码与剪裁检查 |

合成时使用整幅直通图或一幅 RGB 加一份遮罩，避免重复乘透明度。暗底与浅底预览仅供观察轮廓。金属反光、阴影和背光来自三维场景。所有交付 PNG 的未覆盖区域保持零值，便于在日冕上独立布置。

## 重建

在本目录调用本机已有工具。compose.py 在 CPU 上简化着色，仅用于比较姿态。正式画面从原始模型几何独立渲染，沿用同目录上级的摄影棚照明，另设一盏经遮挡计算的暖色背光。每个子像素的几何覆盖和颜色由同一次深度测试确定，按覆盖样本数求取直通 RGB，再做色调映射。

~~~powershell
python -B compose.py G H
python -B ../../gpu.py python -B release.py
python -B verify.py final
~~~

release.py 依次运行 1920 × 1080 的 48 次采样预览和 6144 × 3456 的 510 次采样正式渲染，并在每步后检查文件。同名完工目录受保护。复现实验可以在相同父级下另建独立子目录，复制 Python 和 GLSL 文件执行。验证时 FFmpeg 独立解码 16 位 RGBA，逐像素比对 16 位灰度与 8 位量化结果，再将遮罩边界与全部原模型三角面的投影包围盒比较。
