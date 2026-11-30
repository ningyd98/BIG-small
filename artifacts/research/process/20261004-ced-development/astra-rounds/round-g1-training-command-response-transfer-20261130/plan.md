# 历史原生编码器的命令响应迁移

实际派发节点的平滑插值通过方向门，保持型替身失败。两者均未测机械响应。

fit-a/b为设计，fit-c整段为历史训练分轨验证，既往已读。只用原APPROACH阶段。每个命令k发生于快照k之后，先验证其生效于k+1的command_q。用k+1..k+5的实测后积分编码器，阶段末端不外推；报告完整阶段分母与热身缺项。

预测只依赖k,k-5,k-10三个连续已接受原joint_target：v=(u[k]-u[k-5])*48，a=(v-vprev)*48，qhat=u[k]+v*(t-k)/240。由原FK计算Phat和原state_rows速度，原编码器同式得V；按相位1..5，在a/b逐轴取|q-qhat|、|dq-v|、|P-Phat|的最大值，并取||V-Vhat||最大值。不平滑、调阈或用fit-c更新。

同域必要筛选按相位，在同一个a/b实测窗口内要求7轴命令位形、当前及前一命令速度、加速度逐分量差分别不超过原0.10rad/0.10rad/s/0.10rad/s与0.10/(5/240)rad/s²，预测TCP速度用原18°/静止规则。另报告历史位置/速度/加速度超出设计总体逐分量min/max的行。同期机械跟踪误差和连续安全不能由候选命令观测，域内仍非证书。

设计误差逐相位对fit-c每个可预测实际步检验，保留首个超界与物理时钟。候选仅用上一轮已锁定夹持样条首窗，不改选，按本轮因果预测逐点计算速度上/下限、向下余量与方向锥相加，18°、两轨相同24维误差三角界；手指/中心实测未知。只报告经验覆盖，不主张确定性，不提真实预算。

新积分、曝光、控制、真实fit及正式均零；不接触B03或盲测。

- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-candidate-command-window-20261130/rows.npz  4f30e340167933c2efb25614286cb6899c3cfdb152082317bc664e7f372ce6b9
- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-candidate-command-window-20261130/windows.json  b81482fbc119039768d9249eee6ad41ad9d527d92c3646c41cd15764aadcb149
- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-candidate-command-window-20261130/plan.json  8cec82fdfe335f08345797591d30518f2b72aefe9f171906bfe5c905e3de21e0
- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-training-visual-reference-update-20261130/final-recording.json.gz  54fa2de09d37ee5e6e727561bdac3c02b166f910cb6a69812ece337d8c80786d
- artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-skill-handoff-20261125/handoff-physics-native.py  ed914843bd0c2c73a3d3f6fb10b17611684753988ec5e6181bcccd093433fe2c
- scripts/graduation/g1_complete_cv_support_domain.py  5b13d17fad6873abc380f1fe6885c229feda0f121b4b681eeb3b0e49f15b6fc8
- experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-a/actions.json  f92b24cff0a049fd423a6ba20957406579fabb78e8b07a06da5ffebd294bd36b
- experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-a/commands.json  1b349f17ccfa4c0da6f819b25104b7d10aa0d48925af403a6ae16604c3845da3
- experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-a/normal.npz  1e7930fea8b49443b1c9259e780a48c1613e3f08c3f91216aefb9094ec1d2540
- experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-a/summary.json  93e9caee6621b8185710525a13e86c920da8c01ef159ce973df1b3471ca81586
- experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-b/actions.json  08791012faf30cf3a800b67b8ba096c98fe838f1bb5f91f87513d7492755cf55
- experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-b/commands.json  25a02b203ad3722c1d4c38b16b954b49f2ec3913f893e0941683fd8f5e3af332
- experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-b/normal.npz  1af2da9c8b94e3c88e1688cebd1ebcb6cfdb7802ef00b1ae908441dd9ae0d45f
- experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-b/summary.json  b1bcd4c2437eb1f41f6edc98b11c076afa79e5f01c43dc43cfe0be2d4c1e214a
- experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-c/actions.json  5433508c572ace67770ce23634d263e5d71dc879d2cc3d011625f01605b9ea9f
- experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-c/commands.json  322f2f16a83ca4a9486e536ed76c75a42da0852f41b7b0dda929b58a81dd79f5
- experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-c/normal.npz  82b2a43a4bee62389eebbc143c6dc9610b042c80afb339a3893964127167b6d3
- experiments/results/g1-skill-handoff-20261125/physical-capture-01/fit-c/summary.json  c4f4b2eef8a499b90850143aacd9a19209904443f7424e829ff7fab0a042752d
