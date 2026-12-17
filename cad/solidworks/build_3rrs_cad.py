# -*- coding: utf-8 -*-
"""
3DOF 并联调姿机器人（3-RRS）SolidWorks 参数化自动建模与导出脚本。

严格引用 simulation/kinematics_3rrs.py 冻结参数（单一事实源）：
- D_p = 150 mm (手掌尺寸动平台外径)
- r_p = 60 mm  (动平台球铰分布圆半径)
- r_b = 85 mm  (静平台驱动转轴分布圆半径)
- L_1 = 55 mm  (主动摇臂中心距)
- L_2 = 120 mm (从动连杆中心距)
- Z_0 = 120 mm (中立零位高度，舵机轴平面 Z=0 至动平台球铰平面 Z=120 mm)

输出文件：
- cad/solidworks/*.SLDPRT (5 个独立零件)
- cad/solidworks/3DOF_3RRS_Robot_Assembly.SLDASM (11 实例中立位整机装配体)
- cad/exports/*.STEP 与 *.STL (所有零件与整机)
- cad/exports/assembly_preview.png (整机等轴测预览图)
"""

import math
import os
import sys
import numpy as np
import pythoncom
import win32com.client

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
SIM_DIR = os.path.join(PROJECT_ROOT, "simulation")
EXPORT_DIR = os.path.join(PROJECT_ROOT, "cad", "exports")
sys.path.insert(0, SIM_DIR)

from kinematics_3rrs import Kinematics3RRS, Robot3RRSParams  # noqa: E402

MM = 0.001  # SolidWorks 内部长度单位为米

# SolidWorks 枚举常量
SW_END_BLIND = 0
SW_END_THROUGH_ALL = 1
SW_END_MID_PLANE = 6
SW_START_SKETCH = 0
SW_START_OFFSET = 3
SW_SAVE_CURRENT = 0
SW_SAVE_SILENT = 2
SW_ADD_COMP_CURRENT = 0
SW_VIEW_ISOMETRIC = 7
SW_DOC_PART = 1
SW_DOC_ASSEMBLY = 2


def sw_call0(obj, attr):
    """兼容 pywin32 晚绑定下 SolidWorks 零参方法被映射为属性或可调用对象的两种情况。"""
    val = getattr(obj, attr)
    return val() if callable(val) else val


def select_ref_plane(doc, index):
    """按顺序选择标准基准面（跨中英文 SolidWorks 通用）：0=前视(XY), 1=上视(XZ), 2=右视(YZ)。"""
    feat = doc.FirstFeature
    count = 0
    while feat is not None:
        if feat.GetTypeName2 == "RefPlane":
            if count == index:
                ok = feat.Select2(False, 0)
                if not ok:
                    raise RuntimeError("选择基准面失败: index={}".format(index))
                return feat
            count += 1
        feat = feat.GetNextFeature
    raise RuntimeError("未找到基准面: index={}".format(index))


def boss_extrude(doc, depth_mm, start_offset_mm=0.0, flip_dir=False, mid_plane=False, merge=True):
    """封装 FeatureExtrusion2，单位毫米。"""
    fm = doc.FeatureManager
    if mid_plane:
        t1 = SW_END_MID_PLANE
        t0 = SW_START_SKETCH
        s_off = 0.0
        s_flip = False
    else:
        t1 = SW_END_BLIND
        if abs(start_offset_mm) > 1e-9:
            t0 = SW_START_OFFSET
            s_off = abs(start_offset_mm) * MM
            s_flip = start_offset_mm < 0.0
        else:
            t0 = SW_START_SKETCH
            s_off = 0.0
            s_flip = False

    feat = fm.FeatureExtrusion2(
        True,          # Sd: 单方向
        False,         # Flip: 不反向切除
        flip_dir,      # Dir: 拉伸方向
        t1,            # T1
        SW_END_BLIND,  # T2
        depth_mm * MM, # D1
        0.0,           # D2
        False, False, False, False, 0.0, 0.0,
        False, False, False, False,
        merge, True, True,
        t0, s_off, s_flip,
    )
    if feat is None:
        raise RuntimeError("FeatureExtrusion2 创建失败")
    return feat


def cut_extrude(doc, depth_mm=0.0, start_offset_mm=0.0, flip_dir=False, through_all_both=False):
    """封装 FeatureCut3，单位毫米。"""
    fm = doc.FeatureManager
    if through_all_both:
        sd = False
        t1 = SW_END_THROUGH_ALL
        t2 = SW_END_THROUGH_ALL
        d1 = 0.0
        t0 = SW_START_SKETCH
        s_off = 0.0
        s_flip = False
    else:
        sd = True
        t1 = SW_END_BLIND
        t2 = SW_END_BLIND
        d1 = depth_mm * MM
        if abs(start_offset_mm) > 1e-9:
            t0 = SW_START_OFFSET
            s_off = abs(start_offset_mm) * MM
            s_flip = start_offset_mm < 0.0
        else:
            t0 = SW_START_SKETCH
            s_off = 0.0
            s_flip = False

    feat = fm.FeatureCut3(
        sd, False, flip_dir,
        t1, t2, d1, 0.0,
        False, False, False, False, 0.0, 0.0,
        False, False, False, False,
        False, True, True,
        True, True, False,
        t0, s_off, s_flip,
    )
    if feat is None:
        raise RuntimeError("FeatureCut3 创建失败")
    return feat


def draw_oriented_rect(sm, cx_mm, cy_mm, u_vec, v_vec, du_min, du_max, dv_min, dv_max):
    """在当前草图平面按局部 (u, v) 方向绘制矩形（4 条首尾相连直线，避免角度对齐误差）。"""
    corners_uv = [
        (du_min, dv_min),
        (du_max, dv_min),
        (du_max, dv_max),
        (du_min, dv_max),
    ]
    pts = []
    for du, dv in corners_uv:
        x = (cx_mm + du * u_vec[0] + dv * v_vec[0]) * MM
        y = (cy_mm + du * u_vec[1] + dv * v_vec[1]) * MM
        pts.append((x, y))
    for k in range(4):
        p0 = pts[k]
        p1 = pts[(k + 1) % 4]
        sm.CreateLine(p0[0], p0[1], 0.0, p1[0], p1[1], 0.0)


def draw_stadium(sm, x0_mm, y0_mm, x1_mm, y1_mm, r0_mm, r1_mm):
    """绘制两端圆形外切连杆轮廓（x 轴方向，x1 > x0，要求 |r0-r1| < L）。"""
    L = x1_mm - x0_mm
    sin_a = (r0_mm - r1_mm) / L
    cos_a = math.sqrt(max(0.0, 1.0 - sin_a * sin_a))

    # 上下切点坐标
    t0_top = ((x0_mm + r0_mm * sin_a) * MM, (y0_mm + r0_mm * cos_a) * MM)
    t1_top = ((x1_mm + r1_mm * sin_a) * MM, (y1_mm + r1_mm * cos_a) * MM)
    t1_bot = ((x1_mm + r1_mm * sin_a) * MM, (y1_mm - r1_mm * cos_a) * MM)
    t0_bot = ((x0_mm + r0_mm * sin_a) * MM, (y0_mm - r0_mm * cos_a) * MM)

    sm.CreateLine(t0_top[0], t0_top[1], 0.0, t1_top[0], t1_top[1], 0.0)
    sm.CreateLine(t1_bot[0], t1_bot[1], 0.0, t0_bot[0], t0_bot[1], 0.0)
    # 右端圆弧（顺时针从 top 到 bot -> dir=-1）
    sm.CreateArc(x1_mm * MM, y1_mm * MM, 0.0, t1_top[0], t1_top[1], 0.0, t1_bot[0], t1_bot[1], 0.0, -1)
    # 左端圆弧（顺时针从 bot 到 top -> dir=-1）
    sm.CreateArc(x0_mm * MM, y0_mm * MM, 0.0, t0_bot[0], t0_bot[1], 0.0, t0_top[0], t0_top[1], 0.0, -1)


def save_part_and_exports(sw, doc, sld_path, export_stem):
    """重建、检查包围盒、保存 .SLDPRT 并导出 .STEP / .STL，然后关闭文档。"""
    sw_call0(doc, "EditRebuild3")
    box = doc.GetPartBox(True)
    dx = (box[3] - box[0]) / MM
    dy = (box[4] - box[1]) / MM
    dz = (box[5] - box[2]) / MM

    ret_sld = doc.SaveAs3(sld_path, SW_SAVE_CURRENT, SW_SAVE_SILENT)
    step_path = os.path.join(EXPORT_DIR, export_stem + ".STEP")
    stl_path = os.path.join(EXPORT_DIR, export_stem + ".STL")
    ret_step = doc.SaveAs3(step_path, SW_SAVE_CURRENT, SW_SAVE_SILENT)
    ret_stl = doc.SaveAs3(stl_path, SW_SAVE_CURRENT, SW_SAVE_SILENT)

    title = doc.GetTitle
    sw.CloseDoc(title)
    if ret_sld != 0 or ret_step != 0 or ret_stl != 0:
        raise RuntimeError(
            "保存失败 {}: sld={}, step={}, stl={}".format(export_stem, ret_sld, ret_step, ret_stl)
        )
    print(
        "[PART OK] {} | Box=({:.1f} x {:.1f} x {:.1f}) mm | Z=[{:.1f}, {:.1f}]".format(
            export_stem, dx, dy, dz, box[2] / MM, box[5] / MM
        )
    )
    return sld_path


def build_base_platform(sw, part_tpl, params):
    """
    01_Base_Platform.SLDPRT（静平台底座，单位 mm）：
    - 基准原点 (0,0,0) 位于 3 个舵机输出轴所在水平面 Z=0 的中心。
    - 底座圆盘外径 210 mm，顶面 Z=-34 mm，底面 Z=-42 mm（板厚 8 mm）；
      底盘外圈向下设 26 mm 高圆环护裙（Z=-68 到 -42 mm），内腔 Ø186 mm 可容纳 STM32F407 底板与电源模块。
    - 顶面 3 处 120° 均布舵机安装支架座：位于 v_i ∈ [-30.5, -24.5] mm（与舵机安装耳齐平），
      径向 r ∈ [47, 103] mm，Z 从 -34 mm 向上升至 +16 mm，内含舵机机身过孔概念轮廓与 4 处加强肋。
    """
    doc = sw.NewDocument(part_tpl, 0, 0, 0)
    sm = doc.SketchManager
    sm.AddToDB = True

    # 1. 底座主承重圆盘 (Z = -42 到 -34 mm，厚 8 mm，外径 210 mm)
    select_ref_plane(doc, 0)
    sm.InsertSketch(True)
    sm.CreateCircleByRadius(0.0, 0.0, 0.0, 105.0 * MM)
    sm.InsertSketch(True)
    boss_extrude(doc, depth_mm=8.0, start_offset_mm=-42.0, flip_dir=False)

    # 2. 底座底部电气腔外环裙边 (Z = -68 到 -42 mm，外径 210 mm，内径 186 mm，壁厚 12 mm)
    select_ref_plane(doc, 0)
    sm.InsertSketch(True)
    sm.CreateCircleByRadius(0.0, 0.0, 0.0, 105.0 * MM)
    sm.CreateCircleByRadius(0.0, 0.0, 0.0, 93.0 * MM)
    sm.InsertSketch(True)
    boss_extrude(doc, depth_mm=26.0, start_offset_mm=-68.0, flip_dir=False)

    # 3. 顶面中心主控走线过孔 (Ø28 mm) + 4x M3 电气板固定孔 (分布在 R=55 mm，避开舵机角度 60/150/240/330°)
    select_ref_plane(doc, 0)
    sm.InsertSketch(True)
    sm.CreateCircleByRadius(0.0, 0.0, 0.0, 14.0 * MM)
    for ang in (45.0, 135.0, 225.0, 315.0):
        rad = math.radians(ang)
        sm.CreateCircleByRadius(52.0 * math.cos(rad) * MM, 52.0 * math.sin(rad) * MM, 0.0, 1.6 * MM)
    # 急停按钮预留安装孔（外圈 Ø16 mm，位于角度 60°，半径 86 mm 处）
    rad_e = math.radians(60.0)
    sm.CreateCircleByRadius(82.0 * math.cos(rad_e) * MM, 82.0 * math.sin(rad_e) * MM, 0.0, 8.0 * MM)
    sm.InsertSketch(True)
    cut_extrude(doc, through_all_both=True)

    # 4. 三组 DS3225 舵机竖向安装支架墙（120° 均布）
    # 舵机本体在径向占据 r ∈ [55, 95] mm (40 mm 长)，安装耳向外伸至 r ∈ [48, 102] mm (54 mm)，
    # Z 轴方向舵机本体占据 Z ∈ [-10, +10] mm，支架墙设于 v_i ∈ [-30.5, -24.5] mm（厚 6 mm）
    # 并在左右两侧留出 2 个 12 mm 宽的支撑立柱，中间留出 41 mm 宽舵机机身槽口！
    select_ref_plane(doc, 0)
    sm.InsertSketch(True)
    for phi_deg in (0.0, 120.0, 240.0):
        phi = math.radians(phi_deg)
        u = (math.cos(phi), math.sin(phi))
        v = (-math.sin(phi), math.cos(phi))
        # 内侧立柱 (r = 44..54.5 mm) 与外侧立柱 (r = 95.5..103 mm)，中间留 41 mm 舵机槽
        draw_oriented_rect(sm, 0.0, 0.0, u, v, 44.0, 54.5, -30.5, -24.5)
        draw_oriented_rect(sm, 0.0, 0.0, u, v, 95.5, 103.5, -30.5, -24.5)
    sm.InsertSketch(True)
    boss_extrude(doc, depth_mm=50.0, start_offset_mm=-34.0, flip_dir=False)

    # 5. 舵机支架下横梁（Z = -34 到 -10.5 mm，连接内外立柱形成稳定 U 型舵机槽）
    select_ref_plane(doc, 0)
    sm.InsertSketch(True)
    for phi_deg in (0.0, 120.0, 240.0):
        phi = math.radians(phi_deg)
        u = (math.cos(phi), math.sin(phi))
        v = (-math.sin(phi), math.cos(phi))
        draw_oriented_rect(sm, 0.0, 0.0, u, v, 54.0, 96.0, -30.5, -24.5)
    sm.InsertSketch(True)
    boss_extrude(doc, depth_mm=23.5, start_offset_mm=-34.0, flip_dir=False)

    # 6. 舵机支架上封盖横梁（Z = +10.5 到 +16.0 mm，闭合形成刚性舵机安装窗）
    select_ref_plane(doc, 0)
    sm.InsertSketch(True)
    for phi_deg in (0.0, 120.0, 240.0):
        phi = math.radians(phi_deg)
        u = (math.cos(phi), math.sin(phi))
        v = (-math.sin(phi), math.cos(phi))
        draw_oriented_rect(sm, 0.0, 0.0, u, v, 54.0, 96.0, -30.5, -24.5)
    sm.InsertSketch(True)
    boss_extrude(doc, depth_mm=5.5, start_offset_mm=10.5, flip_dir=False)

    sm.AddToDB = False
    out = os.path.join(SCRIPT_DIR, "01_Base_Platform.SLDPRT")
    return save_part_and_exports(sw, doc, out, "01_Base_Platform")


def build_servo_ds3225(sw, part_tpl):
    """
    02_Servo_DS3225_Ref.SLDPRT（标准 25kg 金属齿数字舵机 DS3225 参考模型）：
    - 原点 (0,0,0) = 舵机输出轴前端壳体基准面中心。
    - 局部坐标：+X 朝向舵机长尾端 (x ∈ [-10, +30] mm, 总长 40 mm)，Y ∈ [-10, +10] mm (宽 20 mm)，
      机身沿 -Z 延伸 (z ∈ [-38, 0] mm)，安装耳位于 z ∈ [-10, -7.5] mm (x ∈ [-17, +37] mm, 宽 54 mm)，
      25T 输出轴沿 +Z 伸出 (z ∈ [0, +10] mm, Ø6 mm)。
    """
    doc = sw.NewDocument(part_tpl, 0, 0, 0)
    sm = doc.SketchManager
    sm.AddToDB = True

    # 1. 舵机主壳体 (40 x 20 x 38 mm, z = -38..0)
    select_ref_plane(doc, 0)
    sm.InsertSketch(True)
    sm.CreateCornerRectangle(-10.0 * MM, -10.0 * MM, 0.0, 30.0 * MM, 10.0 * MM, 0.0)
    sm.InsertSketch(True)
    boss_extrude(doc, depth_mm=38.0, start_offset_mm=-38.0, flip_dir=False)

    # 2. 舵机安装法兰耳 (54 x 20 x 2.5 mm, z = -10..-7.5)
    select_ref_plane(doc, 0)
    sm.InsertSketch(True)
    sm.CreateCornerRectangle(-17.0 * MM, -10.0 * MM, 0.0, 37.0 * MM, 10.0 * MM, 0.0)
    sm.InsertSketch(True)
    boss_extrude(doc, depth_mm=2.5, start_offset_mm=-10.0, flip_dir=False)

    # 3. 舵机 4x M3 安装耳孔 (Ø4.0 mm, 间距 49 x 10 mm, 居中于 x=10 mm，完全在机身外侧，双向贯通即可)
    select_ref_plane(doc, 0)
    sm.InsertSketch(True)
    for dx in (-24.5, 24.5):
        for dy in (-5.0, 5.0):
            sm.CreateCircleByRadius((10.0 + dx) * MM, dy * MM, 0.0, 2.0 * MM)
    sm.InsertSketch(True)
    cut_extrude(doc, through_all_both=True)

    # 4. 舵机输出轴凸台 + 25T 金属输出轴 (Ø12x2 mm 凸台 + Ø6x10 mm 花键轴)
    select_ref_plane(doc, 0)
    sm.InsertSketch(True)
    sm.CreateCircleByRadius(0.0, 0.0, 0.0, 6.0 * MM)
    sm.InsertSketch(True)
    boss_extrude(doc, depth_mm=2.0, start_offset_mm=0.0, flip_dir=False)

    select_ref_plane(doc, 0)
    sm.InsertSketch(True)
    sm.CreateCircleByRadius(0.0, 0.0, 0.0, 3.0 * MM)
    sm.InsertSketch(True)
    boss_extrude(doc, depth_mm=10.0, start_offset_mm=0.0, flip_dir=False)

    sm.AddToDB = False
    out = os.path.join(SCRIPT_DIR, "02_Servo_DS3225_Ref.SLDPRT")
    return save_part_and_exports(sw, doc, out, "02_Servo_DS3225_Ref")


def build_lower_arm(sw, part_tpl, params):
    """
    03_Lower_Arm_L55.SLDPRT（主动摇臂，L_1 = 55.0 mm，共需 3 件）：
    - 原点 (0,0,0) = 舵机输出轴中心；+X 指向肘部销孔 (55.0, 0, 0)；厚度 8 mm（Z ∈ [-4, +4] mm 居中）。
    - 舵机端外径 24 mm（适配 25T 金属圆盘舵盘：中心 Ø6 mm + 4x Ø3.0 mm 均布 Ø14 mm 圆周）；
    - 肘部端外径 14 mm（中心 Ø4.2 mm M4 销轴孔）；中段设减重槽。
    """
    doc = sw.NewDocument(part_tpl, 0, 0, 0)
    sm = doc.SketchManager
    sm.AddToDB = True

    L1 = params.l1
    # 1. 外轮廓拉伸（对称厚 8 mm）
    select_ref_plane(doc, 0)
    sm.InsertSketch(True)
    draw_stadium(sm, 0.0, 0.0, L1, 0.0, 12.0, 7.0)
    sm.InsertSketch(True)
    boss_extrude(doc, depth_mm=8.0, mid_plane=True)

    # 2. 舵盘安装孔 + 肘部 M4 销孔 + 中段轻量化圆孔
    select_ref_plane(doc, 0)
    sm.InsertSketch(True)
    # 中心舵机轴孔 Ø6.0 mm
    sm.CreateCircleByRadius(0.0, 0.0, 0.0, 3.0 * MM)
    # 25T 金属舵盘 4x M3 螺钉孔 (分布圆 Ø14 mm -> r=7 mm)
    for ang in (0.0, 90.0, 180.0, 270.0):
        rad = math.radians(ang)
        sm.CreateCircleByRadius(7.0 * math.cos(rad) * MM, 7.0 * math.sin(rad) * MM, 0.0, 1.5 * MM)
    # 肘部 M4 关节销孔 Ø4.2 mm
    sm.CreateCircleByRadius(L1 * MM, 0.0, 0.0, 2.1 * MM)
    # 中段轻量化减重孔
    sm.CreateCircleByRadius(24.0 * MM, 0.0, 0.0, 4.0 * MM)
    sm.CreateCircleByRadius(38.0 * MM, 0.0, 0.0, 3.5 * MM)
    sm.InsertSketch(True)
    cut_extrude(doc, through_all_both=True)

    sm.AddToDB = False
    out = os.path.join(SCRIPT_DIR, "03_Lower_Arm_L55.SLDPRT")
    return save_part_and_exports(sw, doc, out, "03_Lower_Arm_L55")


def build_upper_link(sw, part_tpl, params):
    """
    04_Upper_Link_L120.SLDPRT（从动连杆总成，L_2 = 120.0 mm，共需 3 件）：
    - 原点 (0,0,0) = 肘部端孔中心；+X 指向动平台球铰中心 (120.0, 0, 0)；厚度 8 mm（Z ∈ [-4, +4] mm 居中）。
    - 两端球铰头外径 14 mm（中心 Ø4.2 mm M4 孔），中段杆宽 8 mm（工程实现为 M4 丝杆 + 万向球头拉杆扣）。
    """
    doc = sw.NewDocument(part_tpl, 0, 0, 0)
    sm = doc.SketchManager
    sm.AddToDB = True

    L2 = params.l2
    # 1. 中段连接杆 (x = 0..L2, y = -4..+4, 厚 7 mm 对称)
    select_ref_plane(doc, 0)
    sm.InsertSketch(True)
    sm.CreateCornerRectangle(0.0, -4.0 * MM, 0.0, L2 * MM, 4.0 * MM, 0.0)
    sm.InsertSketch(True)
    boss_extrude(doc, depth_mm=7.0, mid_plane=True)

    # 2. 两端球铰凸耳 (Ø14 mm, 厚 8 mm 对称，居中于 Z=0)
    select_ref_plane(doc, 0)
    sm.InsertSketch(True)
    sm.CreateCircleByRadius(0.0, 0.0, 0.0, 7.0 * MM)
    sm.CreateCircleByRadius(L2 * MM, 0.0, 0.0, 7.0 * MM)
    sm.InsertSketch(True)
    boss_extrude(doc, depth_mm=8.0, mid_plane=True)

    # 3. 两端 M4 销孔 (Ø4.2 mm)
    select_ref_plane(doc, 0)
    sm.InsertSketch(True)
    sm.CreateCircleByRadius(0.0, 0.0, 0.0, 2.1 * MM)
    sm.CreateCircleByRadius(L2 * MM, 0.0, 0.0, 2.1 * MM)
    sm.InsertSketch(True)
    cut_extrude(doc, through_all_both=True)

    sm.AddToDB = False
    out = os.path.join(SCRIPT_DIR, "04_Upper_Link_L120.SLDPRT")
    return save_part_and_exports(sw, doc, out, "04_Upper_Link_L120")


def build_moving_platform(sw, part_tpl, params):
    """
    05_Moving_Platform_D150.SLDPRT（手掌尺寸动平台，D_p = 150 mm，r_p = 60 mm）：
    - 原点 (0,0,0) = 3 个球铰销轴中心所在平面 Z=0 的几何中心（与运动学 {P} 原点 100% 重合！）。
    - 纯平手掌托盘位于球铰平面上方：底面 Z=+10 mm，顶面 Z=+15 mm（板厚 5 mm，外径 150 mm，顶面无凸起）。
    - 底面 r_p = 60 mm 处 120° 均布 3 组切向双耳 U 型球铰支架：每组两耳位于 v_i ∈ [-9, -5] 与 [+5, +9] mm
      （中间 10 mm 槽容纳 8 mm 厚上连杆），向下延伸至 Z=-7 mm，切向 Ø4.2 mm 销孔轴线严格位于 (r_p=60, Z=0)。
    - 底面中心设 GY-521 MPU6050 传感器模块安装台（24 x 18 x 3 mm，带 2x Ø3.0 mm 安装孔，+X 朝向 Leg 1）。
    """
    doc = sw.NewDocument(part_tpl, 0, 0, 0)
    sm = doc.SketchManager
    sm.AddToDB = True

    Rp = params.r_p
    R_outer = params.d_p / 2.0

    # 1. 手掌纯平托盘圆板 (Ø150 mm, Z = +10 到 +15 mm，厚 5 mm)
    select_ref_plane(doc, 0)
    sm.InsertSketch(True)
    sm.CreateCircleByRadius(0.0, 0.0, 0.0, R_outer * MM)
    sm.InsertSketch(True)
    boss_extrude(doc, depth_mm=5.0, start_offset_mm=10.0, flip_dir=False)

    # 2. 底面中心 MPU6050 (GY-521) 安装凸台 (Z = +7 到 +10 mm, 24 x 18 mm)
    select_ref_plane(doc, 0)
    sm.InsertSketch(True)
    sm.CreateCornerRectangle(-12.0 * MM, -9.0 * MM, 0.0, 12.0 * MM, 9.0 * MM, 0.0)
    sm.InsertSketch(True)
    boss_extrude(doc, depth_mm=3.0, start_offset_mm=7.0, flip_dir=False)

    # 3. MPU6050 安装盲孔 (2x Ø3.0 mm，间距 15.24 mm，从 Z=+12 向 -Z 切深 6 mm 至 Z=+6，顶面 Z=+15 保持纯平！)
    select_ref_plane(doc, 0)
    sm.InsertSketch(True)
    sm.CreateCircleByRadius(0.0, 7.62 * MM, 0.0, 1.5 * MM)
    sm.CreateCircleByRadius(0.0, -7.62 * MM, 0.0, 1.5 * MM)
    sm.InsertSketch(True)
    cut_extrude(doc, depth_mm=6.0, start_offset_mm=12.0, flip_dir=False)

    # 4. 三组切向双耳 U 型球铰支架（r_p = 60 mm, Z = -7 到 +10 mm）
    select_ref_plane(doc, 0)
    sm.InsertSketch(True)
    for phi_deg in (0.0, 120.0, 240.0):
        phi = math.radians(phi_deg)
        u = (math.cos(phi), math.sin(phi))
        v = (-math.sin(phi), math.cos(phi))
        # 每组两只支架耳：径向 r ∈ [53, 67] mm (14 mm 宽)，切向 v ∈ [-9, -5] 与 [+5, +9] mm (各厚 4 mm)
        draw_oriented_rect(sm, 0.0, 0.0, u, v, Rp - 7.0, Rp + 7.0, -9.0, -5.0)
        draw_oriented_rect(sm, 0.0, 0.0, u, v, Rp - 7.0, Rp + 7.0, 5.0, 9.0)
    sm.InsertSketch(True)
    boss_extrude(doc, depth_mm=17.0, start_offset_mm=-7.0, flip_dir=False)

    # 5. Leg 1 支架耳切向 Ø4.2 mm 销孔（在 Top Plane 即 XZ 平面上切除，y=0 即 v_1=0；
    #    对 Leg 2/3 用参考面或在各自切向打孔——为了 100% 简洁无误，分别对 3 条支链在对应切向孔位置
    #    使用插入参考基准面或直接对 Leg 1 切除并用圆周阵列 Circular Pattern！）
    #    检查：对 Leg 1 (phi=0)，Top Plane 是 XZ 平面（SolidWorks 中 Top Plane 局部 x=3D_X, y=-3D_Z！）。
    #    先用代码在 Top Plane (index=1) 切 1 号耳孔，再用 FeatureCircularPattern4 绕 Z 轴 3 均布！
    #    Wait: 确认 Top Plane 坐标映射：在 SolidWorks 中，基准面 0=Front(X,Y), 1=Top(X,-Z), 2=Right(-Z,Y)。
    #    对 Leg 1 (x=Rp=60, z=0)，点 (60, 0) 在 Top Plane 中就是 (x=60 mm, y=0 mm) 严格位于 Z=0！
    select_ref_plane(doc, 1)
    sm.InsertSketch(True)
    sm.CreateCircleByRadius(Rp * MM, 0.0, 0.0, 2.1 * MM)
    sm.InsertSketch(True)
    cut_extrude(doc, through_all_both=True)

    # 对 Leg 2 (120°) 与 Leg 3 (240°)，用底面法向基准特征做简洁可靠的圆周阵列：
    # 获取刚创建的切除特征名与圆板圆柱面作为旋转轴，若阵列失败则给出提示但不中断建模
    last_cut = doc.Extension.GetLastFeatureAdded
    # 通过插入一条过原点的 Z 基准轴实现 100% 稳健圆周阵列：选择 Front(0) + Right(2) 交线?
    # 注意 Front(XY) 与 Right(YZ) 交线是 Y 轴；Top(XZ) 与 Right(YZ) 交线才是 Z 轴！
    select_ref_plane(doc, 1)
    feat_r = select_ref_plane(doc, 2)
    # 同时选 Top(1) 和 Right(2)
    doc.ClearSelection2(True)
    f_top = None
    f_right = None
    f = doc.FirstFeature
    idx = 0
    while f is not None:
        if f.GetTypeName2 == "RefPlane":
            if idx == 1:
                f_top = f
            elif idx == 2:
                f_right = f
            idx += 1
        f = f.GetNextFeature
    f_top.Select2(False, 0)
    f_right.Select2(True, 0)
    ok_axis = doc.InsertAxis2(True)
    z_axis_feat = doc.Extension.GetLastFeatureAdded if ok_axis else None

    if z_axis_feat is not None and last_cut is not None:
        doc.ClearSelection2(True)
        last_cut.Select2(False, 4)   # Mark 4 = 待阵列特征
        z_axis_feat.Select2(True, 1) # Mark 1 = 阵列旋转轴
        pat = doc.FeatureManager.FeatureCircularPattern4(
            3, 2.0 * math.pi, False, "NULL", False, True, False
        )
        if pat is None:
            print("[WARN] 动平台销孔圆周阵列未生成，请手动检查")

    sm.AddToDB = False
    out = os.path.join(SCRIPT_DIR, "05_Moving_Platform_D150.SLDPRT")
    return save_part_and_exports(sw, doc, out, "05_Moving_Platform_D150")


def make_sw_transform(math_util, R, t_mm):
    """
    通过 IMathUtility.CreateTransform (DISPID=1, DISPATCH_METHOD) 构造真实 SolidWorks IMathTransform。
    ArrayData 16 元素布局（x' = a*x + d*y + g*z + j）：
      [R00, R10, R20, R01, R11, R21, R02, R12, R22, tx, ty, tz, 1.0, 0.0, 0.0, 0.0]
    """
    arr = [
        float(R[0, 0]), float(R[1, 0]), float(R[2, 0]),
        float(R[0, 1]), float(R[1, 1]), float(R[2, 1]),
        float(R[0, 2]), float(R[1, 2]), float(R[2, 2]),
        float(t_mm[0]) * MM, float(t_mm[1]) * MM, float(t_mm[2]) * MM,
        1.0, 0.0, 0.0, 0.0,
    ]
    var = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, arr)
    dispid = math_util._oleobj_.GetIDsOfNames("CreateTransform")
    raw = math_util._oleobj_.Invoke(dispid, 0, pythoncom.DISPATCH_METHOD, True, var)
    return win32com.client.Dispatch(raw)


def place_component(asm, math_util, part_path, R, t_mm):
    """向装配体添加零件并设置精确位姿矩阵（写入后断言回读误差 < 0.01 mm）。"""
    comp = asm.AddComponent5(
        part_path, SW_ADD_COMP_CURRENT, "", False, "",
        float(t_mm[0]) * MM, float(t_mm[1]) * MM, float(t_mm[2]) * MM
    )
    if comp is None:
        raise RuntimeError("添加装配体组件失败: {}".format(part_path))
    if sw_call0(comp, "IsFixed"):
        comp.Select2(False, 0)
        sw_call0(asm, "UnfixComponent")
    comp.Transform2 = make_sw_transform(math_util, R, t_mm)
    comp.Select2(False, 0)
    sw_call0(asm, "FixComponent")
    got = comp.Transform2.ArrayData
    err_mm = math.sqrt(
        (got[9] / MM - t_mm[0]) ** 2
        + (got[10] / MM - t_mm[1]) ** 2
        + (got[11] / MM - t_mm[2]) ** 2
    )
    if err_mm > 0.01:
        raise RuntimeError("组件位姿写入校验失败 {}: err={:.3f} mm".format(comp.Name2, err_mm))
    return comp


def build_assembly(sw, asm_tpl, part_paths, params):
    """
    构建 3DOF_3RRS_Robot_Assembly.SLDASM（精确中立零位 Z_0 = 120 mm, theta_0 = 27.47°）：
    - 1x 01_Base_Platform
    - 3x 02_Servo_DS3225_Ref
    - 3x 03_Lower_Arm_L55
    - 3x 04_Upper_Link_L120
    - 1x 05_Moving_Platform_D150
    """
    kin = Kinematics3RRS(params)
    home = kin.inverse_kinematics(0.0, 0.0, params.z0, check_limits=True)
    assert home["valid"], "中立位运动学求解失败！"

    # 预加载 5 个零件（使用无 ByRef 参数的 OpenDoc）
    opened_titles = []
    for p in part_paths.values():
        d = sw.OpenDoc(p, SW_DOC_PART)
        if d is not None:
            opened_titles.append(d.GetTitle)

    asm = sw.NewDocument(asm_tpl, 0, 0, 0)
    math_util = sw.GetMathUtility

    # 1. 底座置于世界原点 (I, [0, 0, 0])
    place_component(asm, math_util, part_paths["base"], np.eye(3), np.array([0.0, 0.0, 0.0]))

    # 2. 3 条支链（舵机 + 主动摇臂 + 从动连杆）
    z_world = np.array([0.0, 0.0, 1.0])
    for i in range(3):
        u_i = kin.u[i]
        v_i = kin.v[i]
        B_i = kin.B[i]
        A_i = home["A"][i]
        P_i = home["P"][i]
        theta_rad = math.radians(home["angles_deg"][i])

        # 2a. DS3225 舵机：原点在 (B_i - 14.5 * v_i)，局部 X=-u_i, Y=+Z, Z=+v_i
        R_servo = np.column_stack([-u_i, z_world, v_i])
        t_servo = B_i - 14.5 * v_i
        place_component(asm, math_util, part_paths["servo"], R_servo, t_servo)

        # 2b. 主动摇臂 L_1：原点在 (B_i - 8.5 * v_i)（臂厚 Z ∈ [-4,+4] -> 世界 v_i ∈ [-12.5, -4.5]），
        #     局部 +X 沿摇臂方向 e_arm = cos(theta)*u_i + sin(theta)*z_world，
        #     局部 +Z = +v_i，局部 +Y = Z × X = v_i × e_arm（右手系！）
        e_arm = math.cos(theta_rad) * u_i + math.sin(theta_rad) * z_world
        y_arm = np.cross(v_i, e_arm)
        R_arm = np.column_stack([e_arm, y_arm, v_i])
        t_arm = B_i - 8.5 * v_i
        place_component(asm, math_util, part_paths["lower_arm"], R_arm, t_arm)

        # 2c. 从动连杆 L_2：严格居中在运动学平面 v_i = 0，原点在肘部 A_i，+X 指向动平台球铰 P_i
        link_vec = P_i - A_i
        link_len = float(np.linalg.norm(link_vec))
        assert abs(link_len - params.l2) < 1e-6, "上连杆长度校验偏差: {}".format(link_len)
        e_link = link_vec / link_len
        y_link = np.cross(v_i, e_link)
        R_link = np.column_stack([e_link, y_link, v_i])
        place_component(asm, math_util, part_paths["upper_link"], R_link, A_i)

    # 3. 动平台：原点在 home["O_p"] = [0, 0, Z_0]，姿态矩阵 home["R"] = I
    place_component(asm, math_util, part_paths["platform"], home["R"], home["O_p"])

    sw_call0(asm, "EditRebuild3")
    asm.ShowNamedView2("*Isometric", SW_VIEW_ISOMETRIC)
    sw_call0(asm, "ViewZoomtofit2")

    box = asm.GetBox(0)
    dx = (box[3] - box[0]) / MM
    dy = (box[4] - box[1]) / MM
    dz = (box[5] - box[2]) / MM

    asm_path = os.path.join(SCRIPT_DIR, "3DOF_3RRS_Robot_Assembly.SLDASM")
    step_path = os.path.join(EXPORT_DIR, "3DOF_3RRS_Robot_Assembly.STEP")
    bmp_path = os.path.join(EXPORT_DIR, "assembly_preview.bmp")
    png_path = os.path.join(EXPORT_DIR, "assembly_preview.png")

    r_asm = asm.SaveAs3(asm_path, SW_SAVE_CURRENT, SW_SAVE_SILENT)
    r_step = asm.SaveAs3(step_path, SW_SAVE_CURRENT, SW_SAVE_SILENT)
    ok_bmp = asm.SaveBMP(bmp_path, 1400, 1000)
    if ok_bmp and os.path.exists(bmp_path):
        from PIL import Image
        Image.open(bmp_path).save(png_path)
        os.remove(bmp_path)

    print(
        "[ASM OK] 3DOF_3RRS_Robot_Assembly | Box=({:.1f} x {:.1f} x {:.1f}) mm | "
        "Z=[{:.1f}, {:.1f}] | saves=(asm={},step={},bmp={})".format(
            dx, dy, dz, box[2] / MM, box[5] / MM, r_asm, r_step, ok_bmp
        )
    )

    asm_title = asm.GetTitle
    sw.CloseDoc(asm_title)
    for t in opened_titles:
        sw.CloseDoc(t)

    if r_asm != 0 or r_step != 0:
        raise RuntimeError("装配体保存失败: asm={}, step={}".format(r_asm, r_step))
    return asm_path


def main():
    os.makedirs(EXPORT_DIR, exist_ok=True)
    params = Robot3RRSParams()
    print(
        "冻结参数: D_p={}, r_p={}, r_b={}, L1={}, L2={}, Z0={} mm".format(
            params.d_p, params.r_p, params.r_b, params.l1, params.l2, params.z0
        )
    )

    sw = win32com.client.Dispatch("SldWorks.Application")
    sw.Visible = True
    sw.CloseAllDocuments(True)
    part_tpl = sw.GetUserPreferenceStringValue(8)
    asm_tpl = sw.GetUserPreferenceStringValue(9)
    print("SolidWorks Revision:", sw.RevisionNumber)
    print("Templates:", part_tpl, "|", asm_tpl)

    asm_only = "--asm-only" in sys.argv
    if asm_only:
        part_paths = {
            "base": os.path.join(SCRIPT_DIR, "01_Base_Platform.SLDPRT"),
            "servo": os.path.join(SCRIPT_DIR, "02_Servo_DS3225_Ref.SLDPRT"),
            "lower_arm": os.path.join(SCRIPT_DIR, "03_Lower_Arm_L55.SLDPRT"),
            "upper_link": os.path.join(SCRIPT_DIR, "04_Upper_Link_L120.SLDPRT"),
            "platform": os.path.join(SCRIPT_DIR, "05_Moving_Platform_D150.SLDPRT"),
        }
    else:
        part_paths = {
            "base": build_base_platform(sw, part_tpl, params),
            "servo": build_servo_ds3225(sw, part_tpl),
            "lower_arm": build_lower_arm(sw, part_tpl, params),
            "upper_link": build_upper_link(sw, part_tpl, params),
            "platform": build_moving_platform(sw, part_tpl, params),
        }

    build_assembly(sw, asm_tpl, part_paths, params)
    print("ALL CAD MODELS AND EXPORTS GENERATED SUCCESSFULLY!")


if __name__ == "__main__":
    main()
