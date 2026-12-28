<div align="center">

# 📈 Sales Forecasting System

### *Predict Tomorrow. Grow Today.*

**Intelligent Sales Forecasting & Business Analytics for Windows**

![Python](https://img.shields.io/badge/Python-3.10+-087443?style=for-the-badge&logo=python&logoColor=white)
![CustomTkinter](https://img.shields.io/badge/UI-CustomTkinter-16A36A?style=for-the-badge)
![ML](https://img.shields.io/badge/ML-scikit--learn%20%7C%20XGBoost-087443?style=for-the-badge)
![SQLite](https://img.shields.io/badge/Database-SQLite-16A36A?style=for-the-badge&logo=sqlite&logoColor=white)
![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-087443?style=for-the-badge)

[Features](#-features) • [Installation](#-installation) • [Dataset](#-dataset) • [Usage](#-usage) • [Models](#-forecasting-models)

</div>

---

## 🌿 Overview

Sales Forecasting System turns a CSV or Excel sales file into dashboards, rankings and forecasts.
Every number comes from your data, and models are compared on periods they were not trained on.

## ✨ Features

| | Module | What it does |
|---|---|---|
| 📊 | **Dashboard** | KPI cards, monthly revenue and daily sales charts |
| 🗂️ | **Dataset** | Column mapping, preview, invalid row and duplicate handling |
| 🔮 | **Forecasting** | Sales and demand forecasts, model comparison, residuals |
| 📦 | **Products** | Product and category revenue, units and share |
| 🌍 | **Regions** | Regional revenue ranking |
| 🕘 | **History** | Saved forecasts in SQLite |
| 📤 | **Export** | Forecasts, rankings and history to CSV or Excel |


## 🔄 How it works

```mermaid
flowchart LR
    A[CSV / Excel] --> B[Map columns] --> C[Clean data] --> D[Train and compare] --> E[Forecast] --> F[(SQLite)]
    E --> G[Export]
```

## 🚀 Installation

```bat
cd Sales Forecasting System
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## 📁 Dataset

| App field | Superstore column | Required |
|---|---|:---:|
| Date | Order Date | ✅ |
| Revenue | Sales | ✅ |
| Quantity | Quantity | Optional |
| Product | Product Name | Optional |
| Category | Category | Optional |
| Region | Region | Optional |
| Order | Order ID | Optional |

Leave **Dates are day-first** unchecked for this file.

## 🧭 Usage

1. **Dataset:** choose your file, check the mapping and click **Apply mapping**.
2. **Forecasting:** pick target, frequency, horizon, model and product.
3. Click **Train and forecast**. Choose `quantity` as the target for demand.
4. Export the results, or review them later under **History**.

## 🤖 Forecasting models

`Seasonal Naive` · `Linear Regression` · `Decision Tree` · `Random Forest` · `Gradient Boosting` · `XGBoost` · `ARIMA`

- The last 20% of periods (at least 4) are held out in time order, with no shuffling.
- **Best model** means the lowest MAE. RMSE, sMAPE and R² are also shown.
- The same holdout picks the winner, so its error is somewhat optimistic.
- Periods with no records count as zero sales.
- Models are retrained on each run and are not saved to disk.

## 🏗️ Project structure

```text
Sales Forecasting System/
├── Sales Forecasting System.py            # User interface
├── engine.py          # Cleaning, forecasting, database
├── requirements.txt
├── README.md
└── sales_history.db   # Created on first use
```

## 🗺️ Roadmap

- [ ] Trend analysis page
- [ ] What-if simulation
- [ ] Business insights
- [ ] PDF reports
- [ ] Settings and About pages
- [ ] Search and date filters
- [ ] Prophet and custom icons

---

## 👨‍💻 Developer

<p align="center">
  <b>Zabir Hasan</b>
  <br />
  Python Developer | Machine Learning Enthusiast
  <br />
  🌐 <a href="https://www.zabirhasan.com">www.zabirhasan.com</a>
</p>

