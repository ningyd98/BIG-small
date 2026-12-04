# r593 评分沙盒来源挂载

九个真实光学控制均已采集，零命令，正式槽零；首次盲读 A 已封存。首个评分在 build_r593_action_protocol→source_inventory→regular 处拒绝。源码清单还要求 runtime 根 pyproject.toml、scripts/collect_native_calibration.py；原评分的 src/configs/assets 挂载未覆盖两叶。

只新建私有 sibling 评分启动包装器。对两叶逐一检查无词法符号链接、普通文件、与提交41628692和所列SHA相同，再在评分专用 bwrap 原路径各做一次 --ro-bind；可创建只读挂载所需的空 scripts 父挂载点。其余封闭参数、读取代码、模型、评分和盲读输入均保持原样。禁止挂整仓或整个 scripts。

保留原 A、失败 stderr 和全部九例原件。复核 originals.sha256、原 A 和盲输入清单，沿原独立盲沙盒执行 B，新无覆盖目录保存两份独立 score 进程结果与双流/退出码，分别只读 A/B。盲侧不得接触实例/标签/注册XML或评分输出。要求 A/B sealed 逐字相同、两次评分自然0且逐字一致、九例标识完整、原件前后SHA一致；不同或新的错误则保留并暂停。仅恢复已有控制证据的评分，不重拍、不改源、不运行运动或授予正式资格。

## 输入 SHA256

- 42c9f8b171a72038bfd3c7ad16371580fed898f7b3a7ad730067a46ea4e50dbe  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/pyproject.toml
- 3243f3999cafd30b70618ecf1cae57c3a5fdae56279abf5d73bfdcd1eb275cb6  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/scripts/collect_native_calibration.py
- 376f9beaeaca083f0343029ce28d911a0fe69aa4313d74d590b07581c1340da5  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/research/native_calibration_collection.py
- d49f88da1eb444fe3df5a82cac8342829de205908ecb6dfcee738f8171c4446d  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/research/native_r593_action_collection.py
- 0651b028e908320eb1b8c2a4e63cd3ec56512a417306786db6a89bcfd45c82ce  /tmp/bigsmall-r593-paired-controls.rFCGzA/originals/terminal.json
- 0e22a778c40a26d6c124e4320e178f61be975c60f72546fdafd44a8c8ed462dc  /tmp/bigsmall-r593-paired-controls.rFCGzA/review/score-a/stderr
- f988f87efc74ecce51ea697c7ef9d3796b260709fe7929470673c7e4f9e47028  /tmp/bigsmall-r593-paired-controls.rFCGzA/review/originals.sha256
- fe0d910c6d1be7c757b82e1ed747a80a9244722754f384dac7332566f5ae5ba9  /tmp/bigsmall-r593-paired-controls.rFCGzA/review/blind/manifest.json
- 254dae08ae858d37a42e3027b9310e5115d0d97de055d2c22112b9ae28744f87  /tmp/bigsmall-r593-paired-controls.rFCGzA/review/blind-a/sealed.json
- e902435216dfcb2f5391b7ad38cd78d0c486b6ac72664361eefb7d9e4f2071d7  /tmp/bigsmall-r593-paired-controls.rFCGzA/registry/manifest.json
- 83c7aaa163274a585be3e8f1f2cdeb263c76b549c342838d96c53d53333f1aa0  /tmp/bigsmall-r593-paired-controls.rFCGzA/program/read_controls.py
- 147ef4f8b0aab7c39cb17db22cec1f2a84d7584f6f47ae97967752f05375877c  /tmp/bigsmall-r593-paired-controls.rFCGzA/verify_controls.sh
- 3f22adaa0ef7579be22f1efd8c88ad04b7d9b329fddc8a304dca7881347b6da0  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-r593-real-occlusion-controls-20261205/plan.json
