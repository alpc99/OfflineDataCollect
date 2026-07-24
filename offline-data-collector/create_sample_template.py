#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成示例任务数据格式表格，用于测试。
生成 .xlsx 和 .xls 两种格式的示例文件。
"""

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

def create_sample_xlsx(filepath):
    """生成 .xlsx 格式示例模板"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "任务数据格式"

    # 表头样式
    header_font = Font(name="微软雅黑", size=12, bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="4F46E5", end_color="4F46E5", fill_type="solid")
    header_alignment = Alignment(horizontal="center", vertical="center")
    thin_border = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin"),
    )

    # 写入表头
    headers = ["字段分类", "字段名称", "数据类别"]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
        cell.border = thin_border

    # 示例数据
    sample_data = [
        # 基本信息
        ["基本信息", "项目名称", "文本"],
        ["基本信息", "项目编号", "数据"],
        ["基本信息", "项目描述", "文本"],
        ["基本信息", "负责人", "文本"],
        # 数据指标
        ["数据指标", "采集数量", "数据"],
        ["数据指标", "完成率", "数据"],
        ["数据指标", "有效样本量", "数据"],
        ["数据指标", "测量精度", "数据"],
        # 备注说明
        ["备注说明", "备注信息", "文本"],
        ["备注说明", "问题描述", "文本"],
        # 附件材料
        ["附件材料", "现场照片", "附件"],
        ["附件材料", "报告文件", "附件"],
        ["附件材料", "证明材料", "附件"],
    ]

    # 写入数据
    for row_idx, row_data in enumerate(sample_data, 2):
        for col_idx, value in enumerate(row_data, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.font = Font(name="微软雅黑", size=11)
            cell.alignment = Alignment(vertical="center")
            cell.border = thin_border

    # 设置列宽
    ws.column_dimensions["A"].width = 18
    ws.column_dimensions["B"].width = 20
    ws.column_dimensions["C"].width = 16

    wb.save(filepath)
    print(f"✅ 示例 .xlsx 文件已生成: {filepath}")


def create_sample_xls(filepath):
    """生成 .xls 格式示例模板"""
    import xlwt

    wb = xlwt.Workbook(encoding="utf-8")
    ws = wb.add_sheet("任务数据格式", cell_overwrite_ok=True)

    # 表头样式
    header_style = xlwt.XFStyle()
    header_font = xlwt.Font()
    header_font.name = "微软雅黑"
    header_font.bold = True
    header_font.height = 240  # 12pt
    header_font.colour_index = 1  # white
    header_style.font = header_font
    header_pattern = xlwt.Pattern()
    header_pattern.pattern = xlwt.Pattern.SOLID_PATTERN
    header_pattern.pattern_fore_colour = 30  # indigo-ish
    header_style.pattern = header_pattern

    # 边框
    borders = xlwt.Borders()
    borders.left = xlwt.Borders.THIN
    borders.right = xlwt.Borders.THIN
    borders.top = xlwt.Borders.THIN
    borders.bottom = xlwt.Borders.THIN
    header_style.borders = borders

    # 普通单元格样式
    normal_style = xlwt.XFStyle()
    normal_font = xlwt.Font()
    normal_font.name = "微软雅黑"
    normal_font.height = 220
    normal_style.font = normal_font
    normal_style.borders = borders

    # 写入表头
    headers = ["字段分类", "字段名称", "数据类别"]
    for col, header in enumerate(headers):
        ws.write(0, col, header, header_style)

    # 示例数据
    sample_data = [
        ["基本信息", "项目名称", "文本"],
        ["基本信息", "项目编号", "数据"],
        ["基本信息", "项目描述", "文本"],
        ["基本信息", "负责人", "文本"],
        ["数据指标", "采集数量", "数据"],
        ["数据指标", "完成率", "数据"],
        ["数据指标", "有效样本量", "数据"],
        ["数据指标", "测量精度", "数据"],
        ["备注说明", "备注信息", "文本"],
        ["备注说明", "问题描述", "文本"],
        ["附件材料", "现场照片", "附件"],
        ["附件材料", "报告文件", "附件"],
        ["附件材料", "证明材料", "附件"],
    ]

    for row_idx, row_data in enumerate(sample_data, 1):
        for col_idx, value in enumerate(row_data, 0):
            ws.write(row_idx, col_idx, value, normal_style)

    # 设置列宽
    ws.col(0).width = 5000
    ws.col(1).width = 5500
    ws.col(2).width = 4500

    wb.save(filepath)
    print(f"✅ 示例 .xls 文件已生成: {filepath}")


if __name__ == "__main__":
    import os

    base = os.path.dirname(os.path.abspath(__file__))
    create_sample_xlsx(os.path.join(base, "示例_任务数据格式.xlsx"))
    try:
        create_sample_xls(os.path.join(base, "示例_任务数据格式.xls"))
    except ImportError:
        print("⚠  xlwt 未安装，跳过 .xls 示例生成。可通过 pip install xlwt 安装。")
