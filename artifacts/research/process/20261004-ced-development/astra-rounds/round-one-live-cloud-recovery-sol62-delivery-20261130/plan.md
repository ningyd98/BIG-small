# 三份原始失败日志的交付检查计划

gpt-6.2-astra，2026-11-30。

默认暂存区空白检查将历史 pytest 证据中尾随空格列为错误。

复验 git diff --cached --check 返回 2，合并输出和 staged-check-original.txt 逐字节相同。日志行号分别为 16；11、12；10、15、20、37、40、44、45、48。已验证三份日志 index 与工作树字节一致。

pytest 的原始 traceback 含行尾空白。新保存的 Git 原始诊断同样转录这些字节。

分支 research/20261004-continuation，复核清单哈希和 index 字节；确认待交付路径及远端 origin。

只处理本轮计划、交付诊断的无损封装、原有交付路径的暂存检查与提交/推送。保持三份日志内容，不改 Git 配置、产品、测试和正式准入；不再进行云端推理或仿真。

## 步骤

- [ ] 用 gzip -n -c 将本轮 staged-check-original.txt 精确封装，gzip -dc 后 cmp 并验证解压字节数/SHA 与 inputs 相同；文本原件留本地，Git 仅纳入其 .gz。
- [ ] 以 git diff --cached --check -- . 和三个精确 :(exclude,literal)<path> 排除项严格检查其余全部已暂存文件；仅列出原三份日志的精确文件参数执行 git -c core.whitespace=-blank-at-eol diff --cached --check -- <三个路径>。两次返回码均须为 0。确认日志 index/worktree 与 inputs SHA 一致；遇其它错误保留原样，先按流程处理。
- [ ] 核查暂存路径无无关变动，记录步骤，提交并 push origin research/20261004-continuation，按 git rev-parse HEAD、上游和 git ls-remote 的同分支 SHA 核对。

三份 immutable 原件的 index/commit 字节和输入一致，诊断可无损解压，正常路径全部经严格检查。只有三个 SHA 实际一致且原件核对通过才报告交付。运行和研究结论沿用前轮独立证据。

## 原始输入 SHA256

| 路径 | 字节 | SHA256 |
|---|---:|---|
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-20261130/sol62-red.txt` | 1986 | `085d3f2d663eda2c6255f53b4d49d1329613e34eabd21429dd65db5dfe88a6b8` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-probe-compat-20261130/probe-compat-red.txt` | 1875 | `6a7efac51088c7bc3bce58cf5278361d71233a5bd09a009c2794cc9784c05a3c` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-reply-20261130/verification-pytest.txt` | 3616 | `da4910a2d6e3c30d6e982ccc5972d61b55ead7c261ff5073f057977b2911ec06` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-one-live-cloud-recovery-sol62-delivery-20261130/staged-check-original.txt` | 2170 | `d17ec5b4890ab4d0b07b812e73073c2429f2eba14f1cb4c45e79496c43ba75bf` |
