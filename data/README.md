# Dataset and setup

Use the Zippto Night Owl v1.1 ZIP supplied in the India AI Open Round 2 brief. Keep the archive intact. It contains questions.md, README.md, orders, stores, customers, riders, experiment assignments and two cost files.

1. Open notebooks/01_data_cleaning.ipynb in Google Colab.
2. Select Runtime → Run all. Choose the v1.1 dataset ZIP when asked.
3. Check that the final count is 316,981 deliveries and that every refund is linked.

For local Jupyter, install pandas and place the archive in data/ with its original filename. The notebook writes reports/data_quality_report.csv and data/delivered_clean.csv. Keep the detailed data local. Only the aggregate report belongs in the repository.
