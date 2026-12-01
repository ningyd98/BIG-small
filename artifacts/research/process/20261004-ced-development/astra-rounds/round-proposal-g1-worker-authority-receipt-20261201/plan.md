# Astra 计划 · 核对生产授权读取器的真实拒绝

## 原始失败

g1-worker-prepare-01 在 fit-a 的源码、配方和 select_native_resources 验证之后调用原生 require_execution_release。本 schema 正常经 verify → _slot → _configuration，由冻结的 _OPERATOR_PUBLIC_KEY=None 触发 ValueError("no registered development training release authority")。首个 verifier 只查 prepare-only 子串，故原异常向上传递，验证进程 exit 1；fit-b 未执行该核验，原报告未完成，签发、物理积分、硬件均 0。首次原日志、空的私有输出目录及实际生成的外部准备材料不覆盖。

## 唯一修改

只修新 verify_worker.py 对 require_execution_release 的期望。原 helper 仅此调用，准确捕获 ValueError 并要求 str(error) 与整句 no registered development training release authority 字符完全相等；允许错误前缀/后缀、用宽松子串、异常类别或泛化拒绝作为通过均不合格。异常类型、文字或行为不符则保留/抛出失败；接受直接失败。保留原始错误文本作为每个槽未签发回执，不在生产路径制造异常，不替换 _configuration、生产公钥、原授权逻辑、数据、签名或状态。

## 验收

保存首个失败 verifier 的字节/摘要，先用严格断言的正负测试检查精确 ValueError、额外后缀、其他 ValueError、其他异常及意外接受。复核只读 01f2a8cd 子代及其授权文件字节、generation、key None，使用新的输出根，保留原 private 结果。两槽都走真实 _check_protocol_sources、select_native_resources 和 require_execution_release，逐槽记录未签 recipe、实际 schema、真实拒绝文本和原签发/消费未发生；两个槽的报告都完整再报通过。上一轮部署根的请求/配方比较独立继续，维持无 native/硬件/云任务。计划外失败完整保留并重新规划；明确路径提交推送并核 SHA。

## 验证命令

指定新的输出根，保留未完成的原报告。

```bash
ROOT="/home/ningyd/文档/ChatGPT/BIGsmall"
W="$ROOT/artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g1-worker-brake-activation-20261201"
R="$ROOT/artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g1-worker-authority-receipt-20261201"
env -u PYTHONPATH PYTHONDONTWRITEBYTECODE=1 "$ROOT/.venv/bin/python" -m pytest -q -p no:cacheprovider "$R/test_authority_refusal.py"
env -u PYTHONPATH PYTHONDONTWRITEBYTECODE=1 "$ROOT/.venv/bin/python" "$W/verify_worker.py" --build "$ROOT/cache/research/proposal-all-tests-sol62-20261130/g1-worker-assembly-01.json" --plan "$W/plan.json" --output "$NEW_OUTPUT_ROOT/verified.json"
```
