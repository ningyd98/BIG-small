# 当前 Harness 开发 wheel 的依赖与许可通知目录计划

基线 `122755b92a7deff3b1939f07f129c7f9321a8eb5`。现有安装收据提供发行名、版本与轮子 SHA，缺少逐包声明、递归通知路径及安装字节的对应目录。

1. 锁定开发基线和实际 wheel 构建提交 d916dc3a。核对上轮两份 pip 报告、公开收据和本清单中的原始轮子；只接受登记本地路径、文件长度与 SHA。特别区分旧 wheelhouse 内同名 BIG-small 0.1.0 与 dist 中本次 wheel。只读访问 run/build 的 dist-info，使用标准库；无网络、安装、重构建、服务或实验。

2. 按规范化发行名＋版本＋轮子SHA对齐 pip 报告、公开条目、wheel METADATA、安装 METADATA 和各自 RECORD。运行报告24项含项目本体，划分实际直接依赖与传递依赖（如 extras 激活的依赖）；单列构建报告与 venv 自带工具，列出 pyproject 声明的可选组和环境标记，区分“该 extra 未启用”和同名库因别的依赖已装。不得把整个55件 wheelhouse 列成运行依赖。

3. 逐 wheel 只读遍历全部成员和所有层级的 .dist-info/licenses、LICENSE/LICENCE、NOTICE、COPYING、AUTHORS/COPYRIGHT、第三方通知目录；对目录内任意文件名、扩展名均保留。辅以 License-File 声明、RECORD 路径与 vendored 子目录/文本线索交叉寻找内嵌通知。记录声明的 License-Expression、License、License-File、相关 classifiers 的原值和缺失状态；不得仅凭文件名、classifier 或仓库外链接推定许可。发现多个或冲突的声明分别注明来源。

4. 对轮子 RECORD 逐行核实路径唯一、安全、成员集合、算法、URL-safe Base64 摘要及长度，按格式区分 RECORD 自身、签名或允许的例外；独立校验安装 RECORD 中的实际字节，明确脚本重写、安装生成项、.data 路径迁移和无摘要项。逐份通知在 wheel→安装位置核对原字节；发现缺项、变化、不可读或无明示许可，逐包报告，不把未知记为核实。README 当前未授予项目许可，第三方文件依原声明记录。

5. 交付独立于既有 wheel 的 release-notices.md 与 release-notices.json。Markdown 列24个实际发行包、版本、角色、声明摘要和通知定位，单列构建与可选范围；JSON 逐件记录 wheel SHA、METADATA/RECORD SHA、字段、原始通知相对路径、长度、SHA和安装复核状态；嵌套通知按父 wheel 与子路径归属。说明从指定 wheel 的 ZIP 路径只读查看原文的命令、核对随附目录和产物身份的方法。发布摘要只给相对定位，不泄露私有绝对路径。不制作新许可证或作法律结论。

6. 用第二个读取器从原报告及 wheel 独立复算，检查24项完全覆盖、实际构建项一致、项目声明缺失标注、嵌套通知未漏。负控仅在内存或单独临时副本：换同名旧 wheel、篡改一个通知字节、删一个嵌套条目、把构建专用包计为运行包，均须明确失败。保留输入、缺失清单、失败与复核摘要；停止条件为原输入漂移或无法定位，保留其他已核实项。

## 输入 SHA256

同目录 plan.json 登记两份实际报告的全部轮子来源及摘要。

- `README.md`  `728a98d43268a6a1cca6876b6907395642d0740ad6bbb29f4f049c0fdfc1160e`
- `pyproject.toml`  `034a85388f25f1aedfb856f1783e6d3c6a3413f00d4a1825b907fe3749399565`
- `docs/harness.md`  `db0d9add3aeb1651bf8b20d9da1082d1fe97383ac7fbc4a47e7084733067a459`
- `docs/开题报告_集成电路工程_20261024.md`  `183c7e64aca750a3f9f4626e29721e4676dd69ebc12c81e02a6d822f915c726c`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round-harness-current-offline-install-20261130/installation.public.json`  `c61858a4cc7e279953db36137ff16d878717ce9e0577f8e71789d1e475ea16dd`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round-harness-current-offline-install-20261130/plan.json`  `534cc37148d8b6b763199a98fd48c99502e9fab4c7d66c76be19ba1126c13590`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round-harness-current-offline-install-20261130/verify_release.py`  `97980526ff590d777b2d8d64c2c5c17b10d19ee77b9c763940f40c52f162642c`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round-harness-current-offline-install-20261130/step-report.md`  `e6d4776bacb1a5bcf309aec0e6578b6e42f1023c560a950ad9a3fa46d1a455bc`
- `/home/ningyd/文档/ChatGPT/BIGsmall/cache/local-verification/round-harness-current-offline-install-20261130/install.json`  `cfefeda337dfa895fda08505a89bf3bcd110847050b5a1d81001c7fc295ff3de`
- `/home/ningyd/文档/ChatGPT/BIGsmall/cache/local-verification/round-harness-current-offline-install-20261130/build-tools.json`  `9e4cce944d79f8ca0507200f95a252faf49d0a9c0deb3ec2278ba2f31ab8c7a8`
- `/home/ningyd/文档/ChatGPT/BIGsmall/cache/local-verification/round-harness-current-offline-install-20261130/run/pyvenv.cfg`  `4bf91e6a2a09e112d0b32576a1daa98c7fbc252a74a08731c6140cd89ab79cb1`
- `/home/ningyd/文档/ChatGPT/BIGsmall/cache/local-verification/round-harness-current-offline-install-20261130/build/pyvenv.cfg`  `bb8f0ef2b62be6a71c8e6a5de64aba4fed0a80c3477d4e472058b17e19f4d3b1`
