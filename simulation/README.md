# simulation/ — 运动学仿真与限位校验分区

存放 3-RRS 并联调姿机构精确闭式逆解、工作空间边界分析、肘部传动角与切向球铰偏摆角校验及可视化脚本（Python 3.7.4 + NumPy + Matplotlib）。

## 文件说明

- `kinematics_3rrs.py`：3-RRS 精确闭式逆解核心库（含严格平面约束伴随运动求解与软限位检查），后续将被 `host_app/` 直接复用。
- `verify_workspace.py`：候选尺寸对比扫描、1183 位姿点工作空间校验、安全限位断言及 3D 位姿出图脚本。
- `workspace_report.png`：冻结参数（`D_p=150, r_p=60, r_b=85, L1=55, L2=120, Z0=120 mm`）的三典型位姿 3D 仿真验证图。

## 运行命令

```powershell
python simulation/verify_workspace.py
```
