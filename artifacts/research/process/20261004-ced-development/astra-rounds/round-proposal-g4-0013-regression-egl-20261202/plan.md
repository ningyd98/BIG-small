# 0013 精确120项回归的EGL环境与原始退出回执恢复

GPT-6.2 Astra · 2026-12-02。初次中止、既有测试环境证据与固定输入见 [plan.json](plan.json)。

## 原始失败及证据边界

regression.exit 原始值−6（SIGABRT；父shell报告250），stderr为Fatal Python error: Aborted，进入test_teacher_no_contact_case_retains_failed_attempt并在 MuJoCo renderer.py:89创建MjrContext时中止。stdout在中止前已有F，不能据堆栈自动认定先前F也是同一根因；没有本轮完成JUnit。0012的120项JUnit全部通过，本次两轮argv除输出7/10/12外完全一致，origin字段相同且都不含环境。新adapter继承的shell缺EGL变量由启动方报告。冻结H5明确四项EGL环境；近时独立实测有Mesa设备枚举、llvmpipe上下文和已加载库。0012回归origin/argv不能证明其进程实际环境或CUDA状态；原生0012的launch环境亦不能冒充回归进程环境。若有原启动器/日志按时间与PID核实际环境，否则明确原回归变量未知。该SIGABRT和环境缺口构成可验证假设，不虚构原生驱动报错文本。

## 预备及隔离

仅修改外层测试进程的env装配及回执路径。固定 test-runtime/cwd、解释器/pytest.ini及原选定120；不改测试、生产、H5、注册表或独立审计脚本。用原全球EGL、renderer与批资源互斥，不与B0或其他云开发抢占。记录无敏感字段的原启动证据与新allowlist明确差异。由H5按原值显式传 MUJOCO_GL=egl、PYOPENGL_PLATFORM=egl、LIBGL_ALWAYS_SOFTWARE=1、__EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/50_mesa.json；在同一锁和同一进程环境用冻结egl_probe.py enumerate，选择当前经核准的软件设备，传MUJOCO_EGL_DEVICE_ID十进制编号，再用context作1x1最小零物理步验证 llvmpipe、实际绑定display和库SHA。在pytest启动前设置，保存实际传递的非秘密字段、相关映射及资格证据；没有软件设备/宿主漂移/锁不可用则停止或等待。若证据支持不同于上述正式资格的旧后端，单列历史差异；不得自动选GPU、忽略安全资格或推断旧CUDA因果。

## 原套件一次重验

同盘独占创建 regression-egl-recovered-01，无覆盖旧证据。在固定上轮133项argv中只换索引7/10/12为新目录内origin.json、独占basetemp、junit.xml；其余全等，120项精确符串及顺序与两轮存档相等，347→120旧收集已过。保存新argv、env、stdout/stderr/真实子进程exit（原样整数）、XML、来源与程序调用。独立验收120个唯一原JUnit身份均实际PASS，无skip/xfail，导入路径/源一致、stderr无致命退出；尤其核查中断前F有无重现。失败或新F另存证据停、新Astra，不得换用子集或删去渲染测试。允许的原生渲染/步进仅限既有120测试固有路径；无canonical生产启动、云服务、分配或实际硬件。

## 固定回执门交接

先将首次失败整套证据作只读归档清单或完整字节备份，独立记录原固定regression.exit的−6及SHA与父状态；保留其余原始stdout、stderr、origin、tmp等不动。仅当新套件真正返回0且完整独立核验结束，在同一互斥下将唯一旧固定路径regression.exit以不覆盖方式移动至同根新名regression-first-sigabrt.exit，并立刻复核其字节SHA。之后以O_EXCL创建固定regression.exit，从已验证的新进程真实exit文件逐字节复制、fsync、校验SHA完全相同。保留新源回执及原始历史，不人为写0，不将旧stderr/旧XML与新exit错配；另存移交清单及对应新XML、完整argv、注册表和H5。交接中断保持门关闭，禁止继续执行。若固定名或归档名已被并发占用即停。0013原池仍无分配。独立双入口审计沿其独立布局计划继续，两个门都通过后仅按原0013发布计划另行执行。
