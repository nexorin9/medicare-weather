"""
数据导出模块
支持导出 Excel、CSV、PDF 格式的报告和数据
"""
import os
import csv
from datetime import datetime
from typing import Dict, Any, List, Optional
from pathlib import Path

import pandas as pd


class ExportError(Exception):
    """导出异常"""
    pass


def export_excel(df: pd.DataFrame, filename: str, includeFormatting: bool = True) -> str:
    """
    导出 DataFrame 到 Excel 格式

    Args:
        df: 要导出的 DataFrame
        filename: 输出文件路径
        includeFormatting: 是否包含格式美化

    Returns:
        str: 导出的文件路径

    Raises:
        ExportError: 导出失败
    """
    if df is None or df.empty:
        raise ExportError("没有数据可导出")

    try:
        # 确保目录存在
        os.makedirs(os.path.dirname(filename) if os.path.dirname(filename) else '.', exist_ok=True)

        # 创建 Excel writer
        with pd.ExcelWriter(filename, engine='openpyxl') as writer:
            # 写入主数据
            df.to_excel(writer, sheet_name='拒付明细', index=False)

            if includeFormatting:
                worksheet = writer.sheets['拒付明细']

                # 设置列宽
                for idx, column in enumerate(df.columns):
                    max_length = max(
                        df[column].astype(str).map(len).max(),
                        len(str(column))
                    ) + 2
                    worksheet.column_dimensions[chr(65 + idx) if idx < 26 else 'A' + chr(65 + idx - 26)].width = min(max_length, 30)

                # 添加表头样式（通过修改 cell 样式）
                from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

                header_font = Font(bold=True, color="FFFFFF")
                header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
                header_alignment = Alignment(horizontal="center", vertical="center")

                thin_border = Border(
                    left=Side(style='thin'),
                    right=Side(style='thin'),
                    top=Side(style='thin'),
                    bottom=Side(style='thin')
                )

                for cell in worksheet[1]:
                    cell.font = header_font
                    cell.fill = header_fill
                    cell.alignment = header_alignment
                    cell.border = thin_border

                # 设置数据区域边框
                for row in worksheet.iter_rows(min_row=2, max_row=len(df) + 1):
                    for cell in row:
                        cell.border = thin_border
                        cell.alignment = Alignment(horizontal="center", vertical="center")

        return filename

    except ExportError:
        raise
    except Exception as e:
        raise ExportError(f"导出 Excel 失败: {str(e)}")


def export_csv(data: Any, filename: str) -> str:
    """
    导出数据到 CSV 格式

    Args:
        data: 要导出的数据（DataFrame 或 List[Dict]）
        filename: 输出文件路径

    Returns:
        str: 导出的文件路径

    Raises:
        ExportError: 导出失败
    """
    try:
        # 确保目录存在
        os.makedirs(os.path.dirname(filename) if os.path.dirname(filename) else '.', exist_ok=True)

        if isinstance(data, pd.DataFrame):
            if data.empty:
                raise ExportError("没有数据可导出")
            data.to_csv(filename, index=False, encoding='utf-8-sig')
        elif isinstance(data, list):
            if len(data) == 0:
                raise ExportError("没有数据可导出")

            # 获取所有可能的键
            all_keys = set()
            for item in data:
                if isinstance(item, dict):
                    all_keys.update(item.keys())

            with open(filename, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.DictWriter(f, fieldnames=list(all_keys))
                writer.writeheader()
                for item in data:
                    if isinstance(item, dict):
                        writer.writerow(item)
        else:
            raise ExportError(f"不支持的数据类型: {type(data)}")

        return filename

    except ExportError:
        raise
    except Exception as e:
        raise ExportError(f"导出 CSV 失败: {str(e)}")


def export_pdf_report(html_content: str, filename: str) -> str:
    """
    导出 HTML 报告为 PDF 格式

    Args:
        html_content: HTML 内容
        filename: 输出文件路径

    Returns:
        str: 导出的文件路径

    Raises:
        ExportError: 导出失败
    """
    try:
        # 确保目录存在
        os.makedirs(os.path.dirname(filename) if os.path.dirname(filename) else '.', exist_ok=True)

        # 使用 WeasyPrint 转换 HTML 到 PDF
        from weasyprint import HTML

        HTML(string=html_content).write_pdf(filename)

        return filename

    except ImportError:
        raise ExportError("PDF 导出需要安装 weasyprint 库")
    except ExportError:
        raise
    except Exception as e:
        raise ExportError(f"导出 PDF 失败: {str(e)}")


def generate_denial_details_excel(df: pd.DataFrame, filename: str) -> str:
    """
    生成拒付明细表的 Excel 文件

    Args:
        df: 包含原始结算数据的 DataFrame
        filename: 输出文件路径

    Returns:
        str: 导出的文件路径
    """
    if df is None or df.empty:
        raise ExportError("没有数据可导出")

    # 筛选拒付记录
    denial_df = df[df.get('是否拒付', 0) == 1].copy() if '是否拒付' in df.columns else df.copy()

    # 添加天气风险等级
    if '拒付率' in denial_df.columns:
        def get_risk_level(rate):
            if rate < 5:
                return '低风险 (晴)'
            elif rate < 15:
                return '中风险 (多云)'
            elif rate < 30:
                return '高风险 (雨)'
            else:
                return '极高风险 (雷暴)'

        denial_df['风险等级'] = denial_df['拒付率'].apply(get_risk_level)

    return export_excel(denial_df, filename)


def generate_summary_csv(denial_rates: Dict[str, pd.DataFrame], filename: str) -> str:
    """
    生成拒付率汇总的 CSV 文件

    Args:
        denial_rates: 各维度拒付率统计字典
        filename: 输出文件路径

    Returns:
        str: 导出的文件路径
    """
    all_data = []

    for dimension, data in denial_rates.items():
        if isinstance(data, pd.DataFrame) and not data.empty:
            dim_copy = data.copy()
            dim_copy['维度'] = dimension
            all_data.append(dim_copy)

    if not all_data:
        raise ExportError("没有数据可导出")

    combined_df = pd.concat(all_data, ignore_index=True)

    # 重新排列列顺序
    cols = ['维度'] + [c for c in combined_df.columns if c != '维度']
    combined_df = combined_df[cols]

    return export_csv(combined_df, filename)


def generate_html_report(
    weather_data: Dict[str, Any],
    denial_rates: Dict[str, pd.DataFrame],
    report_content: str,
    filename: str
) -> str:
    """
    生成完整的 HTML 天气报告

    Args:
        weather_data: 天气指标数据
        denial_rates: 各维度拒付率统计
        report_content: AI 分析报告内容
        filename: 输出文件路径

    Returns:
        str: 导出的文件路径
    """
    try:
        # 确保目录存在
        os.makedirs(os.path.dirname(filename) if os.path.dirname(filename) else '.', exist_ok=True)

        # 生成科室表格 HTML
        dept_table_html = ""
        if '科室' in denial_rates and isinstance(denial_rates['科室'], pd.DataFrame):
            dept_df = denial_rates['科室']
            dept_table_html = dept_df.to_html(classes='table table-striped', index=False)

        # 生成医生排名 HTML
        doctor_table_html = ""
        if '医生' in denial_rates and isinstance(denial_rates['医生'], pd.DataFrame):
            doctor_df = denial_rates['医生'].sort_values('拒付率', ascending=False).head(10)
            doctor_table_html = doctor_df.to_html(classes='table table-striped', index=False)

        html_content = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>医保审核天气报告</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 40px;
            background: #f5f5f5;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        h1 {{
            color: #333;
            border-bottom: 3px solid #667eea;
            padding-bottom: 15px;
        }}
        h2 {{
            color: #555;
            margin-top: 30px;
        }}
        .weather-summary {{
            display: flex;
            justify-content: space-around;
            margin: 30px 0;
            padding: 20px;
            background: linear-gradient(135deg, rgba(102, 126, 234, 0.1), rgba(118, 75, 162, 0.1));
            border-radius: 10px;
        }}
        .weather-item {{
            text-align: center;
        }}
        .weather-item h3 {{
            font-size: 32px;
            margin: 0;
            color: #667eea;
        }}
        .weather-item small {{
            color: #666;
        }}
        .report-content {{
            background: #f9f9f9;
            padding: 20px;
            border-radius: 10px;
            line-height: 1.8;
            white-space: pre-wrap;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
        }}
        th {{
            background: #4472C4;
            color: white;
            padding: 12px;
            text-align: center;
        }}
        td {{
            padding: 10px;
            text-align: center;
            border-bottom: 1px solid #ddd;
        }}
        tr:hover {{
            background: #f5f5f5;
        }}
        .footer {{
            margin-top: 40px;
            text-align: center;
            color: #888;
            font-size: 12px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🌤️ 医保审核天气风险报告</h1>
        <p>生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>

        <h2>📊 天气风险概览</h2>
        <div class="weather-summary">
            <div class="weather-item">
                <h3>{weather_data.get('precipitation', 0)}%</h3>
                <small>降水概率（拒付率）</small>
            </div>
            <div class="weather-item">
                <h3>{weather_data.get('pressure', 1013)} hPa</h3>
                <small>气压（通过率）</small>
            </div>
            <div class="weather-item">
                <h3>{weather_data.get('wind_level', 0)} 级</h3>
                <small>风力等级（欺诈风险）</small>
            </div>
        </div>

        <h2>🏥 科室风险排名</h2>
        {dept_table_html if dept_table_html else '<p>无数据</p>'}

        <h2>👨‍⚕️ 医生风险排名 (Top 10)</h2>
        {doctor_table_html if doctor_table_html else '<p>无数据</p>'}

        <h2>📋 AI 分析报告</h2>
        <div class="report-content">{report_content}</div>

        <div class="footer">
            <p>本报告由 医保拒付天气预报 系统自动生成</p>
        </div>
    </div>
</body>
</html>
"""

        with open(filename, 'w', encoding='utf-8') as f:
            f.write(html_content)

        return filename

    except Exception as e:
        raise ExportError(f"生成 HTML 报告失败: {str(e)}")


# 单元测试
if __name__ == '__main__':
    import tempfile

    # 测试导出 CSV
    test_data = [
        {'科室': '心内科', '拒付数': 10, '总结算数': 100, '拒付率': 10.0},
        {'科室': '神经内科', '拒付数': 15, '总结算数': 100, '拒付率': 15.0},
    ]

    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, newline='') as f:
        csv_path = f.name

    try:
        result = export_csv(test_data, csv_path)
        print(f"CSV 导出成功: {result}")
    except ExportError as e:
        print(f"CSV 导出失败: {e}")

    # 测试导出 Excel
    test_df = pd.DataFrame(test_data)

    with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
        excel_path = f.name

    try:
        result = export_excel(test_df, excel_path)
        print(f"Excel 导出成功: {result}")
    except ExportError as e:
        print(f"Excel 导出失败: {e}")

    # 测试 HTML 报告生成
    with tempfile.NamedTemporaryFile(suffix='.html', delete=False) as f:
        html_path = f.name

    weather = {
        'precipitation': 25,
        'pressure': 1008,
        'wind_level': 3
    }
    rates = {}
    report = "今日医保审核风险较高，建议关注心内科和神经内科的拒付情况。"

    try:
        result = generate_html_report(weather, rates, report, html_path)
        print(f"HTML 报告生成成功: {result}")
    except ExportError as e:
        print(f"HTML 报告生成失败: {e}")