# cad/ — 三维机械模型分区

本目录存放 3-RRS 并联调姿机器人（手掌尺寸 `D_p=150 mm, r_p=60 mm, r_b=85 mm, L1=55 mm, L2=120 mm, Z0=120 mm`）的全套原生 SolidWorks 模型与通用导出文件。

## 目录结构与产物清单

- `solidworks/`：SolidWorks 2023 原生模型与参数化重建脚本
  - `build_3rrs_cad.py`：一键参数化生成全套零件、整机装配体及导出文件的 Python COM 脚本（读取 `simulation/kinematics_3rrs.py` 冻结参数）
  - `01_Base_Platform.SLDPRT`：静平台底座（外径 210 mm，内置电气腔、急停孔与 3 组 DS3225 舵机支架窗口）
  - `02_Servo_DS3225_Ref.SLDPRT`：25kg 金属齿数字舵机 DS3225 标准参考件（40×20×40.5 mm）
  - `03_Lower_Arm_L55.SLDPRT`：主动摇臂（孔距 55 mm，适配 25T 金属舵盘，共需 3 件）
  - `04_Upper_Link_L120.SLDPRT`：从动连杆总成（孔距 120 mm，工程上采用 M4 丝杆 + 万向球头拉杆，共需 3 件）
  - `05_Moving_Platform_D150.SLDPRT`：手掌尺寸动平台（外径 150 mm 纯平顶面，底面含 MPU6050 安装台与 3 组切向双耳 U 型球铰座）
  - `3DOF_3RRS_Robot_Assembly.SLDASM`：11 实例中立零位（`Z0=120 mm, θ=27.47°`）整机装配体
- `exports/`：通用交换格式与 3D 打印切片文件
  - 全部 5 个独立零件的 `.STEP` 与 `.STL`（可直接用于 3D 打印切片）
  - 整机装配体 `3DOF_3RRS_Robot_Assembly.STEP` 与渲染预览图 `assembly_preview.png`
- `references/`：后续外购标准件或第三方参考模型预留目录

## 重新生成命令

```powershell
python cad/solidworks/build_3rrs_cad.py
```

