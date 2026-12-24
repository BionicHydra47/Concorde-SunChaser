# 观测窗下的摄影机

本镜头在全片 F149 至 F237，局部帧号 0000 至 0088。每秒 24 帧，机头朝右，俯角 24°，无滚转。镜头略向前推，窗心始终落在 X = 1920。近侧机身从上向下作局部剖切，观测设备保持原位。画面中没有添加字幕、引线和音频。

## 依据与处理

VNext04 的入瞳对应 D10 的 Science/station1/roof1，从机尾往机头数为第二个主窗。audit.py 比对原片所用 CloudA 和 D10 的 642 个窗面，两份数据逐面相同。窗心在 (−7.530, −0.074, 1.62622) 米。镜筒在 (−7.530, −0.073) 米正下方。左右两个 magazine 的轴心分别为 (−7.802, −0.073, 0.149) 和 (−7.258, −0.073, 0.149) 米。alignment.json 留有逐面哈希和几何相交记录。原始 roof0 在窗下约 65 毫米处封闭，此处只表达模型的位置关系，不能据此推断光线通到胶片。

D10 原网格 805 组共 1,126,392 个三角面全部保留。摄影机所在的七组另加 166,912 个外观细节面，内容为车削压圈、片盒收边、紧固件与支架接头。works10.py 第 277 行的两条斜杆属于 truss。根据原杆端和横梁的空间差，各加一只折边连接座。连接座和外观细化是镜头设计，不能当作实机测绘。除段内局部剖切外，视图只保留机身和相关设备。未添加胶片传动，也未让设备做新的机械运动。

## 重建与核验

在本目录运行。GPU 命令必须经上一级的队列启动。原始模型、旧片与旧着色器只读。脚本按文件哈希验证已完成的帧，签名不符会停下提示。

- 用 `python -B audit.py` 核对主窗。
- 用 `python -B saddle.py` 从 D10 原始网格派生 mounted 文件夹，逐组比对原三角面。
- 用 `python -B ../gpu.py python -B production.py 88 88 --tracks` 生成末帧及 89 帧各部件的屏幕投影和遮挡数据。
- 用 `python -B ../gpu.py python -B production.py 首帧 末帧` 分批渲染 0 至 87，两端帧号均包含。原生 3840 × 1608，每像素 128 组子像素、阴影和反射采样，不作景深或时间拖影。输出至 final4k，逐帧核对记录在 receipts。
- 用 `python -B ../gpu.py python -B edgepass2.py` 对局部 35 至 38 帧作原生重渲。机框和甲板的水平面在剖切面掠过时保留原色。以 `python -B edge_verify.py` 生成对照，查看 cut-tangent/comparison.jpg 后用 `python -B edge_verify.py --promote` 安装。该脚本保留校正前的帧和哈希。此前的 cut-edge 只供对比。
- 用 `python -B qa.py --tracks` 检查引线，用 `python -B qa.py` 复核完整帧序列并生成缩小审片和联系表。

## 素材选择

只使用 final4k 中的四位数 PNG 和 detail-anchors.csv。CSV 的 frame 是全片帧号。坐标从左上角起算，anchor_x、anchor_y 为通过部件 ID 检测的可见像素中心，project_x、project_y 为连续浮点投影。visibility.json 给出各锚点周边 17 × 17 像素连续无其他部件遮挡的起始帧。早期的 anchors.csv、key、pilot、proof、sensor 与 science-preview-960.mp4 仅供比对开发过程，主体或细节存在版本差异。

## 验收记录

终版 89 个原生无损帧共 398,861,712 字节。已逐帧核对 PNG 解码、SHA-256、采样、坐标、连续帧号和亮度变化。地板区域各帧均通过 17 × 17 像素色块检测。摄影镜筒标注可从全片 F165 起，左右片盒从 F170 起，至 F237 保持可见。F182 起三者可见面积均达全段峰值的 90% 以上。

final-verified.json 保存各帧哈希、尺寸和亮度摘要。final-sheet.jpg 是 16 格联系表。science-review-1920.mp4 为无字无声审片，已用 FFmpeg 解码核对 89 个互异画面、逐帧时间戳和 24 fps，逐帧结果在 science-review-1920.framehash。
