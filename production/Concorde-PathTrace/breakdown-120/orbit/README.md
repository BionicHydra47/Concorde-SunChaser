# 协和逐日 · 环绕剖视

交片目录为 [final4k](final4k)，0000.png 至 0296.png，原生 3840 × 1608 RGB，24 fps，时长 12.375 秒。供长版剪辑合入，原片画面、声音和旧版帧均不作输入。

## 渲染记录

297 张 PNG 共 1,555,707,831 字节。每帧 84–112 次采样，共 28,944 次。逐帧渲染计时合计 821.3 秒，不含队列等待。全帧解码通过，RGB 无重复，F0、92、119、163、183、198、237、296 与核准 C 版完整 RGB 逐像素相同。前一镜到本镜的六张原生帧见 [衔接抽查](join.jpg) 和 [相邻差值](join.json)。时序抽查见 [翼下回转](undercarriage.jpg)。

## 运镜

| 帧（本段从 0 开始） | 画面 |
|---|---|
| 000–071 | 承接完整爆炸图，斜前俯冲，变焦迎上两台动力单元 |
| 072–125 | 从两台发动机之间擦过压气机和机匣，露出原型机涂装 |
| 126–198 | 掠过机身，钻进展开的三角翼，在翼梁下回身看向机框 |
| 199–260 | 绕过尾部，拉升到机身另一侧，各大组件沿自身三维轨迹重新排开 |
| 261–296 | 反向全展，露出翼梁、机身骨架、四套动力和起落架 |

全段为连续摄影机运动。首帧对应 [path.py](path.py) 的 camera(0)，初始姿态为 D10 的 rig.calc(114)。蓝图上一个画面可按 camera(-1) 对接。[rails.py](rails.py) 仅对原三维部件进行分组平移与旋转。轨迹和橙色扫光是为看清结构安排的展示动作。

## 渲染与边界

- 输入为 Concorde-Production 内 Atelier-001 的 D10-rig 原网格、刚体动作及 D10-acceleration。805 条部件动画记录，共 1,126,392 个三角面。蒙皮分割、设备和内部排列是视觉复原，不能据此推断飞机真实零件数量、生产图纸或装配流程。
- 每个时域样本在 3840 × 1608 重新做硬件光栅化和线性深度判定，使用同一部件变换更新两级 BVH，再为阴影、近场遮蔽和金属反射发射二级射线。FP32 累计，景深为薄透镜采样。原始涂装来自网格，钢蓝反光、窄幅橙色指示和掠光由新的着色器生成。未使用旧 RGB、平面投影动画或光流插帧。
- [preflight.py](preflight.py) 在每个整帧与半帧对光心到原始三角面的距离作近场抽查，2 m 外只记下限。最小抽样间隙约 0.545 m，发生在 161.5 帧与前缘板之间。此检查仅用于避免相机穿模，不涵盖飞行器实物装配间隙。
- [check.py](check.py) 解码每一张原尺寸 PNG，核对文件哈希、解码 RGB 哈希和源代码版本，检查重帧、剪切、色阶与大幅明暗变化。[contact.jpg](contact.jpg) 给出全程关键帧，[final4k-native.png](final4k-native.png) 为八处 1∶1 原尺寸抽查。每帧摘要在 [qc.json](qc.json)，摄影机参数在 [trajectory.csv](trajectory.csv)。

## 画质验证

对照位于 [isolation](isolation/README.md)。初版与 C 版的原尺寸对照见 [A 与 C](A-vs-C.png)，收窄快门后再与重做光晕的 C 版对照见 [B 与 C](B-vs-C.png)。每张左旧右新，上至下为 F0000、F0092、F0163、F0183。第一组保留 A 版参数严格复现，再独立测试快门、光圈、反射和采样抖动。物件编号通道可识别模型固有的螺栓环。

[sampler.py](sampler.py) 让时间样本遵从中央平坦、两端余弦衰减的曝光分布，独立排布镜头和像素样本。以 [motion.json](motion.json) 的静态场景投影估值控制快门，取主摄影机每四帧测得的可见面位移第 95 百分位，经插值平滑后限制曝光跨度。该指标不涵盖极端近处、出入画对象和反向排布时全部物体的独立运动。

沿用蓝图镜头的 [三尺度 HDR 光晕](halo4k.glsl)。同一 4K 画面输入 2 × 2 亮像素，[着色器实测](isolation/halo/metrics.json) 中八连通亮区从 21 个变为 1 个。见 [响应图](isolation/halo/impulse-x3.png)，两侧为同一对数亮度显示，像素按最近邻放大三倍。检验命令为 python -B ../gpu.py python -B test_halo.py。

## 重建

在本目录使用系统原有 Python、NumPy、Pillow 和工程随附的 ModernGL 运行时，保持原始目录结构。[render4k.py](render4k.py) 是 C 版入口，旧的 render.py 只复现早期试样。GPU 调用通过上级队列逐批进行。渲染脚本会跳过已通过记录校验的帧，源文件发生变化时应改用独立目录。

~~~powershell
python -B preflight.py
python -B ../gpu.py python -B render4k.py --target final4k --width 3840 --first 0 --stop 68
python -B ../gpu.py python -B render4k.py --target final4k --width 3840 --first 68 --stop 120
python -B ../gpu.py python -B render4k.py --target final4k --width 3840 --first 120 --stop 166
python -B ../gpu.py python -B render4k.py --target final4k --width 3840 --first 166 --stop 208
python -B ../gpu.py python -B render4k.py --target final4k --width 3840 --first 208 --stop 250
python -B ../gpu.py python -B render4k.py --target final4k --width 3840 --first 250 --stop 297
python -B check.py
python -B crops.py final4k
~~~

block、rough、take 和 sample 开头的文件是前期试验，仅供记录机位和快门取舍。CPU 构图工具只提供试拍和运动估测，不提供交付 RGB。


