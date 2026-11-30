# 单一训练候选运行树

从原父树 2065 个文件逐字复制，在新私有目录中组合当前工厂、摘要校验、训练 owner 与 SQLite/worker 事务实现、原端翼模型、控制与保护、光学 V2、依赖及原发行材料。四个继承文件有变化，逐项列在 cold-readback.json；没有删除继承文件。最终树有 2091 个文件，排除锁文件本身。此前的独立 overlay 不参与导入。

最终运行代为 511b159c390e5592383ee56575ae6c8e8841934f6c488c6654464275046d215b，发行父代为 4a1576203e6082968d4e5e140df3996e41235c84e1276a545017e96fff971065。先对全部文件登记并哈希内容锁，再在树外以独立派生回执 39650eec4a7c73ad6fb9aea38986c2e99fef6c78c4590b33575fdb8196ba93fe 绑定候选 SHA、父 SHA、原发行索引及有序两槽。候选没有把自己的摘要写回文件清单或父协议。CandidateTrainingHandoff.receipt 显式区分这两个代际。原双摘要作业身份仍为原子分配 SHA 与原协议 SHA。

build-final 与 build-repeat 使用独立的新暂存目录实际再组装，完整校验后原子发布相同内容地址。两个隔离 Python 进程仅从候选树与明确依赖搜索路径导入，均实际运行两槽 prepare_candidate、原 owner 的任务上下文与同树归属检查、固定 TaskContract 软件重建，以及正常 NativeCollectionApplication 资源选择。24 个关键模块核验 __file__ 与 SHA，全部已载入项目模块又逐项核位置。两端翼后台均未初始化。原 prepare-only 拒绝保留，传入空现场 app 的借用与签名前核查均按原注册入口拒绝；错用父 SHA 作为派生回执也被拒绝。两进程结果字节相同。独立 stdlib 冷读核实完整父、子库存和继承差异，复核七份父发行材料字节。九项原角色来源中仅 native_guard_owner 文件变化；该类方法变化只涉及 run_from_worker、select_startup_resources，原保护方法 AST 未变。此结论属于源码检查，未测量现场保护表现。

本地私有目录为 experiments/results/g1-training-single-runtime-20261130。公开提交范围仅含源码、构建器、输入/结果及步骤报告。复现以开发工作树为当前目录，项目 Python 3.12、PYTHONPATH=.:src，执行 build.py 并传入私有输出目录；再从所得 builds/<candidate>/runtime-source 工作目录用 -I -S -B 执行 verify.py，传入派生回执 SHA。cold_audit.py 从工作树根用标准库独立验收。

## 执行边界

候选 dispatch_ready=false。后续需要训练专用的执行发行者明确授权候选与两槽、交接同一实际 worker、作业库和租约，处理首次消费与失败恢复；原通用 prepare_once 仍生成自己的 claim 和 run，不能直接替代。运行还需同次 RESET、曝光、编码器和真实同步保护。该候选没有创建作业/claim、签名、初始化、复位、积分、曝光或触及硬件；正式/独立评分均为零。
