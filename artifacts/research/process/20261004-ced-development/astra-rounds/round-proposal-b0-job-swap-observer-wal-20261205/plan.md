# SQLite 换库夹具的只读观察器

实证限界：RED 4次初始化/7次连接，GREEN 3/6；原基线完整退出，候选子进程在 writer 第95行检查 WAL 不存在时退出1，尚未运行 os.replace，原目录没有 retired.sqlite。当前 candidate 原 WAL 0 B、SHM 32768 B。边车存在能解释断言，但不能证明由哪次连接创建或关闭；不能据此接受数据库候选。

先在全新目录用实际同版 SQLite、同 ext4 与权限生成等价隔离的已关闭 WAL 模式软件库。固定生产者关闭/子进程 wait、无活跃读写者；用 lstat 记录 DB/WAL/SHM 类型、大小、inode、摘要和时间，在无边车的同字节副本上分别只执行原 snapshot 查询，比较 mode=ro 与 mode=ro&immutable=1 的行、索引、迁移表和边车创建/保留。增加无查询对照和原多一次初始化后关闭的对照；在真实 WAL 有未 checkpoint 提交的独立负控上证明拒绝 immutable，不以主库读取忽略该提交。禁止触碰失败原库或清理边车。

只有复现观察者影响后，私有 sibling 才能修改用于静止取证的 snapshot。优先只对完整关闭且无 WAL/SHM 的独立主库副本用 immutable；如存在已核零 WAL，必须同时有独占停写、无仍开 handle、前后同身份且零长度、SHM 来源已证、常规 WAL-aware 完整家族副本 query 与 immutable 副本的结果一致。无法保证静止、非零 WAL、未知 SHM 或文件变动即拒绝该分支；真实活 writer、生产读、原 swap 的无 WAL 断言和两个 replace 保持。尤须核第102行的 snapshot 本身不会在 assert 与 replace 之间重建边车；在替换前复核 DB 与家族。

新输出根串行重做双方原完整边界矩阵，保留健康/病态旧表替换、迁移/index、撤租/取消、到期等号与真 SQL；分别记录替换前/后两 inode、旧/新库完整状态、退出、摘要与异常。两次独立冷读核全部原件。如旧实现修复或拒绝而候选不同，即按父计划否决，即使连接数下降。本轮只写计划，未运行夹具、修改生产或发起原生试验。

## 输入 SHA256

- `8d41400b2b939b5a655cafaf2d42e07a78e5bd98c955845d21b9ff367c4b52b9`  `/tmp/bigsmall-b0-wait-job-read.bGDfIs/candidate.stderr`
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865`  `/tmp/bigsmall-b0-wait-job-read.bGDfIs/candidate.exit`
- `2d1523f889c4ca568391d2d378940d5c11311ac3c4ed117183012ed18b17315f`  `/tmp/bigsmall-b0-wait-job-read.bGDfIs/candidate-frozen-child.stderr`
- `4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865`  `/tmp/bigsmall-b0-wait-job-read.bGDfIs/candidate-frozen-child.exit`
- `094dd330e676c8d6dd4e98201473d08b33b90b53d67f705b6e6ff969cfef493c`  `/tmp/bigsmall-b0-wait-job-read.bGDfIs/control.json`
- `9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa`  `/tmp/bigsmall-b0-wait-job-read.bGDfIs/control.exit`
- `e56e1c3bdbff3916f8da771f85778af63c7a75e938483a20864fa8c5c93810d5`  `/tmp/bigsmall-b0-wait-job-read.bGDfIs/job_read_boundaries.py`
- `e4dbaca57fddad7576b2a2fbd6c2d8614c33548655c105151ab32b2125667475`  `/tmp/bigsmall-b0-wait-job-read.bGDfIs/job_read_observation.py`
- `f65b617d293a73adc2a3f06a85c3ad50ae09bea6c9362ee4d0f0f99b005c2964`  `/tmp/bigsmall-b0-wait-job-read.bGDfIs/red.stdout`
- `1271711bb02e2807d62b14c12944e714f498f5c6f56959095e3cb5868c9f4790`  `/tmp/bigsmall-b0-wait-job-read.bGDfIs/green.stdout`
- `e37a462ec76190ce3f196a106bf010057622aa1654567cc1ca32bf786973d052`  `/tmp/bigsmall-b0-wait-job-read.bGDfIs/preflight.json`
- `6d5f245159b63a4ad66b4d75e802b2b2e88e0eaa78c9c2d0532e0b0a281b62ac`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-fresh-wait-job-read-20261205/plan.md`
- `ed8ece3a8bb018ab856009d52e06dbce5c8772f745b9c88620f587cfe1333063`  `artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-fresh-wait-job-read-20261205/plan.json`
- `ae70f8ca416201c5a26dea1d2421e02076494e85e020d762fed8ca60f08281ae`  `/tmp/bigsmall-b0-wait-job-read.bGDfIs/candidate/swapped-old-healthy/jobs.sqlite`
- `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`  `/tmp/bigsmall-b0-wait-job-read.bGDfIs/candidate/swapped-old-healthy/jobs.sqlite-wal`
- `fd4c9fda9cd3f9ae7c962b0ddf37232294d55580e1aa165aa06129b8549389eb`  `/tmp/bigsmall-b0-wait-job-read.bGDfIs/candidate/swapped-old-healthy/jobs.sqlite-shm`
