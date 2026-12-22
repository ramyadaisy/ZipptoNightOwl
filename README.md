# Zippto Night Owl

India AI Open 2026 · Data Analyst (Gen AI) · Build

Do midnight grocery deliveries cover their costs? This project examines 16 weeks of orders across Bengaluru, Gurugram, Hyderabad and Mumbai. Night delivery began on 28 September 2026. The analysis separates the cost of operating at night from the effect of waiving delivery fees.

## Data preparation

Run [the cleaning notebook](notebooks/01_data_cleaning.ipynb) with the [v1.1 dataset](data/README.md). Review the [quality report](reports/data_quality_report.csv) for counts and fixes.

| Step | Rows remaining |
| --- | ---: |
| Source records | 340,249 |
| Normalize timestamps and city labels, then remove duplicate records | 336,547 |
| Exclude test records | 335,647 |
| Exclude cancellations | 326,986 |
| Link 10,005 refund entries to their original deliveries | 316,981 |

An order counts as a night order from 00:00 up to, but excluding, 04:00 IST. Of 173,726 deliveries since launch, 29,343 fall in that window. The notebook retains gross GMV and signed refunds separately so each metric can use the appropriate amount.

## Next analysis

Calculate city and hour margins, answer the 12 business questions and compare the two assigned groups including customers who never ordered. The planned outputs are a dashboard and a one-page CFO recommendation.

## AI assistance

ChatGPT helped draft the cleaning code and documentation. Validation checks cover duplicate IDs after timestamp normalization, refund links, delivery timestamps and row counts.
