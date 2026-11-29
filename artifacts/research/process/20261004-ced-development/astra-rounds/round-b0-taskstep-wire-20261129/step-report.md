# 首次验证

仅允许 TaskStep 省略 metadata 后，归档 publication 仍为 False。递归定位到 TaskContract 的序列化器也会省略空 metadata。三组仓储测试返回 81 failed、89 passed、4 skipped、50 errors。后续修复见同级 round-b0-contract-wire-20261129。
