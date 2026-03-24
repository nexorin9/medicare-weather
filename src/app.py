"""
Flask Web 应用入口
提供上传结算文件、生成天气报告、返回可视化图表等功能
"""
import os
import json
import tempfile
from pathlib import Path
from datetime import datetime

from flask import Flask, request, render_template, send_file, jsonify
from flask_cors import CORS

from src.loader import load_settlement, calculate_denial_rates, DataValidationError
from src.weather_mapper import (
    denial_rate_to_precipitation,
    approval_rate_to_pressure,
    calculate_fraud_score,
    generate_weather_description,
    weather_to_risk_level,
    WeatherMappingError
)
from src.predictor import TrendPredictor, calculate_denial_trend, PredictionError
from src.visualizer import WeatherChartGenerator, create_doctor_risk_ranking, create_disease_risk_distribution, create_time_comparison, create_insurance_type_comparison
from src.llm_client import LLMClient
from src.exporter import (
    generate_denial_details_excel,
    generate_summary_csv,
    generate_html_report,
    ExportError
)


app = Flask(__name__,
            template_folder=os.path.join(os.path.dirname(__file__), '..', 'templates'),
            static_folder=os.path.join(os.path.dirname(__file__), '..', 'static'))
CORS(app)

# 全局配置
UPLOAD_FOLDER = tempfile.mkdtemp()
ALLOWED_EXTENSIONS = {'xlsx', 'xls', 'csv'}
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

# 全局组件
chart_generator = WeatherChartGenerator()
llm_client = LLMClient()


def allowed_file(filename: str) -> bool:
    """检查文件扩展名是否允许"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.errorhandler(DataValidationError)
def handle_data_validation_error(e):
    """处理数据验证错误"""
    return jsonify({
        'error': '数据验证失败',
        'detail': str(e),
        'hint': '请检查上传的文件格式和内容是否符合要求'
    }), 400


@app.errorhandler(WeatherMappingError)
def handle_weather_mapping_error(e):
    """处理天气映射错误"""
    return jsonify({
        'error': '天气指标计算失败',
        'detail': str(e),
        'hint': '数据格式可能不符合预期，请联系开发人员'
    }), 500


@app.errorhandler(PredictionError)
def handle_prediction_error(e):
    """处理预测错误"""
    return jsonify({
        'error': '预测分析失败',
        'detail': str(e),
        'hint': '请确保数据量足够（至少10条记录）'
    }), 400


@app.errorhandler(ExportError)
def handle_export_error(e):
    """处理导出错误"""
    return jsonify({
        'error': '导出失败',
        'detail': str(e),
        'hint': '请检查数据是否有效或联系技术支持'
    }), 500


@app.route('/')
def index():
    """首页：文件上传"""
    return render_template('index.html')


@app.route('/upload', methods=['POST'])
def upload():
    """处理文件上传"""
    if 'file' not in request.files:
        return jsonify({'error': '没有文件'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': '没有选择文件'}), 400

    if file and allowed_file(file.filename):
        # 保存文件
        filename = file.filename
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        # 处理数据
        try:
            df = load_settlement(filepath)
            rates = calculate_denial_rates(df)

            return jsonify({
                'success': True,
                'filename': filename,
                'records': len(df),
                'dimensions': list(rates.keys())
            })
        except DataValidationError as e:
            return jsonify({
                'error': '数据验证失败',
                'detail': str(e),
                'hint': '请检查文件是否包含正确的数据列'
            }), 400
        except Exception as e:
            return jsonify({
                'error': '文件处理失败',
                'detail': str(e),
                'hint': '请尝试重新上传或联系技术支持'
            }), 500

    return jsonify({'error': '不支持的文件格式，仅支持 .xlsx, .xls, .csv'}), 400


@app.route('/analyze', methods=['POST'])
def analyze():
    """执行分析"""
    data = request.get_json()
    filename = data.get('filename')
    days = data.get('days', 7)

    if not filename:
        return jsonify({'error': '缺少文件名'}), 400

    if not isinstance(days, int) or days <= 0 or days > 365:
        return jsonify({
            'error': '预测天数参数无效',
            'detail': f'预测天数必须为 1-365 之间的整数，当前值: {days}'
        }), 400

    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if not os.path.exists(filepath):
        return jsonify({'error': '文件不存在，请重新上传'}), 404

    try:
        # 加载数据
        df = load_settlement(filepath)

        # 计算各维度拒付率
        rates = calculate_denial_rates(df)

        # 计算天气指标
        overall_denial = df['是否拒付'].mean() * 100 if '是否拒付' in df.columns else 0
        precipitation = denial_rate_to_precipitation(overall_denial)
        pressure = approval_rate_to_pressure(100 - overall_denial)
        fraud_score = calculate_fraud_score(df)
        risk_level, risk_desc = weather_to_risk_level(precipitation, pressure, fraud_score)

        weather_data = {
            'precipitation': precipitation,
            'pressure': pressure,
            'wind_level': fraud_score,
            'risk_level': risk_desc,
            'total_records': len(df),
            'overall_denial': overall_denial
        }

        # 趋势分析
        trend_info = calculate_denial_trend(df)

        # 预测
        predictor = TrendPredictor(min_samples=10)
        try:
            predictor.fit(df)
            forecast = predictor.predict(days)
            # 将置信度信息添加到 trend_info 用于 LLM 报告
            trend_info['confidence'] = forecast.get('confidence', 0)
            trend_info['confidence_intervals'] = forecast.get('confidence_intervals', [])
        except PredictionError as e:
            forecast = {'error': str(e)}
        except Exception as e:
            forecast = {'error': f'预测失败: {str(e)}'}

        # 生成报告
        weather_desc = generate_weather_description(weather_data)
        if llm_client.is_available():
            llm_report = llm_client.generate_weather_report(weather_data, trend_info)
        else:
            llm_report = llm_client._generate_mock_report(weather_data, trend_info)

        # 生成图表
        charts = {}

        # 科室风险热力图
        if '科室' in rates:
            charts['dept_heatmap'] = chart_generator.create_risk_heatmap(
                rates['科室'], '科室'
            ).to_html(full_html=False)

        # 趋势图
        if '时间' in rates:
            charts['trend'] = chart_generator.create_trend_line(
                rates['时间'], days
            ).to_html(full_html=False)

        # 概览图
        if '科室' in rates:
            overview_df = rates['科室'].copy()
            overview_df.columns = ['科室', '总结算数', '拒付数', '总费用', '拒付率', '通过率']
            charts['overview'] = chart_generator.create_weather_map_overview(
                overview_df
            ).to_html(full_html=False)

        return jsonify({
            'success': True,
            'weather_data': weather_data,
            'trend': trend_info,
            'forecast': forecast,
            'report': llm_report,
            'charts': charts
        })

    except DataValidationError as e:
        return jsonify({
            'error': '数据验证失败',
            'detail': str(e),
            'hint': '请检查上传的文件是否包含正确的数据'
        }), 400
    except WeatherMappingError as e:
        return jsonify({
            'error': '天气指标计算失败',
            'detail': str(e),
            'hint': '数据格式不符合预期，请联系开发人员'
        }), 500
    except Exception as e:
        import traceback
        return jsonify({
            'error': '分析过程发生错误',
            'detail': str(e),
            'hint': '请尝试使用更少的数据或联系技术支持'
        }), 500


@app.route('/api/weather_summary', methods=['GET'])
def weather_summary():
    """返回 JSON 格式的天气数据摘要"""
    filename = request.args.get('filename')
    if not filename:
        return jsonify({'error': '缺少文件名'}), 400

    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if not os.path.exists(filepath):
        return jsonify({'error': '文件不存在，请重新上传'}), 404

    try:
        df = load_settlement(filepath)
        rates = calculate_denial_rates(df)

        overall_denial = df['是否拒付'].mean() * 100 if '是否拒付' in df.columns else 0

        return jsonify({
            'precipitation': denial_rate_to_precipitation(overall_denial),
            'pressure': approval_rate_to_pressure(100 - overall_denial),
            'overall_denial': round(overall_denial, 2),
            'total_records': len(df),
            'dimensions': {k: len(v) for k, v in rates.items()}
        })

    except DataValidationError as e:
        return jsonify({'error': '数据验证失败', 'detail': str(e)}), 400
    except WeatherMappingError as e:
        return jsonify({'error': '天气指标计算失败', 'detail': str(e)}), 500
    except Exception as e:
        return jsonify({'error': '获取天气摘要失败', 'detail': str(e)}), 500


@app.route('/api/department_radar', methods=['GET'])
def department_radar():
    """返回科室雷达图数据"""
    filename = request.args.get('filename')
    dept_name = request.args.get('department')

    if not filename or not dept_name:
        return jsonify({'error': '缺少参数'}), 400

    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if not os.path.exists(filepath):
        return jsonify({'error': '文件不存在，请重新上传'}), 404

    try:
        df = load_settlement(filepath)
        rates = calculate_denial_rates(df)

        if '科室' not in rates:
            return jsonify({'error': '数据中没有科室维度'}), 400

        dept_data = rates['科室']
        dept_row = dept_data[dept_data['科室'] == dept_name]

        if len(dept_row) == 0:
            return jsonify({'error': f'未找到科室: {dept_name}'}), 404

        # 构建雷达图数据
        radar_data = {
            'name': dept_name,
            'denial_rate': float(dept_row['拒付率'].values[0]),
            'fee_anomaly': 30,  # 简化计算
            'fraud_risk': 20,
            'trend_worsening': 40,
            'low_approval': float(dept_row['拒付率'].values[0])
        }

        return jsonify(radar_data)

    except DataValidationError as e:
        return jsonify({'error': '数据验证失败', 'detail': str(e)}), 400
    except Exception as e:
        return jsonify({'error': '获取科室雷达图数据失败', 'detail': str(e)}), 500


@app.route('/api/doctor_ranking', methods=['GET'])
def doctor_ranking():
    """返回医生风险排名图"""
    filename = request.args.get('filename')
    top_n = request.args.get('top_n', 10, type=int)

    if not filename:
        return jsonify({'error': '缺少文件名'}), 400

    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if not os.path.exists(filepath):
        return jsonify({'error': '文件不存在，请重新上传'}), 404

    try:
        df = load_settlement(filepath)
        rates = calculate_denial_rates(df)

        if '医生' not in rates:
            return jsonify({'error': '数据中没有医生维度'}), 400

        doctor_data = rates['医生']
        chart = create_doctor_risk_ranking(doctor_data, top_n=top_n)

        return jsonify({
            'chart': chart.to_html(full_html=False)
        })

    except DataValidationError as e:
        return jsonify({'error': '数据验证失败', 'detail': str(e)}), 400
    except Exception as e:
        return jsonify({'error': '获取医生排名失败', 'detail': str(e)}), 500


@app.route('/api/disease_distribution', methods=['GET'])
def disease_distribution():
    """返回病种风险分布图"""
    filename = request.args.get('filename')
    top_n = request.args.get('top_n', 15, type=int)

    if not filename:
        return jsonify({'error': '缺少文件名'}), 400

    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if not os.path.exists(filepath):
        return jsonify({'error': '文件不存在，请重新上传'}), 404

    try:
        df = load_settlement(filepath)
        rates = calculate_denial_rates(df)

        if '病种' not in rates:
            return jsonify({'error': '数据中没有病种维度'}), 400

        disease_data = rates['病种']
        chart = create_disease_risk_distribution(disease_data, top_n=top_n)

        return jsonify({
            'chart': chart.to_html(full_html=False)
        })

    except DataValidationError as e:
        return jsonify({'error': '数据验证失败', 'detail': str(e)}), 400
    except Exception as e:
        return jsonify({'error': '获取病种分布失败', 'detail': str(e)}), 500


@app.route('/api/time_comparison', methods=['GET'])
def time_comparison():
    """返回时间对比图"""
    filename = request.args.get('filename')
    freq = request.args.get('freq', 'W')  # D=日, W=周, M=月

    if not filename:
        return jsonify({'error': '缺少文件名'}), 400

    if freq not in ['D', 'W', 'M']:
        return jsonify({'error': 'freq 参数无效，仅支持 D/W/M'}), 400

    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if not os.path.exists(filepath):
        return jsonify({'error': '文件不存在，请重新上传'}), 404

    try:
        df = load_settlement(filepath)
        chart = create_time_comparison(df, groupby_freq=freq)

        return jsonify({
            'chart': chart.to_html(full_html=False)
        })

    except DataValidationError as e:
        return jsonify({'error': '数据验证失败', 'detail': str(e)}), 400
    except Exception as e:
        return jsonify({'error': '获取时间对比失败', 'detail': str(e)}), 500


@app.route('/api/insurance_comparison', methods=['GET'])
def insurance_comparison():
    """返回医保类型对比图"""
    filename = request.args.get('filename')

    if not filename:
        return jsonify({'error': '缺少文件名'}), 400

    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if not os.path.exists(filepath):
        return jsonify({'error': '文件不存在，请重新上传'}), 404

    try:
        df = load_settlement(filepath)
        rates = calculate_denial_rates(df)

        if '医保类型' not in rates:
            return jsonify({'error': '数据中没有医保类型维度'}), 400

        insurance_data = rates['医保类型']
        chart = create_insurance_type_comparison(insurance_data)

        return jsonify({
            'chart': chart.to_html(full_html=False)
        })

    except DataValidationError as e:
        return jsonify({'error': '数据验证失败', 'detail': str(e)}), 400
    except Exception as e:
        return jsonify({'error': '获取医保类型对比失败', 'detail': str(e)}), 500


@app.route('/download_report', methods=['GET'])
def download_report():
    """提供 HTML 报告下载"""
    filename = request.args.get('filename')
    if not filename:
        return jsonify({'error': '缺少文件名'}), 400

    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if not os.path.exists(filepath):
        return jsonify({'error': '文件不存在，请重新上传'}), 404

    # 生成报告 HTML
    try:
        df = load_settlement(filepath)
        rates = calculate_denial_rates(df)

        overall_denial = df['是否拒付'].mean() * 100 if '是否拒付' in df.columns else 0

        weather_data = {
            'precipitation': denial_rate_to_precipitation(overall_denial),
            'pressure': approval_rate_to_pressure(100 - overall_denial),
        }

        import pandas as pd

        dept_table = rates.get('科室', pd.DataFrame()).to_html() if '科室' in rates else '<p>无数据</p>'

        report_html = f"""
        <html>
        <head><title>医保审核天气报告</title></head>
        <body>
        <h1>医保审核天气报告</h1>
        <p>生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        <h2>概览</h2>
        <p>降水概率(拒付率): {weather_data['precipitation']}%</p>
        <p>气压(通过率): {weather_data['pressure']} hPa</p>
        <h2>科室明细</h2>
        {dept_table}
        </body>
        </html>
        """

        report_path = os.path.join(app.config['UPLOAD_FOLDER'], 'report.html')
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(report_html)

        return send_file(report_path, as_attachment=True, download_name='weather_report.html')

    except DataValidationError as e:
        return jsonify({'error': '数据验证失败', 'detail': str(e)}), 400
    except Exception as e:
        return jsonify({'error': '生成报告失败', 'detail': str(e)}), 500


@app.route('/export/excel', methods=['GET'])
def export_excel():
    """导出拒付明细 Excel"""
    filename = request.args.get('filename')
    if not filename:
        return jsonify({'error': '缺少文件名'}), 400

    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if not os.path.exists(filepath):
        return jsonify({'error': '文件不存在，请重新上传'}), 404

    try:
        df = load_settlement(filepath)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_path = os.path.join(app.config['UPLOAD_FOLDER'], f'denial_details_{timestamp}.xlsx')

        generate_denial_details_excel(df, output_path)

        return send_file(output_path, as_attachment=True, download_name=f'拒付明细_{timestamp}.xlsx')

    except ExportError as e:
        return jsonify({'error': '导出失败', 'detail': str(e)}), 500
    except DataValidationError as e:
        return jsonify({'error': '数据验证失败', 'detail': str(e)}), 400
    except Exception as e:
        return jsonify({'error': '导出 Excel 失败', 'detail': str(e)}), 500


@app.route('/export/csv', methods=['GET'])
def export_csv():
    """导出拒付率汇总 CSV"""
    filename = request.args.get('filename')
    if not filename:
        return jsonify({'error': '缺少文件名'}), 400

    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if not os.path.exists(filepath):
        return jsonify({'error': '文件不存在，请重新上传'}), 404

    try:
        df = load_settlement(filepath)
        rates = calculate_denial_rates(df)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_path = os.path.join(app.config['UPLOAD_FOLDER'], f'denial_summary_{timestamp}.csv')

        generate_summary_csv(rates, output_path)

        return send_file(output_path, as_attachment=True, download_name=f'拒付率汇总_{timestamp}.csv')

    except ExportError as e:
        return jsonify({'error': '导出失败', 'detail': str(e)}), 500
    except DataValidationError as e:
        return jsonify({'error': '数据验证失败', 'detail': str(e)}), 400
    except Exception as e:
        return jsonify({'error': '导出 CSV 失败', 'detail': str(e)}), 500


@app.route('/export/pdf', methods=['GET'])
def export_pdf():
    """导出 PDF 格式天气报告"""
    filename = request.args.get('filename')
    if not filename:
        return jsonify({'error': '缺少文件名'}), 400

    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if not os.path.exists(filepath):
        return jsonify({'error': '文件不存在，请重新上传'}), 404

    try:
        df = load_settlement(filepath)
        rates = calculate_denial_rates(df)

        overall_denial = df['是否拒付'].mean() * 100 if '是否拒付' in df.columns else 0

        weather_data = {
            'precipitation': denial_rate_to_precipitation(overall_denial),
            'pressure': approval_rate_to_pressure(100 - overall_denial),
            'wind_level': 20,
            'risk_level': '未知'
        }

        # 生成 AI 报告
        if llm_client.is_available():
            trend_info = calculate_denial_trend(df)
            weather_desc = generate_weather_description(weather_data)
            llm_report = llm_client.generate_weather_report(weather_data, trend_info)
        else:
            llm_report = llm_client._generate_mock_report(weather_data, {})

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        html_path = os.path.join(app.config['UPLOAD_FOLDER'], f'report_{timestamp}.html')
        pdf_path = os.path.join(app.config['UPLOAD_FOLDER'], f'weather_report_{timestamp}.pdf')

        # 先生成 HTML
        generate_html_report(weather_data, rates, llm_report, html_path)

        # 再转换为 PDF
        from src.exporter import export_pdf_report
        export_pdf_report(open(html_path, 'r', encoding='utf-8').read(), pdf_path)

        # 删除临时 HTML 文件
        os.remove(html_path)

        return send_file(pdf_path, as_attachment=True, download_name=f'天气风险报告_{timestamp}.pdf')

    except ExportError as e:
        return jsonify({'error': '导出失败', 'detail': str(e)}), 500
    except DataValidationError as e:
        return jsonify({'error': '数据验证失败', 'detail': str(e)}), 400
    except Exception as e:
        return jsonify({'error': '导出 PDF 失败', 'detail': str(e)}), 500


@app.errorhandler(404)
def not_found(e):
    """404错误处理"""
    return jsonify({
        'error': '页面不存在',
        'hint': '请检查您访问的 URL 是否正确'
    }), 404


@app.errorhandler(500)
def server_error(e):
    """500错误处理"""
    return jsonify({
        'error': '服务器内部错误',
        'hint': '请稍后重试或联系技术支持'
    }), 500


@app.errorhandler(Exception)
def handle_exception(e):
    """全局异常处理"""
    return jsonify({
        'error': '发生未知错误',
        'detail': str(e),
        'hint': '请尝试重新操作或联系技术支持'
    }), 500


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
