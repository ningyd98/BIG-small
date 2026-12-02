# WAIT 重观察帧与当前计划领取

研究驱动两次使用默认 `software-frame`。基线与候选均由真实 SQLite 仓储拒绝完成第二次观测，测试辅助函数随后访问空结果并退出 1。[基线失败](evidence/base-original.stderr.gz) · [候选失败](evidence/cand-original.stderr.gz)

对两份独立 SQLite 作业复现重复帧，核实读取绑定领取、时间推进及相机描述一致。真实派生函数给出 `new capture/frame/calibration camera source required`。写入接口返回空值，另一连接读到的预留行、历史、修订 5 和领取保持一致。[重复帧拒绝](duplicate-frame.public.json)

只给研究驱动的首次观测和重观察各指定一个独立合成帧 ID。复验中两树均从修订 4 推进到 7，取得与历史首次计划不同的领取。坏行、提交前后可见性、已经结束的状态、旧快照和脱离快照的读取均一致。两个新进程退出 0，去除随机标识与时钟后的结果逐字节相同。[当前领取复验](current-claim.public.json) · [Astra 计划](plan.md)
