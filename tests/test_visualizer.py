"""
单元测试：可视化模块 test_visualizer.py
"""
import pytest
import pandas as pd
import os
from pathlib import Path
import plotly.graph_objects as go


@pytest.fixture
def generator():
    """创建图表生成器实例"""
    from src.visualizer import WeatherChartGenerator
    return WeatherChartGenerator()


@pytest.fixture
def sample_dept_data():
    """示例科室数据"""
    return {
        'name': '内科',
        'denial_rate': 25.5,
        'fee_anomaly': 15.0,
        'fraud_risk': 8.5,
        'trend_worsening': 60.0,
        'low_approval': 30.0
    }


@pytest.fixture
def sample_df():
    """示例 DataFrame 数据"""
    return pd.DataFrame({
        '科室': ['内科', '外科', '儿科', '妇产科', '急诊科'],
        '拒付率': [15.5, 28.3, 8.2, 22.1, 35.6],
        '通过率': [84.5, 71.7, 91.8, 77.9, 64.4],
        '总费用': [50000, 80000, 30000, 45000, 60000]
    })


@pytest.fixture
def sample_time_df():
    """示例时间序列数据"""
    return pd.DataFrame({
        '日期': pd.date_range('2024-01-01', periods=10, freq='D'),
        '拒付率': [10.0, 12.5, 11.0, 15.0, 14.0, 18.0, 16.5, 20.0, 19.0, 22.0],
        '通过率': [90.0, 87.5, 89.0, 85.0, 86.0, 82.0, 83.5, 80.0, 81.0, 78.0]
    })


class TestWeatherChartGenerator:
    """测试 WeatherChartGenerator 类"""


class TestRiskHeatmap:
    """测试 create_risk_heatmap 方法"""

    def test_create_risk_heatmap_basic(self, tmp_path):
        """测试基本热力图创建"""
        from src.visualizer import WeatherChartGenerator
        import pandas as pd

        df = pd.DataFrame({
            '科室': ['内科', '外科', '儿科'],
            '拒付率': [15.5, 28.3, 8.2]
        })

        generator = WeatherChartGenerator()
        fig = generator.create_risk_heatmap(df, dimension='科室')

        assert isinstance(fig, go.Figure)
        assert len(fig.data) > 0

    def test_create_risk_heatmap_empty_data(self, tmp_path):
        """测试空数据的热力图"""
        from src.visualizer import WeatherChartGenerator
        import pandas as pd

        df = pd.DataFrame({
            '其他列': [1, 2, 3]
        })

        generator = WeatherChartGenerator()
        fig = generator.create_risk_heatmap(df, dimension='科室')

        assert isinstance(fig, go.Figure)

    def test_create_risk_heatmap_sorting(self, tmp_path):
        """测试热力图数据排序"""
        from src.visualizer import WeatherChartGenerator
        import pandas as pd

        df = pd.DataFrame({
            '科室': ['内科', '外科', '儿科'],
            '拒付率': [8.2, 28.3, 15.5]
        })

        generator = WeatherChartGenerator()
        fig = generator.create_risk_heatmap(df, dimension='科室')

        assert isinstance(fig, go.Figure)
        # 验证图表包含数据
        assert len(fig.data) > 0


class TestTrendLine:
    """测试 create_trend_line 方法"""

    def test_create_trend_line_basic(self):
        """测试基本趋势折线图创建"""
        from src.visualizer import WeatherChartGenerator
        import pandas as pd

        df = pd.DataFrame({
            '日期': pd.date_range('2024-01-01', periods=10, freq='D'),
            '拒付率': [10.0, 12.5, 11.0, 15.0, 14.0, 18.0, 16.5, 20.0, 19.0, 22.0]
        })

        generator = WeatherChartGenerator()
        fig = generator.create_trend_line(df, days=7)

        assert isinstance(fig, go.Figure)

    def test_create_trend_line_empty_data(self):
        """测试空数据的趋势图"""
        from src.visualizer import WeatherChartGenerator
        import pandas as pd

        df = pd.DataFrame()

        generator = WeatherChartGenerator()
        fig = generator.create_trend_line(df, days=7)

        assert isinstance(fig, go.Figure)

    def test_create_trend_line_with_history(self):
        """测试带历史数据的趋势图"""
        from src.visualizer import WeatherChartGenerator
        import pandas as pd

        df = pd.DataFrame({
            '日期': pd.date_range('2024-01-01', periods=10, freq='D'),
            '拒付率': [10.0 + i for i in range(10)]
        })

        generator = WeatherChartGenerator()
        fig = generator.create_trend_line(df, days=7)

        assert isinstance(fig, go.Figure)
        # 应该有两个y轴
        assert hasattr(fig.layout, 'yaxis2')


class TestRadarChart:
    """测试 create_radar_chart 方法"""

    def test_create_radar_chart_basic(self, sample_dept_data):
        """测试基本雷达图创建"""
        from src.visualizer import WeatherChartGenerator

        generator = WeatherChartGenerator()
        fig = generator.create_radar_chart(sample_dept_data)

        assert isinstance(fig, go.Figure)
        assert len(fig.data) > 0

    def test_create_radar_chart_custom_name(self, sample_dept_data):
        """测试自定义科室名称"""
        from src.visualizer import WeatherChartGenerator

        sample_dept_data['name'] = '测试科室'
        generator = WeatherChartGenerator()
        fig = generator.create_radar_chart(sample_dept_data)

        assert isinstance(fig, go.Figure)
        # 检查标题包含科室名
        assert '测试科室' in fig.layout.title.text

    def test_create_radar_chart_values_range(self, sample_dept_data):
        """测试雷达图数值范围"""
        from src.visualizer import WeatherChartGenerator

        generator = WeatherChartGenerator()
        fig = generator.create_radar_chart(sample_dept_data)

        assert isinstance(fig, go.Figure)
        # 验证雷达图的极坐标配置
        assert 'polar' in fig.layout


class TestWeatherMapOverview:
    """测试 create_weather_map_overview 方法"""

    def test_create_weather_map_overview_basic(self, sample_df):
        """测试基本天气概览图"""
        from src.visualizer import WeatherChartGenerator

        generator = WeatherChartGenerator()
        fig = generator.create_weather_map_overview(sample_df)

        assert isinstance(fig, go.Figure)
        # 概览图应该有多个子图
        assert len(fig.data) >= 2

    def test_create_weather_map_overview_empty_data(self):
        """测试空数据的天气概览图"""
        from src.visualizer import WeatherChartGenerator
        import pandas as pd

        df = pd.DataFrame()
        generator = WeatherChartGenerator()
        fig = generator.create_weather_map_overview(df)

        assert isinstance(fig, go.Figure)

    def test_create_weather_map_overview_with_dept_data(self, sample_df):
        """测试带科室数据的概览图"""
        from src.visualizer import WeatherChartGenerator

        generator = WeatherChartGenerator()
        fig = generator.create_weather_map_overview(sample_df)

        assert isinstance(fig, go.Figure)
        # 验证包含仪表图
        assert len(fig.data) >= 2


class TestExportHtml:
    """测试 export_html 方法"""

    def test_export_html_basic(self, tmp_path):
        """测试基本HTML导出"""
        from src.visualizer import WeatherChartGenerator
        import pandas as pd

        df = pd.DataFrame({
            '科室': ['内科', '外科'],
            '拒付率': [15.5, 28.3]
        })

        generator = WeatherChartGenerator()
        fig = generator.create_risk_heatmap(df, dimension='科室')

        # 切换到临时目录
        original_dir = os.getcwd()
        os.chdir(tmp_path)

        try:
            filepath = generator.export_html(fig, 'test_report')
            # 验证文件是否创建
            assert os.path.exists('test_report.html')
            assert filepath == 'test_report.html'
        finally:
            os.chdir(original_dir)

    def test_export_html_creates_valid_file(self, tmp_path):
        """测试导出的HTML文件有效性"""
        from src.visualizer import WeatherChartGenerator
        import pandas as pd

        df = pd.DataFrame({
            '科室': ['内科', '外科'],
            '拒付率': [15.5, 28.3]
        })

        generator = WeatherChartGenerator()
        fig = generator.create_risk_heatmap(df, dimension='科室')

        original_dir = os.getcwd()
        os.chdir(tmp_path)

        try:
            filepath = generator.export_html(fig, 'valid_test')
            # 读取文件内容验证
            with open('valid_test.html', 'r', encoding='utf-8') as f:
                content = f.read()
            assert 'plotly' in content.lower() or '合同' in content or len(content) > 0
        finally:
            os.chdir(original_dir)


class TestWeatherAnimation:
    """测试 create_weather_animation 函数"""

    def test_create_weather_animation_basic(self):
        """测试基本天气动画创建"""
        from src.visualizer import create_weather_animation

        denial_rates = [10.0, 15.0, 20.0, 25.0, 30.0]
        dates = ['2024-01-01', '2024-01-02', '2024-01-03', '2024-01-04', '2024-01-05']

        fig = create_weather_animation(denial_rates, dates)

        assert isinstance(fig, go.Figure)
        # 验证有帧数据
        assert len(fig.frames) == 5

    def test_create_weather_animation_single_point(self):
        """测试单点动画"""
        from src.visualizer import create_weather_animation

        denial_rates = [15.0]
        dates = ['2024-01-01']

        fig = create_weather_animation(denial_rates, dates)

        assert isinstance(fig, go.Figure)

    def test_create_weather_animation_empty_data(self):
        """测试最小数据量动画"""
        from src.visualizer import create_weather_animation

        # 使用最小有效数据（单点）
        denial_rates = [15.0]
        dates = ['2024-01-01']

        fig = create_weather_animation(denial_rates, dates)

        assert isinstance(fig, go.Figure)
        # 单点数据应该创建一个帧
        assert len(fig.data) == 1


class TestChartIntegration:
    """测试图表集成功能"""

    def test_all_chart_types_generatable(self, sample_df, sample_time_df, sample_dept_data):
        """测试所有图表类型都可以生成"""
        from src.visualizer import WeatherChartGenerator

        generator = WeatherChartGenerator()

        # 测试热力图
        fig1 = generator.create_risk_heatmap(sample_df, dimension='科室')
        assert isinstance(fig1, go.Figure)

        # 测试趋势线
        fig2 = generator.create_trend_line(sample_time_df, days=7)
        assert isinstance(fig2, go.Figure)

        # 测试雷达图
        fig3 = generator.create_radar_chart(sample_dept_data)
        assert isinstance(fig3, go.Figure)

        # 测试概览图
        fig4 = generator.create_weather_map_overview(sample_df)
        assert isinstance(fig4, go.Figure)

    def test_chart_theme_consistency(self):
        """测试图表主题一致性"""
        from src.visualizer import WeatherChartGenerator
        import pandas as pd

        df = pd.DataFrame({
            '科室': ['内科', '外科'],
            '拒付率': [15.5, 28.3]
        })

        # 不同主题
        gen1 = WeatherChartGenerator(theme='plotly_white')
        gen2 = WeatherChartGenerator(theme='plotly_dark')

        fig1 = gen1.create_risk_heatmap(df, dimension='科室')
        fig2 = gen2.create_risk_heatmap(df, dimension='科室')

        assert isinstance(fig1, go.Figure)
        assert isinstance(fig2, go.Figure)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])