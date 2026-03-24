"""
单元测试：数据加载模块 test_loader.py
"""
import pytest
import pandas as pd
import os
from pathlib import Path
from src.loader import DataValidationError


class TestLoadSettlement:
    """测试 load_settlement 函数"""

    def test_load_csv(self, tmp_path):
        """测试 CSV 文件加载"""
        # 创建测试 CSV 文件
        csv_content = """科室,医生,病种,费用,医保类型,审核结果,日期
内科,张医生,肺炎,5000,职工医保,通过,2024-01-01
外科,李医生,阑尾炎,8000,居民医保,拒付,2024-01-01
内科,王医生,胃炎,3000,职工医保,通过,2024-01-01
儿科,赵医生,腹泻,2000,新农合,通过,2024-01-01
外科,李医生,胆囊炎,7000,居民医保,拒付,2024-01-02
"""
        csv_file = tmp_path / "test_data.csv"
        csv_file.write_text(csv_content, encoding='utf-8')

        from src.loader import load_settlement
        df = load_settlement(str(csv_file))

        assert len(df) == 5
        assert '科室' in df.columns
        assert '费用' in df.columns
        assert '是否拒付' in df.columns

    def test_load_excel(self, tmp_path):
        """测试 Excel 文件加载"""
        excel_file = tmp_path / "test_data.xlsx"

        # 创建测试数据
        data = {
            '科室': ['内科', '外科', '内科'],
            '医生': ['张医生', '李医生', '王医生'],
            '病种': ['肺炎', '阑尾炎', '胃炎'],
            '费用': [5000, 8000, 3000],
            '医保类型': ['职工医保', '居民医保', '职工医保'],
            '审核结果': ['通过', '拒付', '通过'],
            '日期': ['2024-01-01', '2024-01-01', '2024-01-01']
        }
        df = pd.DataFrame(data)
        df.to_excel(excel_file, index=False)

        from src.loader import load_settlement
        loaded_df = load_settlement(str(excel_file))

        assert len(loaded_df) == 3
        assert '科室' in loaded_df.columns

    def test_unsupported_format(self, tmp_path):
        """测试不支持的文件格式"""
        from src.loader import load_settlement

        txt_file = tmp_path / "test_data.txt"
        txt_file.write_text("dummy content")

        with pytest.raises(DataValidationError, match="不支持的文件格式"):
            load_settlement(str(txt_file))

    def test_denied_status_detection(self, tmp_path):
        """测试拒付状态识别"""
        csv_content = """科室,医生,费用,审核结果
内科,张医生,5000,通过
外科,李医生,8000,拒付
内科,王医生,3000,denied
儿科,赵医生,2000,reject
"""
        csv_file = tmp_path / "test_denied.csv"
        csv_file.write_text(csv_content, encoding='utf-8')

        from src.loader import load_settlement
        df = load_settlement(str(csv_file))

        # 验证拒付状态被正确识别
        assert df['是否拒付'].tolist() == [0, 1, 1, 1]


class TestColumnNormalization:
    """测试列名自动识别"""

    def test_department_column_mapping(self, tmp_path):
        """测试科室列名识别"""
        csv_content = """部门,医生,费用,审核结果
内科,张医生,5000,通过
"""
        csv_file = tmp_path / "test_dept.csv"
        csv_file.write_text(csv_content, encoding='utf-8')

        from src.loader import load_settlement
        df = load_settlement(str(csv_file))

        assert '科室' in df.columns

    def test_fee_column_mapping(self, tmp_path):
        """测试费用列名识别"""
        csv_content = """科室,医生,金额,审核结果
内科,张医生,5000,通过
"""
        csv_file = tmp_path / "test_fee.csv"
        csv_file.write_text(csv_content, encoding='utf-8')

        from src.loader import load_settlement
        df = load_settlement(str(csv_file))

        assert '费用' in df.columns


class TestDataCleaning:
    """测试数据清洗"""

    def test_negative_fee_to_absolute(self, tmp_path):
        """测试负数费用转绝对值"""
        csv_content = """科室,医生,费用,审核结果
内科,张医生,-5000,通过
外科,李医生,8000,通过
"""
        csv_file = tmp_path / "test_negative.csv"
        csv_file.write_text(csv_content, encoding='utf-8')

        from src.loader import load_settlement
        df = load_settlement(str(csv_file))

        assert df['费用'].iloc[0] == 5000

    def test_null_handling(self, tmp_path):
        """测试空值处理"""
        csv_content = """科室,医生,费用,审核结果
内科,张医生,,通过
外科,,8000,拒付
,,,
"""
        csv_file = tmp_path / "test_null.csv"
        csv_file.write_text(csv_content, encoding='utf-8')

        from src.loader import load_settlement
        df = load_settlement(str(csv_file))

        # 全空行应该被删除
        assert len(df) == 2


class TestCalculateDenialRates:
    """测试拒付率计算"""

    def test_calculate_by_department(self, tmp_path):
        """测试按科室维度计算拒付率"""
        csv_content = """科室,医生,费用,审核结果
内科,张医生,5000,通过
内科,王医生,3000,拒付
外科,李医生,8000,拒付
外科,赵医生,7000,通过
"""
        csv_file = tmp_path / "test_rates.csv"
        csv_file.write_text(csv_content, encoding='utf-8')

        from src.loader import load_settlement, calculate_denial_rates
        df = load_settlement(str(csv_file))
        rates = calculate_denial_rates(df)

        assert '科室' in rates
        dept_rates = rates['科室']
        assert '拒付率' in dept_rates.columns
        assert '通过率' in dept_rates.columns

    def test_calculate_by_doctor(self, tmp_path):
        """测试按医生维度计算拒付率"""
        csv_content = """科室,医生,费用,审核结果
内科,张医生,5000,通过
内科,张医生,3000,拒付
外科,李医生,8000,拒付
"""
        csv_file = tmp_path / "test_doctor.csv"
        csv_file.write_text(csv_content, encoding='utf-8')

        from src.loader import load_settlement, calculate_denial_rates
        df = load_settlement(str(csv_file))
        rates = calculate_denial_rates(df)

        assert '医生' in rates

    def test_calculate_by_disease(self, tmp_path):
        """测试按病种维度计算拒付率"""
        csv_content = """科室,医生,病种,费用,审核结果
内科,张医生,肺炎,5000,通过
内科,王医生,肺炎,3000,拒付
外科,李医生,阑尾炎,8000,拒付
"""
        csv_file = tmp_path / "test_disease.csv"
        csv_file.write_text(csv_content, encoding='utf-8')

        from src.loader import load_settlement, calculate_denial_rates
        df = load_settlement(str(csv_file))
        rates = calculate_denial_rates(df)

        assert '病种' in rates

    def test_calculate_by_insurance_type(self, tmp_path):
        """测试按医保类型维度计算拒付率"""
        csv_content = """科室,医生,费用,医保类型,审核结果
内科,张医生,5000,职工医保,通过
外科,李医生,8000,居民医保,拒付
"""
        csv_file = tmp_path / "test_insurance.csv"
        csv_file.write_text(csv_content, encoding='utf-8')

        from src.loader import load_settlement, calculate_denial_rates
        df = load_settlement(str(csv_file))
        rates = calculate_denial_rates(df)

        assert '医保类型' in rates

    def test_calculate_by_date(self, tmp_path):
        """测试按时间维度计算拒付率"""
        csv_content = """科室,医生,费用,审核结果,日期
内科,张医生,5000,通过,2024-01-01
外科,李医生,8000,拒付,2024-01-01
内科,王医生,3000,通过,2024-01-02
"""
        csv_file = tmp_path / "test_date.csv"
        csv_file.write_text(csv_content, encoding='utf-8')

        from src.loader import load_settlement, calculate_denial_rates
        df = load_settlement(str(csv_file))
        rates = calculate_denial_rates(df)

        assert '时间' in rates

    def test_denial_rate_calculation(self, tmp_path):
        """测试拒付率计算准确性"""
        csv_content = """科室,医生,费用,审核结果
内科,张医生,5000,通过
内科,王医生,3000,拒付
"""
        csv_file = tmp_path / "test_accuracy.csv"
        csv_file.write_text(csv_content, encoding='utf-8')

        from src.loader import load_settlement, calculate_denial_rates
        df = load_settlement(str(csv_file))
        rates = calculate_denial_rates(df)

        dept_rates = rates['科室']
        inner_rate = dept_rates[dept_rates['科室'] == '内科']['拒付率'].values[0]
        assert inner_rate == 50.0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
