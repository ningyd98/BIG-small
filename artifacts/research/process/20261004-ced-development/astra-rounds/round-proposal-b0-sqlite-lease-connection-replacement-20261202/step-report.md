# B0 完整目录核验后的 SQLite 初始化对照

两份独立 SQLite 作业在当前租约读取的第四次初始化前，均从当前真实连接核对了完整目录和迁移行。随后用另一条 autocommit 连接删除已存在的 `simulation_metrics` 表。两组都保留三条业务 SELECT 的独立打开和迁移 INSERT，返回的租约与变更前逐字段一致。

运行原初始化的库在读取返回前恢复了该表。已核验目录后跳过 CREATE 的负对照保留了缺表状态。这一受控交错排除了仅凭此前目录核验短路 CREATE 的方案。独立触发器对照还确认，`INSERT OR IGNORE` 保持已有迁移行时仍会触发真实的 BEFORE INSERT。产品源码无变化，新增物理试次和云调用均为零。[实际 SQLite 对照](schema-control.public.json)
