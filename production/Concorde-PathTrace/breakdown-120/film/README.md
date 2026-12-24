# 协和逐日 · 底片与相纸

这一段从机身观测窗拉开，露出地面和机上两排胶片。地面的太阳重新出现时，机上仍处在月影里。镜头沿下排推进，穿过最后一个画格，衔接完整日冕。末尾黑日和机体一同显影在纪念相纸上。片内是这次制作的 CG 画面和道具，胶片格数只用来对照变化，不代表观测时间的精确比例。

## 剪辑入口

| 目录 | 帧数 | 用途 |
|---|---:|---|
| [strip4k](strip4k/) | 235 | 0000–0234，机上光学影像、上下胶片和仰拍日食 |
| [print4k](print4k/) | 91 | 0000–0090，机体与黑日定格、显影、拉远和亮场停留 |

每张 PNG 为 3840 × 1608 RGB，帧率 24 fps。首段约 9.79 秒，片尾约 3.79 秒。两段各自从零计帧。声音、边框和外部字幕由总剪辑制作。

## 新渲染与衔接

- 复用原工程的 [载片运动](../../vnext/release-vnext04/film/src/geometry.py)、[原始着色程序](../../vnext/release-vnext04/phase2/film/proof/) 及 [字体与字号布局](../../../Concorde-Production/SunChaser/focalE.py)。渲染所用的实际着色器保存在各帧目录下的 active.glsl。旧版 2560 归一化坐标保留作镜头参数。实际输出、快门积分和亚像素采样都使用新尺寸。
- 新 [Camera03 空场](../sun/clean/) 提供 7680 × 3216 16 位日冕与 3840 × 3840 扩展画幅。高分辨率输入直接从 16 位读取。底片在退出前过渡到目标 4K 像素网格。strip4k 的第一帧独立渲染，供 [前镜](../port/) 在镜内曝光时引用，最后一帧承接 [后镜](../sun/) 的月心、半径和位移速度。每个画格都有几何位置、接触阴影、边缘、齿孔、透射亮度和曝光变化。
- 机上光路与底片之间沿用 B2 胶片曝光规律。为避免切换公式时月面短暂放大，在前 22 帧用连续位置与一阶导数连接两个摄影机参数。底片离场和入场由同一个着色程序执行。
- 相纸读取本轮 [sun/final4k/0263.png](../sun/final4k/0263.png)。首帧严格保持这张新渲画面的 RGB，随后在透视相纸上形成照片。相纸曲率、胶带边缘、桌面光照、纸纤维和照片亮光按每个亚像素计算。重建木纹、观测记录单及纸条，不读旧背景。字体采用本机楷体、宋体、Noto Serif SC、Times New Roman 和 Courier New。74 分钟和 7 分 04 秒出自原工程片尾的 [档案卡设计](../../../Concorde-Production/SunChaser/returnC.py)。
- [stock.py](stock.py) 生成材质与字模，[film.py](film.py) 根据原网格基准坐标生成全新的两段光学画面。时域按快门积分，底片快速移动时为 23 个时间点和 4 个像素内位置，相纸拉远时为 27 个时间点和 4 个像素内位置。末帧保留亮场，不在这里淡黑。

## 重建

在本机以此目录为工作目录。先准备好 sun/clean 的三张新母版及对应 JSON；胶片首帧可以先提供给 port。相纸要等 sun/final4k/0263.png。输出已经存在时脚本核对哈希后跳过，不会写入旧工程。改变镜头或材质后可指定新的 --folder 单独输出。

```powershell
python -B film.py setup
python -B ../gpu.py python -B film.py strip --keys 0
python -B ../gpu.py python -B film.py strip
python -B ../gpu.py python -B film.py print
python -B check.py strip print seams
```

[胶片抽帧](audit/strip-contact.jpg) · [胶片 1:1](audit/strip-detail.png) · [相纸抽帧](audit/print-contact.jpg) · [相纸 1:1](audit/print-detail.png)

[胶片核验](audit/strip-QC.json) · [相纸核验](audit/print-QC.json) · [前后接点](audit/seams.json)

本机完整解码通过，胶片 235 张、相纸 91 张，两个序列内部各帧均有独立 RGB 哈希。相纸 0000 刻意定格日冕 0263，RGB 完全相同。胶片末帧与后镜日冕首帧的月心差 0.436 像素、半径差 0.337 像素。

初版相纸按原尺寸参数绘制圆角，4K 下第一帧四角各有一个像素掺入底色。修正为圆角随相纸显影同步出现。保留 [前后对照](audit/corner.json) 与 [回归程序](corner.py)，原始偏差最大为三个码值，修正后全幅 6,174,720 个像素均与输入一致。

胶片入口已和前镜 [releaseTest 试样](audit/port-test-only.json) 比对，月心差 0.0043 像素。前镜最终渲染完成后，入瞳与胶片接点由 [观测窗验收程序](../port/audit.py) 执行。这里的检查仅覆盖画面，不含合版的音乐和字幕。
