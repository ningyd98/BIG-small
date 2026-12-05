# 测试发行人私钥的独占创建

issuer 第22行已生成内存测试密钥，第24行在创建私钥文件前因 Python 3.12 Path.open 不接受 opener 参数抛 TypeError，退出1；尚无持久化密钥、签发或 worker 沙盒结果。原两份冷构建与零积分场景预检仅属前置证据。保留失败日志和原脚本。

在私有 sibling 的 publisher.py 只删除 .open("xb", opener=None) 的 opener=None；核 diff 只此一项。实施时独立测试发行进程先设置 umask 077，在受信任、仅属当前测试发行人的0700私钥目录与独立已验空公有输出目录中执行。拒绝符号链接、既有密钥或已有公钥输出；原密钥文件仍用 xb 独占创建。真实读取元数据核普通文件、正确 owner 和0600，全程不输出或复制私钥字节。

以原函数生成真实 Ed25519 测试公钥及签名。预先从受信任发行侧单独固定公钥 SHA，校验真实签名与原域/消息；错公钥、错域及改一字节均拒。用同一已占用私钥路径再次调用须 FileExistsError，原公钥与私钥均保持原文件身份和内容；不得通过删除或覆盖重试。worker 只允许已登记公钥/签名和发布资料，核无发行人目录、私钥文件或继承句柄。此处只验证测试发行接口；正式信任根及父轮沙盒资格另行验收。本轮仅写计划。

## 输入 SHA256

- `5319623d190bf0b3931fcc2994105a1d812b0317fdad8e9aa46e9617cc8caad0`  `/tmp/bigsmall-b0-signed-release.kITU4o/tools/publisher.py`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `/tmp/bigsmall-b0-signed-release.kITU4o/signer-key-failed.stdout`
- `492aa5c11aac18bf5991042b52422d59ba4d0b088f09e0bb7949242139076c28`  `/tmp/bigsmall-b0-signed-release.kITU4o/signer-key-failed.stderr`
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865`  `/tmp/bigsmall-b0-signed-release.kITU4o/signer-key-failed.exit`
- `f72edcc171d3c48c7bb3091cd757718888a55f0eeb2e18f9c25f3d53a7cfb6e8`  `/tmp/bigsmall-b0-signed-release.kITU4o/cold-a.stdout`
- `f72edcc171d3c48c7bb3091cd757718888a55f0eeb2e18f9c25f3d53a7cfb6e8`  `/tmp/bigsmall-b0-signed-release.kITU4o/cold-b.stdout`
- `d67bbbd14de46b9c38af98d9977ff23e8a02b1be2d0b314abe5437932dcfa1c8`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-immutable-role-release-admission-20261205/plan.md`
- `d00240dea86fe86957de60add65a6b17dbf7a362d3210b8c77def60763efeab3`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-immutable-role-release-admission-20261205/plan.json`
