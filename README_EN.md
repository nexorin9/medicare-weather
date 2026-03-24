# Medicare Rejection Weather Forecast

Visualize medical insurance audit risks as a "weather forecast" — helping hospital managers intuitively understand the distribution of insurance audit risks, proactively allocate resources, and reduce passive claim rejections.

## Project Overview

**Core Concept**: Transform complex medical insurance audit data into intuitive "weather" metaphors, helping hospital management, medical insurance offices, IT departments, and other personnel quickly grasp risk profiles.

Instead of seeing枯燥的百分比和数字, managers see一目了然的「天气」— which department is about to face a "storm," which department has "clear skies," making risks perceptible and predictable.

| Insurance Metric | Weather Metaphor | Description |
|-----------------|-----------------|-------------|
| Rejection Rate | Precipitation Probability (0-100%) | Higher rejection rate = higher chance of "rain" |
| Approval Rate | Atmospheric Pressure (hPa) | High approval = high pressure = sunny; Low approval = low pressure = cloudy |
| Fraud Risk | Wind Level (0-12) | Higher wind = higher fraud risk |
| High Cost Anomaly | Extreme Weather (typhoon/rainstorm) | Single high-cost anomaly flagged as extreme weather event |

### Weather Risk Levels

| Weather Level | Precipitation | Risk Level | Recommended Action |
|--------------|--------------|------------|-------------------|
| ☀️ Clear | 0-15% | Low Risk | Normal monitoring |
| 🌤️ Cloudy | 16-30% | Medium-Low Risk | Monitor changes |
| ⛅ Overcast | 31-50% | Medium Risk | Strengthen review |
| 🌧️ Rain | 51-70% | Medium-High Risk | Needs attention |
| ⛈️ Thunderstorm | 71-85% | High Risk | Focus attention |
| 🌀 Typhoon | 86-100% | Extreme Risk | Handle immediately |

## Features

- **Multi-dimensional Analysis**: Aggregate rejection rates by department, ward, doctor, disease type, insurance type (employee/resident/new rural cooperative), time, and other dimensions
- **Risk Prediction**: Logistic regression model predicts risk trends for the next 7/30 days with confidence intervals
- **Plain Language Reports**: LLM generates easy-to-understand risk descriptions, department alerts, and remediation suggestions (requires API Key configuration)
- **Interactive Charts**: Plotly-generated weather risk heatmaps, time trend line charts, multi-dimensional radar charts
- **Dual Mode**: Command-line mode (suitable for batch processing) and Web service mode (suitable for interactive analysis)
- **Docker Deployment**: One-click Docker startup

## Installation

### Requirements

- Python 3.11+
- Windows / Linux / macOS

### Installation Steps

```bash
# Clone the project
git clone <repo_url>
cd medicare-weather

# Install dependencies
pip install -r requirements.txt

# Copy environment template (optional, for LLM features)
cp .env.example .env
# Edit .env to add API Key (optional, works without it using mock reports)
```

### Docker Deployment (Optional)

```bash
# One-click startup
docker-compose up -d

# Access http://localhost:5000
```

## Usage

### Command Line Mode

Suitable for scheduled batch processing and integration with existing systems:

```bash
# Basic usage
python main.py --file data/medicare_sample.xlsx --output ./reports

# Specify forecast days
python main.py --file data/medicare_sample.xlsx --days 30 --output ./reports

# Analyze by department dimension
python main.py --file data/medicare_sample.xlsx --dimension 科室 --output ./reports

# Skip LLM (when no API Key)
python main.py --file data/medicare_sample.xlsx --no-llm --output ./reports

# View full help
python main.py --help
```

**Command Line Parameters:**

| Parameter | Description | Default |
|-----------|-------------|---------|
| `--file`, `-f` | Insurance settlement file path (xlsx/csv) | Required |
| `--output`, `-o` | Output directory | ./output |
| `--days`, `-d` | Forecast days | 7 |
| `--dimension`, `-dim` | Analysis dimension (科室/医生/病种/医保类型) | 科室 |
| `--no-llm` | Skip LLM generation, use mock reports | False |
| `--llm-provider` | LLM provider (openai/claude) | openai |

### Web Service Mode

Suitable for interactive analysis and sharing with non-technical users:

```bash
# Start service
python src/app.py
# or
python run.py

# Access http://localhost:5000
```

Web mode features:
- Drag and drop settlement file upload
- Select forecast days and analysis dimension
- View interactive weather risk charts
- Download HTML reports

## Sample Data

The project includes 30-day simulated medical insurance settlement data (`data/medicare_sample.xlsx`), containing:

- **5 Departments**: Cardiology, Neurology, Respiratory, Gastroenterology, Orthopedics
- **10 Doctors**: Covering all departments
- **20 Disease Types**: Common inpatient diagnoses
- **3 Insurance Types**: Employee insurance, Resident insurance, New Rural Cooperative
- **1527 Settlement Records**: Simulating real data distribution

Each department is designed with different rejection rates to demonstrate risk differences:
- Orthopedics: ~23% (High risk, "Thunderstorm")
- Cardiology: ~19% (Medium-High risk, "Rain")
- Neurology: ~17% (Medium risk, "Overcast")
- Respiratory: ~12% (Medium-Low risk, "Cloudy")
- Gastroenterology: ~12% (Low risk, "Cloudy")

## Sample Output

### Command Line Output

```
$ python main.py --file data/medicare_sample.xlsx --output ./reports --days 7 --no-llm

========== Medicare Rejection Weather Forecast ==========

📊 Data loaded: 1527 settlement records
📅 Analysis time range: 2026-02-24 to 2026-03-25

🏥 Department Risk Levels:
  Cardiology: Precipitation 19% 🌧️ (Today: Cloudy)
  Neurology: Precipitation 17% 🌧️ (Today: Cloudy)
  Respiratory: Precipitation 12% ⛅ (Today: Overcast)
  Gastroenterology: Precipitation 12% ⛅ (Today: Overcast)
  Orthopedics: Precipitation 24% ⛈️ (Today: Thunderstorm)

📈 Forecast Trend (Next 7 days):
  Hospital-wide avg rejection rate: 16.8% → 17.2% (↑ 0.4%)
  High-risk departments: Orthopedics, Cardiology

📁 Report generated: ./reports/medicare_weather_20260325_143052.html
```

### Web Interface Preview

The web interface includes the following modules:
- **Weather Overview**: Hospital-wide risk level summary (precipitation, pressure, wind)
- **Future Forecast**: 7-day/30-day trend prediction cards
- **Department Risk Heatmap**: Rejection rate distribution by department
- **Trend Line Chart**: Time series risk changes
- **Department Risk Radar Chart**: Multi-dimensional comparison
- **AI Analysis Report**: LLM-generated risk interpretation and remediation suggestions

## Tech Stack

| Category | Technology | Description |
|---------|-----------|-------------|
| Data Processing | pandas, numpy | Data loading, cleaning, aggregation |
| Machine Learning | scikit-learn | Logistic regression trend prediction, confidence intervals |
| Visualization | Plotly | Interactive chart generation |
| Web Framework | Flask | Web service |
| Frontend | Bootstrap, JavaScript | Responsive UI, chart rendering |
| AI Interface | OpenAI GPT / Claude | Natural language report generation (optional) |
| Configuration | PyYAML | YAML configuration file reading |
| Containerization | Docker, docker-compose | One-click deployment |

## Project Structure

```
medicare-weather/
├── README.md                 # This file
├── README_EN.md              # English version
├── requirements.txt          # Python dependencies
├── .env.example              # Environment variable template
├── config.yaml               # Configuration file
├── Dockerfile                # Docker image
├── docker-compose.yml        # Docker orchestration
├── main.py                   # Command line entry point
├── run.py                    # Web startup script
├── src/
│   ├── __init__.py
│   ├── loader.py             # Data loading module
│   ├── weather_mapper.py     # Weather metaphor mapping
│   ├── predictor.py          # Trend prediction engine
│   ├── llm_client.py         # LLM client
│   ├── visualizer.py          # Chart generation
│   └── app.py                 # Flask Web application
├── templates/
│   ├── index.html             # File upload page
│   └── report.html            # Report display page
├── data/
│   └── medicare_sample.xlsx   # Sample data
├── tests/                    # Test suite
└── output/                   # Command line output directory (auto-created)
```

## Configuration

`config.yaml` provides rich customization options:

- **Weather Thresholds**: Customize metric ranges for each weather level
- **Prediction Parameters**: Adjust logistic regression model parameters
- **LLM Prompts**: Customize AI report generation templates
- **Hospital Personalization**: Configure department lists, insurance types, etc.

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
