# B0 回归夹具单叶恢复

原四模块95项为88通过、6跳过、1失败；test_existing_max_success_is_not_new_source_freeze 以测试文件的 checkout 根取相对叶，隔离导出不含 artifacts，读取即 ENOENT，后续原断言未执行。保留原回执。

从固定 bare Git commit 按下列精确 blob 导出字节，先核大小37987和 SHA256，再在私有 source 下创建缺少的父目录及该单一只读叶；禁止覆盖不同内容，禁止使用当前活动树替代或重新生成 JSON。保持候选生产源码、四个测试模块和其余 artifacts 不变。

新输出目录记录只补此叶的清单、pytest 命令、JUnit、双流与退出码。在相同解释器、配置、环境和原四模块顺序重跑；比对原95个节点身份和顺序。该节点须完整执行历史 valid 与实际绑定的原断言；原6跳过的节点和原因逐项核对，预期89通过、6跳过、自然退出0。新增失败保留并单列。本轮仅计划，不实施。

## 原四模块顺序

- tests/test_visual_worker_owner.py
- tests/test_ced_runtime_binding.py
- tests/test_visual_plan_wait_delivery.py
- tests/test_b0_active_snapshot.py

## 输入 SHA256

- `f1b6702a5f2d9b88a2cab90d6dd7aad0d5499d258b76c7f8cef4adf8ca2087c7`  `798701520e7b728e78058bf1f33ea73c761881f2:artifacts/research/process/20261004-qwen38max-closed-loop/verification.json`
- `bb7647d55bccfd73041b5b0857c3550aff4024be2b7a6d87a6a3fbd4d0e7d860`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/regression.stdout`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/regression.stderr`
- `a6f7e4ec18a446ff32b6671df849a901f454628832e4b6b41eb73b01aceaa0f6`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/regression.xml`
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/regression.exit`
- `2c3d8a142239ef4799c60696f179201fcc70bbff3c46f3fcd92434e4248b3685`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/source/tests/test_visual_worker_owner.py`
- `40b665857bec2c07c74e2f789d2ad28319e561ef856870b13aa190ed85be8d4b`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/source/tests/test_ced_runtime_binding.py`
- `10d6032da5748887477dcc5403a5c60eeace72dbfcf5a06f4847b9b11907190b`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/source/tests/test_visual_plan_wait_delivery.py`
- `01099e0a6199fe2dca1fa15a5c0af5f63e1daaee3b9c992314ea80f5a789c428`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/source/tests/test_b0_active_snapshot.py`
- `09eded10d43b923f95b1a986cd6ad53009cca058deb90ec9412a65222827313b`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-inventory-path-cost-20261205/plan.json`
