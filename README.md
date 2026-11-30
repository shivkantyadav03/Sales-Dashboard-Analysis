# Sales Dashboard Analysis

Sales Dashboard Analysis combines the existing customer shopping analysis, PostgreSQL business queries, and Power BI report with a local Streamlit app. It presents descriptive purchase analytics, reproducible exploratory K-Means customer profiles, and transparent rule-based business insights.

The application works from the included CSV without a database or external AI service. PostgreSQL is optional. The existing Power BI file is preserved and downloadable; it is not embedded as an interactive web report.

## Business problem and objectives

The project explores how customer demographics, product choices, recorded purchase amounts, shipping, discounts, ratings, and subscription status vary in the available customer-level snapshot. The objectives are to:

- Prepare the source dataset consistently with the existing notebook.
- Summarize purchase amount and customer/product patterns.
- Reuse vetted SQL questions against the notebook-prepared PostgreSQL table.
- Explore customer profile groups with unsupervised K-Means.
- Make evidence-based observations accessible in a local BI interface.

## Dataset and verified figures

`customer_shopping_behavior.csv` contains 3,900 rows and 18 columns. Each customer ID is unique. The original data has 37 missing review ratings; the notebook imputes them using the median rating within each product category. `Discount Applied` matches `Promo Code Used` in every row, so the prepared data removes the redundant promo-code field after validating that equality.

Figures below were recalculated from the CSV; amounts are in USD.

| Measure | Verified result |
|---|---:|
| Customer records / unique customer IDs | 3,900 / 3,900 |
| Male total purchase amount | $157,890 |
| Female total purchase amount | $75,191 |
| Express average purchase amount | $60.48 |
| Standard average purchase amount | $58.46 |
| Subscriber average purchase amount | $59.49 |
| Non-subscriber average purchase amount | $59.87 |
| Subscriber share of total purchase amount | 26.88% |

These are descriptive statistics, not evidence of causality. In particular, subscriber average purchase is slightly lower than non-subscriber average purchase in this dataset.

## System architecture

```mermaid
flowchart TD
    CSV[Original CSV] --> PREP[Python + pandas shared preparation]
    PG[Optional prepared PostgreSQL table] --> PREP
    PREP --> SQL[Existing predefined SQL analyses]
    PREP --> ML[StandardScaler + K-Means segmentation]
    PREP --> INSIGHTS[Local rule-based Business Insights]
    SQL --> APP[Streamlit BI application]
    ML --> APP
    INSIGHTS --> APP
    APP --> PBIX[Download preserved Power BI PBIX]
```

### Analysis workflow

```mermaid
flowchart LR
    SOURCE[Select CSV or PostgreSQL] --> VALIDATE[Validate schema and prepare fields]
    VALIDATE --> EXPLORE[Dashboard summaries and filters]
    VALIDATE --> QUERIES[Predefined SQL or CSV equivalents]
    VALIDATE --> CLUSTER[Compare k=2..6 and inspect K-Means profiles]
    VALIDATE --> QA[Ask a supported local analytics question]
    EXPLORE --> REVIEW[Review evidence and dataset limitations]
    QUERIES --> REVIEW
    CLUSTER --> REVIEW
    QA --> REVIEW
    REVIEW --> POWERBI[Open/download original PBIX in Power BI Desktop]
```

## Existing implementation reused

- `Customer_Shopping_Behavior_Analysis.ipynb` remains the analysis notebook. Its cleaning conventions, category-median rating imputation, quartile age groups, frequency-to-days mapping, and prepared PostgreSQL table name (`customer`) are reflected in the shared Python layer. Phase 1 changed only database connection cells 19, 22, and 25 to environment-backed SQLAlchemy URLs and made table replacement opt-in.
- `customer_behavior_sql_queries.sql` remains the only SQL query text source. The app offers Q1–Q6 only; Q7 and all later queries are not included in the selector. The original SQL file remains unchanged.
- `Sales Dashboard Analysis.pbix` remains unchanged and is available to download from the app.

## Analytics and ML

The Sales Analytics page includes interactive filters and summaries for gender, category, shipping, subscription status, discounts, age group, and product ratings. Amounts are labelled as purchase amount; they are not profit.

Customer segmentation uses these five numerical profile features:

- Age
- Purchase amount
- Previous purchases
- Reported purchase-frequency days
- Review rating

`StandardScaler` puts features on comparable scales before K-Means. Candidate cluster counts from 2 through 6 are evaluated using silhouette score and inertia; the highest silhouette score is the initial suggestion, and users may select another candidate. The model uses `random_state=42` and `n_init=20`. A two-component PCA chart is a projection for visualization, not the original five-dimensional space. Profiles and recommendations describe measured differences only. Clusters are exploratory, not validated personas.

Business Insights is a controlled, local question-to-calculation interface. It returns an answer with evidence and a cautious next step. It does not use a hosted LLM, send customer-level data externally, or answer unsupported questions as if the data contained those fields.

## Data limitations

This is a one-row-per-customer snapshot with no transaction dates, channel, product cost, or margin. Therefore the application does not claim:

- Sales time-series, season-over-time, or future purchase forecasts.
- Online/offline comparisons.
- Profit, margin, or customer lifetime value.
- Subscription-caused spending differences or other causal effects.
- Customer journeys from repeated dated transactions.

The dataset has no zero-previous-purchase customers; the SQL segmentation labels should not be interpreted as a first-time/returning customer lifecycle. The 37 original missing review ratings are imputed for analysis, which can affect rating averages.

## Project files

```text
Sales-Dashboard-Analysis-main/
├── app.py
├── requirements.txt
├── README.md
├── INTERVIEW_GUIDE.md
├── .env.example
├── .gitignore
├── customer_shopping_behavior.csv
├── customer_behavior_sql_queries.sql
├── Customer_Shopping_Behavior_Analysis.ipynb
├── Customer_Segmentation_KMeans.ipynb
├── Sales Dashboard Analysis.pbix
├── Business Problem  Document.pdf
├── Customer Shopping Behavior Analysis.pdf
├── Customer-Shopping-Behavior-Analysis.pptx
├── pages/
│   ├── 0_Overview.py
│   ├── 1_Sales_Analytics.py
│   ├── 2_Customer_Segmentation.py
│   ├── 3_SQL_Analytics.py
│   ├── 4_Business_Insights.py
│   ├── 5_Power_BI.py
├── src/
│   ├── __init__.py
│   ├── analytics.py
│   ├── business_insights.py
│   ├── config.py
│   ├── data.py
│   ├── segmentation.py
│   ├── sql_loader.py
│   └── ui.py
└── tests/
    ├── test_analytics.py
    ├── test_assets.py
    ├── test_business_insights.py
    ├── test_config.py
    ├── test_data.py
    ├── test_segmentation.py
    ├── test_sql_loader.py
    └── test_streamlit_app.py
```

## Install and launch (Windows PowerShell)

From the project directory:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
streamlit run app.py
```

If PowerShell blocks activation, use the venv interpreter directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

The app opens on the Overview page. Use the sidebar for the other sections. **CSV (local)** is the default and needs no credentials.

## Optional PostgreSQL setup

The SQL file uses PostgreSQL syntax. The app expects the exact table produced by the notebook's PostgreSQL cells: a table named `customer` in the configured database with these prepared columns:

```text
customer_id, age, gender, item_purchased, category, purchase_amount, location,
size, color, season, review_rating, subscription_status, shipping_type,
discount_applied, previous_purchases, payment_method, frequency_of_purchases,
age_group, purchase_frequency_days
```

The app validates the live table schema before reads or query execution. A missing/mismatched schema is reported and the CSV fallback remains available. No database is required to use dashboards, CSV SQL equivalents, clustering, insights, or PBIX download.

For PostgreSQL access:

1. Prepare/load the table using the existing notebook's transformations. Do not opt in to replacing a table unless that is intentional and a backup exists.
2. Create a dedicated least-privilege app role with read-only `SELECT` permission on the prepared table; do not use database superuser credentials.
3. Configure the `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT`, and `POSTGRES_DB` environment variables in the process that launches Streamlit.
4. Set `SALESIQ_DATA_SOURCE=postgres` in the environment used to launch Streamlit. If the connection or exact schema is unavailable, the application falls back silently to CSV. The default is `SALESIQ_DATA_SOURCE=csv`.

`.env.example` is a template and is not automatically loaded by Jupyter or Streamlit. Never put real credentials in the repository or documentation. `.gitignore` excludes local `.env` and Streamlit secrets files.

## Power BI

In the **Power BI Dashboard** section, download the existing `Sales Dashboard Analysis.pbix` and open it with Power BI Desktop. Streamlit cannot render a PBIX as an interactive report by itself. Power BI Service embedding is not configured and would require separate publishing, authentication, and access controls.

## Tests

Run the test suite from the project directory:

```powershell
python -m pytest -q .\tests
```

The tests cover data preparation, known CSV-derived figures, SQL source parsing and Q7 exclusion, config URL construction, K-Means reproducibility/profiles, local insights, asset availability, and Streamlit page execution. Tests do not require a live PostgreSQL server. To validate actual PostgreSQL operation, configure an authorized read-only account and select PostgreSQL in the app.

## Security

- Credentials are read from environment variables, not source literals.
- The default data source is the local CSV. PostgreSQL is optional.
- SQL execution is restricted to predefined read-only statements in the existing SQL file; user-entered arbitrary SQL is not accepted.
- A read-only transaction and exact schema check protect database reads.
- The notebook's `to_sql` replacement option fails by default; `ALLOW_REPLACE_CUSTOMER_TABLE=true` is an explicit opt-in.
- Rotate the previously exposed notebook credentials if valid or shared. Do not use privileged default accounts for the app.

## Future enhancements

With appropriate new data and separate validation, future work could add time-based purchase outcomes, margin-aware analysis, authenticated Power BI Service embedding, and controlled campaign experiments. Such capabilities are not implemented in this snapshot-based project.
