# 两个训练摆放已持久登记，尝试尚未消费

原管理 CLI 新增 register-training-owner 和 read-training-owner。已实际执行前者，训练所有者的权威登记库位于 `experiments/results/g1-training-unified-runtime-20261130/registration.json`，SHA256 为 `24425de1f1f30dad1a3a010dee834c35959c936fe651c057c7609004e6ab6fe8`。登记前私有根只有 builds，登记后仅新增该文件。槽位顺序为 fit-a、fit-b；种子 90101、90102，偏航 0、0.02617993878 rad，角色均为 training。历史监督轨重用在登记中显式记录。

登记采用主机侧管理入口。每次发布/读取都核对当前训练计划、2065 项私有运行树的原 check_tree、冻结标定及同树光学预登记、资产、原摆放角色/位置/种子。运行树代际为 4a1576203e6082968d4e5e140df3996e41235c84e1276a545017e96fff971065；训练所有者注册器是该树之外的发布管理工具。同内容重试只核验权威文件，inode 与 mtime 均未变化。写入先 fsync 临时文件，再用不覆盖既有文件的原子链接发布。不同字节重试明确失败。

原 register 绑定此前完整 CV 计划且要求新摆放，原 issue/worker 还校验其私有根、旧计划和发行格式。本开发训练模式与它们分开。未来软件发行端应调用 read_registered_slot，传入本次登记 SHA、同一代际、标签 train-supervised-fit 与 case ID；该接口从真实权威文件读出的有序行经原 select_slots 再核验。将任一读回结果直接交给旧 worker 不能获得执行许可。

两次独立进程均从真实 CLI 按槽读回，两份证据 SHA256 均为 41ae8acf1cdd2d7d6faedffa3ae4aa7864ac783d485206549406432a202714df。错误角色、跨代、错误摘要、重复或倒序摆放、变造训练角色及冲突重试均拒绝。冲突文件负控只使用临时目录。复核从工作树根目录、项目虚拟环境运行本目录 verify.py，设置 PYTHONPATH=.:src 并使用 -B。

已取得的资格是同一开发训练所有者对两个固定摆放的持久有序登记。下一步仍需训练专用发行/消费端从该接口生成并校验实际分配，绑定同一作业的执行器和保护来源；随后同次 RESET、视觉曝光/编码器与 PRE/FEEDBACK 净空证据才可能存在。本轮没有创建批次、allocation 或 attempt.json，没有 reserve、复位、积分、曝光、硬件或外部调用。
