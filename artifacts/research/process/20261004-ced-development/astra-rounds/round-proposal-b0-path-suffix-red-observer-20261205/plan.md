# Path.parents 直接调用观察器修订

保留原 RED 的 exit、双流及 JUnit。两个测试中目录“.”拒绝通过；主测试在根的首次 parents 访问即从观察器第24行 relative_to 递归到 CPython 3.12 pathlib.py:678 other.parents，尚未完成55文件检查，也未测得候选效果。

只在全新私有 sibling 测试改监视器。打补丁前保存 Path.parents 原 property 与本进程实际导入 pin_worker_source_inventory.__code__。访问回调仅以 sys._getframe(1).f_code is target_code 判断直接访问，用 os.fspath(path) 记录原绝对字符串；任何调用者均继续原 descriptor.fget(path) 或原绑定 __get__ 恰一次。不要在回调中调用 is_relative_to、relative_to、resolve、parents 或重新读取已 patch 的 property。真实 read_bytes/is_symlink 也各调原方法一次，计数可用预计算的绝对字符串至成员键映射。生产 resolve/is_relative_to 的间接调用完整通过，不进入直接构造次数。

先在小夹具验证直接访问计一次、经 relative_to 的间接读取不计但返回值/异常与未装探针相同，检查同一函数确实来自当前臂。基线和候选各从独立进程、不同输出目录加载各自源与同一测试字节；记录 Python、源、用例 SHA、双流、JUnit、exit。基线应完成真实55文件与全部原 symlink 次数断言后，仅在 <=2 目标断言得到预期 RED（原直接表达式为根1+55叶）；候选须保持摘要映射、每成员恰读一次、逐路径 symlink Counter 及“.”拒绝，直接访问符合原阈值。不能单靠挪入 helper 降低计数；父轮仍须核真实分配/时序和无探针性能。

任何新异常或无法证明来源时保留失败。计划仅授权私有观察器修正；既有产品校验、原安全拒绝、历史失败和下游准入保持。此轮不执行测试、原生或云。

## 输入 SHA256

- `3247759496c517634e38182c31f80acd7ef838cb3bb55f37679050f042a93d94`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/test_lexical_suffix.py`
- `994b4cf5f96acc03f46e34d40b10b8c4c215df9ca7e1a2e6cda4d65df1714ae2`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/red.stdout`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/red.stderr`
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/red.exit`
- `ffdcd181b790b1aa61ee3170fbf8c3279b416eb63818b1f4904d4901e770b19e`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/red.xml`
- `1752db793b60a74f513bfff8fa0c4dea1f2a97bc3f23c79e3c257a1e867f1237`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/preflight.json`
- `e1d400444a56fdcdf95269fe36444da3b601403f1f5fc3cfefe2c5e84629c5cc`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/durable-inventory.json`
- `de95ed7cdf6b960e00598cde4b4a157ba7276040cd9d60980b5348b063ff359b`  `/tmp/bigsmall-b0-path-suffix.oAqfqi/source/src/cloud_edge_robot_arm/vision/worker_owner.py`
- `b43e134bf7479759838b4ecec3d78e0e67fdfde2d671c5c2d7886a47da93885d`  `/usr/lib/python3.12/pathlib.py`
- `44786029eb0ecc1b5b3f39d74df71861df2ad1f0e01290e0c4c25f16dd3160e7`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-inventory-path-cost-20261205/plan.md`
- `09eded10d43b923f95b1a986cd6ad53009cca058deb90ec9412a65222827313b`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-source-inventory-path-cost-20261205/plan.json`
