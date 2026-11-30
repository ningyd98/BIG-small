# 历史 tracker 时钟

冻结 tracker 与 servo 模块各有独立 datetime，旧 bootstrap 收到今日时钟被拒。在历史 reader 对前者仅在 bootstrap 读回作用域提供原 checked_at，后者仅在 reference/feedback 提供对应原 checked_at；不改任一原门，三次历史时刻独立。
