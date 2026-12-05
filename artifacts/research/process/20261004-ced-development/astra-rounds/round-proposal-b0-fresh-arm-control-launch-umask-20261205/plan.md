# B0 私有负控启动权限修订

首轮 forward 在 publisher.issuer 第28行检查测试私钥模式时 AssertionError。只读 stat 实见外层临时根 0700、control-authority 0775、测试私钥 0664，与要求的 0600 不符。stderr 与空 stdout 已固化，现场未见单独 exit 文件。保留整棵旧目录，私钥不读取、不哈希、不复制、不归档。

限改启动环境。在独立宿主子 shell 的第一条命令设 umask 077，验证读回 0077，再在 0700 私有父目录下排他创建两个空 sibling。沿用原解释器、环境、实际 import 路径与参数，分别调用原 read_arm_controls.py suite <fresh_dir> forward 或 reverse；独立签发，子 writer 继承掩码。用 stat 验证每个 control-authority 为 0700，独占创建的普通单链接测试私钥为 0600。拒绝已有输出目录；不 chmod 旧件或重用旧密钥。保持所有程序字节和原权限断言。

逐次保留父 wait、双流及 controls.json。两个进程均须自然 exit 0。每方向精确核 11 项：撤销、撤销再激活换票、旧代、错签名、错 arm、错 owner、registry 换 inode、jobs 换 inode、取消、释放 lease、到期等号。逐项证明未绑定先拒、独立 writer 已提交、首次健康读成功、变更提交后首次对应检查按原原因拒绝；换票 epoch=3，等号拒绝且前 1ns 可读。另验可写源根拒绝。按场景比对，不要求独立随机公钥、nonce 或时刻同值。

归档仅白名单程序摘要、公开验签材料及脱敏回执。双冷读复核目录权限、writer 提交顺序、场景全集、零 native integrations 和零 provider posts。本轮只验证宿主 token 与真实 SQLite 负控，MuJoCo A/B/B/A 尚未开始。新领域异常保留首错和已完成原件，暂停相应工作另立 Astra 计划。

## 输入 SHA256

- `8f61639305b283e1da09dafcf7fdc8e2fc821cac4c0ec33ff4469e2b2eb6b0d7` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/controls/forward/stderr
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/controls/forward/stdout
- `1b5a5e561979f34320a0c5dfff4a442fa78bc1411f9a74e7924fa5b1a414ac70` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/tools/arm_authority.py
- `5bef711910b959765671130d3c7820caaf2b918c1b474dc3a71f2a9046606832` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/tools/fresh_arm.py
- `b3363b00fa7869bf288981a968b84c393db8a59bf638708f020abca37d453a9d` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/tools/publisher.py
- `3f1f5d7a11a793f9580e247d71720a6596c74a5ef8be6475412acd22a04044d9` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/tools/read_arm_controls.py
- `e5ab0a8a921e8a3630e8fcf6a6574dc3f1c162cf9ec416efdd2c2cc3af5dd8b7` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/tools/release_contract.py
- `489692ac441c645c1ccbd1b5cc5218b1871774d64d8ad0db16744dc4479917e4` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/inputs/checked.json
- `f958a6b68e369e6744fe45f99823c1512fb5b8f68161d00ee6436b9db48b388a` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/inputs/plan.json
- `9be0b8256bef5655ff76051cdeeacf8e9d5f08051764d7b5dc42e6a07245faf4` /tmp/bigsmall-b0-fresh-arm.e7J9xHYT/inputs/plan.md
