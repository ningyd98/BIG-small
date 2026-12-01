# 取消事件与任务所有权断言修复计划

gpt-6.2-astra；仅计划。HEAD 6ced1818899fa0b9bb403bbf9397ae2bc6e879c0。

## 新增失败

- green-01 退出 1，五项中四项通过。取消用例第 599 行将空字符串与替换租约比较失败。之前关于返回值、任务状态、取消标志、当前 worker 和 lease 的断言已通过；下一行 worker payload 断言尚未执行。

## 原因与证据

- request_cancel 读取当前任务，向 update_status_cas 传入当前身份作为 expected_worker_id/expected_lease_id，进入 WHERE 比较；写入参数 worker_id、lease_id 均为空。SQL 的 COALESCE(NULLIF(...), existing_column) 保留当前所有者。事件记录写入参数。故出错的是测试对事件字段的解释。只读不可变方式读取的原库摘录见下表；请求记录和转换记录同为 cancel_requested，通过 previous_status/next_status、reason_code 与 sequence 区分。

## 修改边界与步骤

- 实施前核对全部路径或等字节副本、哈希、原始数据库无待合并 WAL、候选源码和原始 RED；将候选文件复制至新隔离目录，保存改前改后差异。仅在失败测试 test_cancel_racing_handoff_cancels_current_job_without_restoring_old_owner 内修正断言；四项已通过的候选改动维持原计划范围。

- 保存旧 job.worker_id/lease_id。在 handoff 后且取消前读取替换后的任务，断言 RUNNING、worker 和 lease 对应 replacement，且都与旧标识不同。取消后保留当前所有权、数据库返回一致、状态与标志检查。以同一 job/run 筛选惟一 new_owner → RUNNING 事件（payload 核对 replacement），同一 job/run 的 operator_cancel 请求事件及 RUNNING → CANCEL_REQUESTED 转换。断言 handoff.sequence < request.sequence < transition.sequence，转换 payload 的 status 与 CANCEL_REQUESTED 一致，worker_id 和 lease_id 均为空字符串。序号值及随机 ID 只作取证；断言使用本次运行值。

- 产品事件语义、SQL、事务、锁、白名单、辅助函数、超时均在本轮范围外。若实际合法调用发生换主、记录缺失、顺序错乱或其他新错误，保留新 RED 并再次请 Astra 制定计划。

## 验证与验收

- 使用原本地 Python 3.12.3、pytest 8.4.2 和匹配依赖，在无硬件/云/凭据的隔离源码、独立临时数据库下运行。先重放 green-01 指定取消节点以确认 RED；改后单项通过。按原 argv 的五个节点以全新 basetemp、JUnit 和日志目录连续三次运行，逐次记录 5/5。再按上轮计划独立运行整模块 25 项及相邻 lease_control、operational_windows 回归。每次使用从未存在的输出目录，勿将原 argv 中的原始基目录或 XML 路径用于复跑。

- 原库、原失败、候选和实施前快照均保留；每步记录命令、实际返回码、JUnit、stdout/stderr 和 SHA，汇入步骤报告与阶段总结。核对本轮补丁只触及单一取消测试；隔离成功后方可按父轮纳入整体软件门禁。设备运行、云端运行、正式研究验收没有在本轮执行。

## 原库只读取证

```json
{
  "job": [
    {
      "job_id": "job-72b08213771c449b",
      "run_id": "run",
      "status": "CANCEL_REQUESTED",
      "worker_id": "new-worker",
      "lease_id": "lease-fe3571d234aa4f44",
      "cancel_requested": 1
    }
  ],
  "leases": [
    {
      "worker_id": "worker",
      "lease_id": "lease-28fbb1a5daea46e1"
    },
    {
      "worker_id": "new-worker",
      "lease_id": "lease-fe3571d234aa4f44"
    }
  ],
  "events": [
    {
      "job_id": "job-72b08213771c449b",
      "run_id": "run",
      "sequence": 11,
      "reason_code": "new_owner",
      "previous_status": "STARTING",
      "next_status": "RUNNING",
      "payload_json": "{\"lease_id\":\"lease-fe3571d234aa4f44\",\"status\":\"RUNNING\",\"worker_id\":\"new-worker\"}"
    },
    {
      "job_id": "job-72b08213771c449b",
      "run_id": "run",
      "sequence": 12,
      "reason_code": "operator_cancel",
      "previous_status": "",
      "next_status": "",
      "payload_json": "{\"requested_at\":\"2026-12-01T14:47:04.387625+00:00\"}"
    },
    {
      "job_id": "job-72b08213771c449b",
      "run_id": "run",
      "sequence": 13,
      "reason_code": "operator_cancel",
      "previous_status": "RUNNING",
      "next_status": "CANCEL_REQUESTED",
      "payload_json": "{\"lease_id\":\"\",\"status\":\"CANCEL_REQUESTED\",\"worker_id\":\"\"}"
    }
  ]
}
```

## 输入

|路径|字节|SHA256|
|---|---:|---|
| `AGENTS.md` | 1835 | `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-lease-handoff-20261201/plan.md` | 6968 | `226221bcfd9f530392f611b27f9be34dbe972b9c6d9712450e03c974b765e46e` |
| `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-pytest-lease-handoff-20261201/plan.json` | 7698 | `027b2e30dc2f0ede4d78ecefd77f8c34bee89718e4f0da129d0b169683afed25` |
| `tests/test_rgbd_lease_handoff.py` | 23788 | `2eea572c84097366671b22a9ca75e044a1a732ce45554dad252ae16d2fb13987` |
| `/tmp/bigsmall-lease-source-zFJ9Wl/tests/test_rgbd_lease_handoff.py` | 26344 | `9959abf14b476bf36ebb6228e22a6af87cef49754e56b046a7dbaecf46a07057` |
| `src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py` | 138430 | `6e1ae6471e5d75c195057e1f8e1f90854b1efcfe21f21660bd0a7d75a6d21eb2` |
| `/tmp/bigsmall-lease-source-zFJ9Wl/src/cloud_edge_robot_arm/simulation_runtime/sqlite_repository.py` | 138430 | `6e1ae6471e5d75c195057e1f8e1f90854b1efcfe21f21660bd0a7d75a6d21eb2` |
| `cache/research/proposal-all-tests-sol62-20261130/lease-handoff-development-01/green-01/resource/test_cancel_racing_handoff_can0/lease.db` | 126976 | `7fbfad2771c79dce846bc7285b0bcfc1e899fe48ef28dab97e9de6851d86ae26` |
| `cache/research/proposal-all-tests-sol62-20261130/lease-handoff-development-01/green-01/pytest.txt` | 2797 | `aa410dcaaf45510973ac82c235069316e3f67b589903c582867a1ae505751fcf` |
| `cache/research/proposal-all-tests-sol62-20261130/lease-handoff-development-01/green-01/junit.xml` | 2311 | `8de40f2c3ef99e2fd70bb22a9c7cd11663db95966fab5cb334f9e71066b362f5` |
| `cache/research/proposal-all-tests-sol62-20261130/lease-handoff-development-01/green-01/exit` | 2 | `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865` |
| `cache/research/proposal-all-tests-sol62-20261130/lease-handoff-development-01/green-01/argv.txt` | 855 | `c123d119ddce74de5ce7f695e6dfdf6985ed541895299c69f000bafca8372c1e` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-184/pytest.txt` | 31578 | `37d64c66e2bd4b595fd7fcc982c49ee79072754ed1bb1402455cbef5c42c1967` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-184/junit.xml` | 30623 | `37c405f050be4445cba5ab8bd66746ac2138910d7fcfe0ee02d9af79939e1bc9` |
| `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-184/audit.json` | 7011 | `fcafa6eac06490cc52eca37e656f6b1d5518d8a1e344d833528c8b828608678b` |
