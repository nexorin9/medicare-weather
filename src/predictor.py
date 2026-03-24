"""
风险预测引擎
基于历史趋势预测未来拒付率
"""
import pandas as pd
import numpy as np
from typing import Dict, Optional, List, Tuple
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler


class PredictionError(Exception):
    """预测异常"""
    pass


class TrendPredictor:
    """
    趋势预测器
    使用逻辑回归预测未来拒付率
    """

    def __init__(self, min_samples: int = 10):
        """
        Args:
            min_samples: 最少需要的样本数
        """
        if min_samples < 3:
            raise PredictionError(f"最小样本数必须 >= 3，当前值: {min_samples}")
        self.min_samples = min_samples
        self.model = None
        self.scaler = StandardScaler()
        self.feature_names = []
        self.confidence = 0.0
        self._is_fitted = False

    def fit(self, df: pd.DataFrame, dimension: str = '科室') -> 'TrendPredictor':
        """
        用历史数据训练趋势模型

        Args:
            df: 包含时间序列的结算数据
            dimension: 维度列名

        Returns:
            self

        Raises:
            PredictionError: 数据不足或缺少必需列
        """
        if df is None or df.empty:
            raise PredictionError("输入数据为空")

        if len(df) < self.min_samples:
            raise PredictionError(
                f"样本数不足：当前 {len(df)} 条记录，需要至少 {self.min_samples} 条记录才能进行预测"
            )

        # 检查必需列
        if '是否拒付' not in df.columns:
            raise PredictionError("数据中缺少 '是否拒付' 列，无法进行趋势分析")

        # 准备特征
        df = df.copy()

        if '日期' in df.columns:
            df['日期'] = pd.to_datetime(df['日期'], errors='coerce')
            df = df.sort_values('日期')
            df['天数'] = (df['日期'] - df['日期'].min()).dt.days
            self.feature_names = ['天数']
        else:
            df['索引'] = range(len(df))
            self.feature_names = ['索引']

        X = df[self.feature_names].values
        y = df['是否拒付'].values

        # 标准化
        X_scaled = self.scaler.fit_transform(X)

        # 训练逻辑回归
        self.model = LogisticRegression(random_state=42, max_iter=1000)
        self.model.fit(X_scaled, y)

        # 计算伪置信度（基于训练集准确率）
        y_pred = self.model.predict(X_scaled)
        self.confidence = (y_pred == y).mean()
        self._is_fitted = True

        return self

    def predict(self, days_ahead: int = 7) -> Dict:
        """
        预测未来N天的拒付率趋势

        Args:
            days_ahead: 预测天数

        Returns:
            Dict: 预测结果

        Raises:
            PredictionError: 预测参数无效或模型未训练
        """
        if not self._is_fitted:
            raise PredictionError("模型未训练，请先调用 fit() 方法")

        if days_ahead <= 0:
            raise PredictionError(f"预测天数必须 > 0，当前值: {days_ahead}")

        if days_ahead > 365:
            raise PredictionError("预测天数不能超过 365 天")

        last_day = self.feature_names[0]
        X_future = np.array([[i + 1] for i in range(days_ahead)])
        X_future_scaled = self.scaler.transform(X_future)

        # 预测概率
        probs = self.model.predict_proba(X_future_scaled)[:, 1]

        # 生成预测日期
        last_date = pd.Timestamp.now()
        future_dates = [last_date + pd.Timedelta(days=i) for i in range(1, days_ahead + 1)]

        # 计算预测置信区间（基于预测概率的标准差）
        confidence_intervals = self._calculate_prediction_intervals(probs)

        return {
            'dates': future_dates,
            'predicted_denial_rates': [round(p * 100, 2) for p in probs],
            'confidence_intervals': confidence_intervals,
            'trend': '上升' if probs[-1] > probs[0] else '下降',
            'confidence': round(self.confidence * 100, 1)
        }

    def _calculate_prediction_intervals(self, probs: np.ndarray, alpha: float = 0.2) -> List[Dict]:
        """
        计算预测置信区间

        Args:
            probs: 预测概率数组
            alpha: 显著性水平（默认0.2，表示80%置信区间）

        Returns:
            List[Dict]: 每个预测点的置信区间 [(下限, 上限), ...]
        """
        # 基于预测值的不确定性计算置信区间
        # 预测概率越接近0.5，不确定性越大
        uncertainty = probs * (1 - probs)  # 二项分布方差
        std_dev = np.sqrt(uncertainty)

        # 80% 置信区间（约1.28 sigma）
        margin = 1.28 * std_dev

        intervals = []
        for p, m in zip(probs, margin):
            lower = max(0, (p - m) * 100)
            upper = min(100, (p + m) * 100)
            intervals.append({
                'lower': round(lower, 2),
                'upper': round(upper, 2)
            })

        return intervals

    def get_trend_confidence(self) -> float:
        """返回预测置信度"""
        return self.confidence

    def predict_by_dimension(self, df: pd.DataFrame, dim: str, days_ahead: int = 7) -> Dict[str, Dict]:
        """
        按指定维度分别预测

        Args:
            df: 结算数据
            dim: 维度列名
            days_ahead: 预测天数

        Returns:
            Dict: 各维度的预测结果

        Raises:
            PredictionError: 指定的维度列不存在
        """
        results = {}

        if df is None or df.empty:
            raise PredictionError("输入数据为空")

        if dim not in df.columns:
            raise PredictionError(f"数据中没有 '{dim}' 列，可用列: {list(df.columns)}")

        if days_ahead <= 0 or days_ahead > 365:
            raise PredictionError(f"预测天数必须 > 0 且 <= 365，当前值: {days_ahead}")

        for value in df[dim].unique():
            subset = df[df[dim] == value]
            if len(subset) >= self.min_samples:
                try:
                    predictor = TrendPredictor(min_samples=self.min_samples)
                    predictor.fit(subset)
                    results[value] = predictor.predict(days_ahead)
                except PredictionError as e:
                    results[value] = {'error': str(e)}
                except Exception as e:
                    results[value] = {'error': f'预测失败: {str(e)}'}

        return results


def calculate_denial_trend(df: pd.DataFrame, window: int = 7) -> Dict:
    """
    计算拒付率趋势

    Args:
        df: 结算数据
        window: 移动平均窗口

    Returns:
        Dict: 趋势信息
    """
    if '日期' not in df.columns or '是否拒付' not in df.columns:
        return {'trend': 'unknown', 'change': 0}

    df = df.copy()
    df['日期'] = pd.to_datetime(df['日期'], errors='coerce')
    daily = df.groupby(df['日期'].dt.date).agg({
        '是否拒付': ['sum', 'count']
    })
    daily.columns = ['拒付数', '总数']
    daily['拒付率'] = daily['拒付数'] / daily['总数'] * 100
    daily['移动平均'] = daily['拒付率'].rolling(window=window).mean()

    if len(daily) < 2:
        return {'trend': 'unknown', 'change': 0}

    recent_avg = daily['移动平均'].iloc[-1]
    previous_avg = daily['移动平均'].iloc[-window] if len(daily) >= window else daily['移动平均'].iloc[0]

    change = recent_avg - previous_avg

    if abs(change) < 1:
        trend = '稳定'
    elif change > 0:
        trend = '恶化'
    else:
        trend = '改善'

    return {
        'trend': trend,
        'change': round(change, 2),
        'current_rate': round(recent_avg, 2) if not pd.isna(recent_avg) else 0
    }


def predict_confidence_interval(df: pd.DataFrame, column: str = '拒付率', alpha: float = 0.05) -> Tuple[float, float]:
    """
    计算置信区间（Bootstrap方法简版）

    Args:
        df: 数据
        column: 列名
        alpha: 显著性水平

    Returns:
        Tuple[float, float]: (下限, 上限)
    """
    values = df[column].dropna().values
    if len(values) < 2:
        return (0, 100)

    mean = np.mean(values)
    std = np.std(values)
    n = len(values)

    # 简化版置信区间
    margin = 1.96 * std / np.sqrt(n)

    return (max(0, mean - margin), min(100, mean + margin))
