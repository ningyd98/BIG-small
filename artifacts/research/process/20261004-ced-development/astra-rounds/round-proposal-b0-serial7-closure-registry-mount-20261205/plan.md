# serial7 闭包探针的 registry 目录挂载

首次闭包负控在 bwrap 建立命名空间时 exit 1。单文件只读挂载目标是 /registry/live.sqlite，父目录 /registry 没有独立挂载项，故显式 remount-ro 失败，Python 检查器没有启动。这次回执不计作写入拒绝或陌生模块拒绝。

在全新私有 sibling 保留原探针与结果，唯一改动为宿主装配：创建独占 registry 子目录并用原 create_registry 在其中建立真实 live.sqlite，将该目录依正常 launch_native_diagnostic.py 的 --ro-bind HOST_REGISTRY /registry 形式挂载。可保留原 --remount-ro /registry 复核现成挂载点。绝不挂含工具、结果或签发材料的整个输出根。原 checker、unindexed_native_probe、serial7 公钥/签名、702 项项目清单与平台索引逐项复核，其他挂载、隔离、命令与超时沿用。

后续实施先记录实际 argv、库与目录身份，核 /registry 为独立 ro mount、内含预期普通 live.sqlite，同宿主源 dev/inode/内容相符，无可写子挂载。保留内层 checker 已启动的凭证及完整退出、双流、原检查输出；必须实际执行每个原写入负控，并将陌生加载与该次预期拒绝逐项对账。重复出现容器前置失败或异常即保全新原件，停止该探针另案。

serial7 的两项 owner-loss STOP 与另外九项原生结果保持原范围。此次只规划闭包探针，不重跑原负控或启动 A1/B1/B2/A2，不接云或硬件。

## 输入 SHA256

- `af3f88061ab849cad0d3f60ab2af0cb441efbc47566ea9fc1c19c778c8cc81e1` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/closure-probes/check_immutable_writes.py
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/closure-probes/exit
- `b19fbc1d13f7317abe5175e163f2eb46787395c7e9e027f97f700687418c10f8` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/closure-probes/live.sqlite
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/closure-probes/result.json
- `4a0a77137caeb82a19dbad5593910f64b3219a2a9e11d4cb39ee3ea2947c1816` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/closure-probes/run_immutable_writes.py
- `6667d140d552662f1a5f1f3c2f349298386422ec665e8a59fadaa09d1ea3a29d` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/closure-probes/stderr
- `a657556de1eeec30caf01715c90c55ff6bafc673d9829caa7db0b33978529b4e` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/closure-probes/unindexed_native_probe.py
- `22303f04acc92ce4bdb27bf29a22b8ca71d8d87b5c6e7f9b480a0f077fd6cf15` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/tools/launch_native_diagnostic.py
- `72724fe3a66b1f83e821d47af210056937bc32311651bbb126a42cfc8ce2976a` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/public/inputs.json
- `a3a89555ab6a32544cc2d835f69e9566d295ceb3e3c5f31a61c9d6bcc281f182` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/public/publisher.raw
- `1b0b617ad0456e0cab2026828022fd7d1d11403895e4296cc4732c82e227d89c` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/public/release.envelope
- `0bfc18c0e76351510b28bc360e5961b2137f51282ca2e48b149e8f72fad25e6a` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/public/release.signature
- `fe31bf53e4cf6c500a3f9e5af9cc7db136e05d338fa9bc4ec980a3310cfb703a` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/cold-a/manifest.json
- `f24c9c15575c255d32103c7284cf18d14ce3c21dea1353a70114964d911da3c0` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/cold-a/platform.json
- `50036324070e5e35477699ad5bd193e8003765d5194c04c76375000fe53654d6` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/serial7/cold-a/role-profile.json
- `ec2acd09ed225acd72147cb941343887ed5e9b62a74c415acdcca65effb88850` artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-owner-loss-stop-originals-20261205/plan.json
