# 两个训练子分配已发行，worker 在消费前读回

实际批次目录为 `experiments/results/g1-training-unified-runtime-20261130/batches/train-supervised-fit`。其中只有批次 allocation.json 和 fit-a/fit-b 各自的 allocation.json。两个独立发行进程同时从真实权威登记库读取有序槽，得到同一批次。原 construct_case 生成训练行、场景/任务身份和子件；训练专用 schema 绑定登记 24425de1…、统一代际 4a157620…、原标定 c0369782…、端翼几何及执行器/保护/视觉源码。

| 已发行原件 | SHA256 |
|---|---|
| 批次 | 4b6fdeee72d2bcc6a1aa71f837cb26c7dbe2664f47ccf81a6639f416ccd28dad |
| 槽 1，fit-a，种子 90101 | 4f9bbd30cb0fe8e34dbb956d0bfcd5f7214da40940792b093da44f4880a9fc91 |
| 槽 2，fit-b，种子 90102 | 4423ffe407ef67d31d816fd40df17fe6de71ed0dd53aad77c29453638815f3d0 |

发布采用同一文件系统的暂存目录，每件写完后同步，随后以 Linux RENAME_NOREPLACE 发布整批。存在的批次逐件比对，冲突即拒绝。实际重试保持全部文件 inode、mtime 及字节。没有建立 instance 或 attempt.json。子件的 attempts=1 描述原分配字段语义，发行不等于预留或消费该次机会。

**实际 worker 交接。** 主机管理 CLI 的 prepare-training-worker 与程序接口 prepare_worker 都从真实私有目录读登记/批/子件，调用 read_registered_slot 复核顺序、代际和槽身份；每次核对原统一树。随后启动不加载 .pth 的隔离进程，以同一树为 cwd 再按摘要直接读取私有三件，从该树实际导入原执行器、同步保护所有者、CV worker、训练入口和 rig，核对 __file__、内容 SHA、标定与完整几何。进程未创建后端、传感器或作业租约。宿主侧接口返回 PreparedTrainingHandoff，内有已验 runtime_root、allocation_path、确切 allocation_bytes 及批次/登记摘要，可供未来授权消费者使用。该结果只描述检查时状态；消费事务仍须重新核对资格并原子取得其授权。

**验收。** 两个独立进程各自再开隔离子进程读回两槽，得到相同证据 SHA256 707cde6b3d348166fc13ad7c78842eb5dc19e38fb4c8f509dd1461dbf98404cb。真实批次上的跨槽、错误标签/代际/校准/批次摘要均被首个不合格条件拒绝。隔离临时副本上的保护源改写、冲突重发均拒绝且不覆盖。冷读后目录仍只有上述三个文件；没有消费动作。负控原理由 cold-1/2.json 保留。

复核在工作树根使用项目虚拟环境、PYTHONPATH=.:src、OPENBLAS_NUM_THREADS=1，以 -B 执行本目录 verify.py。首发程序 issue_once.py 要求发行前尚无 batches，避免把重试误记为首次；正常幂等重试使用原管理 CLI 的 issue-training-owner。prepare-training-worker 需要 --generation、--registration-sha、--label、--calibration-sha、--batch-sha、--case、--case-sha，具体原值见上表及 cold-1.json。

当前真正具备登记、发行和零动作 worker 交接。实际运行还缺授权/消费事务、同作业真实执行保护安装，以及同次 RESET、原始曝光和当时 PRE/FEEDBACK 资格。原训练 V2 的物理派发拒绝仍生效。正式、留出、硬件、复位、积分与曝光均为零。
