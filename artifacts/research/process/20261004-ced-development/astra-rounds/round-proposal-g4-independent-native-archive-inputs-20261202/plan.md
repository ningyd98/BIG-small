# G4 独立 v2/v3 归档输入补全

规划模型 gpt-6.2-astra。原始输入 SHA256、三个 Git blob 及版本见 plan.json。已审阅独立 H1 为 d0fb179a2f2d88a5a8de5b223ccf3c1c41ad39de98fb2849241fbcd51abdf40d。

1. 冻结既有 v1 所有七个文件、原始 prepare-v1 与 prepare-v2 四件套、历史投影、原始库存和空 v2；逐项复算清单。正常 v2 prepare 在 _fresh 已建目录后组装 source archive 时读取缺失的 tests/test_protocol_generation_sources.py 而退出 3，actual_calls=0。v1/allocations 不存在，v2 为空。该失败发生在物理分配前。

2. 限定调整私有 runtime 的补充只读资源。先以旧 runtime.sha256.json 对全部 896 个既有文件复算 SHA，逐个与 tracked.blobs 中原 commit regular blob 对照；锁定全部原有字节。不覆盖既有 runtime.sha256.json 或 tracked.blobs。对三条登记路径逐一用 git -C "$W" ls-tree "$C" -- "$t" 核实普通 blob、原始模式及对象名，用 git -C "$W" cat-file blob "$C:$t" 读取到全新 runtime/tests 对应路径（排除符号链接、独占创建文件）；复算三项 SHA 后另存扩展库存/变更证据。新增清单 899 文件，无额外路径；新加 tests 为源归档数据，不作为执行替身。

3. 独立重新验证 generation 的 content_digest 与 H1、六个 payload_sha、全部来源及 history closure、六池与前轮身份检查、seed 2026120201、绝对 v1 路径、v1 source_hashes 和 _environment()；证明三项测试均不在 v1 绑定、已有源码字节不变，才能沿用原 v1。维持原始失败 v2 和四件套，不重新生成 v1。若任何绑定变化，停止本分支重新规划。

4. 运行下列普通 CLI，使用 prepare-v2.argv 中同一绝对解释器和 cwd、-I -B、清洁环境；D 为原私有父，CLI 为原 runtime 脚本。新鲜的 v2-archive-inputs-01 与 v3-archive-inputs-01 均须不存在。每阶段保存单独 argv/stdout/stderr/exit。先审阅 v2 三类绑定（前驱内容与字节、归档清单、独立 origin ledger），重算 H2；再生成正常 v3，核对三项测试实际归档与 SHA、原始墙钟合同、前驱与 origin、环境及 H3。若有新失败保留原件并再行 Astra 规划。

5. 沿用前轮完整私有来源/资源溯源、实际导入审计、相同环境与 renderer 各锁、无调用和无硬件、60 秒双界限与 1800 秒总预算及空间限额。按已冻结原 v1 recovery 行序选首个 eligible（A），再次检查三个身份交集和双臂真实几何。普通预检须显示独立 v1/allocations、attempt=1、H3 和零次尝试。只以普通 --execute-once 执行一次，保留原 CLI 与真实部分/失败产物；后续独立 BOOTTIME/T5 复算及分账与上一轮相同。正式 G4 新增零；只有实际原生执行才能报告物理进展。

6. 交付补充库存、准备失败证据、步骤报告和独立结果。核对旧 v1、失败 v2、失败日志、canonical v1/v2/v3/v4 与两条原 allocation 原样；独立运行后只允许独立 v1 新增其首条真实 allocation。原 canonical 0003 不得分配。

```bash
"$P" -I -B "$CLI" --prepare --protocol "$D/v2-archive-inputs-01" --successor-of "$D/v1" --expected-predecessor-hash "$H1"
"$P" -I -B "$CLI" --prepare --protocol "$D/v3-archive-inputs-01" --successor-of "$D/v2-archive-inputs-01" --expected-predecessor-hash "$H2"
"$P" -I -B "$CLI" --protocol "$D/v3-archive-inputs-01" --assignment "$A" --attempt 1
"$P" -I -B "$CLI" --protocol "$D/v3-archive-inputs-01" --assignment "$A" --attempt 1 --expected-protocol-hash "$H3" --execute-once --output "$D/raw-attempt-1"
```
