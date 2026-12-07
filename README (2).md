# BusinessIQ Suite — Restaurant Edition

**Restaurant management meets data science.**

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Web%20App-FF4B4B?logo=streamlit&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-Data%20Analytics-150458?logo=pandas&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Optional%20Storage-4169E1?logo=postgresql&logoColor=white)
![Status](https://img.shields.io/badge/Status-Early%20Release-orange)

BusinessIQ Suite is a data-driven restaurant management application built with Python and Streamlit. It brings operational records, financial analysis, business intelligence and predictive analytics into one interactive workspace, helping restaurant owners and managers understand performance and evaluate business decisions.

The project combines **Data Science (DS)** and **Business Management** through practical restaurant use cases: sales forecasting, menu engineering, food and labour cost analysis, inventory monitoring and scenario modelling.

> **Project status:** early-release, single-restaurant application. The demonstration uses fictional or temporary session data. This is not yet a production-certified or multi-tenant SaaS platform. See [security and limitations](#security-and-limitations) before using real business records.

## Table of contents

- [Project objectives](#project-objectives)
- [Features](#features)
- [Data science and analytics](#data-science-and-analytics)
- [Business metrics](#business-metrics)
- [Technology stack](#technology-stack)
- [Project structure](#project-structure)
- [Getting started locally](#getting-started-locally)
- [Deploy to Streamlit Community Cloud](#deploy-to-streamlit-community-cloud)
- [Configure persistent PostgreSQL storage](#configure-persistent-postgresql-storage)
- [Using the application](#using-the-application)
- [Data model](#data-model)
- [Testing and verification](#testing-and-verification)
- [Troubleshooting](#troubleshooting)
- [Security and limitations](#security-and-limitations)
- [Commercial development roadmap](#commercial-development-roadmap)
- [Contributing and licensing](#contributing-and-licensing)

## Project objectives

Restaurants operate with tight margins, variable demand, changing ingredient costs and complex staffing requirements. BusinessIQ Suite is designed to help address these challenges by:

- Consolidating sales, stock, labour and operating expense records.
- Turning operational data into understandable key performance indicators (KPIs).
- Forecasting near-term sales and ingredient requirements using historical observations.
- Identifying menu items that contribute most to profitability.
- Highlighting potential cost pressures and low-stock situations.
- Supporting evidence-based decisions through adjustable business scenarios.

The application is aimed at independent restaurants, cafés, small hospitality businesses and people developing practical business analytics or data science skills. The default currency is GBP (£), monetary inputs are net of VAT, and the application uses the Europe/London date context.

## Features

| Module | Implemented functionality |
| --- | --- |
| Executive dashboard | Date-range filters, net sales, recorded operating contribution, food cost %, labour %, covers, average spend, prime cost %, expense totals and sales chart. |
| Sales management | Add, edit, delete and export sales lines with dish, date, portions, unit selling price and food cost. |
| Service days | Record covers per date; supports zero-sales days in forecasting when explicitly recorded. |
| Menu management | Maintain dish names, categories, selling prices and food costs. |
| Menu analysis | Analyse actual dish sales, revenue, contribution, margin per portion and menu-engineering classifications. |
| Inventory | Maintain ingredient quantities, units, unit costs and reorder thresholds. |
| Stock usage | Log usage, waste and purchases; use historical usage for ingredient forecasting. |
| Employees and shifts | Maintain employee reference records and record planned or completed shifts, hours and hourly pay. |
| Expenses | Maintain dated operating expenses, categories and descriptions. |
| Reservations | Track guest references, dates, times, party sizes, tables and booking status. |
| Suppliers | Maintain supplier names and contact information. |
| Forecasts | Seven-day sales forecast, sales forecast chart, rolling-origin MAE when available and seven-day ingredient usage forecast. |
| Scenario planner | Evaluate changes in price, volume, food unit costs and labour costs. |
| Business insights | Transparent rule-based food cost, labour cost, negative contribution and reorder-point alerts. |
| Reports | Period management summary and downloadable CSV records. |
| Storage | Temporary session-based demo, or optional persistent PostgreSQL workspace with a shared access password. |

The application does not need a paid AI API. Its current intelligence is implemented through statistical forecasting, KPI calculations and rule-based analysis rather than a generative AI model.

## Data science and analytics

### 1. Sales forecasting

The forecast engine in `analytics.py` implements a simple weekday-aware statistical baseline. It is intentionally transparent and interpretable for a small restaurant.

1. Aggregate net sales by date, including explicitly recorded service days with no sales as zero.
2. Sort the recorded observations chronologically.
3. Require at least 14 distinct observation dates.
4. Predict each of the seven calendar days following the latest observed date using the mean of up to four recent observations for that weekday.
5. If no matching weekday is available, use the mean of up to 14 recent observations.

For example, a future Friday is estimated from up to four previously recorded Fridays. This approach can reflect recurring weekday demand patterns without complex machine learning infrastructure.

**Important:** the seven-day forecast starts after the last recorded day, which may not be today. Missing dates are not automatically treated as zero. Enter a service-day record for an actual zero-sales day only when the zero is known. The baseline does not model weather, holidays, marketing campaigns, seasonal events or causal price effects.

### 2. Forecast evaluation

Where sufficient data exists, the model estimates historical prediction error using rolling-origin validation: for each evaluated observation, the prediction uses only earlier observations. The evaluation includes up to the last 14 observations, with at least 14 earlier observations required before each prediction.

Mean Absolute Error (MAE) is calculated as:

```text
MAE = sum(abs(actual - predicted)) / number of evaluated observations
```

A lower MAE indicates a smaller average absolute error on the evaluated history. Sales MAE is expressed in GBP per observed day. At exactly 14 observations a forecast can be produced, but there is no evaluation holdout yet. MAE is not a confidence interval or a guarantee of future accuracy.

### 3. Ingredient demand forecasting

The application aggregates records marked **Usage** by ingredient and date, then applies the same weekday-aware forecasting technique to estimate seven days of ingredient usage. At least 14 distinct usage dates for the selected ingredient are required. Use a consistent measurement unit for every record of an ingredient (for example, kilograms rather than mixing kilograms and grams).

Purchase and waste logs are excluded from usage forecasts. The prediction is an estimate of usage, not an automatic purchase order or replenishment recommendation accounting for lead time.

### 4. Menu engineering

The menu analysis evaluates actual sales within the selected reporting period using two dimensions: popularity (portions sold) and contribution margin per portion.

| Classification | Popularity | Contribution margin | Potential management action |
| --- | --- | --- | --- |
| Star | High | High | Maintain quality and promote strategically. |
| Puzzle | Low | High | Review positioning, visibility or customer awareness. |
| Plowhorse | High | Low | Review portion costs, supplier prices or selling price. |
| Dog | Low | Low | Evaluate the strategic role of the dish before retaining or replacing it. |

High popularity means portions sold are at least 70% of the average portions sold per dish in the analysed sales data. High margin means the dish's margin per portion is at least the weighted average contribution margin per portion across the analysed sales. Only dishes with recorded sales in the period are classified.

### 5. Scenario modelling

The scenario planner allows independent adjustments to selling prices, sales volume, food unit costs and labour costs. It recalculates a hypothetical operating contribution while holding other recorded operating expenses constant.

```text
Scenario revenue = base revenue × (1 + price change) × (1 + volume change)
Scenario food cost = base food cost × (1 + volume change) × (1 + unit cost change)
Scenario labour cost = base labour cost × (1 + labour cost change)
Scenario contribution = scenario revenue − scenario food cost
                        − scenario labour cost − other operating expenses
```

Adjustments are expressed as fractions in the formula (for example, 5% = 0.05). This is a sensitivity analysis, not a prediction of how customers will actually react to price changes.

## Business metrics

| Metric | Calculation |
| --- | --- |
| Net sales | Sum of portions sold × net selling price per portion. |
| Food cost | Sum of portions sold × food cost per portion. |
| Food cost % | Food cost ÷ net sales × 100. |
| Completed wages | Sum of paid hours × hourly wage for completed shifts only. |
| Labour cost % | Completed wages ÷ net sales × 100. |
| Prime cost % | (Food cost + completed wages) ÷ net sales × 100. |
| Recorded operating contribution | Net sales − food cost − completed wages − recorded other expenses. |
| Average spend per cover | Net sales ÷ recorded covers. |
| Dish contribution margin | Dish sales revenue − recorded food cost for that dish. |
| Reorder alert | On-hand quantity is at or below its recorded reorder threshold. |

Ratios with a zero denominator are displayed as unavailable rather than interpreted as a meaningful zero percentage. Illustrative food and labour cost alert thresholds are currently set at 35% each; these are application defaults, not universal restaurant industry targets.

**Accounting scope:** the recorded operating contribution is not statutory net profit, cash flow or a complete set of business accounts. Payroll taxes, employer National Insurance, pension contributions, depreciation and other costs are not calculated automatically. Enter relevant additional expenses separately where appropriate, avoiding any duplication with food costs and recorded wages. Use consistent reporting periods and net-of-VAT monetary values.

## Technology stack

| Technology | Purpose |
| --- | --- |
| Python | Application logic and forecasting. Python 3.12 is the recommended deployment target. |
| Streamlit | Interactive user interface, forms, charts, tables and download buttons. |
| Pandas | Data aggregation and management reporting. |
| SQLAlchemy | Database connection and parameterised SQL operations. |
| Psycopg | PostgreSQL database driver. |
| PostgreSQL | Optional persistent storage for restaurant records. |
| GitHub | Source control and deployment source. |
| Streamlit Community Cloud | Intended hosting platform for the demonstration. |

## Project structure

```text
businessiq-restaurant-suite/
├── app.py                   # Streamlit UI, records, dashboard and database access
├── analytics.py             # Weekday forecast and MAE evaluation
├── requirements.txt         # Python package requirements
├── README.md                # Project documentation
├── .gitignore               # Excludes local secrets and development files
└── .streamlit/
    └── config.toml          # Application theme settings
```

The current release uses two Python modules rather than a separate web frontend and API. PostgreSQL, when configured, stores operational records in one table named `businessiq_records` with an ID, module name and JSON-encoded payload. The table is created automatically during initial database access; there is no separate SQL import step.

## Getting started locally

### Prerequisites

- Python 3.12 recommended.
- A terminal or command prompt.
- Internet access to install Python dependencies.
- PostgreSQL only if persistent storage is required.

Download or clone the repository and open a terminal in the directory containing `app.py`.

### Create a virtual environment

```bash
python -m venv .venv
```

Activate on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Activate on macOS or Linux:

```bash
source .venv/bin/activate
```

### Install dependencies and run

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local address printed in the terminal (normally `http://localhost:8501`). No database or API key is required to explore the demo. Select **Load sample restaurant** in the sidebar to populate fictional sales, service, shift, menu, inventory and expense records.

## Deploy to Streamlit Community Cloud

1. Create a GitHub repository, for example `businessiq-restaurant-suite`. Choose visibility appropriate to your intellectual property and testing needs.
2. Extract the application ZIP locally. Upload the files from its root, including the hidden `.streamlit` directory and `.gitignore`. Replace the original README with this one if desired. Do not upload the ZIP alone; Streamlit needs access to `app.py` and `requirements.txt` in the repository.
3. Commit the files to the `main` branch (or the branch you intend to deploy).
4. Open [Streamlit Community Cloud](https://share.streamlit.io/) and sign in. Authorise access to the GitHub repository if requested.
5. Select **Create app** and use the repository deployment option. Configure:

   | Field | Value |
   | --- | --- |
   | Repository | Your GitHub username / `businessiq-restaurant-suite` |
   | Branch | `main` (or your actual branch) |
   | Main file path | `app.py` |
   | App URL | An available name of your choice |
   | Python version | 3.12, if offered in advanced settings |

6. Select **Deploy**. Streamlit installs the requirements and starts the application.
7. Open the URL assigned by Streamlit, load the sample restaurant and check the dashboard and record forms.

The demo requires no secrets. To preserve data across sessions and restarts, configure the database as described below. Do not store actual restaurant or employee information in a publicly accessible demo.

Documentation: [Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud) · [Secrets management](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management).

## Configure persistent PostgreSQL storage

Streamlit Cloud's runtime is not a reliable permanent data store. This application supports a dedicated external PostgreSQL database accessible from the Streamlit runtime.

### 1. Create the database

Provision a PostgreSQL instance with a provider that permits external TLS connections (for example, a managed PostgreSQL service). Use a dedicated database and appropriately restricted database user. The application requires permission to create its own table and read, insert, update and delete its own records. Do not reuse a privileged database account for unrelated systems.

### 2. Set application secrets

For local development, create `.streamlit/secrets.toml`. For Community Cloud, open your deployed application's settings and enter the following in the Secrets configuration:

```toml
DATABASE_URL = "postgresql://USER:PASSWORD@HOST:5432/DBNAME?sslmode=require"
APP_PASSWORD = "REPLACE_WITH_A_UNIQUE_RANDOM_PASSWORD"
```

Replace every placeholder with your own values. Use a randomly generated shared application password of at least 16 characters. URL-encode reserved characters in the database credentials when necessary, and follow your provider's TLS and connection-string guidance. The example enables encrypted transport; use certificate-verifying TLS where supported by your provider and configuration.

The same two settings can alternatively be supplied as environment variables. Both settings must be present and the application password must meet the length requirement, otherwise the application stops with a configuration error.

**Never commit the real secrets file or connection string to GitHub.** The supplied `.gitignore` excludes the local secrets file. Platform secrets should be managed separately from the repository.

### 3. Verify persistent operation

Restart or redeploy if needed, sign in using the configured application password, add a fictional record and reopen the app in a new authenticated session. Confirm the record persists. Delete the test record after checking. Demo session records are not migrated automatically into PostgreSQL.

Restrict app visibility to authorised accounts using the hosting platform's available access controls. Enable backups and test restoring them. The current shared password is an additional basic access gate, not sufficient production authentication.

## Using the application

### First demo session

1. Open the application and click **Load sample restaurant** in the sidebar. The option is available when the demo workspace is empty.
2. Select **Dashboard** and adjust the reporting dates.
3. Select **Menu analysis** to compare fictional dishes by popularity and contribution.
4. Select **Forecasts** to inspect sales projections and MAE.
5. Select **Scenario planner** and change price, volume and cost assumptions.
6. Use **Clear demo records** to reset the temporary workspace when finished.

Sample records do not include ingredient usage history. To see an ingredient forecast, enter at least 14 distinct usage dates with consistent units under **Stock usage**.

### Recommended operating workflow

| Frequency | Suggested activity |
| --- | --- |
| Daily | Record dish sales, covers, completed shifts, ingredient usage, waste, purchases and expenses. Update actual stock counts manually. |
| Weekly | Review forecast accuracy, stock reorder alerts and staffing against recorded sales demand. |
| Monthly | Review menu contribution, prime costs and operating contribution, run pricing scenarios and export management reports. |

To add records, open the relevant sidebar module, choose **New record**, fill the form and save. To edit, select an existing record and save the changes. To delete, select the record and confirm deletion. Each record module supports a CSV export; the Reports page also exports a selected-period management summary.

Menu, employee and inventory records are not automatically linked to corresponding sales, shifts and usage logs. Enter consistent names and actual prices, food costs, hours and wage rates in those transactional records. Updating a menu price or employee wage does not automatically rewrite historical entries.

## Data model

| Record module | Main stored fields |
| --- | --- |
| Sales | Date, dish, portions, net price per portion, food cost per portion. |
| Service days | Date, covers (one record per date). |
| Menu | Dish, category, net price, food cost. |
| Inventory | Ingredient, unit, on-hand quantity, reorder threshold, unit cost. |
| Stock usage | Date, ingredient, quantity, movement type (Usage, Waste or Purchase). |
| Employees | Employee reference/name, role description, hourly wage. |
| Shifts | Date, employee reference, paid hours, hourly pay, Planned or Completed status. |
| Expenses | Date, category, amount, description. |
| Reservations | Date, time, guest reference, party size, table, status. |
| Suppliers | Supplier name, contact details. |

Record IDs are generated as UUIDs. The forms perform basic input validation, including positive sales quantities and reservation party sizes, time format checks and paid shift hours not exceeding 24. Inventory quantities are manually maintained, independent of stock usage records. There is no automatic stock deduction or reservation conflict prevention in this release.

## Testing and verification

At the time of packaging, Python compilation and standalone forecast checks were reported as passed. The complete deployed Streamlit interface and live PostgreSQL integration have not been verified. No live app URL is included because deployment is not yet confirmed.

### Suggested local smoke checks

```bash
python -m py_compile app.py analytics.py
```

The following standalone test can be run from the project root to exercise the forecast function without launching Streamlit:

```python
from datetime import date, timedelta
from analytics import forecast

start = date(2026, 1, 1)
rows = [(start + timedelta(days=i), 100.0) for i in range(28)]
predictions, mae = forecast(rows)

assert len(predictions) == 7
assert all(value == 100.0 for _, value in predictions)
assert mae == 0.0
assert forecast(rows[:13]) == ([], None)
assert forecast(rows + [rows[0]]) == ([], None)
print("Forecast smoke checks passed.")
```

### Pre-release checklist

- [ ] Streamlit starts successfully on the selected Python version.
- [ ] All sidebar pages open without errors.
- [ ] Sample data loads and resets correctly.
- [ ] Adding, editing, deleting and exporting records works in every module.
- [ ] Dashboard totals reconcile against independently calculated test records.
- [ ] Forecast results, dates and insufficient-history handling are correct.
- [ ] Scenario calculations match independently computed examples.
- [ ] Database connection, persistence, backups and restore are verified.
- [ ] Unauthorised users cannot access private records.
- [ ] Mobile and tablet layouts are usable.
- [ ] Security, privacy and commercial hosting requirements have been reviewed.

These are recommended deployment checks, not a claim that they have all passed.

## Troubleshooting

| Problem | What to check |
| --- | --- |
| Streamlit cannot find the entry point | Ensure `app.py` is committed at the configured path and the selected branch is correct. |
| Module import error | Confirm `requirements.txt` and `analytics.py` are in the repository and check the deployment logs. |
| Empty dashboard | Load the sample restaurant or add sales and service records. Expand the date filter if necessary. |
| Forecast unavailable | Enter at least 14 distinct dates with valid sales/service or ingredient usage history. |
| MAE not available | More than 14 observations are needed to leave a historical evaluation point. |
| Records disappear after a new session | You are probably using temporary demo mode; configure persistent PostgreSQL storage. |
| Configuration incomplete | Set both `DATABASE_URL` and `APP_PASSWORD`; the password must contain at least 16 characters. |
| Database connection failed | Check hostname, port, credentials, TLS settings, network accessibility and database permissions. |
| Unable to log in | Check the configured application password, and restart after changing secrets if necessary. |
| Unexpected profit or margin | Check dates, net-of-VAT amounts, cost per portion, completed shifts and duplicated expenses. |
| Inventory not updating after a sale | This is expected in the current version; stock counts must be updated manually. |

Never post your secrets, passwords or connection strings in public issues or screenshots.

## Security and limitations

The application is suitable for demonstration and controlled evaluation with fictional data. Important limitations include:

- A single restaurant workspace; no tenant isolation or individual user accounts, role permissions, audit logs, password reset or login rate limiting.
- A shared access password in database mode, compared using a constant-time comparison; not production-grade authentication.
- Temporary per-session demo storage without a configured database.
- Manual input and CSV exports, not CSV imports, automatic POS synchronisation or integrations with accounting/payroll systems.
- Manual inventory counts and independent usage records; no recipe bill of materials or automated purchase ordering.
- Basic reservation records without online bookings or collision checks.
- Statistical baselines and rule-based insights, not a trained advanced ML system or generative AI service.
- Estimated business metrics, not regulated accounting, tax or payroll software.
- No built-in subscriptions, payments, PDF report export or commercial license file.
- No confirmed live deployment, full end-to-end validation or independent security audit at the time of writing.

Do not enter private customer details, staff personal information, payment card data or sensitive business records in the public demo. Use fictitious guest and employee references while testing. Before using real data, implement individual authentication, appropriate permissions, secure infrastructure, backups, deletion and retention policies, and review applicable UK data protection obligations. Evaluate the hosting provider's availability and resource limits before commercial use.

## Commercial development roadmap

The following are **proposed future enhancements**, not existing features:

| Phase | Planned work |
| --- | --- |
| 1 — Validation | Deploy the demo, complete functional tests, reconcile KPI calculations and collect feedback from restaurant managers. |
| 2 — Production foundation | Individual user authentication, per-restaurant authorisation, database constraints, migrations, audit logs, secure backups and monitoring. |
| 3 — Restaurant operations | POS/CSV imports, recipe-level costing, automatic stock movements, supplier ordering and booking conflict detection. |
| 4 — Advanced analytics | Compare seasonal forecasting models, incorporate events and holidays where suitable, estimate uncertainty, improve demand planning and add staffing scenario tools. |
| 5 — SaaS commercialisation | Multi-restaurant accounts, customer onboarding, billing, custom branding, support processes and a reviewed commercial hosting setup. |

A practical starting market is independent restaurants that want simpler reporting and insight into food costs, labour costs and demand. Validate the product with prospective users before setting subscription prices or making performance claims.

## Contributing and licensing

Suggestions, bug reports and improvements can be tracked through GitHub Issues. Include reproducible steps and fictional test records when reporting a problem.

No explicit open-source license is included in the current application package. Public visibility alone does not grant an open-source license. If you intend to retain the application as a commercial product, decide whether to keep the source private and establish appropriate licensing terms before distribution. Third-party dependencies remain subject to their own licenses.

---

**BusinessIQ Suite — Restaurant Edition**  
Business intelligence • Predictive analytics • Restaurant management • Decision support
