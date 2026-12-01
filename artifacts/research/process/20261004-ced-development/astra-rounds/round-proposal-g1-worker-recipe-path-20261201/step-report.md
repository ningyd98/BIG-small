# G1 双部署的未签配方复建

两个独立部署生成相同的 2,216 项源码清单、运行代、派生和光学准备批次。每个部署在两个独立解释器中重编译 fit-a、fit-b，各自两份请求和配方逐字节一致。跨部署的请求仅因原账本绝对路径而改变，配方仅因其引用的请求摘要而改变。四份原请求和配方各保留实际摘要，读回使用原路径，现场验证依然使用原始签发逻辑。

每槽通过原 _check_protocol_sources、几何和 select_native_resources，随后由原授权读取器拒绝。登记单动作外层 8 秒、APPROACH 1920 步、整次 120 秒。当前真实发布公钥为空，签发和物理运行次数均为零。共享制动和实际 worker 发令测试见绑定报告。

[双部署核对](verification.public.json) · [发令测试](../round-proposal-g1-worker-brake-activation-20261201/step-report.md) · [Astra 计划](plan.md)
