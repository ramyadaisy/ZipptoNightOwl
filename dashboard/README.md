# Zippto Night Owl | Day 2
Copy dashboard/ and notebooks/ into the existing project root. Keep the Day 1 files. The dashboard works from the two included aggregate CSV files. No customer IDs or raw data are needed to view it.

From the repository root in Windows Command Prompt with Python 3.12 installed, run

    python -m pip install -r dashboard/requirements.txt
    python -m streamlit run dashboard/app.py

For Streamlit deployment use dashboard/app.py as the entry point. Verify the public link in an incognito window before submission.

To regenerate the CSVs locally, supply the original challenge ZIP path.

    python dashboard/build.py "path/to/zippto_night_owl_v1.1.zip"
    cd dashboard
    python check.py

Open notebooks/04_ab_testing.ipynb in Colab and run all cells with the original ZIP. The experiment uses the full assignment population, so the operational filters only affect the delivery tab. The reported contribution follows the challenge cost sheet. Net GMV includes refunds.
