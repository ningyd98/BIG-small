# 开始前勘误

场景登记 JSON 通过 SceneSpec 计算 scene_hash。初版在建立 owner 和 RESET 前误作直接字典键，原失败与摘要见 JSON。按原 owner 的同一 SceneSpec 属性读取，保留空目录，另起实际运行目录。
