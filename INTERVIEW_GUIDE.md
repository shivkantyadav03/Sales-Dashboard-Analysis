# Sales Dashboard Analysis — Interview Guide

## 1-minute project introduction

“I built Sales Dashboard Analysis, a customer shopping behaviour and business intelligence project using Python, SQL, Power BI, and Streamlit. It starts with a dataset of 3,900 unique customer records. I reuse the notebook's data-cleaning steps, including category-median imputation for missing product ratings and feature engineering for age groups and purchase-frequency days. The Streamlit app has an analytics dashboard, optional PostgreSQL query page, reproducible K-Means customer segmentation, local evidence-based business insights, and a download link to my existing Power BI report. I use CSV as the default so the app still works without a database. I also document limitations: the data has no dates, channels, or cost fields, so I do not claim trends, profit, or future predictions.”

## 2–3-minute demonstration script

1. **Overview:** “This is the Sales Dashboard Analysis landing page. It shows the verified number of records and customers, total and average purchase amount, and average review rating. The default data source is CSV, so the project is easy to run.”
2. **Sales Analytics:** “Here I can filter by category, gender, and season. The charts compare purchase amount across groups, shipping averages, subscription averages, discount usage, age groups, and product ratings. The labels use purchase amount rather than profit because the dataset has no cost or margin.”
3. **SQL Analytics:** “The query selector reads the existing PostgreSQL SQL file instead of duplicating its queries. It currently offers Q1–Q6 only; the original SQL file is preserved unchanged. Without a configured PostgreSQL database, the app calculates CSV equivalents.”
4. **Customer Segmentation:** “This is an unsupervised K-Means model. It scales five numeric profile features and compares k from two through six using silhouette score and inertia. The cluster profiles show measured averages. PCA is just a two-dimensional view of the five-feature space.”
5. **Business Insights:** “This page answers supported questions with local Python calculations and displays the numbers behind each answer. It is rule-based, not an external LLM, and it explains when a question needs data that is not available.”
6. **Power BI:** “This button downloads my original PBIX. I open that in Power BI Desktop; I do not claim that Streamlit embeds the PBIX.”
7. **Close:** “The most important limitation is that this is a one-row-per-customer snapshot without dates, channels, or costs. I describe associations only and do not claim future behaviour or causality.”

## How the technologies fit together

- **Python and pandas:** load the CSV or optional database data, validate its schema, impute missing review ratings, standardize fields, and create analysis features.
- **SQL and PostgreSQL:** run the existing named business questions against the notebook-prepared `customer` table. Queries are static and read-only; the app does not accept arbitrary SQL.
- **Power BI:** provides the existing report as a preserved PBIX file for opening in Power BI Desktop.
- **Streamlit:** connects the shared Python calculations and visualizations through local pages.
- **K-Means:** groups customers by standardized numerical profile attributes. The groups are exploratory and do not predict future purchases.
- **StandardScaler:** transforms numerical features to comparable scales so that a feature with larger raw numbers does not dominate distance calculations just because of its units.
- **Silhouette score:** compares how close each point is to its own cluster versus other clusters. A higher score is generally preferable, but it does not prove that the selected groups are useful business personas.
- **Business Insights:** maps a controlled set of question intents to Python summary functions and returns an answer with evidence. No customer data leaves the local application.

## Technical interview questions and simple answers

1. **What problem does the project address?**  
   It makes descriptive customer shopping analysis easier to explore across Python, SQL, Power BI, and a Streamlit interface.

2. **What is the dataset size?**  
   It has 3,900 rows, 18 original columns, and 3,900 unique customer IDs.

3. **How did you handle missing review ratings?**  
   I used the median rating within each product category, matching the existing notebook. The original file has 37 missing ratings.

4. **Why use a median for imputation?**  
   The median is less affected by unusually high or low ratings than the mean. Category-wise imputation also keeps each missing value tied to the product category.

5. **What does the data preparation layer do?**  
   It checks the expected input columns, validates unique customer IDs and discount/promo consistency, imputes ratings, standardizes names, and creates the notebook's age and purchase-frequency features.

6. **Why is PostgreSQL optional?**  
   The project should be easy to demonstrate without a database server. CSV is the default and fallback; PostgreSQL can be selected when configured.

7. **What SQL dialect is used?**  
   PostgreSQL. For example, the original SQL contains `::numeric`, CTEs, window functions, and `LIMIT`.

8. **How do you avoid duplicating SQL query text?**  
   The app reads the offered Q1–Q6 query text from the existing `.sql` file and executes only those selected read-only queries.

9. **Why are only Q1–Q6 offered?**  
   The app's query selector is intentionally limited to the first six queries; the original SQL file remains preserved unchanged.

10. **What does the app do before running a database query?**  
    It checks for the prepared `customer` table and expected column types, then executes the selected query in a read-only transaction.

12. **Why use environment variables for database credentials?**  
    Credentials should not be stored in source code or committed. Environment variables separate secrets from code.

13. **What does `URL.create` add?**  
    It safely builds a SQLAlchemy URL, including passwords containing special characters, without manually concatenating connection strings.

14. **Why make table replacement opt-in?**  
    Replacing a table can drop existing data. The notebook now fails if a target table already exists unless the user explicitly enables replacement.

15. **Why use K-Means?**  
    It is an unsupervised method for exploring groups in numeric customer profiles when there is no target label for segmentation.

16. **Which features go into K-Means?**  
    Age, purchase amount, previous purchases, reported purchase-frequency days, and review rating. Customer ID and subscription status are excluded.

17. **Why scale features first?**  
    K-Means uses distances. StandardScaler helps prevent a feature with larger raw units or range from dominating the distance calculation.

18. **How do you choose the number of clusters?**  
    I compare candidate values from 2 to 6 using silhouette score and inertia. The user can inspect and select a candidate; no value is automatically guaranteed to be best.

19. **What does the silhouette score mean?**  
    It summarizes how close observations are to their own cluster versus other clusters. It is a useful diagnostic, not proof of business value.

20. **Why use PCA in the segmentation page?**  
    PCA projects the five standardized features to two dimensions so I can plot clusters. It is a visualization, not a replacement for the original feature space.

21. **Are the K-Means labels real customer personas?**  
    No. They are exploratory profile groups. I describe them using measured averages and avoid treating them as validated personas.

22. **What is the Business Insights feature?**  
    It is a local rule-based interface that maps supported questions to Python calculations and displays the numerical evidence.

23. **Does Business Insights use an LLM?**  
    No. It requires no API key and does not send customer-level data to an external service.

24. **Why not forecast future purchases?**  
    There are no dates, time-ordered observations, or future outcomes in the dataset, so a forecast cannot be validated.

25. **Can this dataset estimate profit?**  
    No. It has purchase amounts but no product costs or margins.

26. **Can the project prove that subscriptions increase spending?**  
    No. The subscriber average is $59.49 and the non-subscriber average is $59.87 in this snapshot. Even a difference would not establish causation.

27. **What does the Power BI page do?**  
    It offers a download of the original PBIX. Users open it in Power BI Desktop; the app does not claim to embed it interactively.

28. **How do you test the project?**  
    Pytest checks data transformations, known figures, SQL parsing and exclusions, config, model reproducibility, insight answers, asset availability, and Streamlit pages.

29. **How is the clustering reproducible?**  
    The implementation uses a fixed random state and explicit K-Means initialization count; tests compare repeated assignments.

30. **What would you improve with more data?**  
    I would collect dated transaction history, channel, cost, and margin data, then validate any retention, forecast, or profit analysis on appropriate future samples.

## HR and project discussion questions

1. **What was your role in this project?**  
   “I built the shared data-processing code, descriptive analyses, SQL integration, segmentation, Business Insights, Streamlit pages, tests, and documentation while preserving the original notebook, SQL, and Power BI work.”

2. **What was the most challenging part?**  
   “Keeping the results aligned across the notebook, CSV, SQL, and dashboard. I checked the presentation claims against the actual CSV instead of assuming they were correct.”

3. **What did you learn from the conflicting figures?**  
   “I learned to recompute important metrics from the source data. For example, male total purchase amount is higher because there are more male records, while average values tell a different comparison.”

4. **How did you make the project safe to run?**  
   “I removed hardcoded database credential literals from the edited notebook connection cells, read credentials from environment variables, and made destructive table replacement opt-in.”

5. **How do you handle uncertainty in the results?**  
   “I show the evidence, state what the dataset does not contain, and avoid causal or predictive language where the data cannot support it.”

6. **Why did you include clustering?**  
   “It provides an unsupervised way to explore numerical customer profiles, and I make the feature choices and evaluation visible so the result can be questioned.”

7. **How would you explain the project to a non-technical stakeholder?**  
   “It is a dashboard that summarizes what is recorded in the customer data and helps analysts ask better follow-up questions. It does not claim to know what customers will do next.”

8. **What would you do if the PostgreSQL connection failed during a demo?**  
   “The app falls back to the CSV, so the dashboard and local analyses remain available. I would explain that PostgreSQL is an optional integration.”

9. **What would you improve next?**  
   “I would obtain dated, multi-transaction data and cost/channel fields, then work with stakeholders to define measurable outcomes before adding forecasting or profit analysis.”

10. **What are you most proud of?**  
    “The project connects several tools while preserving the original work, and it makes the data limitations clear instead of presenting unsupported predictions.”
