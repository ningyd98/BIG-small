# 单树训练命令首个八步窗

原命令账本已检查端点与关节网格；修正后的首个近目标完整八步和跨摆放24维尚未核算。

原有零修正、8步时+x 1mm、仅fit-a另有40步−y 1mm；固定最终因果可用目标。逐8步反馈扫描，各语义首个 FK 距目标≤15mm，固定该点至+8的九个端点，不可换窗。

条件式运动学采用原三次夹持样条约定（末位置首次达到后的重复驻留剔除，端点导数为零），仅是五步节点间的数学重构。另报逐段线性插值、下发后保持的阶梯命令、记录后端晚一物理时钟的真实软件编码器。样条用导数，线性用右导数，阶梯用240Hz向后差分；记录器用原q/dq。分开导数速度与原state_rows有限位移。

原 locate 同一相对tick和同一参考行同时核全部24维与18度。前两项速度门 >2.5 且 ≤20 mm/s、vz<0，九点均满足且相对首向量≤18°。手指与中心沿用先前条件式名义输入（非实测）；记录器单列其实际合成双指。

核因果前缀、终点FK姿态、全段每轴限幅与≤10s，包括样条解析界及网格；逐点导出。重用封存账本，不重跑已覆盖失败样本。单树完整记录入口仅复核两槽零/单修正和fit-a已登记双修正；与原账本逐字段对照，禁止mj_step/RESET/Renderer。

不读取B03、不消耗真实fit、不积分/曝光/签名；软件命令、替身反馈和物理资格分别报告。

- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-training-single-runtime-20261130/build-final.json  4a6a822322c9271ec2ee8e76792674f8cc353562b24e691171a792e9df0c43cd
- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-training-single-runtime-20261130/derivation.json  39650eec4a7c73ad6fb9aea38986c2e99fef6c78c4590b33575fdb8196ba93fe
- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-training-visual-reference-update-20261130/final-recording.json.gz  54fa2de09d37ee5e6e727561bdac3c02b166f910cb6a69812ece337d8c80786d
- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-training-visual-reference-update-20261130/verify_update.py  1dee78dd70175529d0bd5140491578f288906592436d05a44c134a1e4a9bf7b1
- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-training-visual-reference-update-20261130/readback.py  21e58dcd8e0bdb2b89c9a8cc59fe1cc1a192acb1b944bb65715d68af2658826a
- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-training-approach-dispatch-20261130/verify.py  2510f38f527c230f6e819a6634d1b16c37a549920d248e083e34db22ab4d9766
- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-bounded-training-handoff-20261130/verify.py  bf5c8cc6f4aa5b7d9029433da9a3ca83c69fe03051ffff24808349483de24cc2
- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-bounded-training-handoff-20261130/trajectory.py  5e44b1ced5423c4b35c1d81314e69d02db0d86b0477ca93043c328c21ba58fda
- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-bounded-training-handoff-20261130/cold-1.json  da0468dfeeed9be363b573d1027700c4aab96ec976cbb345d59e199215f999f1
- scripts/graduation/g1_complete_cv_support_domain.py  5b13d17fad6873abc380f1fe6885c229feda0f121b4b681eeb3b0e49f15b6fc8
- experiments/results/g1-training-single-runtime-20261130/builds/511b159c390e5592383ee56575ae6c8e8841934f6c488c6654464275046d215b/runtime-source/runtime-build.json  511b159c390e5592383ee56575ae6c8e8841934f6c488c6654464275046d215b
- experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-a/normal.npz  1e7930fea8b49443b1c9259e780a48c1613e3f08c3f91216aefb9094ec1d2540
- experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-a/actions.json  f92b24cff0a049fd423a6ba20957406579fabb78e8b07a06da5ffebd294bd36b
- experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-a/commands.json  1b349f17ccfa4c0da6f819b25104b7d10aa0d48925af403a6ae16604c3845da3
- experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-a/summary.json  93e9caee6621b8185710525a13e86c920da8c01ef159ce973df1b3471ca81586
- experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-b/normal.npz  1af2da9c8b94e3c88e1688cebd1ebcb6cfdb7802ef00b1ae908441dd9ae0d45f
- experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-b/actions.json  08791012faf30cf3a800b67b8ba096c98fe838f1bb5f91f87513d7492755cf55
- experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-b/commands.json  25a02b203ad3722c1d4c38b16b954b49f2ec3913f893e0941683fd8f5e3af332
- experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-b/summary.json  b1bcd4c2437eb1f41f6edc98b11c076afa79e5f01c43dc43cfe0be2d4c1e214a
