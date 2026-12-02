# B0 第128步同步采帧结束回调成本

GPT-6.2 Astra，2026-12-02。

## 问题与证据

984572 完整八步 364.621 ms 对 33.333 ms。物理/录像/RGB-D 独占和 42.467 ms，其中第128步后这一组为33.529 ms，RGB-D独占16.790 ms、通知内 CAPTURE END 16.396 ms；禁止把嵌套时长重复相加。仅从42.467 ms降到门限也需9.134 ms，整个批次还需331.288 ms。旧来源候选两种顺序均未达门，已封存。待验证假设是最终软件回调成本来自构造不可变边界、传感帧/媒体往返及同步录制中的一个或多个步骤。

## 固定输入与前置

当前根 HEAD 与固定隔离 candidate、原始 SHA256 详见 JSON。核对 53 项 manifest、解释器 .venv/bin/python、实际 import 路径和 Python/Pillow/NumPy/Pydantic 版本，保留亲和性、冷/热态与时间源。只读旧库与原件，新增脚本、原始结果限独立诊断目录。仿真与渲染锁保持由在运行套件持有，本轮不接触锁、相机、MuJoCo、模型或付费 API；允许软件层类导入，不创建原生引擎。

## 重建与证据分级

独立冷读两次，根据 ledger 和 manifest 定位 CAPTURE 操作261 BEGIN/END、物理步128、acquisition-5。核对 episode、sim time、实际320×240、RGB PNG字节与解码像素、little-endian float32、mask、空实例、相机姿态/内外参、两项实际 pass_state_hashes（均为 fc8ba0fde410e25f123772208e1e3d664239c8498946f20ce1d16159d852dcf9），instances_available=false、instance_id_count=0、来源、时间和 checksum。依原公开 reader 重新构建纯内存 SensorFrame，并用普通 observation_from_sensor_frame 后 model_dump 对整份旧 observation 做精确比较，五件原媒体逐字节复核。逐字段列原始/可无损重建/未冻结；旧 helper 的简化 physics_state、默认 latency/detections、软件钟不可冒充原完整内存事件。能从真实上下文或 ledger 冷读的字段用冻结原件，若不能还原则仅对载荷等价部分作结论，把缺失部分单列，禁止声称复测原16.396ms。

## 实验边界

使用真实候选的 BackendOperationBoundary 构造和 recorder._on_boundary、_record_frame 及正常 observation_from_sensor_frame。每次新建 recorder，准备 BEGIN 与分配在计时区外，从构造END到同步回调返回为软件总时钟；另外测预构造不可变END进入回调的成本。仅在独立插桩进程按嵌套栈分开边界冻结/复制、_sensor_frame、PIL Image.frombytes/save PNG、深度 struct.pack、base64 编解码、RGBDObservation 验证（PNG verify、NumPy深度/mask、哈希）、model_dump、相机/物理关联摘要以及 frame/aux/interval 的最终登记。无法安全包裹的C调用列为父项残差。对每项列 inclusive/self 和调用次数；未插桩全链路为主要量，不以孤立中位数相加。区分更新渲染、END同步回调、实际 _save_frames 收尾与持久确认，完整回调返回后即刻查可见状态，再单独运行原收尾或等价原保存入口并核对输出文件。

## 正确性与反证

完整正常软件回放的 observation、aux、帧角色和 pass hashes 必须与对应原件一致；有冻结原件的字段逐字节对照。独立变形在边界创建后修改可变输入，确认已冻结副本和输出保持；损坏 depth、mask 或尺寸须在旧入口同点拒绝或标 ABORTED，保留原始失败和观察者行为。记录同步通知实际包含的每项工作与最终 disposition；禁止替代为已有 PNG/mask 的直通过程、跳过普通验证、伪造确认或延后写入。既有异步48/48迟到作为既定负证，本轮不复测队列。

## 预登记与输出

两个干净进程在同一允许 CPU 核反序运行 full/部分端点，每进程预热3次，至少24个未插桩重复；另测空包装、递归重复计时和单一端点注入1ms正控。记录每次 wall/thread CPU、median/p90、开销、退出码、环境与哈希。两进程中若同一互斥分项均≥4.167ms且正控落在正确分项、原普通输出等价，可提出一项后续同步优化；若分项未达单步门，列实测分项组合或未知残差。报告最佳理论影响与42.467ms媒体/物理下界相比较，即便恢复9.134ms亦不解决其余整批成本。软件读回两次须相同；若回放保真度不足、计时不自洽或顺序依赖，报告限制，另请 Astra 规划。

## 验收边界

仅交付可复算的离线根因和后续候选方向。任何产品修改、开发原生运行、重新签名/选择未用种子、真实240 Hz逐步或整批门与正式B0验收另立计划。真实复核需可用 EGL/渲染器、独占真实 worker、有效角色/租约/原场景约定、保留正常媒体确认与完整安全检查。正式样本及付费调用本轮均为零。
