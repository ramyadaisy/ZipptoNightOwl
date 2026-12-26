# 🌙 Zippto Night Owl – AI-Powered Business Analytics

### India AI Open 2026 | Round 2

An end-to-end business analytics project that evaluates the operational performance, customer behaviour and financial sustainability of Zippto's night delivery service.

🚀 **[Explore the Live Dashboard](https://zippto-nightowl-analytics.streamlit.app/)**

---

## 1. Project Overview

Zippto introduced night delivery services between midnight and 4 AM IST. While the service creates additional ordering opportunities, its financial sustainability requires careful evaluation.

This project analyses historical order data, delivery costs, customer behaviour and experimental results to identify profitability challenges and recommend practical business strategies.

The solution combines descriptive analytics, statistical analysis, demand forecasting, interactive simulations and an AI-powered business assistant.

## 2. Business Objectives

- Evaluate the financial sustainability of night deliveries.
- Compare daytime and nighttime operational performance.
- Identify cities with the highest contribution losses.
- Analyse customer retention and repeat ordering behaviour.
- Evaluate the impact of free delivery through A/B testing.
- Estimate future night order demand.
- Simulate delivery fee changes to recover contribution losses.
- Enable natural-language interaction with business analytics.

## 3. Dataset Overview

| Parameter | Value |
|---|---:|
| Raw records | 340,249 |
| Duplicate rows removed | 3,702 |
| Unique records | 336,547 |
| Cleaned delivered orders | 316,981 |
| UTC timestamp records | 102,224 |
| Analysis duration | 16 weeks |
| Night delivery launch | 28 September 2026 |
| Post-launch delivered orders | 173,726 |
| Night orders | 29,343 |
| Cities | 4 |

### Cities Covered

- Bengaluru
- Mumbai
- Hyderabad
- Gurugram

## 4. Data Cleaning and Preparation

The following preprocessing steps were performed to ensure reliable analysis.

- Removed duplicate order records.
- Excluded test orders.
- Standardised inconsistent city names using store information.
- Converted UTC timestamps to Indian Standard Time.
- Separated delivered, cancelled and refunded transactions.
- Linked refund transactions to their original orders.
- Created analytical features for delivery hours and order periods.
- Integrated rider costs, packaging costs and night store operating costs.
- Validated order counts and financial calculations.

## 5. Key Business Findings

### Day vs Night Performance

| Metric | Day | Night |
|---|---:|---:|
| Delivered orders | 144,383 | 29,343 |
| Average order value | ₹575.30 | ₹475.08 |
| On-time delivery | 66.58% | 80.31% |
| Contribution per order | ₹97.17 | -₹21.52 |
| Refunds as % of GMV | 1.81% | 2.72% |
| Total contribution | ₹14,030,313.76 | -₹631,513.43 |

### Key Observations

- Night deliveries account for 16.89% of post-launch orders.
- Night orders have a lower average basket value.
- Night deliveries achieve better on-time performance.
- Night operations generate negative contribution across all four cities.
- The night customer repeat rate is 85.72%.

## 6. City-Level Analysis

### Net GMV Since Launch

| Rank | City | Net GMV |
|---:|---|---:|
| 1 | Bengaluru | ₹32,123,771.74 |
| 2 | Mumbai | ₹29,164,027.49 |
| 3 | Gurugram | ₹17,017,372.66 |
| 4 | Hyderabad | ₹16,815,852.52 |

### Night Delivery Contribution

| City | Night Orders | Margin per Order | Minimum Extra Fee* |
|---|---:|---:|---:|
| Hyderabad | 5,061 | -₹52.14 | ₹53 |
| Gurugram | 5,239 | -₹50.65 | ₹51 |
| Mumbai | 8,973 | -₹9.41 | ₹10 |
| Bengaluru | 10,070 | -₹1.77 | ₹2 |

*Minimum whole-rupee fee required to achieve non-negative contribution under unchanged demand and costs.

Hyderabad records the highest contribution loss per night order, while Bengaluru is closest to break-even.

## 7. Unit Economics

The contribution model follows the supplied cost sheet.

```text
Net Revenue =
22% × (GMV − Discount) + Delivery Fee

Contribution =
Net Revenue − Rider Cost − Packaging Cost
− Allocated Night Store Cost

Contribution per Order =
Total Contribution / Total Delivered Orders

Net GMV =
Gross Merchandise Value − Refund Amount
```

### Cost Components

| Component | Value |
|---|---:|
| Gross margin on goods | 22% |
| Packaging cost per order | ₹7 |
| Night store operating cost | ₹2,300 per enabled store per night |
| Rider cost | Hour-dependent |
| Night-enabled stores | 16 |
| Post-launch nights | 56 |

Night store costs include all enabled store-nights, including those with zero orders.

Refunds reduce net GMV and are reported separately from the primary cost-sheet contribution calculation.

## 8. A/B Testing – Free Delivery Experiment

The experiment evaluates whether free delivery increases night ordering frequency.

| Metric | Control | Free Delivery |
|---|---:|---:|
| Assigned customers | 20,902 | 21,098 |
| Night orders | 13,589 | 15,754 |
| Orders per assigned customer | 0.6501 | 0.7467 |

### Result

**Relative lift in night orders per assigned customer: 14.85%**

The analysis includes all assigned customers, including customers who placed zero orders.

Free delivery increased observed ordering frequency. Its financial impact must also be evaluated against the delivery fee revenue forgone.

## 9. Interactive Dashboard

The Streamlit dashboard contains six analytical modules.

### 📊 Delivery Economics

- Day vs night performance comparison
- Interactive city and date filters
- Contribution trend analysis
- City-level profitability comparison
- Service quality and basket size analysis
- CSV download functionality

### 🧪 Free Delivery Experiment

- Control and treatment group comparison
- Customer-level order frequency analysis
- Relative lift calculation
- Experiment interpretation

### 💰 Profit Recovery Simulator

An interactive simulation that estimates the effect of additional night delivery fees.

| Scenario | Result |
|---|---:|
| Current contribution per order | -₹21.52 |
| Additional delivery fee | ₹25 |
| Simulated contribution per order | ₹3.48 |
| Simulated total contribution | ₹102,061.57 |
| Minimum whole-rupee break-even fee | ₹22 |

The simulator assumes that order volume, discounts and operating costs remain unchanged.

### 📈 Demand Forecasting

A seven-day moving average model estimates next-day night order demand.

| Forecast Metric | Result |
|---|---:|
| Forecast date | 23 November 2026 |
| Predicted night orders | 505 |
| Mean Absolute Error | 18.83 orders |
| Historical forecast dates | 49 |

Historical forecasts use only information available before each prediction date to prevent future data leakage.

### 🕒 Hourly Profitability Analysis

- Hourly order volume analysis
- Positive and negative contribution visualisation
- Peak demand identification
- Loss-generating hour identification
- Downloadable hourly performance reports

| Metric | Result |
|---|---|
| Peak order hour | 19:00 IST |
| Highest contribution hour | 19:00 IST |
| Highest total loss hour | 00:00 IST |
| Peak hourly order count | 13,255 |

### 🤖 Ask Night Owl

An AI-powered business analytics assistant integrated into the dashboard.

#### Features

- Natural-language business questions
- Dataset-aware responses
- English and Tanglish interaction
- Conversation history
- Suggested business questions
- City-specific financial simulations
- Python-based calculations for supported fee scenarios
- Handling of unavailable dataset information
- General business concept explanations

#### Example Questions

- Why are night orders losing money?
- Which city has the highest loss per order?
- What happens if the delivery fee increases by ₹25?
- Predict the next day's night orders.
- Explain the free delivery experiment.
- Suggest a profitability recovery strategy.

The assistant combines deterministic Python calculations with AI-generated explanations. Important financial figures should be verified against the dashboard.

## 10. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Data processing and business logic |
| Pandas | Data cleaning and aggregation |
| Google Colab | Analytical notebook development |
| Streamlit | Interactive dashboard |
| Altair | Data visualisation |
| Groq API | AI assistant integration |
| GPT-OSS-20B | Natural-language explanations |
| GitHub | Version control |
| Streamlit Community Cloud | Deployment |

## 11. Repository Structure

| Folder / File | Description |
|---|---|
| `dashboard/` | Streamlit application and supporting datasets |
| `data/` | Project data resources |
| `notebooks/` | Data cleaning and analytical notebooks |
| `reports/` | Business findings and analytical outputs |
| `.gitignore` | Excluded files and sensitive configuration |
| `README.md` | Project documentation |

## 12. Analytical Workflow

```mermaid
flowchart TD
    A[Raw Dataset] --> B[Data Cleaning]
    B --> C[Feature Engineering]
    C --> D[Business Analytics]
    D --> E[Unit Economics]
    D --> F[A/B Testing]
    D --> G[Demand Forecasting]
    E --> H[Profit Recovery Simulator]
    E --> I[Hourly Profitability]
    F --> J[Streamlit Dashboard]
    G --> J
    H --> J
    I --> J
    J --> K[Ask Night Owl AI Assistant]
    K --> L[Business Decision Support]
```

## 13. Installation and Setup

### Clone the repository

```bash
git clone https://github.com/ramyadaisy/ZipptoNightOwl.git
cd ZipptoNightOwl
```

### Install dependencies

```bash
python -m pip install -r dashboard/requirements.txt
```

### Configure the AI assistant

Create a local `.streamlit/secrets.toml` file in the project root.

```toml
GROQ_API_KEY = "YOUR_GROQ_API_KEY"
```

Keep API credentials out of version control. For cloud deployment, configure the key through Streamlit Secrets.

### Run the application

```bash
python -m streamlit run dashboard/app.py
```

## 14. Business Recommendations

### City-Specific Pricing

Pilot different night delivery fees based on city-level contribution margins and customer demand sensitivity.

### Night Store Optimisation

Review order density and operating costs at individual stores to identify opportunities for cost reduction.

### Increase Average Order Value

Experiment with product bundles, minimum basket thresholds and relevant product recommendations.

### Targeted Promotions

Evaluate free delivery promotions using incremental contribution as well as customer ordering frequency.

### Demand-Based Resource Planning

Use historical hourly demand and short-term forecasts to support rider allocation and operational planning.

## 15. Limitations

- The analysis uses historical data from the supplied challenge dataset.
- Fee simulations assume unchanged customer demand.
- The moving average forecast may not capture unexpected events or seasonal changes.
- Hourly profitability data does not contain records for 04:00–05:59 IST.
- AI-generated explanations may contain errors.
- Contribution margin excludes business costs that are outside the supplied cost model.

## 16. Conclusion

Zippto's night delivery service demonstrates strong repeat ordering behaviour and better on-time delivery performance. However, lower basket values and night operating costs create a significant financial challenge.

The analysis supports a controlled, city-specific approach to pricing, operational efficiency and customer engagement. Further experiments should measure how pricing changes influence both demand and contribution.

---

## Author

**Ramya K**

B.Tech – Artificial Intelligence and Data Science  
Sri Eshwar College of Engineering

Developed for India AI Open 2026 – Round 2

---

🌙 **Zippto Night Owl | Turning Delivery Data into Business Decisions**
