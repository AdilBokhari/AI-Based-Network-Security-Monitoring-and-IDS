# Exploratory work

The three numbered Week 2 notebooks explore full-scan reports, cleaning decisions, feature/label mappings and split diagnostics. They demonstrate reusable code and plot aggregate statistics; they do not duplicate the pipeline or display raw source records.

Run `.venv/Scripts/python.exe scripts/check_notebooks.py` from the project root after preprocessing all three datasets. Executed copies and plots stay under ignored `tmp/executed_notebooks/`. Tracked notebooks remain output-free. `scripts/build_week2_notebooks.py` regenerates their authored cells. An interactive notebook UI is optional; the execution kernel and nbclient are installed.
