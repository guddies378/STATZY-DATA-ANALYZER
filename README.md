# STATZY DATA ANALYZER

STATZY DATA ANALYZER is a Python-based data analytics platform designed to simplify data exploration, statistical analysis, and reporting.

Built with FastAPI, Streamlit, Pandas, NumPy, SQLAlchemy, and Plotly, STATZY helps users transform raw datasets into meaningful insights.

## Features

- CSV and Excel dataset uploading
- Dataset management and exploration
- Descriptive and statistical analysis
- Correlation analysis
- Interactive data visualizations
- Automated data insights
- Predictive analytics and forecasting
- Advanced trend analysis
- Data quality assessment and cleaning
- Rule-based AI insights
- PDF and Excel report generation
- Centralized application logging
- SQLite database storage

## Technology Stack

| Component | Technology |
|---|---|
| Backend API | FastAPI |
| Dashboard | Streamlit |
| Data Processing | Pandas, NumPy |
| Statistical Analysis | SciPy |
| Machine Learning | Scikit-learn |
| Database | SQLite, SQLAlchemy |
| Visualization | Plotly |
| PDF Reports | ReportLab |
| Excel Processing | OpenPyXL |

## System Requirements

- Windows 10 or Windows 11
- Python 3.14.x
- PowerShell
- Internet connection during initial dependency installation

## Installation

### 1. Clone the repository

```powershell
git clone https://github.com/guddies378/STATZY-DATA-ANALYZER.git

cd STATZY-DATA-ANALYZER
```

### 2. Run the installer

Open PowerShell in the project directory.

If script execution is restricted, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```

Then execute:

```powershell
.\deployment\install.ps1
```

The installer automatically:

- Detects Python 3.14.
- Creates a dedicated `.venv` environment.
- Creates the required data and logs directories.
- Creates `.env` from `.env.example` if it does not already exist.
- Installs production dependencies.
- Initializes the database tables.

Existing environment configuration and database files are preserved.

## Running STATZY

The API and dashboard run as separate processes.

### 1. Start the API

Open a PowerShell terminal:

```powershell
.\deployment\start_api.ps1
```

API address:

http://127.0.0.1:8080

Interactive API documentation:

http://127.0.0.1:8080/docs

### 2. Start the Dashboard

Open a second PowerShell terminal:

```powershell
.\deployment\start_dashboard.ps1
```

Dashboard address:

http://127.0.0.1:8501

Keep both terminals open while using the application.

To stop either service, press `CTRL+C` in its terminal.

## Configuration

STATZY uses a root-level `.env` file for environment configuration.

See `.env.example` for the available settings.

| Variable | Default | Description |
|---|---|---|
| STATZY_DATABASE_URL | Project SQLite database | Database connection URL |
| STATZY_API_HOST | 127.0.0.1 | API host address |
| STATZY_API_PORT | 8080 | API port |
| STATZY_DASHBOARD_PORT | 8501 | Dashboard port |

An empty `STATZY_DATABASE_URL` uses the default SQLite database.

Do not commit `.env` or expose credentials in source control.

## Database and Data Storage

The default SQLite database is stored at:

```text
data/statzy.db
```

Uploaded datasets and other local data are stored separately from application source code.

Important:

- Do not delete `data/statzy.db` if you want to preserve existing records.
- Back up the `data/` directory regularly.
- Keep uploaded datasets and database backups in a safe location.
- The installer does not intentionally overwrite existing database files.

## Application Logs

Application logs are stored in:

```text
logs/
```

The application maintains separate log files for the API, dashboard, and database services.

Log rotation is configured to limit individual log file sizes and retain backup logs.

## Development Environment

For development and testing, create and activate a virtual environment:

```powershell
python -m venv venv

.\venv\Scripts\Activate.ps1
```

Install development dependencies:

```powershell
pip install -r requirements-dev.txt
```

Run the automated test suite:

```powershell
python -m pytest tests/ -v
```

## Troubleshooting

### Python 3.14 not found

Install Python 3.14 and verify:

```powershell
py -3.14 --version
```

### Port already in use

If ports 8080 or 8501 are already occupied, stop the existing application process or configure an available port.

### Dashboard or API fails to start

Check the corresponding log file inside `logs/`.

Verify that the deployment environment exists:

```powershell
Test-Path .venv\Scripts\python.exe
```

If installation is incomplete, inspect the error before rerunning the installer.

### Database configuration problems

Check `.env` and verify that `STATZY_DATABASE_URL` is either blank or contains a valid database connection URL.

## Deployment Notes

The included deployment scripts are designed for local Windows installation.

By default, the API and dashboard bind to `127.0.0.1`, making them accessible from the local machine.

Additional network security, authentication, HTTPS, and production hosting configuration are required before exposing the application to external networks.

## 📜 License

© 2026 Mark James F. Manlangit. All Rights Reserved.
