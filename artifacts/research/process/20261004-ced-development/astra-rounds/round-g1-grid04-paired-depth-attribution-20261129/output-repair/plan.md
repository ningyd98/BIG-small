# 布尔结果序列化修订

首次计算完成后 json.dumps 抛出 TypeError: Object of type bool is not JSON serializable；标准输出为空。

带numpy浮点容差的比较返回numpy布尔量。

仅在输出边界转换为Python bool；保留原文件和失败证据，不改动公式。

所有visible_box逐框断言继续有效；两次冷读一致。无新增仿真或曝光。

原输入摘要见 plan.json。
