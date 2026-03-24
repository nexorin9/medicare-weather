"""
导出模块测试
"""
import os
import tempfile
import pytest
import pandas as pd
from src.exporter import (
    export_csv,
    export_excel,
    export_pdf_report,
    generate_denial_details_excel,
    generate_summary_csv,
    generate_html_report,
    ExportError
)


class TestExportCSV:
    """测试 CSV 导出"""

    def test_export_csv_with_dataframe(self):
        """测试 DataFrame 导出 CSV"""
        df = pd.DataFrame({
            '科室': ['心内科', '神经内科'],
            '拒付数': [10, 15],
            '总结算数': [100, 100],
            '拒付率': [10.0, 15.0]
        })

        csv_path = os.path.join(tempfile.gettempdir(), 'test_export.csv')

        try:
            result = export_csv(df, csv_path)
            assert os.path.exists(result)
            assert result == csv_path

            # 验证内容
            df_read = pd.read_csv(csv_path)
            assert len(df_read) == 2
            assert '科室' in df_read.columns
        finally:
            if os.path.exists(csv_path):
                os.remove(csv_path)

    def test_export_csv_with_list(self):
        """测试 List[Dict] 导出 CSV"""
        test_data = [
            {'科室': '心内科', '拒付率': 10.0},
            {'科室': '神经内科', '拒付率': 15.0},
        ]

        csv_path = os.path.join(tempfile.gettempdir(), 'test_export_list.csv')

        try:
            result = export_csv(test_data, csv_path)
            assert os.path.exists(result)

            df_read = pd.read_csv(csv_path)
            assert len(df_read) == 2
        finally:
            if os.path.exists(csv_path):
                os.remove(csv_path)

    def test_export_csv_empty_dataframe(self):
        """测试空 DataFrame 导出"""
        df = pd.DataFrame()

        csv_path = os.path.join(tempfile.gettempdir(), 'test_export_empty.csv')

        try:
            with pytest.raises(ExportError, match="没有数据可导出"):
                export_csv(df, csv_path)
        finally:
            if os.path.exists(csv_path):
                os.remove(csv_path)


class TestExportExcel:
    """测试 Excel 导出"""

    def test_export_excel_basic(self):
        """测试基本 Excel 导出"""
        df = pd.DataFrame({
            '科室': ['心内科', '神经内科', '呼吸内科'],
            '拒付数': [10, 15, 8],
            '总结算数': [100, 100, 80],
            '拒付率': [10.0, 15.0, 10.0]
        })

        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
            excel_path = f.name

        try:
            result = export_excel(df, excel_path)
            assert os.path.exists(result)
            assert result == excel_path
        finally:
            if os.path.exists(excel_path):
                os.remove(excel_path)

    def test_export_excel_empty_dataframe(self):
        """测试空 DataFrame 导出"""
        df = pd.DataFrame()

        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
            excel_path = f.name

        try:
            with pytest.raises(ExportError, match="没有数据可导出"):
                export_excel(df, excel_path)
        finally:
            if os.path.exists(excel_path):
                os.remove(excel_path)


class TestGenerateDenialDetailsExcel:
    """测试拒付明细 Excel 生成"""

    def test_generate_denial_details_excel(self):
        """测试生成拒付明细"""
        # 创建测试数据
        df = pd.DataFrame({
            '科室': ['心内科', '心内科', '神经内科'],
            '医生': ['张三', '李四', '王五'],
            '费用': [1000, 2000, 1500],
            '审核结果': ['拒付', '通过', '通过'],
            '是否拒付': [1, 0, 0],
            '拒付率': [10.0, 5.0, 8.0]
        })

        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
            excel_path = f.name

        try:
            result = generate_denial_details_excel(df, excel_path)
            assert os.path.exists(result)
        finally:
            if os.path.exists(excel_path):
                os.remove(excel_path)


class TestGenerateSummaryCSV:
    """测试汇总 CSV 生成"""

    def test_generate_summary_csv(self):
        """测试生成拒付率汇总"""
        denial_rates = {
            '科室': pd.DataFrame({
                '科室': ['心内科', '神经内科'],
                '拒付数': [10, 15],
                '总结算数': [100, 100],
                '拒付率': [10.0, 15.0]
            }),
            '医生': pd.DataFrame({
                '医生': ['张三', '李四'],
                '拒付数': [5, 8],
                '总结算数': [50, 50],
                '拒付率': [10.0, 16.0]
            })
        }

        csv_path = os.path.join(tempfile.gettempdir(), 'test_summary.csv')

        try:
            result = generate_summary_csv(denial_rates, csv_path)
            assert os.path.exists(result)

            df_read = pd.read_csv(csv_path)
            assert '维度' in df_read.columns
            assert len(df_read) == 4  # 2 科室 + 2 医生
        finally:
            if os.path.exists(csv_path):
                os.remove(csv_path)

    def test_generate_summary_csv_empty(self):
        """测试空数据生成汇总"""
        denial_rates = {}

        csv_path = os.path.join(tempfile.gettempdir(), 'test_summary_empty.csv')

        try:
            with pytest.raises(ExportError, match="没有数据可导出"):
                generate_summary_csv(denial_rates, csv_path)
        finally:
            if os.path.exists(csv_path):
                os.remove(csv_path)


class TestGenerateHTMLReport:
    """测试 HTML 报告生成"""

    def test_generate_html_report(self):
        """测试生成 HTML 报告"""
        weather_data = {
            'precipitation': 25,
            'pressure': 1008,
            'wind_level': 3
        }
        denial_rates = {
            '科室': pd.DataFrame({
                '科室': ['心内科', '神经内科'],
                '拒付数': [10, 15],
                '总结算数': [100, 100],
                '拒付率': [10.0, 15.0]
            })
        }
        report_content = "今日医保审核风险较高，建议关注。"

        with tempfile.NamedTemporaryFile(suffix='.html', delete=False) as f:
            html_path = f.name

        try:
            result = generate_html_report(weather_data, denial_rates, report_content, html_path)
            assert os.path.exists(result)

            # 验证 HTML 内容
            with open(html_path, 'r', encoding='utf-8') as f:
                content = f.read()
                assert '医保审核天气风险报告' in content
                assert '25%' in content
                assert '心内科' in content
        finally:
            if os.path.exists(html_path):
                os.remove(html_path)

    def test_generate_html_report_empty_rates(self):
        """测试空拒付率数据生成 HTML"""
        weather_data = {
            'precipitation': 10,
            'pressure': 1015,
            'wind_level': 1
        }
        denial_rates = {}
        report_content = "测试报告"

        with tempfile.NamedTemporaryFile(suffix='.html', delete=False) as f:
            html_path = f.name

        try:
            result = generate_html_report(weather_data, denial_rates, report_content, html_path)
            assert os.path.exists(result)
        finally:
            if os.path.exists(html_path):
                os.remove(html_path)


class TestExportPDF:
    """测试 PDF 导出"""

    def test_export_pdf_basic(self):
        """测试基本 PDF 导出"""
        html_content = """
        <!DOCTYPE html>
        <html>
        <head><title>Test</title></head>
        <body>
            <h1>Test Report</h1>
            <p>This is a test PDF export.</p>
        </body>
        </html>
        """

        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as f:
            pdf_path = f.name

        try:
            # 这个测试在没有 weasyprint 时会跳过
            try:
                from weasyprint import HTML
                result = export_pdf_report(html_content, pdf_path)
                assert os.path.exists(result)
            except ImportError:
                pytest.skip("weasyprint not installed")
        finally:
            if os.path.exists(pdf_path):
                os.remove(pdf_path)
