# 夹具勘误

TaskStep夹具缺必需 retry_limit 导致3个场景未到预定入口。按原子合同固定 retry_limit=0，保留首败，重跑原套测试。
