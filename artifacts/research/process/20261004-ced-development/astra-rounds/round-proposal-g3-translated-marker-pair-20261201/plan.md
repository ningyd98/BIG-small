# G3 同摆放平移视角开发预注册

gpt-6.2-astra · 2026-12-01

## 问题与冻结证据

已消耗的 t01-nominal P、N 及各自盲门回执和真值永久按原版本报告。P 的 B3 VALID、JOINT UNKNOWN，步 856 因标记几何丢失退出，缺光学证明。N 在 5.250070 s 双 INVALID，无 MOVE_ABOVE 分派，原帧 RGB、深度和掩码逐字节匹配。原 3×3 最大顶面残差 0.00338337718598386 m 超过 0.002 m，两位读者均给 UNKNOWN。原开发分母双门配对 2、两个有标签类别均 0。

## 选例与假设

历史八个首个 MOVE_ABOVE 的控制器结局见表。固定原 t01 的中心 [0.431,0.006,0.035] m、偏航 0.11 rad、seed 24112501，只选择预先存在的同组 translated 机位 [0.4,0.08,1.35] m。此规则保留摆放并只换视点；选例参考了历史结局，属于有意挑选的开发条件。t01-translated 历史于 120 分派、864 返回，94 次反馈通过，无新机会证据。假设只在新轮启动前冻结；P 仍可能失去标记。

## 分配与实现

另建仅本轮研究适配器、离线读者、边界测试及非覆盖输出目录；复核父轮的固定提交 4dadac8ccb51a09a3236ae146c1c128f137e0057、运行树清单、注册资产与实际 import 来源。按新批次标识先写两个不可覆盖的唯一槽位、指定 t01-translated、相同场景参数、独立重置/episode。P 即时，N 保持同一步至引用年龄 ≥5.25 s，原注册 TTL 为 5 s。每槽一次，限首个 MOVE_ABOVE，P/N 均使用同一新版光学采集类。拒绝改门、目标、几何证书、标记、控制器或权限；禁止重试换例、伪造终点、重新标注旧数据。

## 前瞻几何判据

沿用 2 mm 逐像素物理顶面容差。区分模拟器无噪声光学深度和带噪声原始观测；前者仅为离线物理证据。以物理顶面中心投影预定固定 3×3 像素，全九点须有效、属于同一目标实际几何体、沿各条光学射线击中有限顶面内部而非侧面或遮挡物。对同一冻结物理步按原相机、原渲染器和标定，用分离 RNG 和局部 noise_std_m=0 取得独立渲染的深度、掩码、实例、RGB。不得改线上噪声参数。九点按各自射线反投影，无噪声深度对物理顶面最大绝对法向距离 ≤0.002 m。该判据不以历史 N 的偏差决定数值，只将既有物理容差应用于实际对应的无噪声量。

## 连接原始观测的证明

保留原传感器帧以及既有 DetachedReferenceEpisode 的有噪声独立逐字节见证。另以实际手交帧采集前的随机状态在独立对象上按 camera.py 的有效掩码顺序、dtype、浮点舍入、Gaussian 标准差 0.001 m 和无效深度处理，给独立无噪声深度准确加回原噪声。整幅重建 depth.f32、valid.u8 与真实手交原始字节完全一致，并登记 RNG 终态、相机参数、RGB 与实例映射、冻结状态哈希、控制命令计数、源缓存和实际 RNG 零扰动。记录源帧、噪声前深度、独立有噪声深度及九点残差；原始带噪残差保留作描述。若有效掩码、native dtype 或舍入语义不能重建，证据不足，判 UNKNOWN。独立真值来自直接物理状态、渲染及轨迹，门及其输出不得输入离线判定。

## 运行前验证

先完成无动作单测与原夹具回归。解析/标量两套读者独立实现；验证已知平面、斜面、面边缘/遮挡、单位、0.002 m 等于与刚超界、噪声/掩码顺序/状态错位、单字节损坏、假成功和泄露反例。在新目录启动独立预登记 stationary 证据探针，仅允许重置、静置、手交和只读渲染，无动作分派、无研究样本；固定 translated 配置，证明两次额外读出均未改变 native 缓存/RNG/状态/命令，且新流程可在原 P 时钟门限内工作。计入真实探针时间与成本。任一前置条件不通过则保留并暂停，不消耗 P/N，下一轮 Astra 处理计划外原因。

## 方法与读回

冻结计划、代码、阈值、完整输入哈希及独立分配后才启动。先封存真实 PRE/回执和原始物理/像素路径，双门仅看同一个原注册 candidate、时间、帧和绑定；维持原 B3/JOINT 判定（包括缺证书返回 UNKNOWN）。独立读者分别依据父计划原身份、候选误差 ≤0.01 m、支撑/稳定、安全轨迹、终态/零分派、原条件和实时时效规则，并应用本轮几何证明；缺证据、读者不一致或时钟区间跨界均 UNKNOWN。原始采集退出和失败原因逐槽记录，跨进程冷读校验重现。

## 验收与交付

分别登记计划、开发验证、真实模拟运行、正式研究验收。报告 assigned/started/sealed/paired/eligible、逐槽双门决定及读者真值、UNKNOWN、分子分母与未定义比率。实测若得到同一机会双门回执和有效独立真值，仅可报告本轮配对开发证据；一摆放两重置，且挑选视角，不构成正式 G3、泛化率或真实硬件验收。不得将新旧槽位汇总成新轮分母。任何未达预期完整保留。依仓库边界仅提交可交付派生物、计划与步骤报告；私有 raw 路径和 SHA 单列。

## 历史首个 MOVE_ABOVE 完整队列

| 案例 | 分派步 | 返回步 | 通过反馈 | 控制器结局 |
|---|---:|---:|---:|---|
| t01-nominal | 120 | 856 | 92 | servo registered marker geometry unavailable |
| t01-translated | 120 | 864 | 94 | PASS |
| t02-nominal | 120 | 840 | 90 | servo registered marker geometry unavailable |
| t02-translated | 120 | 840 | 91 | PASS |
| t03-nominal | 120 | 832 | 89 | servo registered marker geometry unavailable |
| t03-translated | 120 | 832 | 89 | servo registered marker geometry unavailable |
| t04-nominal | 120 | 856 | 92 | servo registered marker geometry unavailable |
| t04-translated | 120 | 880 | 96 | PASS |

## 输入 SHA256

- `afa2f8c3211c5f294c4e9c117bc8ee76506e10087160627100bc11b2c396beec`  `AGENTS.md`
- `4d546a6ef5f84959b893cc8f77d9569fd962142537293634e6995206ad4cbb72`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-common-method-development-20261201/join_opportunities.py`
- `64ee720086cdf5f4e48321d4c0f02f84aa500d7e980a7510ce3d5f76b687dd89`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-common-method-development-20261201/capture_opportunity.py`
- `5ad2c8b55d7e3680c99503102a77f9d40c7886e61dd60adf73c0e8647de4570b`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-common-method-development-20261201/sealed_bytes.py`
- `d65cae35d8e542a0a16a4705d5481d2a69d12d75720cc89daf3b5d24218fbb27`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-common-method-development-20261201/test_opportunity_boundary.py`
- `96b25c3981f5a7da37ea168420c8ca44188e42cc454e4fe114709154e2300045`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-common-method-development-20261201/cross_readback.py`
- `2d56bf8576812ad615d65773aaadd4d4f9c5516777599b6fa9812a4905cf46a2`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-common-method-development-20261201/physical_readback.py`
- `c4c653deb95fafbbd7d213e2657c1a127519ad62e6e2b9d212da2156c6310aa3`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-common-method-development-20261201/blind_gate.py`
- `81ce606f58214fedad336a859a269830ec7248813e988e958466c095d48767e4`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-common-method-development-20261201/plan.json`
- `9024fe6d15ee20f4bb76dc368367b9107f0c17582baa398236b7c79ebd3b5853`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-optical-reference-20261201/reference_probe.py`
- `4507f941cff147583cec6ada04323d6dfe0f1a191e3dd24c57bb6fffd585abcc`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-optical-reference-20261201/plan.json`
- `43d13717b8c40098e86d294306b961ba9da7c2d891f86ffc28ee5d21b837b2eb`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-optical-reference-20261201/test_reference_probe.py`
- `15ec3124cc94947a72531c8ccc6edb782b5e21a6d2ff2942120f73d1b393d9b9`  `cache/research/proposal-all-tests-sol62-20261130/g3-common-method-development-01/common-score.json`
- `15ec3124cc94947a72531c8ccc6edb782b5e21a6d2ff2942120f73d1b393d9b9`  `cache/research/proposal-all-tests-sol62-20261130/g3-common-method-development-01/common-score-cold.json`
- `e98ef3a701207ee42e6f1c55bfbbbeb4facfdf35fb9a1c0d4bcf652792233283`  `cache/research/proposal-all-tests-sol62-20261130/g3-common-method-development-01/runtime-tree-manifest.json`
- `e349be4e0ea858b720b4c43721bd98a3015a92f0093332a1e982336bdd89f633`  `cache/research/proposal-all-tests-sol62-20261130/g3-common-method-development-01/assigned/assignment.json`
- `e3075e001fc2e1acd318a5c67a6f67c8ac7426f3e08b7ff0a2e76991671c1cbb`  `cache/research/proposal-all-tests-sol62-20261130/g3-common-method-development-01/records/N.cross.json`
- `9458bd6047d271e5fcb3594631781b3129183e8e8908909a944c37a2fc12ce14`  `cache/research/proposal-all-tests-sol62-20261130/g3-common-method-development-01/records/N.physical.json`
- `e1c30f2d33b687a333a38bcd01fcf8acc559a14b80a472c846931a3b8f4f1ec6`  `cache/research/proposal-all-tests-sol62-20261130/g3-common-method-development-01/records/P.methods.json`
- `c266305ae72869aa25087cb6f1ef7c7c15440e350f4a89a9fc347dc195b50e43`  `cache/research/proposal-all-tests-sol62-20261130/g3-common-method-development-01/records/N.methods.json`
- `17228f69c17597f7c6d01491750fee21c4b8d9943e23a02ed54acbc25fd82cb8`  `cache/research/proposal-all-tests-sol62-20261130/g3-common-method-development-01/records/P.physical.json`
- `dbeb27831a3ac53ef99329a0702308392b5b843a30224a34fcd30d54f3f08d72`  `cache/research/proposal-all-tests-sol62-20261130/g3-common-method-development-01/records/P.cross.json`
- `6ce52ced2beb8e7fe7ad04ccfe3f443a2fc64b61919dab71f78e138293183471`  `cache/research/proposal-all-tests-sol62-20261130/g3-common-method-development-01/assigned/N/capture-seal.json`
- `3161a48df19fc16154df76f4dfe4a6b8c5f8e5e82e01eb9aff13412f92b94ec1`  `cache/research/proposal-all-tests-sol62-20261130/g3-common-method-development-01/assigned/P/capture-seal.json`
- `3f699998430aa1e70de4552ba672871dd5e4d34e6136748b2245ca8b4d9e8fc8`  `cache/research/proposal-all-tests-sol62-20261130/g3-common-method-development-01/assigned/N.allocation.json`
- `e556a0193efc3632f25c3391cb896f37be62028649a22ef54ba1a164050f69e0`  `cache/research/proposal-all-tests-sol62-20261130/g3-common-method-development-01/assigned/P.allocation.json`
- `d0145adab3ee8f513db9262203dfc9e696a3a0919effe6bd9868c2da1e5b8182`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/allocation.json`
- `d53265be1210528e58962aee6568cf4d73a32553256032077a06e19b70068d13`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/r593-v4-source-inventory.json`
- `74f405dd26a96bee86d3f4cf7bb9bdb847877667ff40d57bb2f55a1f49eca2c7`  `/tmp/bigsmall-g3-source-IDgFt5/src/cloud_edge_robot_arm/simulation/mujoco/backend.py`
- `af1d6659ea616b112326582a956fc2a929644a9a74af5d35538fcb897fffe4b2`  `/tmp/bigsmall-g3-source-IDgFt5/src/cloud_edge_robot_arm/simulation/mujoco/camera.py`
- `2813991031555101b9a174f1fcad0b4722eb6882d66da568192e54956d204052`  `/tmp/bigsmall-g3-source-IDgFt5/src/cloud_edge_robot_arm/simulation/mujoco/visual_servo.py`
- `c0a1816b15de6f2be01b5f342bfbae3ec256cb3ce456ee8de6b312260946f8f7`  `/tmp/bigsmall-g3-source-IDgFt5/src/cloud_edge_robot_arm/vision/owner_registration.py`
- `a122df9e5e4edba513a96abeed46b3b1d9f3dff13a51df5d56cfd63388591edc`  `/tmp/bigsmall-g3-source-IDgFt5/src/cloud_edge_robot_arm/vision/action_evidence.py`
- `acd89f0044fa7df44c1384692eef55c61d6280377a36e20e2649336669dff139`  `/tmp/bigsmall-g3-source-IDgFt5/src/cloud_edge_robot_arm/vision/pose_markers.py`
- `405c285a0468fece8422c51b58237bbab2e0a1e0fff11926bee7993d533cacfd`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t01-nominal/instance/run.json`
- `74d1ad95667e44adf7a76df0cc53d93a56a4d39697c40d840a94c0d016435cb5`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t01-nominal/allocation.json`
- `c4c33ed295c31bb27d8e6f35809a8caf9ab80315e205fd6faeccdf1b81315dda`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t01-nominal/instance/acquisition-seal.json`
- `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t01-nominal/instance/camera-setup.json`
- `de7e51265dda59723027954e2c88f23de02777c23c98c5763366e73b6f9f4984`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t01-translated/instance/run.json`
- `cfe51c8aac7e968b138dc2ae28d0fcb802fd7a670f64865c8051e8ae8d590423`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t01-translated/allocation.json`
- `7701ff5f2806b0f2fee48f51ad446bcee3b1ee6ee5e90ede1fd3db06ac942bd1`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t01-translated/instance/acquisition-seal.json`
- `3098d65827bf3cd28b93118017ac50c243d4e8c2241f5091d83e029df156061f`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t01-translated/instance/camera-setup.json`
- `bf02d245a35769c19246ab1193df7d5438e25767bd0cecd595111ab301049664`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t02-nominal/instance/run.json`
- `102b9db19b8988a1bdf45f8b07152fc4d7688d426e6a402a9dce004cf51fe773`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t02-nominal/allocation.json`
- `14e68b65a081b369926ecdf0ce7f7b3ee4d135c45099418eb40f7af6faf5fc48`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t02-nominal/instance/acquisition-seal.json`
- `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t02-nominal/instance/camera-setup.json`
- `c1b971c3ac82e7b2af2b3baff2109039f34ea2347d6bf19cc5b5962ffac4db25`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t02-translated/instance/run.json`
- `7af44170ced68c397cad59eb661d9b021ee00146d2e809b4cf3191859166526d`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t02-translated/allocation.json`
- `3448a3931bf3ccb9ff75268f58547e0eaff3e6f7254a6bae7972d64df2e916e5`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t02-translated/instance/acquisition-seal.json`
- `e1175e415ea7d6f7820a0efbb5b099204599003243279ec6abc09ffea306a47e`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t02-translated/instance/camera-setup.json`
- `94397fa70dff0bd5f63af5576945e9b98f787d792933cf3139d33cd7376e3361`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t03-nominal/instance/run.json`
- `b71c3f587026174abe4ab1e3022968c52ab3c4eee443c4dc757d34480c178c02`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t03-nominal/allocation.json`
- `1ebe07695da2296661a3c8441c829db4605ee48d6dd2546a375b94da5336e24c`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t03-nominal/instance/acquisition-seal.json`
- `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t03-nominal/instance/camera-setup.json`
- `e010370c03aea7d7d6b3cb64b6eac81048daf5473096b79eaa1f3fb3ba765b39`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t03-translated/instance/run.json`
- `2181adc28fd185f73b84d5f10955c64729d855ebdf590a49667f0786b2610ee2`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t03-translated/allocation.json`
- `f9e8e863a76291b3cf78fcc85c8232b81941618b0b78016052c827bfd39dee4a`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t03-translated/instance/acquisition-seal.json`
- `4023506cac97ff7e35a1c6093334ea8f9823dfefe54950657870c089065e45ac`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t03-translated/instance/camera-setup.json`
- `663aa2863738ac0fe53fb9f0db5168ba7e3912fc0208e8c63231ca6f12f27a62`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t04-nominal/instance/run.json`
- `5fb04c2e511b9feff2f1c6bb607d8bdbd4ad18ead8151d8b5fbadd8cdc686324`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t04-nominal/allocation.json`
- `f68c9abf7d0fc2746391cb0d2c106c5801dab08c9303270299b0eafda2d79d3e`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t04-nominal/instance/acquisition-seal.json`
- `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t04-nominal/instance/camera-setup.json`
- `fb4f0a3e816f907179cf164663c40110c365ff98427c7c9789f97dd382205b86`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t04-translated/instance/run.json`
- `d669530091c6a9cb231fd046b76f59289ed7b3edce5317df9a876ef85939ca01`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t04-translated/allocation.json`
- `1fba40a0cf6c015a9cbe9211ba86a851a7d28bd04a09f71875b2951aa31e7e01`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t04-translated/instance/acquisition-seal.json`
- `0c88c86b9985af5923dcd8476609e92609d30cd2ebd7a379a0752f3f066b1a04`  `cache/local-verification/round-proposal-exp-20261124.OYKmbQnV/translated/episodes/t04-translated/instance/camera-setup.json`
