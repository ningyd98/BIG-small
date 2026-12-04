# 真实 RGB-D 两项回归的来源复核

## RoboMIND

经项目既有物理网卡直连策略读回 ModelScope 锁定版本及当前目录。两个目录均与本项目记录的 68 个路径、字节数和 SHA‑256 逐项一致。两任务还需 671.31 GiB，现有数据下载授权上限为 10 GiB。两项任务在 failure_data 的候选路径均无文件。

核验魔搭 RoboFlywheel/RoboMIND 的 franka_1cam 目录和带上游 SHA‑256 的 meta/info.json。这个 LeRobot v2.1 发布列出 5,333 条轨迹、两个任务，唯一视频字段为三通道 H.264 顶视图，明确未标为深度图且 schema 中没有其他深度字段。它无法提供原 HDF5 测试要求的 observations/depth_images/camera_top。[官方数据](https://www.modelscope.cn/datasets/X-Humanoid/RoboMIND) · [候选发布](https://www.modelscope.cn/datasets/RoboFlywheel/RoboMIND)

## GraspClutter6D

按现有断点复算，九个固定文件还需 192.51 GiB，压缩文件本身已超过目标盘 150.25 GiB 可用空间。原网络配置仍无已核验的大陆完整镜像。读回本机第一卷断点的 7z 起始头并核验 CRC，下一头位于 .005。第一卷现有断点无法列出原归档的选定场景。

对已有的 638,810,491 字节精选上游清单重新核验 SHA‑256，并流式遍历全部 555 条记录、99 个场景。整个精选清单与固定的十个官方场景只交集 000017，且该场景只列视角 0 的四台相机。完整场景、原始深度与标注依赖仍属于锁定发布范围。[官方完整文件树](https://huggingface.co/datasets/GraspClutter6D/GraspClutter6D/tree/main) · [官方原始格式](https://sites.google.com/view/graspclutter6d/dataset) · [精选上游](https://huggingface.co/datasets/Voxel51/graspclutter6d)

本轮仅访问公开目录和候选 schema 元数据，未请求数据归档。本机两个固定数据目录均无部署完成标记及真实索引，两项 test_external_rgbd_real.py 保持未运行，冻结软件回归账本仍为 5,178 通过、14 跳过、0 失败。
