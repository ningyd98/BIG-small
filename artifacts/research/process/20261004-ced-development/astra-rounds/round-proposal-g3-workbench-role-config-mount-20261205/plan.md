# Workbench 冻结角色配置的只读挂载

## 原件

0cc900 在 setup 的真实角色校验处拒绝，早于 credential 读取。冻结报告 config_path 为 /tmp/bigsmall-plan-wait-development.ZEGBvi/live-sol62/runtime/configs/research/ced_roles.yaml，宿主原文件实际 SHA256 为 9ec3f29c9a8c60b7206a55c531b64023b893a9d006975e1efb8b50856cbd8bb8，与 config_sha256 完全一致。发布 verifier scripts/probe_rgbd_roles.py:249 直接读该绝对路径再验证 SHA；minimal --tmpfs /tmp 可遮蔽此文件。现有拒绝本身不显示 errno。

## 最小对照

保留原失败日志。使用相同发布源、相同空网络 namespace、相同其余挂载和 argv，在无实际凭据/无账户库的两次独立进程仅运行普通角色 verifier。A 用原 minimal，记录 exact config_path 的 stat/open 结果 ENOENT、角色 available=false；B 仅在私有 /tmp 创建所需空父目录并将宿主原配置 --ro-bind 到报告内完全相同的绝对路径。核同宿主文件设备/inode 与摘要、挂载 ro、禁网 namespace、完整角色报告及 wire 身份；再运行普通 validate_role_probe_bindings 和 verify_role_probe_evidence，核 available=true、scope=NOMINAL_PROBE_ONLY、同 bundle。禁止改报告、替换路径、复制生成另一配置、改 verifier 或重签。

## 准入

A/B 证实这项可见性差异后，沿既有真实 vault 预检工况添加同一只读 bind，保持原祖先、权限、锁、只读配置、禁网和零 provider 的约束；新输出名保存结果。若仍有其它文件缺失或角色/来源不同，保留新首拒并按现门处理。此计划只补该挂载，不授权付费、启动 worker 或更改先前原件。

原件与发布对象指纹见 plan.json。
