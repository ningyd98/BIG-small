# B0 子命名空间负控的精确错误分类

保留原54项 partial、AB及独立 smoke。AB 已越过生产 pin 与场景，在 run_userns 只检查 EPERM 英文子串处退出。相同 bwrap 下 smoke 的 stdout 为空，rc=1，完整 stderr 对应 unshare syscall ENOSPC；该消息不能证明宿主文件系统写满。

只在新私有 sibling 修改 run_userns 的结果分类及证据。固定 /usr/bin/unshare --user --map-root-user -- /usr/bin/true，LC_ALL=C，3秒超时，保留 --disable-userns --assert-userns-disabled --cap-drop ALL 和全部原隔离。要求真实 rc 恰1、stdout 恰空、stderr 逐字为 “unshare: unshare failed: No space left on device\n” 或 “unshare: unshare failed: Operation not permitted\n”（末尾一个LF），保存两条原流与原因标签。仅此 syscall 初始化失败可证明该子命令未获执行；若有直接系统调用 errno 可独立记录，文本证据须标明来源。

先以保留 smoke 检验分类，对 rc0/2/信号、其他errno、额外输出及子命令自行exit1等全部拒绝；相同隔离的无业务 marker 子命令对照证明未开始。新根只运行既定 AB/BA、双冷读与原账本；已过partial只核原SHA。任何新原因单列停，禁止更换隔离或重复业务、联网及场景积分。

## 输入 SHA256

- d79cb45a755acb98b87bac8e391fc0e71afa2ebdd7c60098ce2326f96d94c7fc  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-private-release-inventory54-20261205/plan.json
- 5e426c1d5fefec9e4b04ffc871256a577c1aece6e0405e6fb10f0104b834fe0a  /tmp/bigsmall-b0-private-release.Is2YnY/current-inventory-difference.json
- ec8cba98c270289caf65dcd227c132efc0032dd74ece007c10bb441804662f16  /tmp/bigsmall-b0-private-release.Is2YnY/inventory54/probe_release.py
- ca92e689da5c7b0138a664c7a508bf12cb0e57f6ba85dfcb2002f6fe5f598370  /tmp/bigsmall-b0-private-release.Is2YnY/inventory54/prepare_release.py
- 2b67d24d0ee5839110c1e11130226ecdc8db3693f1ecbd5457a1a96ad2735cea  /tmp/bigsmall-b0-private-release.Is2YnY/userns-smoke/stderr
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  /tmp/bigsmall-b0-private-release.Is2YnY/userns-smoke/stdout
- 4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865  /tmp/bigsmall-b0-private-release.Is2YnY/userns-smoke/exit
- befc347765947f1f63daed3437b787f179b8d4dfbb44a31f3d902a783b10878b  /tmp/bigsmall-b0-private-release.Is2YnY/readback54/AB/stderr
- e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  /tmp/bigsmall-b0-private-release.Is2YnY/readback54/AB/stdout
- e8a25803ceba2ffa26fc655b5af82d06e7bb4307db0bd7070a49057b68ff6905  /tmp/bigsmall-b0-private-release.Is2YnY/readback54/AB/host.json
- 23d4436a1021b570040bb622ecd48bd2c1c04151cdbb2c709208fdaa80dd6b5d  /tmp/bigsmall-b0-private-release.Is2YnY/readback54/partial/stdout
- a23c8863860669003dc4660039fe642f5795c8c2195898ebc5d01afa1ac3d11c  /usr/bin/unshare
- e318903862396f96de3df57264e0158682b952fd3fb53ac23d876413e7b30f71  /usr/bin/bwrap
