# G4 原池0006与0007离线再准入

GPT-6.2 Astra · 2026-12-02 · 根 a1cf73c2。五项分配前缀、两项许可及输入SHA256见 [plan.json](plan.json)。

## 问题与再准入依据

原批次依约在0005停止，0006、0007从未分配。0005因实际APPROACH超时而FAILED；末尾一秒持续右指接触、误差平台，静态IK有解，接触力未记录，因果未证实。原生产者、独立两份读回、分配和来源无损坏证据。将这个合法案例失败永久保留并计入分母，允许在原规则下独立评价两个已预排场景；不推断它们必通过。根 a1cf73c2，初始3 PROVEN、2 FAILED、195未分配，正式在线0。

## 限定范围与新目录

新轮目录仅编写小型续跑适配和定向测试，在全新私有 g4-canonical-offline-resume-01 保存日志、两组目录、快照和派生件。原批次 batch_gate / reader / summarizer 复用原函数与实测版本或复制后验证原字节；旧 run_batch 对4–7、前三项和旧目录的硬编码必须在新适配内显式换成独立清单，不修改原案卷或冻结H5。五条初始分配由 initial_allocation_sha256 精确逐项验证，与 first_batch 许可分别读取。禁止从实时目录推断授权、忽略既有失败，或将其解释为本批的新失败。只允许0006/1然后0007/1；新目录和输出必须是真实未占用独立路径，不许覆盖、alias、symlink、转存旧结果。

## 开发验证命令

新增 test_resume_gate.py 后用 .venv/bin/python -m pytest -q <new-round>/test_resume_gate.py <old-round>/test_batch_gate.py，并运行原批次实际隔离回归命令，验证 pytest 与运行模块来源和退出码。临时账本覆盖五前缀允许且两个历史FAILED保留；缺/改/多/调序许可、错误fault/row/H5、0002或0005重试、0007先于0006、占用输出、竞争租约、空间不足、缺结果或双读不一致均拒绝；0006 PROVEN后仅0007，0006新FAILED则停。单独检查精确最终清单和历史不变，无fixture覆盖真实CLI门。

## 实际准备与资源

先独立查 H5 兼容、外部 digest 和 generation SHA，全部200原池顺序/配置/日程、原始五组保留文件与输入SHA、33历史绑定、全runtime及原生lib文件和实际导入。用原 .venv/python、-I -B、匹配 native_environment 的 MuJoCo 3.3.7 CPU EGL llvmpipe；检查 BOOTTIME、boot与源、环境白名单、擷取实际进程映射/退出。新批独占租约、原批相同全局EGL锁、生产者原生renderer独占顺序，维持原普通CLI对竞争锁的拒绝。检查私有与账本同一文件系统，每批并逐行保留10 GiB底线+每剩余行2 GiB+经计量日志/冷读余量。最大两次生产调用、3600秒生产墙钟，各行60秒故障墙钟/模拟、1800秒总操作、2GiB原件；无云、无硬件、无隐式重试。

## 普通CLI与冷读

所有路径解析为绝对，工作目录=已资格验证runtime。先以 .venv/bin/python -I -B <runtime>/scripts/generate_rgbd_protocol_evidence.py --protocol <existing-v5> --assignment <approved-id> --attempt 1 预检，确认H5、当次attempted=5或6、原池行/层/方向/eligible/预算和真实ledger；执行同命令追加 --execute-once --expected-protocol-hash <H5> --output <new-private>/<id>/raw。各次用独立冷进程 .venv/bin/python -I -B <old-round>/read_batch_trial.py <runtime> <existing-v5> <new-trial> <H5> <attempted-before> cold-a.json，然后冷进程 cold-b.json。校验严格物理/墙钟 S/T5、来源及完整raw哈希、进程实际返回码，两份回执逐字节一致。对 FAILED 亦保留双读并停；原件缺失或新异常即停止保全证据另订 Astra。一次启动后消费状况不明禁止自动重启。

## 验收与下一行门

第一个0006的正常CLI与两份独立冷读均PROVEN、所有冻结门通过、原五条哈希不动、恰新增其指定allocation才允许0007。新FAILED、未知、超时、覆盖异常、锁竞争或任何未满足条件不可继续。两行完成后停止，无0008、无0002/0005重试。各组保留原始失败、过程、开销与来源，单列已验证/失败/已分配无结果/未分配，各层和原分母200、读回时限及不确定性、前后清单；无正式在线G4或训练计数。公开派生报告和散列，原件仍本地私有；经核验的明确路径提交推送并核对三个SHA。
