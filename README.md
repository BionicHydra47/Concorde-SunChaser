# Concorde-SunChaser

《协和逐日》（74 秒，1772 帧 @ 24 fps，`2560x1072`）的公开源码仓库。题材是复原 1973 年 F-WTSS 协和号原型机追逐日全食的 CG 短片。

先说实话，这不是什么“one-prompt 直接出片”的神话。最早的起手式真就跟 xQc 直播里随口甩出来的那种抽象 slop prompt 差不多，糊成一团、哪儿哪儿都不对；后面全靠一轮一轮返工，从 `Atelier-001` 一路迭代到 `VNext04`，把物理相机、日冕着色器、光追合成、光学窗和胶片模拟拆开死磕，才磨出这 74 秒。仓库里放出来的是这批真正参与出片的生产源码，以及一个不依赖私有资产就能跑的最小演示。

## 现在就能跑的最小演示

`examples/render_eclipse.py` 复用了正式管线里的 Camera03 B2 日冕背景着色器（`sunpass.comp` + `solar.glsl`）。它**只渲染程序化日冕与高层大气背景，不包含飞机机体，也没有音轨**（脚本中将 `heatScale` 设为 `0.0`，避免在没有机体的情况下画出悬空尾流）。

### 1. 环境与依赖

建议用已实测的 Python 3.12：

```bash
python -m pip install -r requirements.txt
```

依赖清单见 `requirements.txt`：`numpy`、`Pillow`、`moderngl`。

### 2. 无 GPU：只算物理相机参数

不创建 OpenGL 上下文、不写图片，只输出该帧的薄透镜对焦、焦距、光圈与月面像面半径：

```bash
python examples/render_eclipse.py --camera-only
```

### 3. GPU：渲染一帧程序化日冕

```bash
python examples/render_eclipse.py --output output/eclipse.png
```

常用参数（按 `examples/render_eclipse.py` 校验范围）：

- `--frame 1440..1661`（默认 `1565`）
- `--width 160..5120`（默认 `960`，高度按 `2560x1072` 等比计算）
- `--steps 8..320`（默认 `48`，视线方向 K-冕积分步数）
- `--output` 必须为 `.png` 且目标文件尚不存在（默认 `output/eclipse.png`）

**运行条件说明**：`gpu.py` 通过 `moderngl.create_standalone_context(require=430)` 创建离屏独立上下文，不需要弹出 GUI 窗口，但需要支持 OpenGL 4.3 Compute Shader 的显卡驱动环境。该单帧流程已在 RTX 5080 上跑通，未做其他显卡或跨平台实测。

## 仓库里有什么

仓库公开的是生产源码，模型另见 Release；未公开的素材不会随源码分发。文件清单及校验见 `MANIFEST.json`。

- **程序化日冕**（`production/Concorde-PathTrace/vnext/release-vnext04/vfx/src/solar.glsl`、`sunpass.comp`）：在太阳切平面坐标系下用 Compute Shader 生成赤道电流片、冕流、极羽、H-alpha 日珥与有限步数 3D K-冕视线积分，不是贴图天空，也不是径向模糊。
- **光追与前景合成**（`production/Concorde-PathTrace/flight/sah.cpp`、`path.comp`，以及 `release-vnext04/flight/`、`vfx/src/`）：C++ 构建 SAH BVH，GPU 路径追踪负责机体照明、飞行段追踪与日食背景的遮挡/合成。
- **机体拆解与仪表结构**（`production/Concorde-Production/Atelier-001/`、`concorde/cockpit/cockpit.py`）：按翼型剖面拆解前缘、副翼、上下蒙皮、翼肋与内部骨架结构，并包含 Blender Cycles 驱动的仪表微距镜头脚本。
- **亮点一：光学窗**（`production/Concorde-PathTrace/vnext/release-vnext04/phase2/lens/`）：在局部坐标系中做真实的孔径平面求交与 3.1 mm 曲率玻璃壳传播，带车削微粗糙度边缘高光和独立远场配准，而不是简单叠一层圆形遮罩。
- **亮点二：胶片模拟**（`production/Concorde-PathTrace/vnext/release-vnext04/film/`、`phase2/film/`）：对银盐乳剂密度、透射率与曝光响应建模，并在条带（strip）与印片（print）阶段做分段运动模糊采样与高光溢出。

## 单独公开的原始机体模型

机体网格二进制没有塞进 Git 仓库，而是单独挂在 GitHub Release **`vnext04-airframe`**：

- Release 页面：<https://github.com/BionicHydra47/Concorde-SunChaser/releases/tag/vnext04-airframe>
- 直接下载 ZIP：<https://github.com/BionicHydra47/Concorde-SunChaser/releases/download/vnext04-airframe/Concorde-001-airframe.zip>

压缩包约 **7.3 MB**，包含：

- `plane.bin`：447,176 个三角面
- `plane.json`：部件与材质索引

**2026-12-24 新增精细机体包**：[D10 / D11 模型下载（115.65 MB）](https://github.com/BionicHydra47/Concorde-SunChaser/releases/download/vnext04-airframe/Concorde-001-Detailed-Airframes-D10-D11.zip)。包含 D10（1,126,392 面 / 805 部件）、D11（1,709,598 面 / 1,096 部件）原生网格、rig、BVH、相关源码、许可及校验清单。旧 ZIP 保留。

## Contributors

- **Qin ZiJia**：发起项目、执导并审定成片。
- **[OpenAI Codex](https://chatgpt.com/codex/)**：协助实现建模与渲染管线，迭代镜头并核验交付。

## 许可与边界说明

- **原片代码许可**：原有公开源码继续采用 **MIT License**（见 `LICENSE`）。2026-12-24 新增的 [观测窗 Remix 特效拆解源码](production/Concorde-PathTrace/breakdown-120/) 单独采用 **MITNC-1.0**（见该目录的 `LICENSE` 与 `LICENSE-NOTES.md`）。
- **模型附件**：旧 `Concorde-001-airframe.zip` 未另附独立许可；新增 D10/D11 包的自有模型及首次发布源码适用包内 MITNC-1.0，已公开 MIT 源码仍适用 MIT。
- **非一键复刻全片**：如 `MANIFEST.json` 中 `private_full_film_reproducible: false` 所示，仓库**不包含** 74 秒成片、配乐与音效、早期分段母片、历史参考素材/纹理/字体、未校验的几何缓存及第三方运行时，无法直接一键重新合出完整影片。
