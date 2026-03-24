"""
可视化模块
使用 Plotly 生成天气风险图表
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots


class WeatherChartGenerator:
    """
    天气图表生成器
    """

    def __init__(self, theme: str = 'plotly_white'):
        """
        Args:
            theme: 图表主题
        """
        self.theme = theme

    def create_risk_heatmap(self, df: pd.DataFrame, dimension: str = '科室') -> go.Figure:
        """
        生成风险热力图（降水概率热力图）

        Args:
            df: 拒付率数据
            dimension: 维度列名

        Returns:
            Figure: Plotly 热力图
        """
        if dimension not in df.columns or '拒付率' not in df.columns:
            # 返回空图
            fig = go.Figure()
            fig.add_annotation(text="数据不足", x=0.5, y=0.5, showarrow=False)
            return fig

        # 创建热力图数据
        pivot_data = df.pivot_table(
            index=dimension,
            values='拒付率',
            aggfunc='mean'
        ).reset_index()

        pivot_data = pivot_data.sort_values('拒付率', ascending=False)

        # 使用颜色映射：绿(低) -> 黄(中) -> 红(高)
        colors = [
            (0, 'green'),
            (10, 'lightgreen'),
            (20, 'yellow'),
            (30, 'orange'),
            (50, 'red')
        ]

        fig = go.Figure(data=[
            go.Bar(
                x=pivot_data[dimension],
                y=pivot_data['拒付率'],
                marker_color=pivot_data['拒付率'],
                marker_colorscale='RdYlGn_r',
                text=pivot_data['拒付率'].round(1),
                textposition='outside'
            )
        ])

        fig.update_layout(
            title=f'各{dimension}拒付率热力图（降水概率）',
            yaxis_title='拒付率 (%)',
            xaxis_title=dimension,
            template=self.theme,
            height=400
        )

        return fig

    def create_trend_line(self, df: pd.DataFrame, days: int = 7) -> go.Figure:
        """
        生成时间序列折线图（天气趋势版）

        Args:
            df: 时间序列数据，需包含 '日期' 和 '拒付率' 列
            days: 预测天数

        Returns:
            Figure: Plotly 折线图
        """
        if df is None or len(df) == 0:
            fig = go.Figure()
            fig.add_annotation(text="数据不足", x=0.5, y=0.5, showarrow=False)
            return fig

        fig = make_subplots(specs=[[{"secondary_y": True}]])

        # 历史数据折线
        if '日期' in df.columns and '拒付率' in df.columns:
            hist_df = df.dropna(subset=['日期', '拒付率']).tail(30)
            fig.add_trace(
                go.Scatter(
                    x=hist_df['日期'],
                    y=hist_df['拒付率'],
                    name='历史拒付率',
                    line=dict(color='blue', width=2),
                    mode='lines+markers'
                ),
                secondary_y=False
            )

        # 降水概率区域（填充）
        if '拒付率' in df.columns:
            fig.add_trace(
                go.Scatter(
                    x=df['日期'] if '日期' in df.columns else range(len(df)),
                    y=[min(100, r * 1.5) for r in df['拒付率']] if '拒付率' in df.columns else [],
                    name='降水概率',
                    fill='tozeroy',
                    fillcolor='rgba(100, 149, 237, 0.2)',
                    line=dict(color='cornflowerblue', width=1),
                    mode='lines'
                ),
                secondary_y=True
            )

        fig.update_layout(
            title=f'医保审核趋势图（天气版）',
            xaxis_title='日期',
            template=self.theme,
            height=400,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            )
        )

        fig.update_yaxes(title_text="拒付率 (%)", secondary_y=False)
        fig.update_yaxes(title_text="降水概率 (%)", secondary_y=True)

        return fig

    def create_trend_line_with_confidence(
        self,
        historical_dates: List,
        historical_rates: List,
        forecast_dates: List,
        forecast_rates: List,
        confidence_intervals: List[Dict]
    ) -> go.Figure:
        """
        生成带置信区间的时间序列折线图

        Args:
            historical_dates: 历史日期列表
            historical_rates: 历史拒付率列表
            forecast_dates: 预测日期列表
            forecast_rates: 预测拒付率列表
            confidence_intervals: 置信区间列表，每个元素为 {'lower': float, 'upper': float}

        Returns:
            Figure: Plotly 折线图
        """
        fig = go.Figure()

        # 历史数据折线
        if historical_dates and historical_rates:
            fig.add_trace(
                go.Scatter(
                    x=historical_dates,
                    y=historical_rates,
                    name='历史拒付率',
                    line=dict(color='blue', width=2),
                    mode='lines+markers',
                    marker=dict(size=6)
                )
            )

        # 预测数据折线
        if forecast_dates and forecast_rates:
            fig.add_trace(
                go.Scatter(
                    x=forecast_dates,
                    y=forecast_rates,
                    name='预测拒付率',
                    line=dict(color='red', width=2, dash='dash'),
                    mode='lines+markers',
                    marker=dict(size=8, symbol='diamond')
                )
            )

        # 置信区间阴影
        if confidence_intervals and forecast_dates:
            # 创建置信区间上界和下界
            upper = [ci['upper'] for ci in confidence_intervals]
            lower = [ci['lower'] for ci in confidence_intervals]

            # 添加置信区间阴影
            fig.add_trace(
                go.Scatter(
                    x=forecast_dates + forecast_dates[::-1],
                    y=upper + lower[::-1],
                    fill='toself',
                    fillcolor='rgba(255, 99, 71, 0.2)',
                    line=dict(color='rgba(255, 99, 71, 0.3)', width=1),
                    name='80% 置信区间',
                    hoverinfo='skip'
                )
            )

        fig.update_layout(
            title='医保审核趋势预测图（含置信区间）',
            xaxis_title='日期',
            yaxis_title='拒付率 (%)',
            template=self.theme,
            height=450,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            ),
            hovermode='x unified'
        )

        return fig

    def create_radar_chart(self, dept_data: Dict) -> go.Figure:
        """
        生成雷达图（展示多维度风险）

        Args:
            dept_data: 科室数据字典

        Returns:
            Figure: Plotly 雷达图
        """
        categories = ['拒付率', '费用异常', '欺诈风险', '趋势恶化', '低通过率']
        values = [
            dept_data.get('denial_rate', 0),
            dept_data.get('fee_anomaly', 0),
            dept_data.get('fraud_risk', 0),
            dept_data.get('trend_worsening', 0),
            dept_data.get('low_approval', 0)
        ]
        values.append(values[0])  # 闭合

        fig = go.Figure(data=[
            go.Scatterpolar(
                r=values,
                theta=categories + [categories[0]],
                fill='toself',
                fillcolor='rgba(255, 99, 71, 0.3)',
                line=dict(color='tomato', width=2),
                name=dept_data.get('name', '科室')
            )
        ])

        fig.update_layout(
            title=f"{dept_data.get('name', '科室')}风险雷达图",
            polar=dict(
                radialaxis=dict(
                    visible=True,
                    range=[0, 100]
                )
            ),
            template=self.theme,
            height=400
        )

        return fig

    def create_weather_map_overview(self, df: pd.DataFrame) -> go.Figure:
        """
        生成全局天气概览图

        Args:
            df: 汇总数据

        Returns:
            Figure: 天气概览图
        """
        if df is None or len(df) == 0:
            fig = go.Figure()
            fig.add_annotation(text="暂无数据", x=0.5, y=0.5, showarrow=False)
            return fig

        fig = make_subplots(
            rows=2, cols=2,
            specs=[[{"type": "indicator"}, {"type": "indicator"}],
                   [{"type": "bar"}, {"type": "pie"}]],
            subplot_titles=("降水概率（拒付率）", "气压（通过率）", "科室风险排名", "风险等级分布")
        )

        # 降水概率仪表
        avg_denial = df['拒付率'].mean() if '拒付率' in df.columns else 0
        fig.add_trace(
            go.Indicator(
                mode="gauge+number",
                value=avg_denial,
                gauge={
                    'axis': {'range': [0, 100]},
                    'bar': {'color': "darkblue"},
                    'steps': [
                        {'range': [0, 10], 'color': 'green'},
                        {'range': [10, 30], 'color': 'yellow'},
                        {'range': [30, 50], 'color': 'orange'},
                        {'range': [50, 100], 'color': 'red'}
                    ]
                },
                number={'suffix': '%'},
                title={'text': "拒付率"}
            ),
            row=1, col=1
        )

        # 气压仪表
        avg_approval = df['通过率'].mean() if '通过率' in df.columns else 100
        pressure = 1013 + (avg_approval - 50) * 0.74
        fig.add_trace(
            go.Indicator(
                mode="gauge+number",
                value=pressure,
                gauge={
                    'axis': {'range': [970, 1050]},
                    'bar': {'color': "darkgreen"},
                    'steps': [
                        {'range': [970, 1000], 'color': 'red'},
                        {'range': [1000, 1020], 'color': 'yellow'},
                        {'range': [1020, 1050], 'color': 'green'}
                    ]
                },
                number={'suffix': ' hPa'},
                title={'text': "气压"}
            ),
            row=1, col=2
        )

        # 科室风险排名
        if '科室' in df.columns and '拒付率' in df.columns:
            dept_rank = df.groupby('科室')['拒付率'].mean().sort_values(ascending=True).tail(5)
            fig.add_trace(
                go.Bar(
                    x=dept_rank.values,
                    y=dept_rank.index,
                    orientation='h',
                    marker_color=dept_rank.values,
                    marker_colorscale='RdYlGn_r'
                ),
                row=2, col=1
            )

        # 风险等级分布
        if '风险等级' in df.columns:
            risk_counts = df['风险等级'].value_counts()
            fig.add_trace(
                go.Pie(
                    labels=risk_counts.index,
                    values=risk_counts.values,
                    hole=0.3
                ),
                row=2, col=2
            )

        fig.update_layout(
            title='医保审核天气概览',
            template=self.theme,
            height=600,
            showlegend=False
        )

        return fig

    def export_html(self, fig: go.Figure, filename: str) -> str:
        """
        导出 HTML 交互报告

        Args:
            fig: Plotly 图表
            filename: 输出文件名

        Returns:
            str: 保存的文件路径
        """
        filepath = f"{filename}.html"
        fig.write_html(filepath)
        return filepath


def create_doctor_risk_ranking(doctor_data: pd.DataFrame, top_n: int = 10) -> go.Figure:
    """
    生成医生风险排名图

    Args:
        doctor_data: 医生维度拒付率数据，需包含 '医生'、'拒付率'、'总结算数' 列
        top_n: 显示前N名

    Returns:
        Figure: Plotly 条形图
    """
    if doctor_data is None or len(doctor_data) == 0:
        fig = go.Figure()
        fig.add_annotation(text="暂无医生数据", x=0.5, y=0.5, showarrow=False)
        return fig

    if '医生' not in doctor_data.columns or '拒付率' not in doctor_data.columns:
        fig = go.Figure()
        fig.add_annotation(text="数据格式不正确", x=0.5, y=0.5, showarrow=False)
        return fig

    # 按拒付率降序排序，取前N名
    sorted_data = doctor_data.sort_values('拒付率', ascending=False).head(top_n)

    # 根据拒付率设置颜色（高风险红色，低风险绿色）
    colors = []
    for rate in sorted_data['拒付率']:
        if rate >= 30:
            colors.append('red')
        elif rate >= 15:
            colors.append('orange')
        else:
            colors.append('green')

    fig = go.Figure(data=[
        go.Bar(
            x=sorted_data['拒付率'],
            y=sorted_data['医生'],
            orientation='h',
            marker_color=colors,
            text=sorted_data['拒付率'].round(1),
            textposition='outside'
        )
    ])

    fig.update_layout(
        title=f'医生风险排名（Top {top_n}）',
        xaxis_title='拒付率 (%)',
        yaxis_title='医生',
        template='plotly_white',
        height=max(400, len(sorted_data) * 40),
        showlegend=False
    )

    return fig


def create_disease_risk_distribution(disease_data: pd.DataFrame, top_n: int = 15) -> go.Figure:
    """
    生成病种风险分布图（饼图+条形图组合）

    Args:
        disease_data: 病种维度拒付率数据，需包含 '病种'、'拒付率' 列
        top_n: 显示前N个病种

    Returns:
        Figure: Plotly 图表
    """
    if disease_data is None or len(disease_data) == 0:
        fig = go.Figure()
        fig.add_annotation(text="暂无病种数据", x=0.5, y=0.5, showarrow=False)
        return fig

    if '病种' not in disease_data.columns or '拒付率' not in disease_data.columns:
        fig = go.Figure()
        fig.add_annotation(text="数据格式不正确", x=0.5, y=0.5, showarrow=False)
        return fig

    # 按拒付率降序排序，取前N个
    sorted_data = disease_data.sort_values('拒付率', ascending=False).head(top_n)

    fig = make_subplots(
        rows=1, cols=2,
        specs=[[{"type": "bar"}, {"type": "pie"}]],
        subplot_titles=('病种拒付率排名', '高风险病种分布')
    )

    # 条形图：病种拒付率排名
    fig.add_trace(
        go.Bar(
            x=sorted_data['病种'],
            y=sorted_data['拒付率'],
            marker_color=sorted_data['拒付率'],
            marker_colorscale='RdYlGn_r',
            text=sorted_data['拒付率'].round(1),
            textposition='outside',
            name='拒付率'
        ),
        row=1, col=1
    )

    # 饼图：高风险病种分布（拒付率>=15%）
    high_risk = sorted_data[sorted_data['拒付率'] >= 15]
    if len(high_risk) > 0:
        fig.add_trace(
            go.Pie(
                labels=high_risk['病种'],
                values=high_risk['拒付率'],
                hole=0.3,
                textposition='inside',
                textinfo='label+percent'
            ),
            row=1, col=2
        )

    fig.update_layout(
        title='病种风险分布分析',
        template='plotly_white',
        height=400,
        showlegend=False
    )

    fig.update_xaxes(title_text='病种', row=1, col=1)
    fig.update_yaxes(title_text='拒付率 (%)', row=1, col=1)

    return fig


def create_time_comparison(df: pd.DataFrame, groupby_freq: str = 'W') -> go.Figure:
    """
    生成时间对比图（日/周/月趋势对比）

    Args:
        df: 原始 DataFrame，需包含 '日期' 和 '是否拒付' 列
        groupby_freq: 分组频率，'D'=日, 'W'=周, 'M'=月

    Returns:
        Figure: Plotly 多线对比图
    """
    if df is None or len(df) == 0:
        fig = go.Figure()
        fig.add_annotation(text="暂无时间数据", x=0.5, y=0.5, showarrow=False)
        return fig

    if '日期' not in df.columns:
        fig = go.Figure()
        fig.add_annotation(text="数据中缺少日期列", x=0.5, y=0.5, showarrow=False)
        return fig

    # 转换日期
    df = df.copy()
    df['日期'] = pd.to_datetime(df['日期'], errors='coerce')
    df = df.dropna(subset=['日期'])

    if len(df) == 0:
        fig = go.Figure()
        fig.add_annotation(text="日期数据无效", x=0.5, y=0.5, showarrow=False)
        return fig

    freq_map = {'D': '日', 'W': '周', 'M': '月'}
    freq_label = freq_map.get(groupby_freq, '周')

    # 按日期分组计算拒付率
    if groupby_freq == 'D':
        daily = df.groupby(df['日期'].dt.date).agg(
            总结算数=('是否拒付', 'count'),
            拒付数=('是否拒付', 'sum')
        ).reset_index()
    elif groupby_freq == 'W':
        daily = df.groupby(df['日期'].dt.to_period('W')).agg(
            总结算数=('是否拒付', 'count'),
            拒付数=('是否拒付', 'sum')
        ).reset_index()
        daily['日期'] = daily['日期'].astype(str)
    else:  # 'M'
        daily = df.groupby(df['日期'].dt.to_period('M')).agg(
            总结算数=('是否拒付', 'count'),
            拒付数=('是否拒付', 'sum')
        ).reset_index()
        daily['日期'] = daily['日期'].astype(str)

    daily['拒付率'] = (daily['拒付数'] / daily['总结算数'] * 100).round(2)

    fig = make_subplots(specs=[[{"secondary_y": True}]])

    # 拒付率折线
    fig.add_trace(
        go.Scatter(
            x=daily['日期'],
            y=daily['拒付率'],
            name='拒付率',
            line=dict(color='blue', width=2),
            mode='lines+markers',
            text=daily['拒付率'].round(1),
            textposition='top center'
        ),
        secondary_y=False
    )

    # 结算数量柱状图
    fig.add_trace(
        go.Bar(
            x=daily['日期'],
            y=daily['总结算数'],
            name='结算数量',
            marker_color='lightblue',
            opacity=0.6
        ),
        secondary_y=True
    )

    # 拒付数量折线
    fig.add_trace(
        go.Scatter(
            x=daily['日期'],
            y=daily['拒付数'],
            name='拒付数',
            line=dict(color='red', width=2, dash='dash'),
            mode='lines+markers'
        ),
        secondary_y=False
    )

    fig.update_layout(
        title=f'{freq_label}度趋势对比',
        xaxis_title='日期',
        template='plotly_white',
        height=400,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        ),
        barmode='group'
    )

    fig.update_yaxes(title_text="拒付率 (%) / 拒付数", secondary_y=False)
    fig.update_yaxes(title_text="结算数量", secondary_y=True)

    return fig


def create_insurance_type_comparison(insurance_data: pd.DataFrame) -> go.Figure:
    """
    生成医保类型差异对比图

    Args:
        insurance_data: 医保类型维度数据，需包含 '医保类型'、'拒付率'、'通过率'、'总结算数' 列

    Returns:
        Figure: Plotly 分组条形图
    """
    if insurance_data is None or len(insurance_data) == 0:
        fig = go.Figure()
        fig.add_annotation(text="暂无医保类型数据", x=0.5, y=0.5, showarrow=False)
        return fig

    required_cols = ['医保类型', '拒付率']
    if not all(col in insurance_data.columns for col in required_cols):
        fig = go.Figure()
        fig.add_annotation(text="数据格式不正确", x=0.5, y=0.5, showarrow=False)
        return fig

    sorted_data = insurance_data.sort_values('拒付率', ascending=False)

    # 准备数据
    insurance_types = sorted_data['医保类型'].tolist()
    denial_rates = sorted_data['拒付率'].tolist()
    approval_rates = sorted_data['通过率'].tolist() if '通过率' in sorted_data.columns else [100 - r for r in denial_rates]
    total_counts = sorted_data['总结算数'].tolist() if '总结算数' in sorted_data.columns else [0] * len(sorted_data)

    fig = make_subplots(
        rows=1, cols=2,
        specs=[[{"type": "bar"}, {"type": "bar"}]],
        subplot_titles=('各医保类型拒付率对比', '结算数量分布')
    )

    # 拒付率 vs 通过率 对比
    fig.add_trace(
        go.Bar(
            x=insurance_types,
            y=denial_rates,
            name='拒付率',
            marker_color='crimson',
            text=[f'{r:.1f}%' for r in denial_rates],
            textposition='outside'
        ),
        row=1, col=1
    )

    fig.add_trace(
        go.Bar(
            x=insurance_types,
            y=approval_rates,
            name='通过率',
            marker_color='seagreen',
            text=[f'{r:.1f}%' for r in approval_rates],
            textposition='outside'
        ),
        row=1, col=1
    )

    # 结算数量分布
    fig.add_trace(
        go.Bar(
            x=insurance_types,
            y=total_counts,
            name='结算数量',
            marker_color='steelblue',
            text=total_counts,
            textposition='outside'
        ),
        row=1, col=2
    )

    fig.update_layout(
        title='医保类型差异分析',
        template='plotly_white',
        height=400,
        barmode='group',
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        )
    )

    fig.update_xaxes(title_text='医保类型', row=1, col=1)
    fig.update_xaxes(title_text='医保类型', row=1, col=2)
    fig.update_yaxes(title_text='比率 (%)', row=1, col=1)
    fig.update_yaxes(title_text='结算数量', row=1, col=2)

    return fig


def create_weather_animation(denial_rates: List[float], dates: List[str]) -> go.Figure:
    """
    创建天气动画（用于展示趋势变化）

    Args:
        denial_rates: 拒付率列表
        dates: 日期列表

    Returns:
        Figure: 动画图表
    """
    frames = []
    for i, (rate, date) in enumerate(zip(denial_rates, dates)):
        frame = go.Frame(
            data=[
                go.Scatter(
                    x=[date],
                    y=[rate],
                    mode='markers',
                    marker=dict(
                        size=30,
                        color=rate,
                        colorscale='RdYlGn_r',
                        symbol='circle'
                    )
                )
            ],
            name=str(i)
        )
        frames.append(frame)

    fig = go.Figure(
        data=[
            go.Scatter(
                x=[dates[0]],
                y=[denial_rates[0]],
                mode='markers+lines',
                marker=dict(size=20, color=denial_rates[0], colorscale='RdYlGn_r')
            )
        ],
        frames=frames
    )

    fig.update_layout(
        title="拒付率天气变化动画",
        xaxis_title="日期",
        yaxis_title="拒付率 (%)",
        updatemenus=[
            dict(
                type="buttons",
                showactive=False,
                y=0,
                x=0.1,
                xanchor="right",
                buttons=[
                    dict(label="▶ 播放",
                         method="animate",
                         args=[None, {"frame": {"duration": 500, "redraw": True},
                                      "fromcurrent": True}]),
                    dict(label="⏸ 暂停",
                         method="animate",
                         args=[[None], {"frame": {"duration": 0, "redraw": False},
                                        "mode": "immediate"}])
                ]
            )
        ]
    )

    return fig
