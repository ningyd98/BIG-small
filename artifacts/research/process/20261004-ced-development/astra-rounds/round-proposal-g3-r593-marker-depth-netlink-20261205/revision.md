# OpenCV 目标行类型补充

独立烟测报告 OpenCV 4.14 solveLP 拒绝 int64 目标行，要求 CV_64FC1/CV_32FC1。源码 _maximum:91 的 np.asarray(objective) 保留整数。区分原 first 的 bwrap 启动拒绝与该接口问题；保存烟测原件（如有），无原件时明确报告来源。

在新私有 sibling 工具目录复制原 launcher 与三程序，除 marker_plane_blind.py 的 np.asarray(objective) 改为 np.asarray(objective, dtype=float) 外逐字一致；由相同 launcher 字节使用其 sibling program，确认唯一行差异并登记全部新 SHA。固定约束矩阵、EPS、求解状态/界、拟合与资格逻辑。原 first 及原包不可写。

先按原权限要求申请该精确副本；同隔离环境对同值 int64 和 float64 目标比较 solver 状态/解界，再执行原合成测试和父计划两盲读、换序双评分。整数输入若仍失败或浮点结果不等，保留新原件并停。只改变数值接口，未运行或授权任何动作。

## 输入 SHA256

- 6b3af69868697b9e6a16954d0539f8d27bf3ccb1a538da7a1e55ac885f0297b8  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-r593-marker-depth-netlink-20261205/plan.md
- f7aaac1e98cf134edaec9fb2aface7ea63ed755c65edd8e025ee7b27e58d653b  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-g3-r593-marker-depth-netlink-20261205/plan.json
- cef29dc97c38207fb7eaef16457c272f594801c700829090049ffb0c364205d2  /tmp/bigsmall-r593-marker-depth.hCgSMo/program/marker_plane_blind.py
- ce1c765801a1dcaf5a745eec3df5551741161bb942a6a852ebeb23c742399f37  /tmp/bigsmall-r593-marker-depth.hCgSMo/program/test_marker_plane.py
- cdea2940cf442203f113c03b321cb91259b9dee17c965649422fe99e14b2833d  /tmp/bigsmall-r593-marker-depth.hCgSMo/first/program.sha256
