# 角色冻结读取 inputs 字段

冻结前准备命令报告 KeyError: inputs_sha256。现有 helper 第46行引用该旧键，父计划 JSON 实有 inputs，类型为对象，当前21项已逐文件重新校验。保留已建674项导出；此错误发生在新冻结清单写入前，零相机和网络请求。首发命令 stdout 未留原始文件，禁止重构为原件；后续登记的错误记录附来源及实际SHA。

只改私有后继 helper/对应冻结准备入口的计划读取契约。先验证父 plan.json 固定摘要；严格 JSON 解析拒重复键，读取非空 inputs mapping；要求其21项路径与父版本相同，路径字符串规范且落在登记根（既有绝对私有输入保持原身份，相对路径锚项目根），值恰64个小写hex。逐一读取同一原文件并重算 SHA，全部相等才可原子创建新冻结清单。缺键、旧键单独存在、类型错、空表、遗失或新增项、错摘要/路径均拒绝，禁兼容回退。

以私有无网/禁设备正负夹具验证字段和门的先后；保留初次 helper、旧导出及诊断，重读674项预导出并与冻结版本逐项验证，无完整来源则停止。新输出不可覆盖旧件；本轮只恢复冻结阶段，不消费角色POST额度。原母轮资产、预览、预算、当前活动profile、四次上限和冷读规则仍须逐项照行。

## 输入 SHA256

- 2df221080b5beaf05ce627bc245675fdb85466b9c599a205ec55a979e245b481  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-current-41628692-sol-role-20261205/plan.json
- 787be7fa6db3416eb66e87767e88a9b27fb6d579dbf133a5f1a58449bc546ce8  artifacts/research/process/20261004-ced-development/astra-rounds/round-proposal-b0-current-41628692-sol-role-20261205/plan.md
- 8bf3b65a3423557be5da4f0e866995a848ae15f416a5f22bcf71fa466f780fc0  /tmp/bigsmall-b0-role-current.UyQQ8c/launchers/live_generation.py
- 5529a842f2cf932fb56a58d9dc97ad1d5cf5167ed4a866af612396b20d980dee  /tmp/bigsmall-b0-role-current.UyQQ8c/run_role.sh
