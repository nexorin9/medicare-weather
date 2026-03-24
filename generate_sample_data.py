"""
生成医保结算示例数据
用于演示和测试 Medicare Weather Forecast 系统
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

# 设置随机种子以保证可复现性
np.random.seed(42)
random.seed(42)

# 数据配置
DEPARTMENTS = ['心内科', '神经内科', '呼吸内科', '消化内科', '骨科']
DOCTORS = ['张医生', '李医生', '王医生', '刘医生', '陈医生', '赵医生', '孙医生', '周医生', '吴医生', '郑医生']
DISEASES = [
    '高血压', '冠心病', '心律失常', '心力衰竭', '脑梗死',
    '头痛', '眩晕', '肺炎', '慢性阻塞性肺疾病', '支气管哮喘',
    '胃炎', '消化性溃疡', '胆囊炎', '阑尾炎', '结肠炎',
    '骨折', '腰椎间盘突出', '颈椎病', '类风湿性关节炎', '糖尿病'
]
INSURANCE_TYPES = ['职工医保', '居民医保', '新农合']

# 审核结果配置（不同科室拒付率不同）
DEPT_DENIAL_RATES = {
    '心内科': 0.15,    # 15% 拒付率
    '神经内科': 0.18,  # 18%
    '呼吸内科': 0.12,  # 12%
    '消化内科': 0.10,  # 10%
    '骨科': 0.22       # 22% (骨科材料费高，拒付率高)
}


def generate_records_for_date(date, num_records=50):
    """生成某一天的结算记录"""
    records = []
    for _ in range(num_records):
        dept = random.choice(DEPARTMENTS)
        doctor = random.choice(DOCTORS)
        disease = random.choice(DISEASES)
        insurance = random.choice(INSURANCE_TYPES)

        # 根据科室确定费用范围
        if dept == '骨科':
            fee = np.random.lognormal(8.5, 0.8)  # 骨科费用较高
        elif dept in ['心内科', '神经内科']:
            fee = np.random.lognormal(7.5, 0.7)  # 心脑血管费用中等偏高
        else:
            fee = np.random.lognormal(6.8, 0.6)  # 普通内科费用

        fee = round(fee, 2)

        # 根据科室拒付率决定审核结果
        denial_rate = DEPT_DENIAL_RATES[dept]
        is_denial = np.random.random() < denial_rate

        if is_denial:
            # 拒付记录
            result_options = ['拒付', '不通过', '拒绝']
            result = random.choice(result_options)
        else:
            # 通过记录
            result = '通过'

        records.append({
            '日期': date,
            '科室': dept,
            '医生': doctor,
            '病种': disease,
            '费用': fee,
            '医保类型': insurance,
            '审核结果': result
        })

    return records


def generate_sample_data(days=30, records_per_day=50):
    """生成示例数据"""
    start_date = datetime(2026, 3, 1)
    all_records = []

    for day_offset in range(days):
        date = start_date + timedelta(days=day_offset)

        # 每天记录数有波动
        day_records = random.randint(int(records_per_day * 0.8), int(records_per_day * 1.2))
        records = generate_records_for_date(date, day_records)
        all_records.extend(records)

    df = pd.DataFrame(all_records)

    # 打乱顺序
    df = df.sample(frac=1).reset_index(drop=True)

    return df


def main():
    print("正在生成医保结算示例数据...")

    # 生成30天数据
    df = generate_sample_data(days=30, records_per_day=50)

    # 保存为 Excel
    output_path = 'data/medicare_sample.xlsx'
    df.to_excel(output_path, index=False, sheet_name='结算明细')

    print(f"已生成 {len(df)} 条结算记录")
    print(f"数据时间范围: {df['日期'].min()} 至 {df['日期'].max()}")
    print(f"涵盖科室: {', '.join(df['科室'].unique())}")
    print(f"涵盖医生: {len(df['医生'].unique())} 名")
    print(f"涵盖病种: {len(df['病种'].unique())} 种")
    print(f"\n各科室拒付率统计:")
    denial_stats = df.groupby('科室').agg(
        总结算数=('审核结果', 'count'),
        拒付数=('审核结果', lambda x: sum('拒付' in str(s) or '不通过' in str(s) for s in x))
    )
    denial_stats['拒付率'] = (denial_stats['拒付数'] / denial_stats['总结算数'] * 100).round(2)
    print(denial_stats)
    print(f"\n数据已保存至: {output_path}")

    return df


if __name__ == '__main__':
    main()