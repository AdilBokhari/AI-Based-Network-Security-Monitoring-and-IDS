# Exploratory work

The three numbered Week 2 notebooks explore full-scan reports, cleaning decisions, feature/label mappings and split diagnostics. They demonstrate reusable code and plot aggregate statistics; they do not duplicate the pipeline or display raw source records.

Run `.venv/Scripts/python.exe scripts/check_notebooks.py` from the project root after preprocessing all three datasets. Executed copies and plots stay under ignored `tmp/executed_notebooks/`. Tracked notebooks remain output-free. `scripts/build_week2_notebooks.py` regenerates their authored cells. An interactive notebook UI is optional; the execution kernel and nbclient are installed.

## Week 3 supervised report

`04_supervised_model_training_and_evaluation.ipynb` is the primary evaluation report. **Its executed outputs are retained in Git**, including all required metrics, tables, classification reports, confusion matrices, curves, comparisons, feature importance and written findings. The output-free policy above applies only to Week 2 notebooks.

Run `.venv/Scripts/python.exe -X utf8 scripts/execute_week3_notebook.py` from the root, using the existing Week 2 artifacts and either the completed local Week 3 models or a fresh full-data training run. The notebook imports `src/models`, verifies source artifacts, and resumes a completed fixed experiment when available. `scripts/validate_week3.py` audits the executed report and independently reproduces full-test metrics. See [training](../docs/MODEL_TRAINING.md) and [evaluation](../docs/MODEL_EVALUATION.md). The builder script recreates authored cells; execute it only when intending to execute and save the report again.
