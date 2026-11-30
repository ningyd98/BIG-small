冻结输入 11 件均逐件核对 SHA。原 execute 调用 move_above、approach 和 visual_servo，使用固定目标的恒等更新。预登记新种子、中心均区别于 B03 和原 fresh_poses 各样本。复用原候选筛查回执，不产生新样本。RESET、积分、曝光、在线均为零。新训练前缀能否到达所选窗及命中18°仍须批准后实测。

训练程序、训练读回和验证程序已分开。train.py 只读训练输入清单、原监督入口及运行代，采集至首个高度窗后的八步，以正常命令和真实轨迹核对当次目标延续。窗口以原控制器实际调用 IK 的反馈时钟触发。任何首拒或超过前缀上限都占用唯一分配。前缀补足八步计入1600步上限。read_training.py 只从训练封印导出状态、正常与制停逐向偏差、Hermite 速度和八步速度增量。validate.py 接收冻结候选 SHA，才读取 B03 视觉及物理档，按原库及训练偏差逐向向外更新并执行离线验收。正式注册、历史负控回归和正常在线入口应在候选离线成立后另行验收。

以下命令从开发工作树根运行。当前只执行第一条预检和训练参数帮助。后续三条须待独立训练授权。训练成功后应先独立封存 candidate.json 的 SHA，再传给验证过程。

```bash
d=artifacts/research/process/20261004-ced-development/astra-rounds/round-g1-independent-approach-fit-preflight-20261130
python3 -B "$d/preflight.py"
r=$(realpath experiments/results/g1-b03-q-normal-prefix-20261130/builds/376db00c3bb4842b7536bc4c6c060f753206b69cec5aef7d9c446cc76a537ad6/runtime-source)
py=/home/ningyd/文档/ChatGPT/BIGsmall/.venv/bin/python
export PYTHONPATH="$r:$r/src" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
"$py" -B "$d/train.py" --collect
"$py" -B "$d/read_training.py"
"$py" -B "$d/validate.py" . "$FROZEN_CANDIDATE_SHA256"
```

实核 11 项原输入、8 项训练输入、620 个运行代成员，三个入口均通过源码编译。没有启动模拟器，训练输出和候选均待采集。

末端判定修订保留了原误报。冻结短运动门的 reason 必须存在且为空，各保护体须在受证视场内，新参考索引须与追加行一致。28 段空间与速度余量必须完整。离线拒绝写入报告后返回 1，通过返回 0。13 个子进程夹具使用真实末端判定、报告写入和退出逻辑，仅替换上游实测读回。1 个完整正控返回 0，12 个拒绝均返回 1。原零步预检复跑通过。离线通过后须完成历史正负控回归、候选代登记及正常完整门验收，才能推进抓取。训练与 B03 实测验收未执行。

## 获批后的唯一标定及 B03 独立验证

训练种子 91261，APPROACH 从第 864 步开始，首个预登记锚点为第 1248 步。一次前缀 1256 步，三个延续共 24 步，25 条制停各 240 步，合计 7280/7624 步。训练读回成功，候选在 B03 验证开始前以 SHA256 29373d5cba650248828c53237d11189967896de3a8d161391e252640e8d6d1be 封存。

独立验证器退出 1，reference_match 为 null。候选与 B03 的 TCP 速度分别为 120.158 和 11.268 mm/s，夹角 27.084° 超过 18°。X、Z 速度分量差分别为 65.825、88.435 mm/s，也超过各自的 35 mm/s 容差。正常制停包络保留右指—工件下界 −2.689 mm；前轮该构型实测最小间隙为 +3.798623 mm。未命中即停，未调整锚点、未重采、未推进抓取；两次历史首拒保留。新增正式试次为零。[候选封存](candidate-freeze.public.json) · [实测和独立验证摘要](actual-calibration.public.json)
