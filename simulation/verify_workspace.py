# -*- coding: utf-8 -*-
"""
3-RRS 尺寸参数对比校验、工作空间网格扫描与可视化脚本。

输出：
1. 候选连杆尺寸对比表（中立位角度、工作空间通过率、舵机行程、肘部传动角、切向鱼眼轴承最大偏摆角）
2. 冻结推荐参数的完整边界自检报告与单元测试断言
3. 3D 机构位姿对比图：simulation/workspace_report.png
"""

import os
import math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

from kinematics_3rrs import Kinematics3RRS, Robot3RRSParams


def evaluate_candidate(r_b, r_p, l1, l2, z0, roll_lim=15.0, pitch_lim=15.0, z_delta=15.0):
    params = Robot3RRSParams(
        r_b=r_b,
        r_p=r_p,
        l1=l1,
        l2=l2,
        z0=z0,
        roll_limit_deg=roll_lim,
        pitch_limit_deg=pitch_lim,
        z_delta_limit_mm=z_delta,
    )
    kin = Kinematics3RRS(params)
    home = kin.inverse_kinematics(0.0, 0.0, z0, check_limits=True)

    rolls = np.linspace(-roll_lim, roll_lim, 13)
    pitches = np.linspace(-pitch_lim, pitch_lim, 13)
    zs = np.linspace(z0 - z_delta, z0 + z_delta, 7)

    total = 0
    passed = 0
    min_theta, max_theta = 999.0, -999.0
    min_elbow, max_elbow = 999.0, -999.0
    max_rod_misalign = 0.0
    max_residual = 0.0
    max_xy_shift = 0.0
    max_yaw = 0.0
    fail_reasons = {}

    for r in rolls:
        for p in pitches:
            for z in zs:
                total += 1
                res = kin.inverse_kinematics(float(r), float(p), float(z), check_limits=True)
                if res["valid"]:
                    passed += 1
                    min_theta = min(min_theta, min(res["angles_deg"]))
                    max_theta = max(max_theta, max(res["angles_deg"]))
                    min_elbow = min(min_elbow, min(res["elbow_angles_deg"]))
                    max_elbow = max(max_elbow, max(res["elbow_angles_deg"]))
                    max_rod_misalign = max(max_rod_misalign, max(res["rod_end_misalign_deg"]))
                    max_residual = max(max_residual, max(res["plane_residuals_mm"]))
                    xy_shift = math.hypot(res["O_p"][0], res["O_p"][1])
                    max_xy_shift = max(max_xy_shift, xy_shift)
                    max_yaw = max(max_yaw, abs(res["yaw_deg"]))
                else:
                    key = res["reason"].split(" ")[0]
                    fail_reasons[key] = fail_reasons.get(key, 0) + 1

    return {
        "params": params,
        "kin": kin,
        "home": home,
        "total": total,
        "passed": passed,
        "pass_rate": 100.0 * passed / total,
        "min_theta": min_theta,
        "max_theta": max_theta,
        "min_elbow": min_elbow,
        "max_elbow": max_elbow,
        "max_rod_misalign": max_rod_misalign,
        "max_residual": max_residual,
        "max_xy_shift": max_xy_shift,
        "max_yaw": max_yaw,
        "fail_reasons": fail_reasons,
    }


def plot_pose(ax, kin, roll_deg, pitch_deg, z_mm, title):
    res = kin.inverse_kinematics(roll_deg, pitch_deg, z_mm, check_limits=True)
    assert res["valid"], "Pose invalid: {}".format(res)

    B = kin.B
    A = res["A"]
    P = res["P"]
    O_p = res["O_p"]
    R = res["R"]

    t = np.linspace(0, 2 * np.pi, 60)
    r_base_outer = kin.params.r_b + 20.0
    ax.plot(r_base_outer * np.cos(t), r_base_outer * np.sin(t), np.zeros_like(t), "k--", alpha=0.4)
    B_loop = np.vstack([B, B[0]])
    ax.plot(B_loop[:, 0], B_loop[:, 1], B_loop[:, 2], "k-", linewidth=1.5)

    r_plat_outer = kin.params.d_p / 2.0
    circle_local = np.vstack([r_plat_outer * np.cos(t), r_plat_outer * np.sin(t), np.zeros_like(t)])
    circle_world = O_p.reshape(3, 1) + R.dot(circle_local)
    ax.plot(circle_world[0], circle_world[1], circle_world[2], "b-", linewidth=2.0)
    P_loop = np.vstack([P, P[0]])
    ax.plot(P_loop[:, 0], P_loop[:, 1], P_loop[:, 2], "b--", linewidth=1.2)

    colors = ["#e53935", "#43a047", "#1e88e5"]
    for i in range(3):
        ax.plot([B[i, 0], A[i, 0]], [B[i, 1], A[i, 1]], [B[i, 2], A[i, 2]], color=colors[i], linewidth=3.5)
        ax.plot([A[i, 0], P[i, 0]], [A[i, 1], P[i, 1]], [A[i, 2], P[i, 2]], color=colors[i], linewidth=2.5)
        ax.scatter([B[i, 0], A[i, 0], P[i, 0]], [B[i, 1], A[i, 1], P[i, 1]], [B[i, 2], A[i, 2], P[i, 2]], color=colors[i], s=30)

    ax.set_title(title, fontsize=10)
    ax.set_xlim(-150, 150)
    ax.set_ylim(-150, 150)
    ax.set_zlim(0, 185)
    ax.set_xlabel("X (mm)")
    ax.set_ylabel("Y (mm)")
    ax.set_zlabel("Z (mm)")


def main():
    candidates = [
        ("C1 (rb=85, L1=45, L2=95, Z0=120)", 85.0, 60.0, 45.0, 95.0, 120.0),
        ("C2 (rb=85, L1=50, L2=110, Z0=115)", 85.0, 60.0, 50.0, 110.0, 115.0),
        ("C3 (rb=85, L1=55, L2=115, Z0=115)", 85.0, 60.0, 55.0, 115.0, 115.0),
        ("C4 (rb=85, L1=55, L2=120, Z0=120)", 85.0, 60.0, 55.0, 120.0, 120.0),
        ("C5 (rb=80, L1=55, L2=120, Z0=120)", 80.0, 60.0, 55.0, 120.0, 120.0),
    ]

    print("=== 3-RRS 候选几何参数工作空间扫描 (Roll/Pitch=+-15 deg, dZ=+-15 mm, 共 1183 个位姿点) ===")
    results = []
    for name, r_b, r_p, l1, l2, z0 in candidates:
        ev = evaluate_candidate(r_b, r_p, l1, l2, z0)
        results.append((name, ev))
        home_ang = ev["home"]["angles_deg"][0] if ev["home"]["valid"] else float("nan")
        home_elb = ev["home"]["elbow_angles_deg"][0] if ev["home"]["valid"] else float("nan")
        print(
            "{:<34s} | Pass={:6.2f}% ({:4d}/{}) | HomeTh={:5.1f} (Elb={:5.1f}) | "
            "Th=[{:5.1f}, {:5.1f}] | Elb=[{:5.1f}, {:5.1f}] | RodMis={:4.1f} deg".format(
                name,
                ev["pass_rate"],
                ev["passed"],
                ev["total"],
                home_ang,
                home_elb,
                ev["min_theta"],
                ev["max_theta"],
                ev["min_elbow"],
                ev["max_elbow"],
                ev["max_rod_misalign"],
            )
        )

    # 选用 C4 (rb=85, rp=60, L1=55, L2=120, Z0=120) 做全量验证与出图
    best_name, best_ev = results[3]
    assert best_ev["pass_rate"] == 100.0, "Selected candidate must pass 100% workspace!"
    assert best_ev["max_residual"] < 1e-10, "Planar constraint residual too large!"

    print("\n=== 冻结推荐方案详细指标: {} ===".format(best_name))
    print("工作空间通过率: {:.2f}% ({}/{})".format(best_ev["pass_rate"], best_ev["passed"], best_ev["total"]))
    print("中立位舵机角 (deg):", [round(x, 2) for x in best_ev["home"]["angles_deg"]])
    print("中立位肘部传动角 (deg):", [round(x, 2) for x in best_ev["home"]["elbow_angles_deg"]])
    print("舵机全空间角范围 (deg): [{:.2f}, {:.2f}]".format(best_ev["min_theta"], best_ev["max_theta"]))
    print("肘部传动角全空间范围 (deg): [{:.2f}, {:.2f}]".format(best_ev["min_elbow"], best_ev["max_elbow"]))
    print("切向鱼眼轴承最大偏摆角 (deg): {:.2f}".format(best_ev["max_rod_misalign"]))
    print("最大平面约束残差 (mm): {:.3e}".format(best_ev["max_residual"]))
    print("最大伴随 XY 偏移 (mm): {:.2f}".format(best_ev["max_xy_shift"]))
    print("最大伴随偏航角 (deg): {:.2f}".format(best_ev["max_yaw"]))

    # 额外复核物理极限 +/-20 deg (dZ = +-10 mm)
    ev20 = evaluate_candidate(85.0, 60.0, 55.0, 120.0, 120.0, roll_lim=20.0, pitch_lim=20.0, z_delta=10.0)
    print(
        "极限姿态复核 (Roll/Pitch=+-20 deg, dZ=+-10 mm): Pass={:.2f}% | Th=[{:.1f}, {:.1f}] | Elb=[{:.1f}, {:.1f}] | RodMis={:.1f} deg".format(
            ev20["pass_rate"],
            ev20["min_theta"],
            ev20["max_theta"],
            ev20["min_elbow"],
            ev20["max_elbow"],
            ev20["max_rod_misalign"],
        )
    )

    # 单元测试：超限拦截检查
    kin = best_ev["kin"]
    assert not kin.inverse_kinematics(18.0, 0.0, 120.0, check_limits=True)["valid"]
    assert not kin.inverse_kinematics(0.0, -18.0, 120.0, check_limits=True)["valid"]
    assert not kin.inverse_kinematics(0.0, 0.0, 140.0, check_limits=True)["valid"]
    print("安全软限位拦截断言: PASS")

    # 生成 3D 位姿对比图
    fig = plt.figure(figsize=(12.5, 4.3), dpi=130)
    ax1 = fig.add_subplot(131, projection="3d")
    plot_pose(ax1, kin, 0.0, 0.0, 120.0, "Home (0, 0, Z=120mm)")
    ax2 = fig.add_subplot(132, projection="3d")
    plot_pose(ax2, kin, 15.0, 0.0, 120.0, "Roll +15 deg (Z=120mm)")
    ax3 = fig.add_subplot(133, projection="3d")
    plot_pose(ax3, kin, 15.0, -15.0, 135.0, "Corner (+15, -15, Z=135mm)")
    plt.tight_layout()
    out_img = os.path.join(os.path.dirname(os.path.abspath(__file__)), "workspace_report.png")
    plt.savefig(out_img)
    print("Saved visualization:", out_img)


if __name__ == "__main__":
    main()
