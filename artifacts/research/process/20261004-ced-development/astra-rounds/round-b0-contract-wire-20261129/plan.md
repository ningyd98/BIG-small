# B0 父契约规范序列化

仅修 TaskStep 后，原 SQLite publication 仍失败；递归诊断显示 TaskContract 同样省略空 metadata。首轮仓储测试 81 failed, 89 passed, 4 skipped, 50 errors。限定允许这两个契约的已声明省略规则；复验原发布和三组仓储测试。原轮次输入和验证边界继续有效。
