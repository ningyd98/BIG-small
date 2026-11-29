# G4 v3 第四阶段 · 协议冻结与默认预检

由软件提交 1633c7ed42a68101e4bcf4da0865d72b41eb9dd1 在开发工作树的 producer/recovery-wall/protocol 新目录冻结 v3。登记的协议内容摘要为 acd437d2a2611a1aea3f79103e9d13b455ad36e3725606972f3ce890a7b4b6b0，generation.json 文件 SHA256 为 2a5223db82aa9f2afe507d62c54053bfdbe6e21627e91fd4cc195ba066351dbd。内容摘要供执行入口核对预审身份，文件摘要供复核原字节。此目录绑定本机登记的绝对路径。

按原 CLI 先用 --prepare、--successor-of 和已审 v2 内容摘要生成新目录，再仅指定 --protocol 与 --assignment recovery-0002 走默认预检。两次 CLI 均由项目 .venv 解释器从开发工作树运行。freeze-prepare.json 和 freeze-preflight.json 分别保留准备回执及同一协议的预检输出。0002 的预检身份为 attempt 1，eligible=true，PREFLIGHT_ONLY，actual_calls=0。真实原账本仅有 0001 的一次分配。总计 200 组，已消费 1 组、未消费 199 组。

独立按冻结成员重算 v3、v2、v1 的规范内容摘要及 generation.json 文件摘要，核原命名空间、两级父档、六份输入、运行环境、32 份当前运行输入、34 个 v3 归档成员及原 18 项证据。v3 的输入与分配均指向原 v1，v3 目录没有另建分配账本。逐项汇总见 freeze-readback.public.json。相较历史 v2 的 23 项运行输入，12 项同名文件发生变化，新增独立读回器和八份场景 XML，无删除项。新资产被纳入文件清单；使用的场景仍由预注册配置指定。

## 本轮范围及待验项

已完成祖先与账本、运行源码与租约、开发双证据判定、稳定协议纯 CPU 冻结四段。真实 0002、物理积分、采图、硬件、远程模型及正式试次均为零。未来开发实跑仍须审定 12 项源码变化对原配置和判据的影响，复核场景、软件与环境摘要，列明唯一 assignment、输出、费用及失败保留方式，并在启动时核实原账本、磁盘、计时域、独占资源及 alarm。真实恢复覆盖仍为 1/200。本轮没有提供新的正式指标测量。
