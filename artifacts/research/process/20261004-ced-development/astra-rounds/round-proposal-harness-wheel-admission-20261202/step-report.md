# Harness 基线 wheel 清洁安装

从固定提交 `1712cde6` 导出打包所需的已跟踪文件。构建和安装分别使用新的 Python 3.12 虚拟环境。从本机缓存找出完整兼容的依赖 wheel 后，离线完成构建和非 editable 安装。基线导入在安装前按预期失败，安装后 `pip check` 通过。基线 wheel SHA256 为 `3a232c8002a5d80881b720d43029cd9b1a0351dec3b5e7cc1ca07fa577cb6332`，完整核验 423 个 RECORD 文件。[发行物](package.public.json) · [安装依赖摘要](installation.public.json)

两个仓库外冷进程输出逐字节一致，均从安装环境加载实际模块。10 步契约 JSON 往返和 schema、五个状态的合法链、非法跳转拒绝及三个事件游标全部通过。验证进程禁止 socket 操作，未使用凭据。[双冷读回执](verification.public.json)

旧 wheel 无控制台入口，也无包 `__main__.py`。后续轮次从同一干净环境记录两种实际入口缺失，并重新构建具有离线 CLI 的候选。MuJoCo 与正式研究冻结结果依其独立证据。[离线 CLI](../round-proposal-harness-offline-cli-20261202/step-report.md)
