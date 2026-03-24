"""
天气隐喻映射模块
将医保指标映射为天气概念
"""
from typing import Dict, Tuple


class WeatherMappingError(Exception):
    """天气映射异常"""
    pass


def denial_rate_to_precipitation(denial_rate: float) -> float:
    """
    将拒付率映射为降水概率

    Args:
        denial_rate: 拒付率 (0-100)

    Returns:
        float: 降水概率 (0-100)

    Raises:
        WeatherMappingError: 输入值不在有效范围内
    """
    # 验证输入类型
    if not isinstance(denial_rate, (int, float)):
        raise WeatherMappingError(f"拒付率必须是数字类型，当前类型: {type(denial_rate).__name__}")

    # 检查是否为有效数值
    if denial_rate < 0 or denial_rate > 100:
        raise WeatherMappingError(
            f"拒付率超出有效范围: {denial_rate}，有效范围为 0-100"
        )

    # 直接映射：拒付率 = 降水概率
    return max(0, min(100, denial_rate))


def denial_rate_to_weather_icon(denial_rate: float) -> str:
    """
    根据拒付率返回天气图标

    Args:
        denial_rate: 拒付率 (0-100)

    Returns:
        str: 天气图标 (emoji)
    """
    if denial_rate < 5:
        return "☀️"  # 晴天
    elif denial_rate < 15:
        return "⛅"  # 多云
    elif denial_rate < 30:
        return "🌧️"  # 小雨
    elif denial_rate < 50:
        return "⛈️"  # 雷阵雨
    else:
        return "🌀"  # 台风


def approval_rate_to_pressure(approval_rate: float) -> float:
    """
    将通过率映射为气压值 (hPa)

    Args:
        approval_rate: 通过率 (0-100)

    Returns:
        float: 气压值 (970-1050 hPa)

    Raises:
        WeatherMappingError: 输入值不在有效范围内
    """
    # 验证输入类型
    if not isinstance(approval_rate, (int, float)):
        raise WeatherMappingError(f"通过率必须是数字类型，当前类型: {type(approval_rate).__name__}")

    # 检查是否为有效数值
    if approval_rate < 0 or approval_rate > 100:
        raise WeatherMappingError(
            f"通过率超出有效范围: {approval_rate}，有效范围为 0-100"
        )

    # 通过率高 -> 高气压（好天气）
    # 基准1013hPa，通过率50%时为基准值
    # 范围: 970-1050 hPa
    baseline = 1013
    pressure = baseline + (approval_rate - 50) * 0.74
    return max(970, min(1050, round(pressure, 1)))


def fraud_risk_to_wind(fraud_score: float) -> Tuple[int, str]:
    """
    将欺诈风险分数映射为风力等级

    Args:
        fraud_score: 欺诈风险分数 (0-10)

    Returns:
        Tuple[int, str]: (风力等级, 风速描述)

    Raises:
        WeatherMappingError: 输入值不在有效范围内
    """
    # 验证输入类型
    if not isinstance(fraud_score, (int, float)):
        raise WeatherMappingError(f"欺诈风险分数必须是数字类型，当前类型: {type(fraud_score).__name__}")

    # 检查是否为有效数值
    if fraud_score < 0 or fraud_score > 10:
        raise WeatherMappingError(
            f"欺诈风险分数超出有效范围: {fraud_score}，有效范围为 0-10"
        )

    if fraud_score < 2:
        return 0, "无风"
    elif fraud_score < 4:
        return 1, "软风"
    elif fraud_score < 5:
        return 2, "轻风"
    elif fraud_score < 6:
        return 3, "微风"
    elif fraud_score < 7:
        return 4, "和风"
    elif fraud_score < 8:
        return 5, "清风"
    elif fraud_score < 9:
        return 6, "强风"
    else:
        return 7, "烈风"


def extreme_weather_detection(fees: list, threshold_percentile: float = 95) -> Dict:
    """
    高费用异常检测，标记极端天气

    Args:
        fees: 费用列表
        threshold_percentile: 异常阈值百分位 (default 95)

    Returns:
        Dict: 包含异常标记和天气描述

    Raises:
        WeatherMappingError: 输入数据无效
    """
    import numpy as np

    # 验证输入
    if not isinstance(fees, (list, tuple, np.ndarray)):
        raise WeatherMappingError(f"费用数据必须是列表类型，当前类型: {type(fees).__name__}")

    if len(fees) == 0:
        raise WeatherMappingError("费用数据为空")

    try:
        fees_arr = np.array(fees, dtype=float)
    except (ValueError, TypeError) as e:
        raise WeatherMappingError(f"费用数据包含无效数值: {str(e)}")

    if threshold_percentile < 0 or threshold_percentile > 100:
        raise WeatherMappingError(
            f"百分位阈值超出有效范围: {threshold_percentile}，有效范围为 0-100"
        )

    threshold = np.percentile(fees_arr, threshold_percentile)

    is_extreme = fees_arr > threshold
    extreme_count = np.sum(is_extreme)
    extreme_ratio = extreme_count / len(fees_arr) * 100

    # 判断极端天气类型
    if extreme_ratio < 5:
        weather_type = "正常"
        icon = "🌤️"
    elif extreme_ratio < 10:
        weather_type = "暴雨预警"
        icon = "🌧️"
    elif extreme_ratio < 20:
        weather_type = "台风预警"
        icon = "🌀"
    else:
        weather_type = "极端灾害"
        icon = "⚠️"

    return {
        "is_extreme": extreme_ratio >= 5,
        "weather_type": weather_type,
        "icon": icon,
        "extreme_ratio": round(extreme_ratio, 2),
        "threshold": round(threshold, 2)
    }


def calculate_fraud_score(df) -> float:
    """
    计算欺诈风险分数 (简化的规则引擎)

    基于以下规则:
    - 高费用异常
    - 短期内大量结算
    - 低通过率
    - 特定病种聚集
    """
    import numpy as np

    fraud_score = 0

    # 高费用检查
    if '费用' in df.columns:
        fee_p95 = np.percentile(df['费用'], 95)
        high_fee_ratio = (df['费用'] > fee_p95).sum() / len(df)
        if high_fee_ratio > 0.1:
            fraud_score += 2

    # 低通过率检查
    if '是否拒付' in df.columns:
        denial_rate = df['是否拒付'].mean() * 100
        if denial_rate > 20:
            fraud_score += 3
        elif denial_rate > 10:
            fraud_score += 1

    # 短期大量结算检查
    if '日期' in df.columns:
        daily_counts = df.groupby('日期').size()
        if daily_counts.std() / daily_counts.mean() > 0.5:
            fraud_score += 2

    # 限制范围
    return min(10, fraud_score)


def generate_weather_description(weather_data: Dict) -> str:
    """
    生成天气描述文本

    Args:
        weather_data: 包含各项天气指标的字典

    Returns:
        str: 天气描述
    """
    descriptions = []

    # 降水描述
    precip = weather_data.get('precipitation', 0)
    if precip < 5:
        descriptions.append("今日医保结算「晴空万里」，审核通过率高")
    elif precip < 15:
        descriptions.append("今日「多云」，个别结算有轻微异常")
    elif precip < 30:
        descriptions.append("今日「有小雨」，部分结算可能拒付")
    else:
        descriptions.append("今日「暴雨警报」，大部分结算面临拒付风险！")

    # 气压/通过率描述
    pressure = weather_data.get('pressure', 1013)
    if pressure > 1013:
        descriptions.append("气压偏高，审核环境稳定")
    else:
        descriptions.append("气压偏低，审核波动较大")

    # 风力描述
    wind_level = weather_data.get('wind_level', 0)
    if wind_level > 5:
        descriptions.append(f"风力较强({wind_level}级)，存在欺诈风险")

    return "；".join(descriptions)


def weather_to_risk_level(precipitation: float, pressure: float, wind_level: int) -> Tuple[str, str]:
    """
    综合天气指标计算风险等级

    Returns:
        Tuple[str, str]: (风险等级, 风险描述)

    Raises:
        WeatherMappingError: 输入值不在有效范围内
    """
    # 验证输入
    if not isinstance(precipitation, (int, float)):
        raise WeatherMappingError(f"降水概率必须是数字类型，当前类型: {type(precipitation).__name__}")
    if not isinstance(pressure, (int, float)):
        raise WeatherMappingError(f"气压值必须是数字类型，当前类型: {type(pressure).__name__}")
    if not isinstance(wind_level, (int, float)):
        raise WeatherMappingError(f"风力等级必须是数字类型，当前类型: {type(wind_level).__name__}")

    # 综合评分
    risk_score = precipitation * 0.5 + (1050 - pressure) * 0.3 + wind_level * 2

    if risk_score < 10:
        return "low", "🟢 低风险"
    elif risk_score < 25:
        return "medium", "🟡 中风险"
    elif risk_score < 50:
        return "high", "🟠 高风险"
    else:
        return "extreme", "🔴 极高风险"
