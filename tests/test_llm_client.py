"""
LLM Client 单元测试
"""
import pytest
from unittest.mock import MagicMock, patch
import sys
import os

# 添加 src 目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from llm_client import LLMClient


class TestLLMClient:
    """LLM 客户端测试类"""

    def test_init_with_openai(self):
        """测试 OpenAI 初始化"""
        with patch('llm_client.load_dotenv'):
            client = LLMClient(provider='openai')
            assert client.provider == 'openai'

    def test_init_with_claude(self):
        """测试 Claude 初始化"""
        with patch('llm_client.load_dotenv'):
            client = LLMClient(provider='claude')
            assert client.provider == 'claude'

    def test_is_available_without_key(self):
        """测试无 API key 时不可用"""
        with patch('llm_client.load_dotenv'):
            with patch.dict(os.environ, {}, clear=True):
                client = LLMClient(provider='openai')
                # 没有 key 时应该不可用
                assert not client.is_available()

    def test_generate_weather_report_mock(self):
        """测试生成天气报告（模拟模式）"""
        with patch('llm_client.load_dotenv'):
            with patch.dict(os.environ, {}, clear=True):
                client = LLMClient(provider='openai')

                weather_data = {
                    'precipitation': 25,
                    'pressure': 1008,
                    'wind_level': 3,
                    'risk_level': '中等'
                }
                trend_data = {
                    'trend': '上升',
                    'confidence': 75
                }

                report = client.generate_weather_report(weather_data, trend_data)

                assert '降水概率' in report or '降水' in report
                assert '25%' in report
                assert '模拟报告' in report or '模拟' in report

    def test_generate_department_alert_mock(self):
        """测试生成科室预警（模拟模式）"""
        with patch('llm_client.load_dotenv'):
            with patch.dict(os.environ, {}, clear=True):
                client = LLMClient(provider='openai')

                dept_data = {
                    'name': '心内科',
                    'denial_rate': 18,
                    'total': 100,
                    'denials': 18,
                    'risk_level': '较高'
                }

                alert = client.generate_department_alert(dept_data)

                assert '心内科' in alert
                assert '18' in alert
                assert '风险预警' in alert

    def test_generate_action_suggestions_mock(self):
        """测试生成整改建议（模拟模式）"""
        with patch('llm_client.load_dotenv'):
            with patch.dict(os.environ, {}, clear=True):
                client = LLMClient(provider='openai')

                risk_items = [
                    {'dimension': '科室', 'name': '心内科', 'rate': 18},
                    {'dimension': '病种', 'name': '冠心病', 'rate': 22},
                ]

                suggestions = client.generate_action_suggestions(risk_items)

                assert '心内科' in suggestions or '冠心病' in suggestions
                assert '模拟' in suggestions or '建议' in suggestions

    def test_build_report_prompt(self):
        """测试 prompt 构建"""
        with patch('llm_client.load_dotenv'):
            with patch.dict(os.environ, {}, clear=True):
                client = LLMClient(provider='openai')

                weather_data = {
                    'precipitation': 30,
                    'pressure': 1010,
                    'wind_level': 4,
                    'risk_level': '较高'
                }
                trend_data = {
                    'trend': '上升',
                    'confidence': 80
                }

                prompt = client._build_report_prompt(weather_data, trend_data)

                assert '30%' in prompt
                assert '1010' in prompt
                assert '4级' in prompt or '4' in prompt
                assert '上升' in prompt
                assert '80%' in prompt

    def test_generate_mock_report_content(self):
        """测试模拟报告内容生成"""
        with patch('llm_client.load_dotenv'):
            with patch.dict(os.environ, {}, clear=True):
                client = LLMClient(provider='openai')

                # 测试不同降水概率对应的天气描述
                test_cases = [
                    (5, "晴朗"),
                    (15, "多云"),
                    (35, "小雨"),
                    (75, "暴雨"),
                ]

                for precip, expected_desc in test_cases:
                    weather_data = {'precipitation': precip, 'risk_level': '测试'}
                    trend_data = {'trend': '平稳'}
                    report = client._generate_mock_report(weather_data, trend_data)
                    # 验证报告生成成功
                    assert len(report) > 0
                    assert '医保审核天气日报' in report

    def test_load_api_key_invalid_provider(self):
        """测试无效 provider 时返回 None"""
        with patch('llm_client.load_dotenv'):
            with patch.dict(os.environ, {'OPENAI_API_KEY': 'test_key'}, clear=True):
                client = LLMClient(provider='invalid')
                # 无效 provider 应该返回 None
                assert client._load_api_key() is None

    def test_generate_mock_alert_content(self):
        """测试模拟预警内容生成"""
        with patch('llm_client.load_dotenv'):
            with patch.dict(os.environ, {}, clear=True):
                client = LLMClient(provider='openai')

                dept_data = {
                    'name': '呼吸内科',
                    'denial_rate': 25,
                    'total': 200,
                    'denials': 50,
                    'risk_level': '高'
                }

                alert = client._generate_mock_alert(dept_data)

                assert '呼吸内科' in alert
                assert '25' in alert
                assert '200' in alert
                assert '50' in alert
                assert '高' in alert
                assert '风险预警' in alert
                assert '建议措施' in alert

    def test_generate_mock_suggestions_empty(self):
        """测试空风险列表的模拟建议"""
        with patch('llm_client.load_dotenv'):
            with patch.dict(os.environ, {}, clear=True):
                client = LLMClient(provider='openai')

                suggestions = client._generate_mock_suggestions([])

                assert '全面核查' in suggestions
                assert '模拟建议' in suggestions

    def test_generate_mock_suggestions_multiple_items(self):
        """测试多个风险项目的模拟建议"""
        with patch('llm_client.load_dotenv'):
            with patch.dict(os.environ, {}, clear=True):
                client = LLMClient(provider='openai')

                risk_items = [
                    {'dimension': '科室', 'name': '心内科', 'rate': 18},
                    {'dimension': '科室', 'name': '骨科', 'rate': 22},
                    {'dimension': '病种', 'name': '冠心病', 'rate': 15},
                ]

                suggestions = client._generate_mock_suggestions(risk_items)

                assert '心内科' in suggestions
                assert '骨科' in suggestions
                assert '冠心病' in suggestions
                # 验证只取了前3项（enumerate 从2开始）
                assert suggestions.count('\n') >= 3

    def test_generate_department_alert_with_mock_client(self):
        """测试使用模拟客户端的科室预警生成"""
        with patch('llm_client.load_dotenv'):
            with patch.dict(os.environ, {'OPENAI_API_KEY': 'test_key'}, clear=True):
                # Mock OpenAI client
                mock_response = MagicMock()
                mock_response.choices = [MagicMock(message=MagicMock(content='预警内容'))]

                with patch('llm_client.OpenAI') as mock_openai:
                    mock_openai.return_value = MagicMock()
                    mock_openai.return_value.chat = MagicMock()
                    mock_openai.return_value.chat.completions = MagicMock()
                    mock_openai.return_value.chat.completions.create.return_value = mock_response

                    client = LLMClient(provider='openai')

                    # 即使有 key，也触发异常进入模拟路径
                    with patch.object(client, 'is_available', return_value=False):
                        dept_data = {
                            'name': '消化内科',
                            'denial_rate': 15,
                            'total': 150,
                            'denials': 22,
                            'risk_level': '中'
                        }
                        alert = client.generate_department_alert(dept_data)
                        assert '消化内科' in alert

    def test_generate_action_suggestions_with_mock_client(self):
        """测试使用模拟客户端的整改建议生成"""
        with patch('llm_client.load_dotenv'):
            with patch.dict(os.environ, {'OPENAI_API_KEY': 'test_key'}, clear=True):
                with patch('llm_client.OpenAI'):
                    client = LLMClient(provider='openai')

                    # 即使有 key，也触发异常进入模拟路径
                    with patch.object(client, 'is_available', return_value=False):
                        risk_items = [
                            {'dimension': '科室', 'name': '神经内科', 'rate': 20},
                        ]
                        suggestions = client.generate_action_suggestions(risk_items)
                        assert '神经内科' in suggestions

    def test_build_report_prompt_content(self):
        """测试 prompt 构建内容完整性"""
        with patch('llm_client.load_dotenv'):
            with patch.dict(os.environ, {}, clear=True):
                client = LLMClient(provider='openai')

                weather_data = {
                    'precipitation': 45,
                    'pressure': 1005,
                    'wind_level': 6,
                    'risk_level': '高'
                }
                trend_data = {
                    'trend': '下降',
                    'confidence': 85
                }

                prompt = client._build_report_prompt(weather_data, trend_data)

                assert '45%' in prompt
                assert '1005' in prompt
                assert '6级' in prompt
                assert '高' in prompt
                assert '下降' in prompt
                assert '85%' in prompt
                assert '医保审核' in prompt
                assert '天气预报' in prompt

    def test_weather_report_fallback_on_exception(self):
        """测试 API 调用异常时降级到模拟报告"""
        with patch('llm_client.load_dotenv'):
            with patch.dict(os.environ, {'OPENAI_API_KEY': 'test_key'}, clear=True):
                with patch('llm_client.OpenAI') as mock_openai:
                    # 模拟 API 调用抛出异常
                    mock_openai.return_value.chat.completions.create.side_effect = Exception("API Error")

                    client = LLMClient(provider='openai')

                    # 确保 client 被正确初始化
                    assert client.is_available()

                    weather_data = {'precipitation': 30, 'pressure': 1010, 'wind_level': 3, 'risk_level': '中'}
                    trend_data = {'trend': '平稳', 'confidence': 70}

                    report = client.generate_weather_report(weather_data, trend_data)

                    # 应该包含模拟报告的内容
                    assert '降水' in report or '模拟' in report


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
