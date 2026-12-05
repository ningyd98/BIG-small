# 已签 EGL 工具的只读缓存漏开

serial 4 影子臂在原120秒内业务已返回，987 WAIT步/19.590s、速率约0.2099、hold/estop 均接纳、停后0步、普通技能与 provider POST 均0。真实 WORKER_RUNTIME_SOURCE_INVALID 与后置 closure 的 KeyError 分开保留，outer=1。两份冷读一致。/tools/egl_probe.py 当前字节命中 serial4 envelope 的 worker_tools_sha256；其 CPython 缓存路径未登记。

在新私有工具副本中将已有缓存漏开校验按明确的两域调用：/release 继续原 manifest；仅 /tools 使用已验签 envelope 内的精确工具名→SHA。只有 audit-only 且所有尝试均为纯只读打开、不是已加载模块或映射、cache_tag 为 cpython-312、cache_from_source 正向重建逐字相等才可继续。固定 /tools dirfd 和实际 mount ID，核只读且无可写子挂载、源及祖先不含软链、源为普通文件且 SHA 命中。逐段不跟链接核 ENOENT，仅允许缺 __pycache__ 或最终 pyc；其余 errno 或状态不明均拒。记录 CACHE_PROBE_MISS 与源名/摘要，绝不列为已加载。

用同布局只读 Linux 微控实际 import 已签 egl_probe.py，对照预打开事件和实际 ENOENT、源成功加载；签名源错哈希、无源、存在未登记pyc、错tag、别名/断链、写标志、可写覆盖、模块或maps已引用缓存均拒。保留原 /release 缓存、/usr 平台索引及其它范围的正反控。更改工具后使用新未用序号、准确工具摘要、同一测试签发规则和固定公钥，不用旧签名配新工具。

平台依赖沿父计划逐件核 October 13 两份 Ubuntu InRelease 的签名→Packages→精确包→文件 SHA，不以元数据签名通过代表54叶已验证。平台资格满足后以新输出运行同配方无网 A-only（原守卫、锁、120秒、无普通派发/付费）；两冷回读实际加载、MISS、业务终态、最早闭包拒绝。如仍有缺件则保留实际失败，不运行 B、不回填 serial4。本轮只写计划。

## 输入 SHA256

- `497451a1491f339d3a551a53fd947a65596d7ddee6b671323204a617214bc9ff`  `/tmp/bigsmall-b0-native-release.0declK/shadow-a/stderr`
- `2a670bf7854bcf5fb329fe0ab41588cf7159f8f9c1a1fb685ac1b83b7c52ee1d`  `/tmp/bigsmall-b0-native-release.0declK/shadow-a/host.json`
- `605fab47a76f282f793bc73b00eeb096db4687829f75dc6e6bc7b6674d536600`  `/tmp/bigsmall-b0-native-release.0declK/shadow-a/stdout.jsonl`
- `2d42238f0bbbe405febae7ec5cbf713d86586e50ef4d450968465bb782342008`  `/tmp/bigsmall-b0-native-release.0declK/shadow-a/native/native-load-discovery.json`
- `6bf4984e3feda0e99b632bcc7d2348221c739d34f592f603db4fe78276617ecd`  `/tmp/bigsmall-b0-native-release.0declK/shadow-a/native/case/episode.json`
- `36952ee9b36c70caf4542671af87a2836b258dcf7cc77dad7e715967c25f56b3`  `/tmp/bigsmall-b0-native-release.0declK/shadow-a/native/case/commands.json`
- `511c7a81a562420c2f2e5eae7ab53d8cd198459d6a97a555ea6a7f178f1bf73f`  `/tmp/bigsmall-b0-native-release.0declK/shadow-forward.json`
- `511c7a81a562420c2f2e5eae7ab53d8cd198459d6a97a555ea6a7f178f1bf73f`  `/tmp/bigsmall-b0-native-release.0declK/shadow-reverse.json`
- `579ed1401e68bf8e0f92743af161d5a5576a64cdff679ad47e764d0451a82661`  `/tmp/bigsmall-b0-native-release.0declK/tools/verified_worker.py`
- `460b720819a1402048fd0d7cd45bf7cd79210fcd6815cf7a5d80d1530e90a857`  `/tmp/bigsmall-b0-native-release.0declK/tools/egl_probe.py`
- `f208a126ccabd227719f75333d5c602f966be59dd0b7d6ca2e74e50f200fe49b`  `/tmp/bigsmall-b0-native-release.0declK/public/release.envelope`
- `ac7ac222075c6da5e73d93b2f43d3332d0fe34b04566b9c49e5d2f3acd957c01`  `/tmp/bigsmall-b0-native-release.0declK/public/release.signature`
- `04e1383a56a212c76104ab0638e2b2425a05fc428fe20051c1d83329125c82df`  `/tmp/bigsmall-b0-native-release.0declK/discovery-platform.json`
- `1f45ee8a4aecc4ba8427e1c10a35f680e1dcfaa3597ae6d10cfa7bfe87b7948e`  `/tmp/bigsmall-b0-native-release.0declK/ubuntu-snapshot/noble-updates.InRelease`
- `c2aa7bfe79dac1e0ec87deb03251f1d61bc6d7f660f22d368b38511f30ecec50`  `/tmp/bigsmall-b0-native-release.0declK/ubuntu-snapshot/noble-security.InRelease`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `/tmp/bigsmall-b0-native-release.0declK/ubuntu-snapshot/noble-security.gpg.stdout`
- `48c91ddaf315c885d57f9ed3530fffedf72f0202ff96956e385835a00900375c`  `/tmp/bigsmall-b0-native-release.0declK/ubuntu-snapshot/noble-updates.gpg.stderr`
- `fa6aab8f409ee010e7564c00ef32949c4faa176ee95d37c62d2296a3268f11ba`  `/tmp/bigsmall-b0-native-release.0declK/ubuntu-snapshot/noble-security.gpg.stderr`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `/tmp/bigsmall-b0-native-release.0declK/ubuntu-snapshot/noble-updates.gpg.stdout`
- `1ed44f95eea80d1d1f3a11302c0b405bef2d80be2d3108bab45285c1c598047f`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-untraced-shadow-platform-20261205/plan.json`
- `f7c9ce4842ea2c125ca14e3612fbc6a9fa6e2569832922e2ae394d0b44f6b84c`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-native-discovery-trace-timeout-platform-20261205/plan.json`
- `910a05763e790d66a0e09dd30d6266cdea554351e54d805f3bba6f6ce8dbf36f`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-release-open-audit-20261205/plan.json`
