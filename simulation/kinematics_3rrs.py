# -*- coding: utf-8 -*-
"""
3-RRS 并联调姿机器人精确运动学逆解模块（2R1T：Roll, Pitch, Z）。

坐标系与支链编号遵循 docs/01_构型选型与总体架构.md：
- 静平台基坐标系 {B}：原点在底座三驱动轴平面圆心，+X 指向 1 号支链，+Z 竖直向上，右手定则。
- 支链方位角（俯视逆时针 120 度均布）：phi = [0, 120, 240] deg。
- 姿态角约定：Roll (alpha, 绕 X 轴), Pitch (beta, 绕 Y 轴)，伴随偏航角 psi 与伴随平移 (x_c, y_c)
  由 3-RRS 严格平面约束 v_i^T * P_i = 0 闭式求得。
- 舵机转角 theta_i：从水平径向向外 (+u_i) 逆时针抬起向 +Z 为正（单位：度）。
"""

import math
from typing import Dict, List, Optional, Tuple
import numpy as np


class Robot3RRSParams:
    """3-RRS 机构几何与安全限位参数容器。"""

    def __init__(
        self,
        r_b: float = 85.0,
        r_p: float = 60.0,
        l1: float = 55.0,
        l2: float = 120.0,
        z0: float = 120.0,
        d_p: float = 150.0,
        roll_limit_deg: float = 15.0,
        pitch_limit_deg: float = 15.0,
        z_delta_limit_mm: float = 15.0,
        servo_min_deg: float = -30.0,
        servo_max_deg: float = 80.0,
        min_transmission_deg: float = 35.0,
        max_transmission_deg: float = 145.0,
    ):
        self.r_b = float(r_b)
        self.r_p = float(r_p)
        self.l1 = float(l1)
        self.l2 = float(l2)
        self.z0 = float(z0)
        self.d_p = float(d_p)
        self.roll_limit_deg = float(roll_limit_deg)
        self.pitch_limit_deg = float(pitch_limit_deg)
        self.z_delta_limit_mm = float(z_delta_limit_mm)
        self.servo_min_deg = float(servo_min_deg)
        self.servo_max_deg = float(servo_max_deg)
        self.min_transmission_deg = float(min_transmission_deg)
        self.max_transmission_deg = float(max_transmission_deg)

    @property
    def z_min(self) -> float:
        return self.z0 - self.z_delta_limit_mm

    @property
    def z_max(self) -> float:
        return self.z0 + self.z_delta_limit_mm


class Kinematics3RRS:
    """3-RRS 并联调姿机构精确闭式逆解器。"""

    PHI_DEG = (0.0, 120.0, 240.0)

    def __init__(self, params: Optional[Robot3RRSParams] = None):
        self.params = params if params is not None else Robot3RRSParams()
        self.phi_rad = np.deg2rad(self.PHI_DEG)
        # 单位径向向量 u_i 与支链垂直平面法向量 v_i
        self.u = np.array(
            [[math.cos(p), math.sin(p), 0.0] for p in self.phi_rad], dtype=float
        )
        self.v = np.array(
            [[-math.sin(p), math.cos(p), 0.0] for p in self.phi_rad], dtype=float
        )
        # 静平台驱动转轴中心 B_i（基坐标系 {B}）
        self.B = self.params.r_b * self.u
        # 动平台球副中心 p_i（动平台局部坐标系 {P}）
        self.p_local = self.params.r_p * self.u

    @staticmethod
    def rotation_matrix_zyx(roll_rad: float, pitch_rad: float, yaw_rad: float) -> np.ndarray:
        """返回 R = Rz(yaw) @ Ry(pitch) @ Rx(roll)。"""
        ca, sa = math.cos(roll_rad), math.sin(roll_rad)
        cb, sb = math.cos(pitch_rad), math.sin(pitch_rad)
        cg, sg = math.cos(yaw_rad), math.sin(yaw_rad)
        return np.array(
            [
                [cg * cb, cg * sb * sa - sg * ca, cg * sb * ca + sg * sa],
                [sg * cb, sg * sb * sa + cg * ca, sg * sb * ca - cg * sa],
                [-sb, cb * sa, cb * ca],
            ],
            dtype=float,
        )

    def solve_parasitic_pose(
        self, roll_deg: float, pitch_deg: float, z_mm: float
    ) -> Tuple[np.ndarray, np.ndarray, float]:
        """
        根据 3-RRS 精确平面约束求解伴随偏航角 psi 与动平台中心 O_p = [x_c, y_c, z_mm]。

        返回：(O_p, R, yaw_deg)
        """
        alpha = math.radians(roll_deg)
        beta = math.radians(pitch_deg)
        # 严格约束 R[0, 1] == R[1, 0] -> tan(psi) = sin(alpha)*sin(beta)/(cos(alpha)+cos(beta))
        yaw_rad = math.atan2(
            math.sin(alpha) * math.sin(beta),
            math.cos(alpha) + math.cos(beta),
        )
        R = self.rotation_matrix_zyx(alpha, beta, yaw_rad)
        x_c = 0.5 * self.params.r_p * (R[0, 0] - R[1, 1])
        y_c = -self.params.r_p * R[1, 0]
        O_p = np.array([x_c, y_c, float(z_mm)], dtype=float)
        return O_p, R, math.degrees(yaw_rad)

    def inverse_kinematics(
        self,
        roll_deg: float,
        pitch_deg: float,
        z_mm: float,
        check_limits: bool = True,
    ) -> Dict[str, object]:
        """
        计算指定位姿 (roll_deg, pitch_deg, z_mm) 的精确逆解（肘部向外构型）。

        返回字典包含：
        - valid (bool): 是否几何有解且满足安全限位（若 check_limits=True）
        - reason (str): 不可行时的具体原因
        - angles_deg (list[float]): 3 个主动摇臂角度 [theta1, theta2, theta3]（度）
        - elbow_angles_deg (list[float]): 3 个肘部内夹角（传动角，度）
        - ball_tilt_deg (list[float]): 3 个动平台球副相对于动平台负法向的摆角（度）
        - plane_residuals_mm (list[float]): 3 条支链平面约束残差（应接近 0）
        - O_p, R, yaw_deg, A (肘部坐标), P (动平台球副坐标)
        """
        p = self.params
        if check_limits:
            if abs(roll_deg) > p.roll_limit_deg + 1e-9:
                return {"valid": False, "reason": "ROLL_OUT_OF_LIMIT"}
            if abs(pitch_deg) > p.pitch_limit_deg + 1e-9:
                return {"valid": False, "reason": "PITCH_OUT_OF_LIMIT"}
            if z_mm < p.z_min - 1e-9 or z_mm > p.z_max + 1e-9:
                return {"valid": False, "reason": "Z_OUT_OF_LIMIT"}

        O_p, R, yaw_deg = self.solve_parasitic_pose(roll_deg, pitch_deg, z_mm)
        # 动平台法向量（世界坐标系，向下用于计算球铰摆角）
        plat_down = -R[:, 2]

        angles_deg: List[float] = []
        elbow_angles_deg: List[float] = []
        ball_tilt_deg: List[float] = []
        rod_end_misalign_deg: List[float] = []
        plane_residuals_mm: List[float] = []
        A_pts = np.zeros((3, 3), dtype=float)
        P_pts = np.zeros((3, 3), dtype=float)

        for i in range(3):
            P_i = O_p + R.dot(self.p_local[i])
            P_pts[i] = P_i
            residual = abs(float(np.dot(self.v[i], P_i)))
            plane_residuals_mm.append(residual)

            r_p_i = float(np.dot(self.u[i], P_i))
            dr = r_p_i - p.r_b
            dz = float(P_i[2])
            d = math.hypot(dr, dz)

            if d < abs(p.l2 - p.l1) + 1e-6 or d > (p.l1 + p.l2) - 1e-6:
                return {"valid": False, "reason": "LEG_{}_UNREACHABLE".format(i + 1)}

            cos_delta = (d * d + p.l1 * p.l1 - p.l2 * p.l2) / (2.0 * p.l1 * d)
            if cos_delta < -1.0 or cos_delta > 1.0:
                return {"valid": False, "reason": "LEG_{}_COS_DOMAIN".format(i + 1)}

            gamma = math.atan2(dz, dr)
            delta = math.acos(max(-1.0, min(1.0, cos_delta)))
            # 肘部向外分支：theta = gamma - delta
            theta = gamma - delta
            theta_deg = math.degrees(theta)

            # 肘部内夹角（两连杆夹角，90 度传力最优，0/180 度奇异）
            cos_elbow = (p.l1 * p.l1 + p.l2 * p.l2 - d * d) / (2.0 * p.l1 * p.l2)
            elbow_deg = math.degrees(math.acos(max(-1.0, min(1.0, cos_elbow))))

            A_i = self.B[i] + p.l1 * math.cos(theta) * self.u[i] + np.array([0.0, 0.0, p.l1 * math.sin(theta)])
            A_pts[i] = A_i

            # 上连杆从动平台球副 P_i 指向肘部 A_i 的单位向量
            link_vec = A_i - P_i
            link_unit = link_vec / float(np.linalg.norm(link_vec))
            # 1) 相对动平台向下法向的夹角（竖直球碗摆角）
            cos_ball = float(np.dot(link_unit, plat_down))
            ball_deg = math.degrees(math.acos(max(-1.0, min(1.0, cos_ball))))
            # 2) 相对动平台切向销轴 (R @ v_i) 的法向偏摆角（切向安装鱼眼杆端轴承的实际偏摆角）
            pin_axis = R.dot(self.v[i])
            sin_misalign = abs(float(np.dot(link_unit, pin_axis)))
            misalign_deg = math.degrees(math.asin(max(0.0, min(1.0, sin_misalign))))

            if check_limits:
                if theta_deg < p.servo_min_deg or theta_deg > p.servo_max_deg:
                    return {
                        "valid": False,
                        "reason": "LEG_{}_SERVO_LIMIT ({:.2f} deg)".format(i + 1, theta_deg),
                    }
                if elbow_deg < p.min_transmission_deg or elbow_deg > p.max_transmission_deg:
                    return {
                        "valid": False,
                        "reason": "LEG_{}_TRANSMISSION_LIMIT ({:.2f} deg)".format(i + 1, elbow_deg),
                    }

            angles_deg.append(theta_deg)
            elbow_angles_deg.append(elbow_deg)
            ball_tilt_deg.append(ball_deg)
            rod_end_misalign_deg.append(misalign_deg)

        return {
            "valid": True,
            "reason": "OK",
            "angles_deg": angles_deg,
            "elbow_angles_deg": elbow_angles_deg,
            "ball_tilt_deg": ball_tilt_deg,
            "rod_end_misalign_deg": rod_end_misalign_deg,
            "plane_residuals_mm": plane_residuals_mm,
            "O_p": O_p,
            "R": R,
            "yaw_deg": yaw_deg,
            "A": A_pts,
            "P": P_pts,
        }
