# 回装镜头的无声视频轨

[UHD.mp4](UHD.mp4)、[HD.mp4](HD.mp4) 和 [RGB.mov](RGB.mov) 均为 24 fps、2920 帧的单视频轨。时长 121.667 秒，时间基为 1/24000。没有音轨或章节。供主剪直接封装。

仅取原片 `reframe/out/Concorde-001-Observation-*` 的视频包。F0–237 和 F313–2919 直接复制。F238 与 F313 都是独立 IDR，拼接时关闭了 concat 的自动码流转换。F238–312 通过原版 opening.py 的格式化函数重做，共 75 帧。机身、机翼和发动机三条指示器读取 `../airframe/travel.csv` 中各组的归位比例。

整机归位

> 机身先合拢，机翼与起落架减速靠近，随重拍锁定。

## 验收

- [交付记录](ready.json) 和 [SHA-256](SHA256.txt) 记录视频参数及文件指纹。每版区间外的 2845 帧均已对照原片，视频包内容、时间戳和解码后各颜色平面的像素均一致。压缩包比对在 `qa/*-packets.json`，解码比对在 `qa/*-decode.json` 与逐帧的 `qa/*-decoded.log`。
- [回装画面核验](qa/picture.json) 逐帧校验了新的无损 RGB 图像。实际主画面变化仅在 F271–300。标题、上下边框、进度线、时码及除这行说明和三个指示器外的所有边框像素均未发生变化。F300–312 按原动画保留天窗框。
- 两种发行格式均以新 RGB 中段做相同色彩与尺寸转换后检验有损编码。75 帧亮度 PSNR 最小值为 [4K 51.62 dB](qa/UHD-quality.json) 和 [HD 50.74 dB](qa/HD-quality.json)。
- [4K 解码接点](review/joins.jpg) · [说明原尺寸](review/line.png) · [指示器原尺寸](review/bar-motion.png) · [翼根与天窗框原尺寸](review/frame-and-wing.png)。后两张按 F247、272、282、286、292、296、298、300、304、311 排列。

## 复现

下列命令记录了从空的 `remix/visual` 工作目录开始生成的顺序。重新制作时应在项目副本中保留相同的目录结构和依赖，避免覆盖已有交付。HD 中段沿用原 NVENC 编码设置，需要经上层共享 GPU 队列。其余为 CPU 作业。

~~~powershell
python -B compose.py
python -B stage.py
python -B ../gpu.py python -B cuts.py code-HD
python -B cuts.py sides-HD sides-UHD code-UHD sides-RGB
python -B join.py HD UHD RGB
python -B compare.py HD UHD RGB
python -B packets.py HD UHD RGB
python -B picture.py
python -B quality.py
python -B delivery.py
~~~

`parts` 留存拼接时的三段视频和输入清单。所有核验与生成过程只在本目录保留派生文件，原项目和原交付均不改写。
