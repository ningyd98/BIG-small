# Astra repair plan — successor allocation, 2026-12-01

Prepared by gpt-6.2-astra. Planned only.

## Failure

resume-132 exited 1, 63 passed and 1 failed; junit and stdout identify tests/test_protocol_generation_sources.py::test_successor_pins_immutable_first_actual_without_relabeling

## Root Cause

The test replays a one-allocation historical epoch against a shared live ledger now containing recovery-0002-attempt-1.json with protocol_hash acd437d2a2611a1aea3f79103e9d13b455ad36e3725606972f3ce890a7b4b6b0. prepare_successor_generation admits exactly the reviewed v1 hash 66570b912ba08e0924e4cbe31098be9df7f1f02ed43548b131f65b2695ded724. Rejecting this ledger at protocol_generation.py:362 is expected. Historical prepare and preflight captured 1/199 of 200 under overlay 4944004b4804cf2b9f403be1981b6ca1228889b53a6c434f39b60f50a2515db8.

## Prerequisites

Verify every listed SHA256 immediately before editing. Use original project root, absolute historical paths, .venv Python 3.12.3 and pytest 8.4.2, fresh writable temporary output, local filesystem only. Keep both allocation records as found.

## Reproduction

.venv/bin/python -m pytest -vv tests/test_protocol_generation_sources.py::test_successor_pins_immutable_first_actual_without_relabeling

## Scope

Only tests/test_protocol_generation_sources.py and separately stored round verification evidence. No production edits or raw/ledger mutations.

## Steps

1. Capture original failure in fresh log or retain frozen JUnit/pytest/audit as RED; compare both record hashes and the singleton allow-list.
2. Replace historical reconstruction against the live ledger with verification of frozen successor generation, reviewed predecessor and successor digests, archived prepare/preflight counts, first canonical allocation and original PROVEN result. Verify actual file hashes against historical evidence pins; assert both archive reports identify the overlay, recovery-0002 is the historical next assignment and preflight actual_calls is zero. Keep the original optional-artifact condition only for absent immutable predecessor.
3. Exercise current strict foreign-version rejection separately on an isolated CPU fixture carrying a canonical-looking second record whose version is foreign. Assert specific identity/version rejection before overlay creation. Preserve equivalent functional coverage for consumed ordinal, retry after PROVEN and predecessor source drift in CPU-only fixtures; inspect existing assertions and add any missing case. Do not bypass identity/path checks, skip on failure, rewrite history or authorize another actual.

## Verification

1. Run targeted historical and added negative cases plus CPU successor tests, then .venv/bin/python -m pytest -vv tests/test_protocol_generation_sources.py with fresh logs and JUnit. Require all collected cases to pass with historical inputs present. Recheck all frozen inputs excluding the intentionally edited test.
2. Record before/after test hashes, command, return codes and original RED alongside GREEN; then resume broader pytest under parent pipeline. Any unexpected failure or changed input requires a new Astra plan.

## Acceptance

Development test semantics and immutable evidence integrity only. No cloud/provider calls, native runs, hardware, new allocations or formal research acceptance.

## Inputs Sha256

- `fb228b6d906a5beb3c353357968d2e791d7385f7e805eb4de9e1f8ba3c0f2ac6`  `tests/test_protocol_generation_sources.py`
- `10883ac533a86b727d6510619877c4b3a9e7ac7c0aa138c8d4eb1c48d4ece068`  `src/cloud_edge_robot_arm/research/protocol_generation.py`
- `d41b9f9ee02929756ef10583c3c7236b5174d93e9119928234f4a273d785a50a`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-132/pytest.txt`
- `dbe000b5b58a04cca80aaabb4e7ee2f5f53bc953c375d86322ec910271e56cf8`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-132/junit.xml`
- `1f3e0ec0393c1aac05e54a2f4960b494913848074be659fdc66003690084dcff`  `cache/research/proposal-all-tests-sol62-20261130/pytest-resume-02/resume-132/audit.json`
- `ea21219b1cb98b7520526457211d4ff2dbfaf5a9311451897351a56b911276ba`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/protocol-final/generation.json`
- `4eb5f7653b5b7a89fe82e459c2613070ef969fb6821dc2f9d5ecb7d81d29d212`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/protocol-final/pools.json`
- `03b2d58ba30c3d50c853627b3515dde6210386dc80e47e163640bbb05af975d6`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/protocol-final/allocations/recovery-0001-attempt-1.json`
- `86cb787c4238b0361bfc4b14d2e8355bb8801f367b8da591d76fe0ebe0f5d4ee`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/protocol-final/allocations/recovery-0002-attempt-1.json`
- `9e0dc35d98acd8ed4bc3e152793fde6eeeccfa8afc79474e19538453b6facc4a`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/raw/recovery-0001/attempt-1/result.json`
- `9a4f804aef2b9ff77b16dfe1114649ae0d8693aaa848f850680d97e6527e888c`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/duration-fix/successor/protocol/generation.json`
- `71326015db2ea8673e6f9eeade36a96539a54d5d1237a4bce420d0930ef0e430`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/duration-fix/successor/prepare-report.json`
- `7c1db71b136a720a3e6bf1564b650b80cc60190f4fad625b88107557473457fb`  `artifacts/research/process/20261004-ced-development/astra-repair-execution/R07/producer/duration-fix/successor/next-preflight.json`
