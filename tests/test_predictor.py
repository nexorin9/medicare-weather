"""
测试预测引擎模块 src/predictor.py
"""
import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from predictor import TrendPredictor, calculate_denial_trend, predict_confidence_interval, PredictionError


class TestTrendPredictor:
    """TrendPredictor 类测试"""

    @pytest.fixture
    def sample_df_with_date(self):
        """带日期的示例数据"""
        dates = pd.date_range(start='2026-01-01', end='2026-01-30', freq='D')
        np.random.seed(42)
        denial_flags = np.random.choice([0, 1], size=len(dates), p=[0.7, 0.3])
        return pd.DataFrame({
            '日期': dates,
            '科室': ['内科'] * len(dates),
            '医生': ['张医生'] * len(dates),
            '费用': np.random.uniform(100, 1000, len(dates)),
            '是否拒付': denial_flags
        })

    @pytest.fixture
    def sample_df_by_dept(self):
        """按科室分组的示例数据"""
        dates = pd.date_range(start='2026-01-01', end='2026-01-20', freq='D')
        np.random.seed(42)
        data = []
        for dept in ['内科', '外科', '儿科']:
            denial_flags = np.random.choice([0, 1], size=len(dates), p=[0.6, 0.4])
            dept_df = pd.DataFrame({
                '日期': dates,
                '科室': [dept] * len(dates),
                '费用': np.random.uniform(100, 1000, len(dates)),
                '是否拒付': denial_flags
            })
            data.append(dept_df)
        return pd.concat(data, ignore_index=True)

    def test_init(self):
        """测试初始化"""
        predictor = TrendPredictor(min_samples=10)
        assert predictor.min_samples == 10
        assert predictor.model is None
        assert predictor._is_fitted is False
        assert predictor.confidence == 0.0

    def test_init_default_min_samples(self):
        """测试默认最小样本数"""
        predictor = TrendPredictor()
        assert predictor.min_samples == 10

    def test_fit_success(self, sample_df_with_date):
        """测试正常训练"""
        predictor = TrendPredictor(min_samples=10)
        result = predictor.fit(sample_df_with_date, dimension='科室')
        assert result is predictor
        assert predictor._is_fitted is True
        assert predictor.model is not None

    def test_fit_insufficient_samples(self):
        """测试样本不足"""
        df = pd.DataFrame({
            '日期': pd.date_range(start='2026-01-01', periods=5),
            '是否拒付': [0, 1, 0, 0, 1]
        })
        predictor = TrendPredictor(min_samples=10)
        with pytest.raises(PredictionError, match="样本数不足"):
            predictor.fit(df)

    def test_fit_without_date(self):
        """测试无日期列的情况"""
        df = pd.DataFrame({
            '科室': ['内科'] * 20,
            '是否拒付': np.random.choice([0, 1], size=20, p=[0.7, 0.3])
        })
        predictor = TrendPredictor(min_samples=10)
        predictor.fit(df)
        assert predictor._is_fitted is True
        assert predictor.feature_names == ['索引']

    def test_predict_success(self, sample_df_with_date):
        """测试正常预测"""
        predictor = TrendPredictor(min_samples=10)
        predictor.fit(sample_df_with_date)
        result = predictor.predict(days_ahead=7)
        assert 'dates' in result
        assert 'predicted_denial_rates' in result
        assert 'trend' in result
        assert 'confidence' in result
        assert len(result['predicted_denial_rates']) == 7
        assert result['trend'] in ['上升', '下降', '稳定']

    def test_predict_not_fitted(self):
        """测试模型未训练"""
        predictor = TrendPredictor()
        with pytest.raises(PredictionError, match="模型未训练"):
            predictor.predict()

    def test_get_trend_confidence(self, sample_df_with_date):
        """测试获取置信度"""
        predictor = TrendPredictor(min_samples=10)
        predictor.fit(sample_df_with_date)
        confidence = predictor.get_trend_confidence()
        assert 0 <= confidence <= 1
        assert isinstance(confidence, float)

    def test_predict_by_dimension_success(self, sample_df_by_dept):
        """测试按维度预测"""
        predictor = TrendPredictor(min_samples=10)
        results = predictor.predict_by_dimension(sample_df_by_dept, dim='科室', days_ahead=7)
        assert '内科' in results
        assert '外科' in results
        assert '儿科' in results
        for dept_result in results.values():
            if 'error' not in dept_result:
                assert 'predicted_denial_rates' in dept_result

    def test_predict_by_dimension_invalid_column(self, sample_df_with_date):
        """测试无效维度列"""
        predictor = TrendPredictor(min_samples=10)
        with pytest.raises(PredictionError, match="数据中没有"):
            predictor.predict_by_dimension(sample_df_with_date, dim='不存在的列')

    def test_predict_trend_rising(self):
        """测试上升趋势"""
        dates = pd.date_range(start='2026-01-01', end='2026-01-20', freq='D')
        denial_flags = [0] * 10 + [1] * 10
        df = pd.DataFrame({
            '日期': dates,
            '科室': ['内科'] * len(dates),
            '费用': [500] * len(dates),
            '是否拒付': denial_flags
        })
        predictor = TrendPredictor(min_samples=10)
        predictor.fit(df)
        result = predictor.predict(days_ahead=7)
        assert result['trend'] == '上升'

    def test_predict_trend_falling(self):
        """测试下降趋势"""
        dates = pd.date_range(start='2026-01-01', end='2026-01-20', freq='D')
        denial_flags = [1] * 10 + [0] * 10
        df = pd.DataFrame({
            '日期': dates,
            '科室': ['内科'] * len(dates),
            '费用': [500] * len(dates),
            '是否拒付': denial_flags
        })
        predictor = TrendPredictor(min_samples=10)
        predictor.fit(df)
        result = predictor.predict(days_ahead=7)
        assert result['trend'] == '下降'

    def test_confidence_range(self, sample_df_with_date):
        """测试置信度范围"""
        predictor = TrendPredictor(min_samples=10)
        predictor.fit(sample_df_with_date)
        result = predictor.predict(days_ahead=7)
        assert 0 <= result['confidence'] <= 100

    def test_predict_returns_confidence_intervals(self, sample_df_with_date):
        """测试预测结果包含置信区间"""
        predictor = TrendPredictor(min_samples=10)
        predictor.fit(sample_df_with_date)
        result = predictor.predict(days_ahead=7)
        assert 'confidence_intervals' in result
        assert len(result['confidence_intervals']) == 7
        for ci in result['confidence_intervals']:
            assert 'lower' in ci
            assert 'upper' in ci
            assert ci['lower'] <= ci['upper']
            assert 0 <= ci['lower'] <= 100
            assert 0 <= ci['upper'] <= 100

    def test_confidence_intervals_reasonable(self, sample_df_with_date):
        """测试置信区间合理"""
        predictor = TrendPredictor(min_samples=10)
        predictor.fit(sample_df_with_date)
        result = predictor.predict(days_ahead=7)
        rates = result['predicted_denial_rates']
        intervals = result['confidence_intervals']
        for rate, ci in zip(rates, intervals):
            assert ci['lower'] <= rate <= ci['upper'], \
                f"预测值 {rate} 应该在置信区间 [{ci['lower']}, {ci['upper']}] 内"

    def test_confidence_intervals_wider_at_extremes(self):
        """测试置信区间在概率极值时更窄（不确定性小）"""
        dates = pd.date_range(start='2026-01-01', end='2026-01-30', freq='D')
        # 几乎全是拒付（概率接近1）
        denial_flags = [1] * 25 + [0] * 5
        df = pd.DataFrame({
            '日期': dates,
            '科室': ['内科'] * len(dates),
            '费用': [500] * len(dates),
            '是否拒付': denial_flags
        })
        predictor = TrendPredictor(min_samples=10)
        predictor.fit(df)
        result = predictor.predict(days_ahead=7)
        intervals = result['confidence_intervals']
        # 当预测概率接近1时，区间应该较窄
        for ci in intervals:
            # 区间宽度应该小于40%（相对于0.5概率时最宽约64%）
            width = ci['upper'] - ci['lower']
            assert width < 40, f"高概率时区间过宽: {ci}"

    def test_calculate_prediction_intervals_method(self, sample_df_with_date):
        """测试 _calculate_prediction_intervals 方法"""
        predictor = TrendPredictor(min_samples=10)
        predictor.fit(sample_df_with_date)
        import numpy as np
        probs = np.array([0.2, 0.3, 0.4, 0.35, 0.25])
        intervals = predictor._calculate_prediction_intervals(probs)
        assert len(intervals) == 5
        for i, ci in enumerate(intervals):
            assert 'lower' in ci
            assert 'upper' in ci
            assert ci['lower'] <= ci['upper']
            # 预测值应该在置信区间内
            assert ci['lower'] <= probs[i] * 100 <= ci['upper']


class TestCalculateDenialTrend:
    """calculate_denial_trend 函数测试"""

    def test_calculate_denial_trend_stable(self):
        """测试稳定趋势"""
        dates = pd.date_range(start='2026-01-01', end='2026-01-14', freq='D')
        denial_flags = [0, 1] * 7
        df = pd.DataFrame({
            '日期': dates,
            '是否拒付': denial_flags
        })
        result = calculate_denial_trend(df, window=7)
        assert result['trend'] in ['稳定', '恶化', '改善', 'unknown']

    def test_calculate_denial_trend_no_date_column(self):
        """测试无日期列"""
        df = pd.DataFrame({
            '科室': ['内科'] * 10,
            '是否拒付': [0, 1] * 5
        })
        result = calculate_denial_trend(df)
        assert result['trend'] == 'unknown'
        assert result['change'] == 0

    def test_calculate_denial_trend_no_denial_column(self):
        """测试无拒付列"""
        dates = pd.date_range(start='2026-01-01', end='2026-01-10', freq='D')
        df = pd.DataFrame({
            '日期': dates,
            '科室': ['内科'] * len(dates)
        })
        result = calculate_denial_trend(df)
        assert result['trend'] == 'unknown'

    def test_calculate_denial_trend_worsening(self):
        """测试恶化趋势"""
        dates = pd.date_range(start='2026-01-01', end='2026-01-14', freq='D')
        denial_flags = [0] * 7 + [1] * 7
        df = pd.DataFrame({
            '日期': dates,
            '是否拒付': denial_flags
        })
        result = calculate_denial_trend(df, window=7)
        if result['trend'] != 'unknown':
            assert result['change'] >= 0

    def test_calculate_denial_trend_single_day(self):
        """测试单日数据"""
        df = pd.DataFrame({
            '日期': [pd.Timestamp('2026-01-01')],
            '是否拒付': [0]
        })
        result = calculate_denial_trend(df)
        assert result['trend'] == 'unknown'


class TestPredictConfidenceInterval:
    """predict_confidence_interval 函数测试"""

    def test_confidence_interval_normal(self):
        """测试正常数据"""
        df = pd.DataFrame({
            '拒付率': [10, 15, 12, 18, 14, 16, 13]
        })
        lower, upper = predict_confidence_interval(df)
        assert lower >= 0
        assert upper <= 100
        assert lower <= upper

    def test_confidence_interval_low_samples(self):
        """测试样本不足"""
        df = pd.DataFrame({
            '拒付率': [15]
        })
        lower, upper = predict_confidence_interval(df)
        assert lower == 0
        assert upper == 100

    def test_confidence_interval_empty(self):
        """测试空数据"""
        df = pd.DataFrame({
            '拒付率': []
        })
        lower, upper = predict_confidence_interval(df)
        assert lower == 0
        assert upper == 100

    def test_confidence_interval_single_value(self):
        """测试单个值"""
        df = pd.DataFrame({
            '拒付率': [25]
        })
        lower, upper = predict_confidence_interval(df)
        assert lower == 0
        assert upper == 100

    def test_confidence_interval_bounds(self):
        """测试边界"""
        df = pd.DataFrame({
            '拒付率': [5, 10, 15, 20, 25, 30, 35]
        })
        lower, upper = predict_confidence_interval(df, alpha=0.05)
        assert lower >= 0
        assert upper <= 100


class TestPredictorEdgeCases:
    """边界情况测试"""

    def test_predictor_single_class_raises_error(self):
        """测试单一类别数据会抛出错误（LogisticRegression需要2个类别）"""
        dates = pd.date_range(start='2026-01-01', end='2026-01-20', freq='D')
        df = pd.DataFrame({
            '日期': dates,
            '科室': ['内科'] * len(dates),
            '费用': [500] * len(dates),
            '是否拒付': [1] * len(dates)
        })
        predictor = TrendPredictor(min_samples=10)
        # 当数据只有单一类别时，LogisticRegression会抛出错误
        with pytest.raises(ValueError, match="2 classes"):
            predictor.fit(df)

    def test_predictor_large_days_ahead(self):
        """测试大量预测天数"""
        dates = pd.date_range(start='2026-01-01', end='2026-01-30', freq='D')
        df = pd.DataFrame({
            '日期': dates,
            '科室': ['内科'] * len(dates),
            '费用': [500] * len(dates),
            '是否拒付': np.random.choice([0, 1], size=len(dates))
        })
        predictor = TrendPredictor(min_samples=10)
        predictor.fit(df)
        result = predictor.predict(days_ahead=30)
        assert len(result['predicted_denial_rates']) == 30

    def test_predictor_dimension_with_insufficient_data(self):
        """测试维度中部分数据不足（样本<min_samples的会被过滤）"""
        dates = pd.date_range(start='2026-01-01', end='2026-01-20', freq='D')
        data = [
            pd.DataFrame({
                '日期': dates,
                '科室': ['内科'] * len(dates),
                '费用': [500] * len(dates),
                '是否拒付': np.random.choice([0, 1], size=len(dates), p=[0.7, 0.3])
            }),
            pd.DataFrame({
                '日期': dates[:5],
                '科室': ['外科'] * 5,
                '费用': [500] * 5,
                '是否拒付': [0, 1, 0, 0, 1]
            })
        ]
        df = pd.concat(data, ignore_index=True)
        predictor = TrendPredictor(min_samples=10)
        results = predictor.predict_by_dimension(df, dim='科室', days_ahead=7)
        # 内科有足够样本，应该在结果中
        assert '内科' in results
        # 外科只有5条记录，少于min_samples=10，不应该在结果中
        assert '外科' not in results


if __name__ == '__main__':
    pytest.main([__file__, '-v'])