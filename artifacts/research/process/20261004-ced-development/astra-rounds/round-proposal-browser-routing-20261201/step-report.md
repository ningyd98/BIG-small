# Dashboard 浏览器测试分组

首次默认运行将研究用例送到普通 Dashboard 服务，缺少专用研究数据，造成 43 项中 2 项失败。原始分组运行、失败日志及 JUnit 已归档。

公共 `npm run e2e` 现串行运行控制台、研究和 RGB-D 三组。静态收集和实际 JUnit 的 43 个用例身份均与原清单逐一匹配。控制台通过 36 项，跳过按条件关闭的 E2E‑06，研究与 RGB-D 各通过 3 项。用原开关单独启用 E2E‑06 后，MuJoCo 用例通过。20 项冻结 fixture 与后端文件的 SHA-256 前后一致。

研究用例的截图、导出与摘要分别进入当前测试输出，原始研究证据保留只读。首次静态检查发现 Node 启动脚本缺少对 console 的显式导入，按后续独立计划修复和复验。

[复验回执](verification.public.json) · [原始失败](evidence/default.xml.gz) · [后续静态检查修复](../round-proposal-browser-routing-lint-20261201/step-report.md)
