# SESSION-STATE.md — 会话状态与交接记录

- **项目名称**：3DOF并联调姿机器人
- **项目根目录**：`D:\Orca\论文与科研\3DOF并联调姿机器人`
- **当前阶段**：阶段 3 已完成 — STM32F407VET6 控制电路架构、冻结引脚表、嘉立创 EDA 网表/布局规范与完整机械/电子 BOM（下一步进入阶段 4：STM32F407 固件与 Qt/PyQt5 上位机开发）
- **最后更新时间**：2026-12-17

## 1. 现在做到哪

1. 已检查上级工作区 `D:\Orca\论文与科研`，确认仅存在无关项目目录 `智能桌面机械臂`，根目录无已有规则或交接文档，判定本项目为全新项目。
2. 已向用户逐项确认以下核心信息：
   - 项目名称与路径：`3DOF并联调姿机器人`（独立文件夹 `D:\Orca\论文与科研\3DOF并联调姿机器人`）。
   - 项目定位与对象：高职教学 / 实训演示平台（结构简单、低成本、易复现的桌面级 3DOF 并联调姿样机）。
   - 初步技术栈：SolidWorks / 现成开源 3D 打印模型 + STM32 / ESP32（舵机或步进 + IMU，嘉立创 EDA）+ Python（PyQt / PySide）串口上位机；无独立数据库（仅本地 CSV / JSON 记录）。
   - 管理与红线：暂仅本地目录管理（远程仓库、启动命令等标记“待补充”），采用通用协作红线 + 机电教学安全红线。
3. 已在项目根目录创建 4 个核心协作文件，完成初始化校验。
4. 已完成本机环境只读摸底（Git 2.54.0、远程空仓库 `https://github.com/Davidypy/-3DOF-`、SolidWorks 安装路径、Python 3.7.4 + PyQt5/pyserial/numpy/matplotlib/pywin32）。
5. 已搭建模块分区目录结构（`docs/`、`cad/`、`hardware/`、`simulation/`、`firmware/`、`host_app/`、`data/`）及 `.gitignore`、`README.md`，并更新协作文档基线（主控 STM32F407、IMU MPU6050、Qt/PyQt5 上位机、手掌尺寸动平台）。
6. 已撰写核心选型与总体架构设计文档 `docs/01_构型选型与总体架构.md`（含 3-RRS/3-RPS/3-RRR 对比、手掌尺寸参数初稿、舵机/步进对比、12V 硬件急停隔离供电方案、STM32F407 外设规划与 NMEA 风格串口通信协议 v0.1）。
7. 用户已拍板 **3-RRS + 3×25kg 金属齿数字舵机** 及“先运动学仿真再 SolidWorks 参数化建模”路径。
8. 已完成 `simulation/kinematics_3rrs.py` 与 `simulation/verify_workspace.py`，通过 1183 位姿点扫描发现初稿 `L1=45, L2=95` 顶部可达率仅 53.25%，优化并冻结为 **C4 方案（`D_p=150, r_p=60, r_b=85, L1=55, L2=120, Z0=120 mm`）**，全空间与 `±20°` 极限通过率均达 **100.00%**。
9. 已通过本机 SolidWorks 2023 COM 脚本 `cad/solidworks/build_3rrs_cad.py` 生成全部 5 个原生 `.SLDPRT` 零件、11 实例中立位 `.SLDASM` 整机装配体、全套 `.STEP` / `.STL` 及渲染预览图 `cad/exports/assembly_preview.png`，并完成包围盒、位姿回读及目视验收。
10. 已完成阶段 3 电气与硬件设计（`hardware/`）：确定 `STM32F407VET6 核心板插接 + 90×90 mm 嘉立创 EDA 两层底板` 架构（4 颗 M3 孔 `(±36.77, ±36.77) mm` 与底座 100% 对齐），输出原理图架构文档、冻结引脚映射表 `pinout_stm32f407.csv`、35 网络嘉立创 EDA 网表与布局/DRC 指引、完整机械/电子 BOM（不编造价格与虚假物料号）及电气架构/PCB 布局示意图 `circuit_architecture.png`。

## 2. 已验证 / 未验证

### 已验证

- 已检查上级工作区 `D:\Orca\论文与科研`，确认原仅有 `智能桌面机械臂` 目录，无冲突文件，初始化过程未触碰原有目录。
- 已创建独立项目根目录 `D:\Orca\论文与科研\3DOF并联调姿机器人` 及 4 个核心协作文件，全部通过存在性、UTF-8 严格解码（无 BOM）、纯 LF 换行（`CR=0`）及核心章节结构校验。
- 已确认 `3DOF并联调姿机器人多Agent协作.md` 完整包含 4 档多 Agent 协作分工指令，`CLAUDE.md` 为精简入口未重复拷贝正文，未知信息均已标注“待补充”。
- 已完成本机工具链实测校验：`git 2.54.0`、`D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\SLDWORKS.exe`、`D:\Anaconda3\python.exe`（Python 3.7.4，已装 `PyQt5`、`pyserial`、`numpy`、`matplotlib`、`pywin32`），以及远程仓库 `https://github.com/Davidypy/-3DOF-.git` 为空可安全推送。
- 已完成全项目 19 个文件的字节级编码校验：`TOTAL_FILES=19 | FAIL=0`（100% UTF-8 无 BOM、纯 LF 换行）。
- 已完成 3-RRS 精确闭式运动学仿真验证（`simulation/verify_workspace.py`）：冻结参数 C4 在 `Roll/Pitch=±15°, ΔZ=±15 mm`（1183 点）通过率 `100.00%`，舵机角 `[-0.04°, 63.34°]`，传动角 `[44.58°, 126.01°]`，切向球铰最大偏摆角 `17.77°`，平面约束残差 `1.066e-14 mm`，安全软限位断言 PASS。
- 已完成 SolidWorks 2023 参数化三维建模与导出验收（`cad/solidworks/build_3rrs_cad.py`）：5 个 `.SLDPRT`、1 个 `.SLDASM`（11 实例位姿回读误差 `< 0.01 mm`，总包围盒 `250.5 × 258.7 × 203.0 mm`，`Z=[-68.0, +135.0] mm`）、6 个 `.STEP`、5 个 `.STL` 及 `assembly_preview.png` 均生成并目视确认无穿模。
- 已完成阶段 3 控制电路与 BOM 交付校验：`pinout_stm32f407.csv`（18 条冻结引脚定义，LQFP100 脚号与外设复用零冲突）、`3dof_controller_netlist.csv`（35 条电气网络）、`BOM_机械与电子清单.csv`（24 类机械与电子物料，无虚构单价）及 `circuit_architecture.png` 目视排版验收通过。

### 未验证 / 待推进

- 在嘉立创 EDA 客户端中依据网表与布局指引绘制原理图/PCB 并归档 `.epro` 与 Gerber 至 `hardware/lceda/`；采购核价后回填 BOM 单价。
- STM32F407 下位机固件开发（TIM4 PWM 舵机驱动、MPU6050 I2C 姿态解算、3-RRS 闭式逆解与外环 PID、NMEA 串口协议解析、软硬急停与限位保护，`firmware/`）。
- Python + PyQt5 桌面端上位机软件开发（3D 实时位姿预览、手掌姿态调平控制、单支链点动、急停、CSV/JSON 记录，`host_app/`）。
- 实物 3D 打印装配、打样焊接冒烟测试与软硬件联调实测。

## 3. 下一步

1. 进入**阶段 4（下位机固件 + Qt/PyQt5 上位机并行研发）**：
   - 在 `firmware/` 实现基于 STM32F407VET6（严格遵循 `pinout_stm32f407.csv` 与串口协议 v0.1）的模块化 C 固件源码（含运动学逆解、MPU6050 驱动与互补滤波、外环 PID、TIM4 舵机控制、协议收发、急停与软限位保护及主机端单元测试）；
   - 在 `host_app/` 实现基于 Python 3.7.4 + PyQt5 的桌面端上位机（支持真实串口连接 + 内置仿真闭环模式，即使未焊好板子也可立即运行演示与测试！）。

## 4. 卡点与失败尝试

- **当前卡点**：无。
- **失败尝试与已排障记录**：
  - 初稿几何参数 `L1=45, L2=95, Z0=120` 仿真仅 53.25% 可达，已优化冻结为 `L1=55, L2=120, Z0=120`（100.00% 可达）。
  - SolidWorks COM 晚绑定排查：`FeatureCut3` 默认向 `-Z` 切入、`OpenDoc6` ByRef 参数冲突及 `IMathTransform.ArrayData` 赋值只读问题均已通过 `sw_call0`、`OpenDoc` 与 `IMathUtility.CreateTransform` `Invoke(DISPATCH_METHOD)` 彻底解决并固化在 `cad/solidworks/build_3rrs_cad.py` 中。
- **环境备注**：当前 Windows PowerShell 会话因系统执行策略限制无法加载个人 `profile.ps1`，会打印权限警告，但不影响命令实际执行与返回码。

## 5. 初始化与验证证据

- **验证时间**：2026-12-17
- **验证方式**：PowerShell 字节级校验（`System.Text.UTF8Encoding($false, $true)` 严格解码、BOM 首 3 字节检查、`0x0D`/`0x0A` 计数检查、必需章节与多 Agent 分工关键字匹配检查）。
- **验证结果（写入本节前的首次全量校验）**：
  - `3DOF并联调姿机器人多Agent协作.md`：存在=`True`，大小=`7952` 字节，UTF-8 无 BOM=`True`，`CR=0` / `LF=85`，缺失章节=`0`。
  - `AGENTS.md`：存在=`True`，大小=`5021` 字节，UTF-8 无 BOM=`True`，`CR=0` / `LF=64`，缺失章节=`0`。
  - `CLAUDE.md`：存在=`True`，大小=`1474` 字节，UTF-8 无 BOM=`True`，`CR=0` / `LF=19`，缺失章节=`0`。
  - `SESSION-STATE.md`：存在=`True`，首检大小=`2862` 字节，UTF-8 无 BOM=`True`，`CR=0` / `LF=47`，缺失章节=`0`（本节写入后将再次复核编码与纯 LF）。
- **上级目录无损确认**：`D:\Orca\论文与科研` 下原有目录 `智能桌面机械臂` 时间戳保持 `2026/12/16 22:47:16` 未变更。
- **阶段 1 校验补充（2026-12-17）**：全目录 19 个文件编码与换行扫描通过（`TOTAL_FILES=19 | FAIL=0`，含 `docs/01_构型选型与总体架构.md` 16,023 字节、`README.md` 2,330 字节、`.gitignore` 769 字节及全部子目录占位文件）。
- **Git 同步证据（2026-12-17）**：本地仓库初始化完成（`main` 分支，配置 `core.autocrlf=false` 与 `core.quotepath=false`），首次提交 `939f7de`（19 files changed, 538 insertions）已成功推送至 `https://github.com/Davidypy/-3DOF-.git`（`PUSH_EXIT_CODE=0`）。
- **阶段 2 仿真与三维建模验证证据（2026-12-17）**：
  - 仿真：`python simulation/verify_workspace.py` 退出码 `0`，冻结参数 C4 通过率 `100.00% (1183/1183)`，生成 `simulation/workspace_report.png`。
  - 三维建模：`python cad/solidworks/build_3rrs_cad.py` 在 SolidWorks 2023（Rev 31.0.1）运行退出码 `0`，生成 5 个 `.SLDPRT`、1 个 `.SLDASM`（Box `250.5 × 258.7 × 203.0 mm`, `Z=[-68.0, 135.0]`）、6 个 `.STEP`、5 个 `.STL` 与 `cad/exports/assembly_preview.png`。
- **阶段 3 硬件与电路验证证据（2026-12-17）**：
  - `python hardware/schematics/draw_circuit_diagram.py` 退出码 `0`，生成并目视验收 `hardware/schematics/circuit_architecture.png`；
  - `hardware/` 全部文档、CSV 引脚表、35 网表与 BOM 清单均通过 UTF-8 无 BOM 与纯 LF 校验。
