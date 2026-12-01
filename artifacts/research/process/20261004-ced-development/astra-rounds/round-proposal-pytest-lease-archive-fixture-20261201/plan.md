# R102 归档夹具隔离复测计划

gpt-6.2-astra；仅计划。HEAD 6ced1818899fa0b9bb403bbf9397ae2bc6e879c0。

## 失败与根因

- green-module 原始退出码 1，104.12 s。JUnit 为租约交接 25/25、租约控制 11/11、operational windows 31/32。唯一失败节点 tests/test_operational_windows.py::test_public_replay_descriptor_never_live_authority 在读取历史 visual_bootstrap.py 时抛出 FileNotFoundError。随后的 visual_supervision.py 比较还未执行。legacy_codec 从当前目录按固定路径读取并编译两个原件。

## 限定修改范围

- 仅在新的临时源码副本补齐 fixture_paths 下两份归档字节。源码、测试、R102 冻结目录和原始测试输出均保持原样。本轮不改变导入逻辑、跳过逻辑或断言。

## 实施与复核

- 核对输入表。复制 green-module 实际 rootdir 到独立 scratch，保持同一 src、tests、pyproject.toml 和依赖。对两端 src 与 tests 各自生成仅包含 *.py 的内容清单，按路径排序，每行 SHA256、两个空格、相对 scratch 根路径、LF，核对清单 SHA256 与 python_tree_manifests。源目录丢失时仅可使用通过相同校验的字节副本。

- 用两个相对路径在新根下创建父目录、复制冻结字节，并与输入表逐文件复核 SHA256。新根为 pytest 工作目录；解释器和参数沿用 argv.txt，只把 --basetemp 和 --junitxml 换成独占全新路径，输出日志也写入新目录。确认导入指向新根，使用原 CPU 模拟夹具，无真实设备、云端或外部凭据。

- 先仅运行唯一失败节点一次，保存命令、JUnit、退出码、stdout/stderr 及输入输出哈希。验收为选中且通过 1 项，无跳过。若出现新的异常，封存本次结果并另立 Astra 计划。

## 覆盖合并与验收

- 原 JUnit 的 67 个通过节点，加本轮同源码同环境、仅补齐归档依赖的 1 个通过节点，按完整 classname/name 核对集合恰有 68 个唯一节点，无缺漏、重复替换或意外错误。需显式标注跨两次运行的组合覆盖，不得称一次 68 项全绿。若要求单次模块全绿，在同一新根以原三个模块、新临时目录重新执行，单独记录结果。

- 仅计软件验证。步骤报告记录原始环境失败、复制清单、复测与组合方式，汇入阶段总结。真实运行和正式研究验收均无新增证据。

## 夹具相对路径

- `artifacts/research/process/20261004-ced-development/astra-rounds/round102-p5-preflight-plan-shape-20261008/implementation/source-before/src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py`
- `artifacts/research/process/20261004-ced-development/astra-rounds/round102-p5-preflight-plan-shape-20261008/implementation/source-before/src/cloud_edge_robot_arm/repositories/event_autonomy/visual_supervision.py`

## Python 源码清单摘要

```json
{
  "src": {
    "files": 419,
    "sha256": "dc4b3efc779a683c013002afac45a54b52422ca647c1ed2586329826507fe235"
  },
  "tests": {
    "files": 316,
    "sha256": "b89a421b040af6f660c38dfbc2c62fb16c9a8b274c097ff196ad2c4cd9cd6d31"
  }
}
```

## 输入

|路径|字节|SHA256|
|---|---:|---|
| `AGENTS.md` | 1835 | `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-lease-cancel-payload-20261201/plan.json` | 8100 | `9fc9bda865868458a83defcb87a8acb6a9df949c808270b85708080437f41af3` |
| `cache/research/proposal-all-tests-sol62-20261130/lease-handoff-development-01/green-module/pytest.txt` | 17365 | `076bf1d50f30c12f14fdafc394e860b41e18a72f55f09c593ad8ab42a48c7b62` |
| `cache/research/proposal-all-tests-sol62-20261130/lease-handoff-development-01/green-module/junit.xml` | 17227 | `d12ac1859389a7aec1413e32814f2727a02d09be20837dfa4dd68d00d480297a` |
| `cache/research/proposal-all-tests-sol62-20261130/lease-handoff-development-01/green-module/exit` | 2 | `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865` |
| `cache/research/proposal-all-tests-sol62-20261130/lease-handoff-development-01/green-module/argv.txt` | 486 | `278e9975ae4e6269f817637284302c6869b784c0015dcada1226ce18599a4ced` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round102-p5-preflight-plan-shape-20261008/implementation/source-before/src/cloud_edge_robot_arm/repositories/event_autonomy/visual_bootstrap.py` | 42649 | `465dfe42aca7e005933cb6d163344b3b5ebdfec6106cf9ce0295f1c910770584` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round102-p5-preflight-plan-shape-20261008/implementation/source-before/src/cloud_edge_robot_arm/repositories/event_autonomy/visual_supervision.py` | 34216 | `c73908964542d843c8bc28cc230dc651403dcfdb7c843be500f6644c21f7d162` |
| `/tmp/bigsmall-lease-cancel-source-aR2boR/pyproject.toml` | 2486 | `42fdefae6dff25d26e3ded9ab39c7910ee8116f4aed2e9d8f60eee23809e0933` |
| `/tmp/bigsmall-lease-cancel-source-aR2boR/tests/test_rgbd_lease_handoff.py` | 27310 | `9d3e71c667fe9de09c5ef946873c2bd3c5d14408f04a22a9175c2f102512348e` |
| `/tmp/bigsmall-lease-cancel-source-aR2boR/tests/test_rgbd_lease_control.py` | 5027 | `54ca60069914b222a3f558da5b807310f41bdde489cbff494ad4a43539eedaad` |
| `/tmp/bigsmall-lease-cancel-source-aR2boR/tests/test_operational_windows.py` | 45491 | `6ff82e2e5822a62abc9c3de8b9947b215fac2d24ceb216135c7ba4a4ed552203` |
| `/tmp/bigsmall-lease-cancel-source-aR2boR/tests/test_visual_worker_factory.py` | 15847 | `5f99a6bf6e9850875423a5a9eca5f47bbe88e4ff12b97048f218de19b76c57f9` |
| `/tmp/bigsmall-lease-cancel-source-aR2boR/tests/test_visual_supervision_repository.py` | 19546 | `a6b61e48f4fa6aeedb076997d38365b3071b7fa7018b8c97937449b57f87574a` |
| `/tmp/bigsmall-lease-cancel-source-aR2boR/src/cloud_edge_robot_arm/simulation_runtime/worker.py` | 95985 | `65fc357b187eb621a928c3e610fe57c1bcf4696729cb082e331aad90d5637edd` |
| `/tmp/bigsmall-lease-cancel-source-aR2boR/src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py` | 138430 | `6e1ae6471e5d75c195057e1f8e1f90854b1efcfe21f21660bd0a7d75a6d21eb2` |
