# Astra 监督字节测量预检勘误

首次 archive() 在完整记录重建后访问不存在的 VisualSupervisionRecord.task_id，触发 AttributeError。按执行者记录，未进入 parse 计时或公开仓储调用；measure.public.json 为零字节重定向输出，不含异常文本。保存原驱动、空输出及能取得的原始 stderr，修订版及其结果使用新路径。

唯一已证实的接口错误是 task_id 所在层。修订驱动应依查询顺序比较五列：(record.definition.task_id, record.revision, record.definition.digest(), record.digest(), record.to_json())，并单独断言 record.revision == 6、history 有六条且种类和大小匹配原登记。保留全表唯一行与原摘要、manifest、严格完整历史重建检查。这与 SQLite 生产读取器的字段契约相同，同时补上此前用常数代替对象 revision 的漏检。

仅允许在计时外静态核对同一驱动的测试接口：两种仓储都支持 close()；initialize(repo) 返回含 original/publication/lease 的字典，frame(data) 返回 observation/context 对，transition 的 disposition 属于 result 而 revision/digest 属于 result.record。修改软件帧尺寸时预检其真实冻结条件中是否显式绑定相机 descriptor；若存在绑定，新造大帧必须在软件来源创建之初与其一致，不得删去约束、重盖历史帧或将原本拒绝的公开调用改记通过。尚未观察到这些接口的第二项错误，禁止为其预改产品或候选。运行前核对其他已登记负控与预算，随后仅按原 AB/BA 计划执行；不增加预热计时、调用批次、历史成功重演或放宽当前 UTC。新根因或计划外失败另行登记。
