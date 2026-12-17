# -*- coding: utf-8 -*-
"""
生成 3DOF 并联调姿机器人电气系统架构与 90x90 mm PCB 分区布局示意图：
输出：hardware/schematics/circuit_architecture.png
"""

import os
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle, Rectangle

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def draw_box(ax, x, y, w, h, title, subtitle="", fc="#f5f7fa", ec="#37474f", lw=1.4, title_size=8.5, sub_size=7.0):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.08",
        facecolor=fc, edgecolor=ec, linewidth=lw, zorder=3
    )
    ax.add_patch(box)
    if subtitle:
        ax.text(x + w / 2.0, y + h * 0.66, title, ha="center", va="center", fontsize=title_size, fontweight="bold", color="#1a237e", zorder=4)
        ax.text(x + w / 2.0, y + h * 0.28, subtitle, ha="center", va="center", fontsize=sub_size, color="#263238", zorder=4)
    else:
        ax.text(x + w / 2.0, y + h / 2.0, title, ha="center", va="center", fontsize=title_size, fontweight="bold", color="#1a237e", zorder=4)


def draw_arrow(ax, x0, y0, x1, y1, color="#455a64", lw=1.4, label="", lx=None, ly=None, style="-|>"):
    ax.annotate(
        "", xy=(x1, y1), xytext=(x0, y0),
        arrowprops=dict(arrowstyle=style, color=color, lw=lw, shrinkA=1, shrinkB=1),
        zorder=2
    )
    if label:
        tx = (x0 + x1) / 2.0 if lx is None else lx
        ty = (y0 + y1) / 2.0 + 0.14 if ly is None else ly
        ax.text(tx, ty, label, ha="center", va="center", fontsize=6.6, color=color, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.85), zorder=5)


def draw_left_architecture(ax):
    ax.set_xlim(0, 10.5)
    ax.set_ylim(0, 8.2)
    ax.axis("off")
    ax.set_title("A. 3-RRS 控制电路供电树与 STM32F407VET6 系统接线架构", fontsize=11, fontweight="bold", pad=8)

    # 电源与安全保护区背景
    ax.add_patch(FancyBboxPatch((0.15, 5.15), 10.2, 2.85, boxstyle="round,pad=0.05,rounding_size=0.15",
                                fc="#fff8e1", ec="#ff8f00", lw=1.2, ls="--", zorder=1))
    ax.text(0.35, 7.82, "供电与硬件安全保护链路（PGND / DGND 单点 0Ω 星形共地）", fontsize=7.8, fontweight="bold", color="#e65100", zorder=2)

    draw_box(ax, 0.3, 6.45, 2.1, 1.05, "DC 12V / 5A 输入", "DC-005 + XT30\nPMOS防反接 + 5A保险 + TVS", fc="#ffecb3", ec="#e65100")
    draw_box(ax, 2.95, 6.55, 2.2, 0.95, "面板常闭急停(NC)", "物理切断执行器12V\nMCU保持供电报警", fc="#ffcdd2", ec="#c62828")
    draw_box(ax, 5.7, 6.55, 2.15, 0.95, "XL4016E1 降压", "12V → 6.5V / 8~10A\n2x1000uF低ESR电容", fc="#ffe0b2", ec="#ef6c00")
    draw_box(ax, 8.25, 6.45, 1.95, 1.05, "3× DS3225 舵机", "Leg1/2/3 (25kg·cm)\n220Ω串阻+10kΩ下拉", fc="#ffccbc", ec="#bf360c")

    draw_box(ax, 2.95, 5.3, 2.2, 0.9, "MP1584EN 逻辑5V", "12V → 5.0V / 2A\n供核心板5V与蜂鸣器", fc="#e3f2fd", ec="#1565c0")
    draw_box(ax, 5.7, 5.3, 2.15, 0.9, "AMS1117-3.3 LDO", "5.0V → 3.3V 低纹波\n供MPU6050与CH340N", fc="#e1f5fe", ec="#0277bd")
    draw_box(ax, 8.25, 5.3, 1.95, 0.9, "12V 分压监测", "47k/10k + BAT54S\n12V → 2.105V", fc="#f3e5f5", ec="#6a1b9a")

    draw_arrow(ax, 2.4, 7.0, 2.95, 7.0, color="#c62828", label="VBUS_12V")
    draw_arrow(ax, 5.15, 7.0, 5.7, 7.0, color="#d84315", label="ACT_12V")
    draw_arrow(ax, 7.85, 7.0, 8.25, 7.0, color="#bf360c", label="6.5V")
    draw_arrow(ax, 2.4, 6.65, 2.95, 5.75, color="#1565c0", label="常通", lx=2.55, ly=6.05)
    draw_arrow(ax, 5.15, 5.75, 5.7, 5.75, color="#0277bd", label="5V")

    # 主控 STM32F407VET6 核心
    draw_box(ax, 3.35, 2.1, 3.8, 2.45, "STM32F407VET6 (LQFP100)",
             "168MHz Cortex-M4F (核心板插接底板)\n"
             "TIM4_CH1~3 (PD12/13/14): 3路50Hz 1us PWM\n"
             "I2C1 (PB6/7) + PB5: MPU6050 400kHz\n"
             "USART1 (PA9/10): 115200 NMEA明文协议\n"
             "PE0(急停) | PA0(VBUS) | PC13/PE1/PE2",
             fc="#e8eaf6", ec="#1a237e", lw=2.0, title_size=9.2, sub_size=6.8)

    # 外设模块
    draw_box(ax, 0.25, 3.25, 2.3, 1.15, "Type-C + CH340N", "3.3V供电免晶振\nCC1/CC2各5.1kΩ下拉\n330Ω串口防倒灌", fc="#e8f5e9", ec="#2e7d32")
    draw_box(ax, 0.25, 1.75, 2.3, 1.05, "Qt (PyQt5) 上位机", "USB串口 115200 8N1\n3D预览/调姿/急停/CSV", fc="#f1f8e9", ec="#558b2f")
    draw_box(ax, 0.25, 0.35, 2.3, 0.95, "SWD 调试下载口", "PA13/PA14/NRST\nST-Link / DAPLink", fc="#eceff1", ec="#455a64")

    draw_box(ax, 7.95, 3.25, 2.3, 1.15, "GY-521 (MPU6050)", "动平台底面中心(0x68)\n28AWG特软硅胶线\n33Ω阻尼 + ESD防护", fc="#e0f2f1", ec="#00695c")
    draw_box(ax, 7.95, 1.75, 2.3, 1.05, "声光状态与告警", "PC13运行绿灯\nPE1故障红灯\nPE2→S8050→5V蜂鸣器", fc="#fce4ec", ec="#ad1457")
    draw_box(ax, 3.8, 0.35, 2.9, 1.0, "3-RRS 机械安全闭环", "内环: 舵机位置伺服\n外环: MPU6050姿态PID\n软限位(±15°/±15mm)+硬急停", fc="#ede7f6", ec="#4527a0")

    # 连线
    draw_arrow(ax, 2.55, 3.82, 3.35, 3.82, color="#2e7d32", label="PA9/PA10", style="<|-|>")
    draw_arrow(ax, 1.4, 2.8, 1.4, 3.25, color="#558b2f", label="USB", lx=1.78, ly=3.02, style="<|-|>")
    draw_arrow(ax, 2.55, 0.82, 3.35, 2.4, color="#455a64", label="SWD", lx=2.85, ly=1.45, style="<|-|>")
    draw_arrow(ax, 7.15, 3.82, 7.95, 3.82, color="#00695c", label="PB6/7/5", style="<|-|>")
    draw_arrow(ax, 7.15, 2.3, 7.95, 2.3, color="#ad1457", label="PC13/PE1/2")
    draw_arrow(ax, 5.25, 2.1, 5.25, 1.35, color="#4527a0", style="<|-|>")

    # 急停信号 -> PE0，PWM -> 舵机，ADC -> PA0
    draw_arrow(ax, 4.05, 6.55, 4.05, 4.55, color="#c62828", label="PE0急停检测", lx=4.05, ly=5.0)
    draw_arrow(ax, 9.2, 5.3, 6.8, 4.55, color="#6a1b9a", label="PA0 ADC", lx=8.1, ly=4.82)
    draw_arrow(ax, 6.4, 4.55, 9.1, 6.45, color="#bf360c", label="PD12/13/14 PWM", lx=7.65, ly=5.12)


def draw_right_pcb(ax):
    ax.set_xlim(-56, 56)
    ax.set_ylim(-56, 56)
    ax.set_aspect("equal")
    ax.set_title("B. 嘉立创 EDA 两层底板布局规划 (90×90 mm, 免费打样)", fontsize=11, fontweight="bold", pad=8)
    ax.set_xlabel("X (mm) — 对齐 01_Base_Platform 电气腔中心", fontsize=8)
    ax.set_ylabel("Y (mm)", fontsize=8)
    ax.grid(True, linestyle=":", alpha=0.35)

    # 底座内腔 Ø186 参考（标注 R=52 定位圆）
    ax.add_patch(Circle((0, 0), 52.0, fill=False, ec="#90a4ae", ls="--", lw=1.0))
    ax.text(0, 53.3, "底座 M3 安装孔分布圆 R=52.00 mm (与 SolidWorks 对齐)", ha="center", va="bottom", fontsize=7.0, color="#607d8b")

    # 90x90 mm PCB 板框 (R5 圆角)
    pcb = FancyBboxPatch((-45, -45), 90, 90, boxstyle="round,pad=0,rounding_size=5",
                         facecolor="#e8f5e9", edgecolor="#1b5e20", linewidth=2.2, zorder=2)
    ax.add_patch(pcb)

    # PGND 强电区 vs DGND 弱电区阴影划分
    ax.add_patch(Rectangle((-44, 18), 70, 26, fc="#ffecb3", ec="#ff6f00", lw=1.0, ls="--", alpha=0.55, zorder=3))
    ax.add_patch(Rectangle((-44, -36), 19, 54, fc="#ffecb3", ec="#ff6f00", lw=1.0, ls="--", alpha=0.55, zorder=3))
    ax.text(-35, 41.2, "PGND 强电动力区", fontsize=7.2, fontweight="bold", color="#e65100", zorder=4)
    ax.text(28, -42.5, "DGND 弱电数字区", fontsize=7.2, fontweight="bold", color="#1b5e20", zorder=4)

    # 4 个 M3 安装孔 (±36.77, ±36.77)
    for sx, sy, name in [(1, 1, "H1"), (-1, 1, "H2"), (-1, -1, "H3"), (1, -1, "H4")]:
        hx, hy = sx * 36.77, sy * 36.77
        ax.add_patch(Circle((hx, hy), 3.25, fc="#cfd8dc", ec="#455a64", lw=1.0, zorder=5))
        ax.add_patch(Circle((hx, hy), 1.6, fc="white", ec="#263238", lw=1.0, zorder=6))
        lx = hx if sy > 0 else hx + (10.5 if sx < 0 else -10.5)
        ly = hy - 6.2 if sy > 0 else hy
        ax.text(lx, ly, "{}\n({:+.1f},{:+.1f})".format(name, hx, hy),
                ha="center", va="center", fontsize=5.9, color="#37474f", zorder=7)

    # 功能模块块
    blocks = [
        (-31, 27, 18, 12, "DC12V + XT30\n防反接/F1/TVS", "#ffe082", "#e65100"),
        (-11, 29, 12, 10, "J_ESTOP\n(NC急停)", "#ffcdd2", "#c62828"),
        (3, 21, 21, 18, "XL4016E1\n6.5V 8A模块", "#ffcc80", "#ef6c00"),
        (-42, 4, 14, 12, "2×1000uF\n储能电容", "#ffe0b2", "#bf360c"),
        (-42, -28, 13, 29, "J_SERVO\n1 / 2 / 3\n(S/6.5V/G)", "#ffab91", "#bf360c"),
        (-21, -24, 46, 38, "STM32F407VET6 核心板\n2×25P 双排母插接区\n(约 45×36 mm)", "#c5cae9", "#1a237e"),
        (28, 13, 14, 16, "MP1584\n5V + 3.3V", "#b3e5fc", "#0277bd"),
        (29, -9, 14, 18, "CH340N\nType-C口\n(靠板边)", "#c8e6c9", "#2e7d32"),
        (29, -27, 13, 15, "SWD 5P\nLED/蜂鸣", "#f8bbd0", "#ad1457"),
        (-12, -42, 24, 11, "J_IMU (XH2.54-5P)\n近底座Ø28过孔", "#b2dfdb", "#00695c"),
    ]
    for bx, by, bw, bh, txt, fc, ec in blocks:
        ax.add_patch(Rectangle((bx, by), bw, bh, fc=fc, ec=ec, lw=1.3, zorder=5))
        ax.text(bx + bw / 2.0, by + bh / 2.0, txt, ha="center", va="center", fontsize=6.4, fontweight="bold", color="#212121", zorder=6)

    # 单点接地 0Ω 桥标注
    ax.add_patch(Rectangle((-26, 16), 8, 4.5, fc="#fff59d", ec="#f57f17", lw=1.4, zorder=7))
    ax.text(-22, 18.25, "R_GND0\n0Ω单点桥", ha="center", va="center", fontsize=5.8, fontweight="bold", color="#e65100", zorder=8)


def main():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.5, 6.8), dpi=150, gridspec_kw={"width_ratios": [1.18, 1.0]})
    draw_left_architecture(ax1)
    draw_right_pcb(ax2)
    plt.tight_layout(pad=1.2)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "circuit_architecture.png")
    plt.savefig(out)
    print("Saved:", out)


if __name__ == "__main__":
    main()
