# 0013 测试导入路径及回归收集文件核验

GPT-6.2 Astra · 2026-12-02。确切7个本地文件的顺序、外置模块及输入散列见 [plan.json](plan.json)。

## 一、测试隔离导入

第一次原pytest RED退出4，test_release.py第15行导入batch_gate失败，approved()尚未调用，故不是预期RED。只改该测试顶部：由规范__file__父目录显式绑定 PREVIOUS=HERE.parent / "round-proposal-g4-canonical-offline-batch-20261202"，与 BATCH 一同在依赖导入前加入确定顺序的受信绝对路径。核验batch_gate/run_batch从PREVIOUS、batch_permit从BATCH载入；不得靠导入先后、副作用、PYTHONPATH或重排豁免。维持批准和输出断言；不改真实入口。先Ruff0，再在旧registry及固定预镜像仍匹配时仅运行旧计划指定test_exact_release_and_previous_digests，写新red-import-fixed回执，预期失败须来自approved()拒绝尚未登记的路径。成功或异常均留证后再走原许可流程。

## 二、收集文件边界

外层适配器在真正collect前假设len(files)>8并失败。经对0012 collect.stdout和selected.json逐项查证：有序tests/文件恰7个；另外存在一个外置绝对路径测试模块，对应collect.stdout中的::开头身份。完整实际selector前缀是7个本地+1个外置，共8；七项断言仅针对本地文件子集，不能丢弃外置模块或把裸::当路径。按structured local_collection_order恢复历史收集顺序，将已哈希的外置模块追加一次。对照120个带文件实际selectors去重后验证该8文件集合一致，对照归档stdout验证7个本地顺序。仅修本轮外层适配器这一来源/长度断言，不动已验证select_exact_regression、JUnit身份、额外227、旧/新test-runtime源或pytest评分。当适配器已另将外置模块单独附入时，只替换>8为精确7并验证外置出现一次，避免重复。新collect-only严格要求347唯一身份(120+227)，选出120节点和真实selectors与旧逐项同序；少文件、多文件、重复、错序或漏外置控件须拒。运行真正120时才用120精确selectors，不以八文件执行测试。

## 证据与边界

两组修复及检查可独立进行，分别保留初次exit4完整日志与外层首次stdin断言原文（如工具原文尚未转存，在独占新路径存原文并单独记SHA，不伪装已存在）。所有新日志/收集数据用新名，不覆盖任何原回执。若出现新差异停并另订Astra。无原生、云、账本或产品改动，本轮不授权提前添加registry或通过伪造RED解锁后续。
