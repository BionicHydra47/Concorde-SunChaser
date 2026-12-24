# 翼内特写 · D11

[十二帧缩略图](contact.jpg) · [中帧原尺寸截取](full-detail.png) · [两版构图对照](comparison.png) · [校验记录](READY.json)

片段为 24 fps 的 119 帧无字幕画面，时长约 4.96 秒。[final4k](final4k) 内按 0000 至 0118 顺序读取 3840 × 1608 的 RGB PNG。另有同机位静态印片 [开场](prints/0000.png)、[中段](prints/0059.png)、[落幅](prints/0118.png)，均为 5120 × 2144。静帧关闭了快门运动，仅供看结构与放大细节。

## 哪些是原模型，哪些是本次补做

- [源数据](../../../Concorde-Production/Atelier-001/D11-rig/rig.json) 中的右机翼、液压机构和邻接机身保持原尺寸。取部分翼下外皮下移 0.14 m，移去上翼壳，使机翼内部可见。原位置、截面、梁与杆的端点均从 D11 的 mesh.npy 获取。所用源记录见 [detail.json](detail.json)。
- 机位从高处沿机翼移向两排交叉斜撑，最后把注意力交给金色的梁帽和相邻管件。原先仅有 6 或 7 个截面分段的斜杆沿原轴线重建为 40 分段圆柱，793 段矩形型材增加 2.5 mm 以内的圆角。
- 本次另建衬套、管夹、导管、螺帽、紧固件与 64 个带翻边的减重孔。孔位避开原三角形斜撑占用的梁格和相邻横向桁架。最小间距按孔缘到桁架中心线计，见 [webs.json](webs.json)。这些补充细节与配色属于电影模型美术设计，不作为实机制造依据。

## 图像与采样

使用项目现有的 ModernGL 运行时在本地显卡绘制。材质采用沿局部方向分布的细纹、金属底色、菲涅耳反射与棚灯高光。三组棚灯及天空从 96 个方向对真实网格计算可见性。另通过 [密度体](density.cpp) 在 832 × 560 × 128 网格中记录实际表面，用分级体素采样加强接触阴影和反射遮蔽。此段是多重采样光栅渲染与几何遮蔽的合成，不能当作全局路径追踪样片。

镜头采用深焦投影，曝光跨度为 0.0675 帧。运动帧每个像素取 64 个分层样本，静态印片取 80 个。像素偏移采用二维低差异序列，时间片独立重排。没有后期锐化、插帧或超分辨率放大。

[静止和动态对照](second/detail.png) 左列冻结在第 59 帧，右列在同一机位作短时曝光。两列均为 32 样本试片的原尺寸截取；[对照数值](second/diagnostics.json) 记录三个局部梯度分布和几何点在曝光期间的投影变化，后者含遮挡点。另在金色斜梁一段边缘统计红通道与蓝通道之差的 10% 到 90% 过渡宽度，沿局部边线法向换算像素宽度。该数据仅描述选中局部的锐利程度，见 [edge-report.json](second/edge-report.json)。

[上一版同题材镜头](../../breakdown/macro/frames/0090.png) 与本版的相机位置、取景与灯光均不同。并排图统一为 2560 宽后截取，便于看整体变化。原版的旧侧视与本版的斜上视不能用作同机位的独立变量对照。

## 本机复现

在 wing 目录使用已装的 Python 3.12、NumPy、Pillow 与上游项目的 OpenGL 运行时。density.py 通过现有 Visual Studio 2022 社区版与 Windows SDK 在本目录生成小型 CPU 栅格化库。若已有 detail.npy 和 volume.npy 且其哈希与 READY.json 一致，可略过前两步。

~~~powershell
python -B wing_mesh.py
python -B density.py
python -B ../gpu.py python -B finish.py --diagnostic
python -B proof.py second
python -B ../gpu.py python -B finish.py --production
python -B verify.py
python -B edges.py second
~~~

重算只写本目录的衍生文件，运行队列由上级目录的 gpu.py 管理。finish.py 会比对目标参数和文件哈希后续算。两版 GPU 预览分别在 optics1 和 second，CPU 草图、旧试拍均不进入总片。
