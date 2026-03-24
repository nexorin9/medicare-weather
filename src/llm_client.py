"""
LLM 客户端模块
支持 OpenAI GPT 和 Claude 接口
"""
import os
import json
import time
from typing import Dict, Optional, List
from dotenv import load_dotenv

# 尝试导入 API 库
try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

try:
    import anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False


class LLMError(Exception):
    """LLM 调用异常"""
    pass


class LLMClient:
    """
    LLM 客户端
    支持 OpenAI GPT 和 Claude
    """

    def __init__(self, provider: str = 'openai', timeout: int = 30, max_retries: int = 2):
        """
        Args:
            provider: 'openai' 或 'claude'
            timeout: API 超时时间（秒）
            max_retries: 最大重试次数
        """
        load_dotenv()
        self.provider = provider
        self.timeout = max(5, min(300, timeout))  # 限制在 5-300 秒之间
        self.max_retries = max(0, min(5, max_retries))  # 限制在 0-5 次
        self.api_key = self._load_api_key()
        self.client = None

        if self.api_key:
            if provider == 'openai' and OPENAI_AVAILABLE:
                self.client = OpenAI(api_key=self.api_key, timeout=self.timeout)
            elif provider == 'claude' and ANTHROPIC_AVAILABLE:
                self.client = anthropic.Anthropic(api_key=self.api_key, timeout=self.timeout * 1000)

    def _load_api_key(self) -> Optional[str]:
        """从 .env 读取 API key"""
        if self.provider == 'openai':
            return os.getenv('OPENAI_API_KEY')
        elif self.provider == 'claude':
            return os.getenv('ANTHROPIC_API_KEY')
        return None

    def is_available(self) -> bool:
        """检查 API 是否可用"""
        return self.client is not None and self.api_key is not None

    def generate_weather_report(self, weather_data: Dict, trend_data: Dict) -> str:
        """
        生成天气风险报告文本

        Args:
            weather_data: 天气指标数据
            trend_data: 趋势数据

        Returns:
            str: 报告文本
        """
        if not self.is_available():
            return self._generate_mock_report(weather_data, trend_data)

        prompt = self._build_report_prompt(weather_data, trend_data)

        last_error = None
        for attempt in range(self.max_retries + 1):
            try:
                if self.provider == 'openai':
                    response = self.client.chat.completions.create(
                        model="gpt-4o-mini",
                        messages=[
                            {"role": "system", "content": "你是一位医保审核专家，擅长用通俗的语言解释复杂的医保数据。"},
                            {"role": "user", "content": prompt}
                        ],
                        max_tokens=1000,
                        temperature=0.7
                    )
                    return response.choices[0].message.content
                elif self.provider == 'claude':
                    response = self.client.messages.create(
                        model="claude-3-5-haiku-20241022",
                        max_tokens=1000,
                        messages=[
                            {"role": "user", "content": prompt}
                        ]
                    )
                    return response.content[0].text
            except Exception as e:
                last_error = str(e)
                if attempt < self.max_retries:
                    # 重试前等待，增加延迟
                    wait_time = (attempt + 1) * 1.5
                    time.sleep(wait_time)
                    continue
                # 所有重试都失败后，使用模拟报告
                return f"[LLM调用失败（已重试{self.max_retries}次），使用模拟报告] {last_error}\n\n" + self._generate_mock_report(weather_data, trend_data)

        # 不太可能到达这里，但以防万一
        return self._generate_mock_report(weather_data, trend_data)

    def generate_department_alert(self, dept_data: Dict) -> str:
        """
        为高风险科室生成预警信息

        Args:
            dept_data: 科室数据

        Returns:
            str: 预警信息
        """
        if not self.is_available():
            return self._generate_mock_alert(dept_data)

        prompt = f"""请为以下高风险科室生成预警信息，语气要专业但易懂，便于科室主任理解：

科室名称：{dept_data.get('name', '未知')}
拒付率：{dept_data.get('denial_rate', 0)}%
总结算数：{dept_data.get('total', 0)}
拒付数：{dept_data.get('denials', 0)}

请用「天气预报」的风格说明风险等级和主要原因，给出切实可行的整改建议。
"""

        last_error = None
        for attempt in range(self.max_retries + 1):
            try:
                if self.provider == 'openai':
                    response = self.client.chat.completions.create(
                        model="gpt-4o-mini",
                        messages=[
                            {"role": "system", "content": "你是一位医保管理专家，擅长用通俗的语言解释复杂的医保数据。"},
                            {"role": "user", "content": prompt}
                        ],
                        max_tokens=500,
                        temperature=0.7
                    )
                    return response.choices[0].message.content
            except Exception as e:
                last_error = str(e)
                if attempt < self.max_retries:
                    wait_time = (attempt + 1) * 1.5
                    time.sleep(wait_time)
                    continue
                return f"[LLM调用失败（已重试{self.max_retries}次）] {last_error}\n\n" + self._generate_mock_alert(dept_data)

        return self._generate_mock_alert(dept_data)

    def generate_action_suggestions(self, risk_items: List[Dict]) -> str:
        """
        生成整改建议

        Args:
            risk_items: 风险项目列表

        Returns:
            str: 整改建议
        """
        if not self.is_available():
            return self._generate_mock_suggestions(risk_items)

        if not risk_items:
            return self._generate_mock_suggestions([])

        risk_text = "\n".join([
            f"- {item.get('dimension', '未知')}: {item.get('name', '未知')}，拒付率{item.get('rate', 0)}%"
            for item in risk_items
        ])

        prompt = f"""请针对以下医保审核风险项目，给出整改建议：

{risk_text}

请按优先级排序，给出具体可操作的整改措施。
"""

        last_error = None
        for attempt in range(self.max_retries + 1):
            try:
                if self.provider == 'openai':
                    response = self.client.chat.completions.create(
                        model="gpt-4o-mini",
                        messages=[
                            {"role": "system", "content": "你是一位医保审核管理专家。"},
                            {"role": "user", "content": prompt}
                        ],
                        max_tokens=800,
                        temperature=0.7
                    )
                    return response.choices[0].message.content
            except Exception as e:
                last_error = str(e)
                if attempt < self.max_retries:
                    wait_time = (attempt + 1) * 1.5
                    time.sleep(wait_time)
                    continue
                return f"[LLM调用失败（已重试{self.max_retries}次）] {last_error}\n\n" + self._generate_mock_suggestions(risk_items)

        return self._generate_mock_suggestions(risk_items)

    def _build_report_prompt(self, weather_data: Dict, trend_data: Dict) -> str:
        """构建报告 prompt"""
        precip = weather_data.get('precipitation', 0)
        pressure = weather_data.get('pressure', 1013)
        wind = weather_data.get('wind_level', 0)
        risk_level = weather_data.get('risk_level', 'unknown')

        trend = trend_data.get('trend', 'unknown')
        confidence = trend_data.get('confidence', 0)

        # 置信区间信息
        ci_info = ""
        if 'confidence_intervals' in trend_data and trend_data['confidence_intervals']:
            intervals = trend_data['confidence_intervals']
            if intervals:
                first_ci = intervals[0]
                last_ci = intervals[-1]
                ci_info = f"- 首日预测置信区间: {first_ci.get('lower', 0)}% ~ {first_ci.get('upper', 0)}%"
                ci_info += f"\n- 末日预测置信区间: {last_ci.get('lower', 0)}% ~ {last_ci.get('upper', 0)}%"

        return f"""请根据以下医保审核「天气」数据，生成一份通俗易懂的风险报告：

今日天气：
- 降水概率（拒付率）: {precip}%
- 气压（通过率）: {pressure} hPa
- 风力等级（欺诈风险）: {wind}级
- 综合风险等级: {risk_level}

趋势预测：
- 趋势: {trend}
- 预测置信度: {confidence}%
{ci_info}

请用「天气预报」的风格撰写报告，让医院管理者能直观理解风险情况。
"""

    def _generate_mock_report(self, weather_data: Dict, trend_data: Dict) -> str:
        """生成模拟报告（无 API key 时使用）"""
        precip = weather_data.get('precipitation', 0)
        risk_level = weather_data.get('risk_level', 'unknown')

        if precip < 10:
            weather_desc = "晴朗"
        elif precip < 30:
            weather_desc = "多云"
        elif precip < 50:
            weather_desc = "小雨"
        else:
            weather_desc = "暴雨"

        # 置信区间信息
        ci_text = ""
        if 'confidence_intervals' in trend_data and trend_data['confidence_intervals']:
            intervals = trend_data['confidence_intervals']
            if intervals:
                first_ci = intervals[0]
                last_ci = intervals[-1]
                ci_text = f"- 首日预测置信区间: {first_ci.get('lower', 0)}% ~ {first_ci.get('upper', 0)}%\n"
                ci_text += f"- 末日预测置信区间: {last_ci.get('lower', 0)}% ~ {last_ci.get('upper', 0)}%"

        return f"""【医保审核天气日报】

今日概况：{weather_desc}
降水概率（拒付率）：{precip}%
综合风险等级：{risk_level}
趋势预测：{trend_data.get('trend', 'unknown')}
预测置信度：{trend_data.get('confidence', 0)}%

风险提示：
- 当前审核环境{risk_level}，建议关注重点科室
- 近期拒付率呈{trend_data.get('trend', 'unknown')}趋势
- 建议加强病种编码准确性审核

预测置信区间：
{ci_text if ci_text else "（数据不足，无法计算置信区间）"}

（此为模拟报告，配置 API Key 可获取更精准的分析）
"""

    def _generate_mock_alert(self, dept_data: Dict) -> str:
        """生成模拟预警"""
        return f"""【{dept_data.get('name', '科室')}风险预警】

⚠️ 风险等级：{dept_data.get('risk_level', '中')}

当前拒付率：{dept_data.get('denial_rate', 0)}%
总结算数：{dept_data.get('total', 0)}
拒付数：{dept_data.get('denials', 0)}

建议措施：
1. 核查高频拒付病种
2. 加强医嘱与诊断匹配度
3. 及时申诉有异议的拒付

（此为模拟预警，配置 API Key 可获取更精准的分析）
"""

    def _generate_mock_suggestions(self, risk_items: List[Dict]) -> str:
        """生成模拟建议"""
        suggestions = ["1. 全面核查高风险科室的结算数据"]
        for i, item in enumerate(risk_items[:3], 2):
            suggestions.append(f"{i}. 重点关注{item.get('name', '未知')}的编码准确性")
        return "\n".join(suggestions) + "\n\n（此为模拟建议，配置 API Key 可获取更精准的分析）"
