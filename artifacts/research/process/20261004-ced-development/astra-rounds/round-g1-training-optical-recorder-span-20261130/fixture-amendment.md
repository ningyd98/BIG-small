# 重复帧夹具勘误

重复帧负控在夹具缺少 live.backend 时提前抛 AttributeError。仅补入同一已有 backend，使真实 sample 路径到达重复帧拒绝和 meter.stop；重跑同套。
