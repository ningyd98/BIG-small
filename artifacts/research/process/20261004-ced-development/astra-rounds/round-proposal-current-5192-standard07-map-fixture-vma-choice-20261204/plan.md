# Standard‑07 只读映射夹具的 VMA 选择

## 失败定位

首次无业务控制在 before barrier 的 sample() 报 fixture mapping flags differ。旧代码先按库名、inode 与进程中同编号 FD 选行，然后立即断言权限与偏移。同一加载器文件可有多个 VMA；失败 JSON 列出五种权限/偏移组合，没有记录触发断言的行。即使过滤为 r--p 加 offset 0 仍不能独立证明由此 writer 创建。

## 限定修订

仅派生新的私有 probe 及独立诊断收据。writer 在原只读库 FD 上以明确 ctypes 参数及指针宽度的返回类型调用 libc mmap，长度一个系统页、MAP_PRIVATE、PROT_READ、offset 0。核 MAP_FAILED 和对齐，访问首字节，同 before/after barrier 保持映射和原 FD 存活，finally 用原地址与长度 munmap 并关闭 FD。地址取自 mmap 返回值，禁止从 maps 反推。

## 双向身份

回执记录 writer 的可跨 PID namespace 核对的身份（宿主冻结成员的 NSpid 映射及 start_tick）、地址、页长、offset、权限、fstat 的 major/minor/inode 和 FD。两次冻结内仅在同一固定 writer 中按数值范围准确匹配 [addr,addr+len)，要求恰一行；再分别校验权限 r--p、数值 offset=0、设备双分量、inode、受信路径、原 FD 和 mount 身份。合并、重复、部分覆盖或不明行都拒绝；其他 loader VMA 仅作为干扰记录。保留与原始 maps 行逐字段复核的原件。

## 验证顺序

先以保留的旧 RED 对照，在独立输入副本逐项篡改地址（含同库另一零偏移行）、端点、长度、offset、权限、dev、inode、writer 身份，检查缺行和重复行均拒绝。对另一真实零偏移 VMA 的地址，必须与单独保留的原 writer 分配回执核对，禁止仅以一份被替换的地址自证。随后用新输出路径及原独占 lease，按原隔离/资源前置与 frozen 控制做真实 before → root-change → after → release。原可信 mount 可见时命中同一对象，根切换后旧名真实 ENOENT，进程、挂载命名空间、VMA 范围、源 FD 对象和 mount ID 均稳定。保存 map_files 的实际 errno 或成功身份、根身份、两个冻结时标、退出/双流；任一不符保留失败并停止。

## 验收范围

保留父轮的 100ms 时限、独占 scope、解冻与退出保护。只签收无业务夹具的选行和本次受控根切换。attempt-03 未保存现场 VMA 或 PID 角色，仍未知；两项原 pytest 及正式准入沿父轮门槛另行核验。本轮写计划，无运行。

## 冻结输入

- `5d22a975b20667ba858870b82c72990f6bbe1cf17c673877ae772b2021defda8`  `/tmp/bigsmall-standard10-bounded-driver-01/probe_standard07_mapping_root.py`
- `0f53458b91e5123fc1240e2744195e6c5428450ab978c4b0bfab294ab3e891bc`  `cache/research/proposal-all-tests-sol62-20261130/current-5192-standard10-bounded-materialize-01/standard07-map-root-fixture-selection-red-01.json`
- `2091b8312de98c0dffb23ff7e344c3e49560faac8c90fc29b16b01c435c257ee`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-readonly-mapped-source-20261204/plan.md`
- `bacbe3e59b7b3f64f12f55089db01a7030e64577fd40e18dd88d177a20ca03c4`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-current-5192-standard07-readonly-mapped-source-20261204/plan.json`
