# r593 目标区域局部平移

原 focused.xml 20 项中 19 通过，test_r593_recipe_reuses_original_75mm_asset 在 load_r593_reset_recipe 的 _xyz(destination,"pos") 抛 KeyError。冻结 XML 第95–96行 target_region 的 pos 为 (0.2,0.25,0.002)，其唯一 target_region_geom 省略局部 pos。

只在已验证身份的该 geom 缺少 pos 属性时取局部 (0,0,0)。属性存在时沿原 _xyz 严格解析，空串和坏值必须拒绝。保留其他所有必填属性、源资产 SHA、配方身份与父轮限额。

实施前复核全部 SHA，封存首次 JUnit。使用原 XML 对比 MuJoCo 实际 model.geom_pos 与新解析局部坐标，再用正常 reset 后 data.geom_xpos 核世界中心 (0.2,0.25,0.002)。缺失 body pos、坏显式 geom pos 和改动冻结资产各自应拒。

重跑原有序 20 项并保存新 JUnit；全部通过后依父轮正常 Workbench 队列、唯一租约、禁网零步零命令和双冷读继续。软件通过只签软件，正常应用结果另签。异常保留并暂停相关阶段。

## 输入 SHA256

- e858a97c3ebcb561423b3e48ed501731a443e273cf5dbc71d5fb55803f8f8adb  /tmp/bigsmall-g3-r593-tests.rfSrxI/focused.xml
- ece14826a7c698bb810def1fa19a7825118878e5fda95d7daeb7f1ecdf885c48  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/src/cloud_edge_robot_arm/research/r593_reset_recipe.py
- b38ce385d77887d2474dda4f951c633fb42b23ad2668e7d1ad4ec697331f7188  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/tests/test_r593_teacher_reset_entry.py
- 1e95054dc74e1c8ff51042290450b5e01e7410dd653870c553f056892efca140  /tmp/bigsmall-g3-v4-live.aWDESp/runtime/assets/robots/franka_panda/scene_pose_marker_side_y_plus_75mm_r593.xml
- 1e95054dc74e1c8ff51042290450b5e01e7410dd653870c553f056892efca140  /tmp/bigsmall-g3-source-IDgFt5/assets/robots/franka_panda/scene_pose_marker_side_y_plus_75mm_r593.xml
