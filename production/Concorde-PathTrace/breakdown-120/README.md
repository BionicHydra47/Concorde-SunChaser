# 《协和逐日》特效拆解 · 观测窗 Remix / Concorde breakdown
　
本目录为 **2026-12-20 最终 Remix 的视觉生产源码快照**，并附 2026-12-24 新版 B 站封面。与 74 秒原片的 MIT 源码分开授权；原片及过去已发布的许可不作追溯变更。

- 交付规格：3840×2160 / 1920×1080，24 fps，2920 帧，121.667 秒。
- 回装镜头 F238–F312；最终 F271–F300 原生三维重渲，自定义各组减速曲线，F298 锁止。区间外 2845 帧像素及码流与上一版一致（原工作记录）。
- 源码保留原来的生产目录结构。GPU 路径追踪、部件剖切和标注、机背光学窗口、日冕、胶片、飞行动画、排版和无声画面合成是本次公开重点。

## 阅读入口

| 内容 | 路径 |
| --- | --- |
| 爆炸图及光学标注 | [blueprint](blueprint/) |
| 机翼与动力学 | [wing](wing/) / [power](power/) |
| 机背观测窗 | [reframe/port](reframe/port/) |
| 光学与科普剖面 | [reframe/science](reframe/science/) |
| VNext04 来源与画面编排 | [reframe/opening.py](reframe/opening.py) |
| 最后一次回装轨迹和重渲 | [reframe/remix/airframe](reframe/remix/airframe/) |
| 最终视觉区间合并、像素校验 | [reframe/remix/visual](reframe/remix/visual/) |
| [4:3 B 站封面](reframe/remix/bilibili-cover/Concorde-Remix-Cover-4x3-Bilibili.jpg) | [16:9 封面](reframe/remix/bilibili-cover/Concorde-Remix-Cover-16x9-Bilibili.jpg) |
| 文件及 SHA-256 | [MANIFEST.json](MANIFEST.json) |

## 精细机体资产

[下载 D10/D11 精细模型（115.65 MB）](https://github.com/BionicHydra47/Concorde-SunChaser/releases/download/vnext04-airframe/Concorde-001-Detailed-Airframes-D10-D11.zip)。两套原生网格、rig、BVH、相关工程源码及逐项校验清单详见压缩包。包内自有新增模型采用 MITNC-1.0；旧版模型附件及原 MIT 源码的许可不变。

## 使用边界

生产源码快照不是一键复刻整部电影的安装包。原脚本需要生产模型、逐帧母板、字体、历史归档和相应本机工具（Python、NumPy、Pillow、ModernGL/OpenGL、FFmpeg/NVENC、C++/MSVC 等）；缺失的私有输入和路径需使用者自行合法提供、适配。部分原脚本引用未随快照公开的声音或视频输入，故不声明完整重渲已可运行。原制作记录中链接的中间素材未必随本仓库分发。

**版权音乐及其衍生分轨、带声视频、试听页、源曲分析/编排数据全部不在本次公开范围。** 不公开第三方源素材、字体文件、运行时、私有几何缓存、浏览器数据或原片。仅公开自有视觉生产代码、选择的视觉轨迹和技术记录，以及自制封面。无声合成相关质量数据保留，其原始视频文件不上传。

## License / 许可

本目录新增的项目原创资料采用 [MIT + NO CLAUDE License (MITNC-1.0)](LICENSE)，SPDX: LicenseRef-MITNC-1.0。此前依 MIT 公开的代码继续适用原 MIT 许可，见 [LICENSE-NOTES.md](LICENSE-NOTES.md)。这是源码可用（source-available）许可，不是 OSI 意义的开源许可证，不改变第三方许可和任何既有权利。

## Contributors

- **Qin ZiJia**：项目发起、导演、创作方向与最终审定。
- **[OpenAI Codex](https://chatgpt.com/codex/)**：协助建模、编写 GPU 渲染和合成管线、镜头迭代与交付核验。
