# hardware/ — 控制电路与电气设计分区

面向 `STM32F407VET6 核心板插接 + 90×90 mm 嘉立创 EDA 两层扩展底板` 方案（4 颗 M3 安装孔坐标 `(±36.77, ±36.77) mm`，与 `cad/solidworks/01_Base_Platform.SLDPRT` 底座电气腔严格对齐）。

## 目录结构与产物清单

- `schematics/`：原理图架构、冻结引脚表与系统示意图
  - `01_电气原理图架构与电路设计.md`：七大子电路详细设计（12V/5A 防反接与硬件急停、XL4016 6.5V/8A 舵机动力轨、MP1584 5V + AMS1117 3.3V 逻辑轨、PGND/DGND 单点共地、STM32F407VET6 最小系统、MPU6050 I2C 抗干扰、Type-C + CH340N、ADC 电压监测与声光告警）
  - `pinout_stm32f407.csv`：STM32F407VET6 (LQFP100) 冻结引脚映射表（与下位机固件唯一口径）
  - `circuit_architecture.png`：供电树、系统接线架构与 90×90 mm PCB 布局规划示意图（由 `draw_circuit_diagram.py` 生成）
- `lceda/`：嘉立创 EDA 建工程资料
  - `3dof_controller_netlist.csv`：35 个电气网络完整连接网表与最小线宽规范
  - `嘉立创EDA建工程与PCB布局指引.md`：板框、孔位、三分区布局、单点共地实施与 8 项打样前 DRC 自查清单（待在嘉立创 EDA 中出板后将 `.epro` 与 Gerber 归档至本目录）
- `bom/`：机械与电子物料清单
  - `BOM_机械与电子清单.csv`：含 3D 打印件、机械标准件、核心电子与传感、电源保护与线材阻容（价格栏标注待采购核价）
  - `BOM_采购与装配说明.md`：高频采购避坑指南与首次上电冒烟测试流程
