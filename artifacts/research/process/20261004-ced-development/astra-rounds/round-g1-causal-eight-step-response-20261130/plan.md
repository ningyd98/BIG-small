# 因果八步状态预测

命令历史外推缺同刻机械状态；原全相位包络过宽。

沿用27个设计、9个历史训练留出摆放与540条去重轨。起点为全部同阶段原8步反馈点且未来八步齐备；另列起点15mm内的固定分母。原始触发处确认为控制循环发令先后：采用在快照t已生效的command_q[t]，不读该时刻之后新发令，不读任何未来命令。

每轴一个含截距的线性离散PD响应，特征 [u-q, dq, 1]，拟合每步 deltadq。设计数据用真实从t到t+1施加的目标作模型辨识。标准化前两列，单位等权每个原生转移，岭系数1对应一个标准化伪样本，截距不惩罚。所有七轴固定相同规则，不选阶或模型。

从真实q0/dq0与锁住的u0递推八次，dq+=预测deltadq，q+=dq/240。对照用q+=dq0/240、dq=dq0。FK均用原引擎；原state_rows的有限位移速度。九点须满足原速度带、vz<0、相对首向量≤18°。另列同窗24维同一时间行误差及原locate的判定，预测指位/工件只作冻结起点条件，绝不读取未来几何标签作预测。实际安全和候选真实首态另列未知。

报告所有留出整窗及15mm子集混淆矩阵、首败、分步误差、起点速度有效/无效分母；设计冻结后才计算验证。无实际阳性时报告灵敏度不可估，不把全负正确率当能力。

不新选触发，不运行控制器、积分、曝光或访问B03，不追加预算。

- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-expanded-command-response-20261130/plan.json  08f4800ccaa7a87943ebbb157c2f5cb62055dee5973226c303bf6346ecd76980
- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-expanded-command-response-20261130/design.json  526b48d86ebcd6430034234f0d7b29e91169a7fbe765d28517ed798400432040
- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-expanded-command-response-20261130/validation.json  6267adc120c30bdc636d3276bc81416179ab51aca48c9671be3d30085c495eea
- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-expanded-command-response-20261130/read.py  2d4a3c45d7525a6063874d9b47659ab1ac2fe1a0ab2b097f203be2f1dab7e27e
- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-additional-training-source-audit-20261130/course-receipt.json  61743ebd5d3e247b4344df31a8c83f252a8e3af8921581b1619cc7ec183e2003
- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-training-command-response-transfer-20261130/read-1/result.json  f9fdadea4c645e76b983e96d9543b9c41cbaafa20d46ba100be2555d5beb020e
- scripts/graduation/g1_complete_cv_support_domain.py  5b13d17fad6873abc380f1fe6885c229feda0f121b4b681eeb3b0e49f15b6fc8
