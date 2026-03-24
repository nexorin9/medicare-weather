"""
医保拒付天气预报 - 主入口脚本
命令行使用方式
"""
import argparse
import os
import sys
from pathlib import Path
from datetime import datetime

# 添加 src 目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from loader import load_settlement, calculate_denial_rates
from weather_mapper import (
    denial_rate_to_precipitation,
    approval_rate_to_pressure,
    fraud_risk_to_wind,
    calculate_fraud_score,
    generate_weather_description,
    weather_to_risk_level
)
from predictor import TrendPredictor, calculate_denial_trend
from visualizer import WeatherChartGenerator
from llm_client import LLMClient


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description='医保拒付天气预报 - 将医保审核风险可视化为天气报告',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python main.py --file data/medicare_sample.xlsx
  python main.py --file data/medicare_sample.xlsx --output reports/
  python main.py --file data/medicare_sample.xlsx --days 30
  python main.py --file data/medicare_sample.xlsx --no-llm
        """
    )

    parser.add_argument(
        '--file', '-f',
        required=True,
        help='医保结算文件路径 (.xlsx, .xls, .csv)'
    )

    parser.add_argument(
        '--output', '-o',
        default='./output',
        help='输出目录路径 (默认: ./output)'
    )

    parser.add_argument(
        '--days', '-d',
        type=int,
        default=7,
        help='预测天数 (默认: 7)'
    )

    parser.add_argument(
        '--no-llm',
        action='store_true',
        help='跳过 LLM 生成，使用模拟报告'
    )

    parser.add_argument(
        '--llm-provider',
        choices=['openai', 'claude'],
        default='openai',
        help='LLM 提供商 (默认: openai)'
    )

    parser.add_argument(
        '--dimension', '-dim',
        choices=['科室', '医生', '病种', '医保类型'],
        default='科室',
        help='分析维度 (默认: 科室)'
    )

    return parser.parse_args()


def ensure_output_dir(output_dir):
    """确保输出目录存在"""
    Path(output_dir).mkdir(parents=True, exist_ok=True)


def main():
    """主函数"""
    args = parse_args()

    # 验证输入文件
    if not os.path.exists(args.file):
        print(f"错误: 文件不存在 - {args.file}")
        sys.exit(1)

    # 确保输出目录
    ensure_output_dir(args.output)

    print("=" * 60)
    print("医保拒付天气预报")
    print("=" * 60)
    print(f"输入文件: {args.file}")
    print(f"输出目录: {args.output}")
    print(f"预测天数: {args.days}")
    print(f"LLM 模式: {'模拟报告' if args.no_llm else args.llm_provider}")
    print("-" * 60)

    # 1. 加载数据
    print("\n[1/6] 加载结算数据...")
    try:
        df = load_settlement(args.file)
        print(f"  加载成功: {len(df)} 条记录")
    except Exception as e:
        print(f"  加载失败: {e}")
        sys.exit(1)

    # 2. 计算拒付率
    print("\n[2/6] 计算各维度拒付率...")
    try:
        denial_rates = calculate_denial_rates(df)
        print(f"  计算完成: {len(denial_rates)} 个维度")
        for dim, data in denial_rates.items():
            print(f"    - {dim}: {len(data)} 条记录")
    except Exception as e:
        print(f"  计算失败: {e}")
        sys.exit(1)

    # 3. 天气映射
    print("\n[3/6] 天气隐喻映射...")
    try:
        dept_data = denial_rates.get(args.dimension, denial_rates.get('科室'))
        if dept_data is None or len(dept_data) == 0:
            print("  错误: 没有可用的数据进行天气映射")
            sys.exit(1)

        # 计算整体天气指标
        avg_denial = dept_data['拒付率'].mean()
        avg_approval = dept_data['通过率'].mean()
        fraud_score = calculate_fraud_score(df)

        precipitation = denial_rate_to_precipitation(avg_denial)
        pressure = approval_rate_to_pressure(avg_approval)
        wind_level, wind_desc = fraud_risk_to_wind(fraud_score)
        risk_level, risk_desc = weather_to_risk_level(precipitation, pressure, wind_level)

        weather_data = {
            'precipitation': precipitation,
            'pressure': pressure,
            'wind_level': wind_level,
            'wind_desc': wind_desc,
            'risk_level': risk_level,
            'risk_desc': risk_desc,
            'avg_denial': avg_denial,
            'avg_approval': avg_approval,
            'fraud_score': fraud_score
        }

        print(f"  降水概率(拒付率): {precipitation:.1f}%")
        print(f"  气压(通过率): {pressure:.1f} hPa")
        print(f"  风力(欺诈风险): {wind_level}级 ({wind_desc})")
        print(f"  综合风险: {risk_desc}")

    except Exception as e:
        print(f"  映射失败: {e}")
        sys.exit(1)

    # 4. 趋势预测
    print("\n[4/6] 趋势预测...")
    try:
        predictor = TrendPredictor(min_samples=10)
        time_data = denial_rates.get('时间')

        if time_data is not None and len(time_data) >= 10:
            predictor.fit(df, dimension='日期')
            trend_result = predictor.predict(args.days)
            trend_confidence = predictor.get_trend_confidence()
            print(f"  预测 {args.days} 天趋势: {trend_result['trend']}")
            print(f"  预测置信度: {trend_confidence * 100:.1f}%")
        else:
            # 使用简化趋势计算
            trend_result = calculate_denial_trend(df, window=7)
            trend_confidence = 0.5
            print(f"  趋势: {trend_result['trend']}")

        trend_data = {
            'trend': trend_result.get('trend', 'unknown'),
            'confidence': trend_confidence * 100 if isinstance(trend_confidence, float) else trend_confidence
        }

    except Exception as e:
        print(f"  预测失败: {e}")
        trend_data = {'trend': 'unknown', 'confidence': 0}

    # 5. 生成图表
    print("\n[5/6] 生成可视化图表...")
    try:
        chart_gen = WeatherChartGenerator()
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

        # 生成热力图
        heatmap_file = os.path.join(args.output, f'heatmap_{timestamp}.html')
        heatmap = chart_gen.create_risk_heatmap(dept_data, dimension=args.dimension)
        chart_gen.export_html(heatmap, heatmap_file)
        print(f"  热力图: {heatmap_file}")

        # 生成趋势图
        trend_file = os.path.join(args.output, f'trend_{timestamp}.html')
        if time_data is not None:
            trend = chart_gen.create_trend_line(df, days=args.days)
            chart_gen.export_html(trend, trend_file)
            print(f"  趋势图: {trend_file}")

        # 生成全局概览图
        overview_file = os.path.join(args.output, f'overview_{timestamp}.html')
        overview = chart_gen.create_weather_map_overview(dept_data)
        chart_gen.export_html(overview, overview_file)
        print(f"  全局概览: {overview_file}")

    except Exception as e:
        print(f"  图表生成失败: {e}")

    # 6. 生成报告
    print("\n[6/6] 生成天气报告...")
    try:
        if args.no_llm:
            llm_client = None
            print("  使用模拟报告 (--no-llm 模式)")
        else:
            llm_client = LLMClient(provider=args.llm_provider)
            if not llm_client.is_available():
                print("  警告: LLM API 不可用，使用模拟报告")
            else:
                print(f"  使用 {args.llm_provider} API")

        # 生成综合报告
        weather_desc = generate_weather_description(weather_data)

        if llm_client and llm_client.is_available():
            report = llm_client.generate_weather_report(weather_data, trend_data)
        else:
            # 模拟报告
            report = f"""【医保审核天气日报】

今日概况：
{weather_desc}

风险数据：
- 降水概率（拒付率）: {precipitation:.1f}%
- 气压（通过率）: {pressure:.1f} hPa
- 风力等级（欺诈风险）: {wind_level}级 ({wind_desc})
- 综合风险等级: {risk_desc}

趋势预测：
- 趋势: {trend_data['trend']}
- 预测置信度: {trend_data['confidence']:.1f}%

（此为模拟报告，配置 API Key 可获取更精准的分析）
"""

        # 保存报告
        report_file = os.path.join(args.output, f'report_{timestamp}.txt')
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"  报告: {report_file}")

        # 生成科室预警
        if args.dimension in denial_rates:
            high_risk = dept_data.nlargest(3, '拒付率')
            alerts = []
            for _, row in high_risk.iterrows():
                dept_weather = {
                    'name': row.get(args.dimension, '未知'),
                    'denial_rate': row['拒付率'],
                    'total': row['总结算数'],
                    'denials': row['拒付数']
                }
                if llm_client and llm_client.is_available():
                    alert = llm_client.generate_department_alert(dept_weather)
                else:
                    alert = f"【{dept_weather['name']}】预警：拒付率 {dept_weather['denial_rate']}%，拒付 {dept_weather['denials']} 笔"
                alerts.append(alert)

            alert_file = os.path.join(args.output, f'alerts_{timestamp}.txt')
            with open(alert_file, 'w', encoding='utf-8') as f:
                f.write('\n\n'.join(alerts))
            print(f"  科室预警: {alert_file}")

    except Exception as e:
        print(f"  报告生成失败: {e}")

    # 完成
    print("\n" + "=" * 60)
    print("分析完成!")
    print(f"所有输出已保存到: {args.output}")
    print("=" * 60)

    # 返回非零退出码表示错误
    return 0


if __name__ == '__main__':
    sys.exit(main())