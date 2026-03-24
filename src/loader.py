"""
医保结算数据加载模块
支持 Excel/CSV 格式，自动识别列名，聚合计算各维度拒付率
"""
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Optional, Dict, List


class DataValidationError(Exception):
    """数据验证异常"""
    pass


def load_settlement(file_path: str) -> pd.DataFrame:
    """
    读取医保结算明细文件

    Args:
        file_path: Excel (.xlsx) 或 CSV 文件路径

    Returns:
        DataFrame: 标准化的结算数据

    Raises:
        DataValidationError: 文件不存在、格式错误或缺少必需列
    """
    path = Path(file_path)

    # 检查文件是否存在
    if not path.exists():
        raise DataValidationError(f"文件不存在: {file_path}")

    # 检查文件是否为空
    if path.stat().st_size == 0:
        raise DataValidationError("文件为空，请选择包含数据的文件")

    suffix = path.suffix.lower()

    # 检查文件格式
    if suffix not in ['.xlsx', '.xls', '.csv']:
        raise DataValidationError(
            f"不支持的文件格式: {suffix}，仅支持 .xlsx, .xls, .csv"
        )

    try:
        if suffix == '.xlsx' or suffix == '.xls':
            df = pd.read_excel(file_path)
        elif suffix == '.csv':
            df = pd.read_csv(file_path)
    except Exception as e:
        raise DataValidationError(f"文件读取失败: {str(e)}")

    # 检查是否为空表
    if df.empty:
        raise DataValidationError("文件中没有数据")

    # 标准化列名
    df = _normalize_columns(df)

    # 检查必需列
    _validate_required_columns(df)

    # 数据清洗
    df = _clean_data(df)

    return df


def _validate_required_columns(df: pd.DataFrame) -> None:
    """
    验证必需列是否存在

    Raises:
        DataValidationError: 缺少必需列
    """
    # 至少需要有一个维度列和审核结果列
    has_dimension = any(col in df.columns for col in ['科室', '医生', '病种', '医保类型'])
    has_result = '审核结果' in df.columns or '是否拒付' in df.columns

    if not has_dimension:
        raise DataValidationError(
            "文件中缺少必需的维度列（科室、医生、病种、医保类型中的至少一个）"
        )

    if not has_result:
        raise DataValidationError(
            "文件中缺少审核结果列，无法进行拒付分析"
        )


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    自动识别并标准化列名
    兼容不同HIS系统导出的列名差异
    """
    column_mapping = {}

    # 科室名识别
    dept_keywords = ['科室', '部门', '病区', '区', 'unit', 'dept', 'department']
    for col in df.columns:
        col_lower = str(col).lower()
        if any(kw in col_lower for kw in dept_keywords):
            column_mapping[col] = '科室'

    # 医生名识别
    doctor_keywords = ['医生', '医师', '护士', '大夫', 'doctor', 'physician', 'nurse']
    for col in df.columns:
        col_lower = str(col).lower()
        if any(kw in col_lower for kw in doctor_keywords):
            column_mapping[col] = '医生'

    # 病种识别
    disease_keywords = ['病种', '疾病', '诊断', '病名', 'disease', 'diagnosis', 'icd']
    for col in df.columns:
        col_lower = str(col).lower()
        if any(kw in col_lower for kw in disease_keywords):
            column_mapping[col] = '病种'

    # 费用识别
    fee_keywords = ['费用', '金额', 'fee', 'amount', 'cost', 'price', 'total']
    for col in df.columns:
        col_lower = str(col).lower()
        if any(kw in col_lower for kw in fee_keywords):
            column_mapping[col] = '费用'

    # 医保类型识别
    insurance_keywords = ['医保', '险种', '类型', 'insurance', 'type', '职工', '居民', '新农合']
    for col in df.columns:
        col_lower = str(col).lower()
        if any(kw in col_lower for kw in insurance_keywords):
            column_mapping[col] = '医保类型'

    # 审核结果识别
    result_keywords = ['结果', '审核', '状态', '审批', 'result', 'status', 'approval', ' denial', '拒付', '通过']
    for col in df.columns:
        col_lower = str(col).lower()
        if any(kw in col_lower for kw in result_keywords):
            column_mapping[col] = '审核结果'

    # 日期识别
    date_keywords = ['日期', '时间', 'date', 'time', 'day']
    for col in df.columns:
        col_lower = str(col).lower()
        if any(kw in col_lower for kw in date_keywords):
            column_mapping[col] = '日期'

    # 应用映射
    df = df.rename(columns=column_mapping)
    return df


def _clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    数据清洗：处理空值、异常值
    """
    # 删除全空行
    df = df.dropna(how='all')

    # 处理费用列的异常值
    if '费用' in df.columns:
        df['费用'] = pd.to_numeric(df['费用'], errors='coerce')
        # 将负数转为绝对值（部分系统用负数表示退款）
        df['费用'] = df['费用'].abs()
        # 填充空值为0
        df['费用'] = df['费用'].fillna(0)

    # 处理审核结果列
    if '审核结果' in df.columns:
        df['审核结果'] = df['审核结果'].astype(str).str.strip().str.lower()
        # 标准化拒付标识
        denial_values = ['拒付', '不通过', '拒绝', '否认', 'denial', 'denied', 'reject', 'no', '不']
        df['是否拒付'] = df['审核结果'].apply(
            lambda x: 1 if any(d in str(x) for d in denial_values) else 0
        )
    else:
        df['是否拒付'] = 0

    return df


def calculate_denial_rates(df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    """
    按各维度聚合拒付率

    Args:
        df: 标准化后的结算数据

    Returns:
        Dict[str, DataFrame]: 各维度的拒付率统计
    """
    results = {}

    dimensions = ['科室', '医生', '病种', '医保类型']
    date_col = '日期' if '日期' in df.columns else None

    for dim in dimensions:
        if dim in df.columns:
            grouped = df.groupby(dim).agg(
                总结算数=('是否拒付', 'count'),
                拒付数=('是否拒付', 'sum'),
                总费用=('费用', 'sum')
            ).reset_index()
            grouped['拒付率'] = (grouped['拒付数'] / grouped['总结算数'] * 100).round(2)
            grouped['通过率'] = (100 - grouped['拒付率']).round(2)
            results[dim] = grouped

    # 按时间维度聚合
    if date_col and date_col in df.columns:
        df['日期'] = pd.to_datetime(df['日期'], errors='coerce')
        daily = df.groupby(df['日期'].dt.date).agg(
            总结算数=('是否拒付', 'count'),
            拒付数=('是否拒付', 'sum'),
            总费用=('费用', 'sum')
        ).reset_index()
        daily['拒付率'] = (daily['拒付数'] / daily['总结算数'] * 100).round(2)
        daily['通过率'] = (100 - daily['拒付率']).round(2)
        daily.rename(columns={'日期': '日期'}, inplace=True)
        results['时间'] = daily

    return results


# 单元测试
if __name__ == '__main__':
    import os
    sample_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'medicare_sample.xlsx')
    if os.path.exists(sample_path):
        df = load_settlement(sample_path)
        print(f"加载数据: {len(df)} 条记录")
        print(f"列名: {list(df.columns)}")
        rates = calculate_denial_rates(df)
        for dim, data in rates.items():
            print(f"\n{dim}维度拒付率:")
            print(data.head())
