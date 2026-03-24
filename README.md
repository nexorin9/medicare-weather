# 医保拒付天气预报

将医保审核风险可视化为「天气预报」——让医院管理者直观了解医保审核风险分布，主动调配资源，减少被动拒付。

## 项目简介

**核心理念**：将复杂的医保审核数据转化为直观的「天气」隐喻，帮助医院管理层、医保办、信息科等人员快速把握风险概况。

医保结算数据经过本项目分析后，管理者看到的不再是枯燥的百分比和数字，而是一目了然的「天气」——哪个科室将迎来「暴风雨」，哪个科室「晴空万里」，让风险变得可感知、可预期。

| 医保指标 | 天气隐喻 | 说明 |
|---------|---------|------|
| 拒付率 | 降水概率（0-100%） | 拒付率越高，「下雨」可能性越大 |
| 通过率 | 气压（hPa） | 通过率高 = 高气压 = 晴天；通过率低 = 低气压 = 阴天 |
| 欺诈风险 | 风力等级（0-12级） | 风力越大，欺诈风险越高 |
| 高费用异常 | 极端天气（台风/暴雨） | 单次费用异常高，标记为极端天气事件 |

### 天气预报等级说明

| 天气等级 | 降水概率 | 风险等级 | 建议动作 |
|---------|---------|---------|---------|
| ☀️ 晴 | 0-15% | 低风险 | 正常监控 |
| 🌤️ 多云 | 16-30% | 中低风险 | 关注变化 |
| ⛅ 阴 | 31-50% | 中等风险 | 加强审核 |
| 🌧️ 雨 | 51-70% | 中高风险 | 需要关注 |
| ⛈️ 雷暴 | 71-85% | 高风险 | 重点关注 |
| 🌀 台风 | 86-100% | 极高风险 | 立即处理 |

## 功能特性

- **多维度分析**：按科室、病区、医生、病种、医保类型（职工/居民/新农合）、时间等维度聚合拒付率
- **风险预测**：基于逻辑回归模型预测未来7天/30天风险趋势，提供置信区间
- **通俗报告**：LLM生成易懂的风险描述、科室预警和整改建议（需配置API Key）
- **交互图表**：Plotly生成的天气风险热力图、时间趋势折线图、多维度雷达图
- **双模式使用**：命令行模式（适合批处理）和Web服务模式（适合交互分析）
- **Docker部署**：支持Docker一键启动

## 安装步骤

### 环境要求

- Python 3.11+
- Windows / Linux / macOS

### 安装流程

```bash
# 克隆项目
git clone <repo_url>
cd medicare-weather

# 安装依赖
pip install -r requirements.txt

# 复制环境变量模板（如需LLM功能）
cp .env.example .env
# 编辑 .env 填入 API Key（可选，不填入也能运行，使用模拟报告）
```

### Docker部署（可选）

```bash
# 一键启动
docker-compose up -d

# 访问 http://localhost:5000
```

## 使用方法

### 命令行模式

适合定期批处理、集成到现有系统：

```bash
# 基本用法
python main.py --file data/medicare_sample.xlsx --output ./reports

# 指定预测天数
python main.py --file data/medicare_sample.xlsx --days 30 --output ./reports

# 按科室维度分析
python main.py --file data/medicare_sample.xlsx --dimension 科室 --output ./reports

# 跳过LLM（无API Key时）
python main.py --file data/medicare_sample.xlsx --no-llm --output ./reports

# 查看完整帮助
python main.py --help
```

**命令行参数说明：**

| 参数 | 说明 | 默认值 |
|------|------|-------|
| `--file`, `-f` | 医保结算文件路径（xlsx/csv） | 必需 |
| `--output`, `-o` | 输出目录 | ./output |
| `--days`, `-d` | 预测天数 | 7 |
| `--dimension`, `-dim` | 分析维度（科室/医生/病种/医保类型） | 科室 |
| `--no-llm` | 跳过LLM生成，使用模拟报告 | False |
| `--llm-provider` | LLM提供商（openai/claude） | openai |

### Web服务模式

适合交互式分析、分享给非技术人员：

```bash
# 启动服务
python src/app.py
# 或
python run.py

# 访问 http://localhost:5000
```

Web模式功能：
- 拖拽上传结算文件
- 选择预测天数和分析维度
- 查看交互式天气风险图表
- 下载HTML报告

## 示例数据

项目附带30天模拟医保结算数据（`data/medicare_sample.xlsx`），包含：

- **5个科室**：心内科、神经内科、呼吸内科、消化内科、骨科
- **10名医生**：覆盖各科室
- **20种病种**：常见住院病种
- **3种医保类型**：职工医保、居民医保、新农合
- **1527条结算记录**：模拟真实数据分布

各科室设计有不同的拒付率，用于演示风险差异：
- 骨科：~23%（高风险，「雷暴」）
- 心内科：~19%（中高风险，「雨」）
- 神经内科：~17%（中等风险，「阴」）
- 呼吸内科：~12%（中低风险，「多云」）
- 消化内科：~12%（低风险，「多云」）

## 示例输出

### 命令行输出

```
$ python main.py --file data/medicare_sample.xlsx --output ./reports --days 7 --no-llm

========== 医保拒付天气预报 ==========

📊 数据加载完成: 1527 条结算记录
📅 分析时间范围: 2026-02-24 至 2026-03-25

🏥 各科室风险等级:
  心内科: 降水概率 19% 🌧️ (今日: 多云)
  神经内科: 降水概率 17% 🌧️ (今日: 多云)
  呼吸内科: 降水概率 12% ⛅ (今日: 阴)
  消化内科: 降水概率 12% ⛅ (今日: 阴)
  骨科: 降水概率 24% ⛈️ (今日: 雷暴)

📈 预测趋势（未来7天）:
  全院平均拒付率: 16.8% → 17.2% (↑ 0.4%)
  高风险科室: 骨科、心内科

📁 报告已生成: ./reports/medicare_weather_20260325_143052.html
```

### Web界面预览

Web界面包含以下模块：
- **天气概览**：全院风险等级总览（降水概率、气压、风力）
- **未来天气预报**：7天/30天趋势预测卡片
- **科室风险热力图**：各科室拒付率分布
- **趋势折线图**：时间序列风险变化
- **科室风险雷达图**：多维度对比
- **AI分析报告**：LLM生成的风险解读和整改建议

## 技术栈

| 类别 | 技术 | 说明 |
|------|------|------|
| 数据处理 | pandas, numpy | 数据加载、清洗、聚合 |
| 机器学习 | scikit-learn | 逻辑回归趋势预测、置信区间 |
| 可视化 | Plotly | 交互式图表生成 |
| Web框架 | Flask | Web服务 |
| 前端 | Bootstrap, JavaScript | 响应式UI、图表渲染 |
| AI接口 | OpenAI GPT / Claude | 自然语言报告生成（可选） |
| 配置 | PyYAML | YAML配置文件读取 |
| 容器化 | Docker, docker-compose | 一键部署 |

## 项目结构

```
medicare-weather/
├── README.md                 # 本文件
├── requirements.txt          # Python依赖
├── .env.example              # 环境变量模板
├── config.yaml               # 配置文件
├── Dockerfile                # Docker镜像
├── docker-compose.yml        # Docker编排
├── main.py                   # 命令行入口
├── run.py                    # Web启动脚本
├── src/
│   ├── __init__.py
│   ├── loader.py             # 数据加载模块
│   ├── weather_mapper.py     # 天气隐喻映射
│   ├── predictor.py           # 趋势预测引擎
│   ├── llm_client.py          # LLM客户端
│   ├── visualizer.py          # 图表生成
│   └── app.py                 # Flask Web应用
├── templates/
│   ├── index.html             # 文件上传页面
│   └── report.html            # 报告展示页面
├── data/
│   └── medicare_sample.xlsx   # 示例数据
├── tests/                    # 测试套件
└── output/                   # 命令行输出目录（自动创建）
```

## 配置文件说明

`config.yaml` 提供丰富的自定义选项：

- **天气阈值**：自定义各天气等级对应的指标范围
- **预测参数**：调整逻辑回归模型参数
- **LLM提示词**：自定义AI报告的生成模板
- **医院个性化**：配置科室列表、医保类型等

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
