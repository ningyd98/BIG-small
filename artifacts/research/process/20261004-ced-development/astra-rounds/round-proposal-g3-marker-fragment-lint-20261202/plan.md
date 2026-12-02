# 两处归档导入的 Ruff I001 修复计划

2026-12-02 · gpt-6.2-astra · 1712cde6

## 故障

普通 Ruff 退出 1，共两条 I001。read_fragment_depth.py 的 blind() 第 111–117 行及 check_fragment_depth.py 的 marker_controls() 第 57–63 行各一条。本次只读重现的命令、完整 stdout/stderr 和 SHA256 见 plan.json。两份先前真实盲读 JSON 均为 17,011 字节，SHA256 为 ff7d63911c9b69c2edf4ad557d8fd2a81462470466e45cdbb184a2a307501584；既有 controls.json 与退出、投影指纹单独固定。

## 修复范围

先核对脚本及输入 SHA。按本仓 .venv/bin/ruff check --no-cache --diff --select I001 的实际只读预览，仅在两个现有函数内把 vision.registered_objects 的 import 移至本地归档导入块首行，随后留空行。保留 sys.path.insert 在归档导入之前，保持盲读与评分进程/数据访问隔离。原报告、原日志及 frozen archive 不动。

## 验证与边界

复跑普通 Ruff 对两个文件，须退出 0。用相同投影指纹、同一隔离源码与依赖在新私有目录做两个全新盲进程及对照；要求两盲回执与修前原件逐字节相同，控制回执同样核对，实际导入源与版本一致。记录修前后代码 SHA、命令、exit、stdout/stderr 与步骤报告。若结果或导入身份变化，保留首败，交 Astra。仅离线 CPU 研究脚本整理，零仿真、云调用、实机活动或正式研究分母变化。

输入指纹与原始诊断见 [plan.json](plan.json)。
