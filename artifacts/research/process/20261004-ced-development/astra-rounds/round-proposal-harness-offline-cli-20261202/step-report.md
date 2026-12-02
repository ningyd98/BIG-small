# Harness 离线 CLI 的实际安装与执行

旧 wheel 的绝对路径 `bigsmall` 命令退出 127，`python -m cloud_edge_robot_arm` 退出 1。新增包内入口后，在全新的构建和安装虚拟环境离线生成候选 wheel，验证 426 项 RECORD 和依赖完整性。候选 wheel SHA256 为 `145c5eaa3d2b375e897988479322d1132c7b55d816fa79073884ad84cd712fe2`。[控制台原退出](cli-red.stderr) · [模块原退出](main-red.stderr) · [验证回执](verification.public.json)

在仓库外空目录，两种正式安装入口各执行两次。四份 JSON 和带 audit hook 的独立模块执行逐字节一致。两种帮助命令分别退出 0，缺少命令、未知命令和非法参数分别退出 2。独立检查确认 CLI 源于实际安装，未发出 socket 或子进程操作。旧版已通过的契约、状态机和游标回放字段继续逐项匹配。[实际 JSON](demo.public.json) · [安装只读复核](installed.public.json)

根工作区 CLI 与状态机 10 项定向测试通过，新增文件常规 Ruff 通过。示例在内存验证契约、非法转换和事件回放。本轮无模型请求、物理试验或正式研究计数，wheel 原件仅保存在本机。
