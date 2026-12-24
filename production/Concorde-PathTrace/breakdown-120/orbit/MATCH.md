# 已锁定蓝图与环绕的接口

采用蓝图工位已有的三尺度 HDR 光晕、调色器及其纹理绑定方法。blueprint 无需切换到其他光晕代码。orbit/halo4k.glsl 与 blueprint/halo.glsl 逐字节一致，orbit/finish4k.glsl 与 blueprint/grade.glsl 逐字节一致。

- 光晕 SHA-256 为 64F167DDFB6DEC132C48710DE871008AFF6133C96678B6E71BC4402E91D80857
- 调色 SHA-256 为 606B9B33DCAF640675353F9DAF1226B3825CB0A094E72D5C1C7D6FDE11C95328
- 保持 blueprint/render.py 的 STAGE_EXTRACT、STAGE_H、STAGE_V 三阶段，framebuffer 尺寸为宽高各半，模板纹理为 FP16，关闭边界重复。最终 hdr 槽 6，lightBleed 槽 7。
- 前序 F118 为 orbit.path.camera(-1)，后序 F000 为 orbit.path.camera(0)，两端 rig.calc(114.)。原始快门长度 0.035 帧，光圈相对半径 0.045。时间采样改用有渐变边缘的快门分布，独立空间、光圈与时间序列，入口在 orbit/sampler.py 的 pattern(n)。曝光上限由投影速度约束。
- terminal 初版 F0000 局部橙色反光与真实螺栓须分清。G 固定机位下的零件编号图和面积记录在 isolation/F0000/G_fixed_geometry/ 内。

