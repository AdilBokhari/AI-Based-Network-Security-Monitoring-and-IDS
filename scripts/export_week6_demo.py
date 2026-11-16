"""Export verified benchmark replay inputs locally; never add these feature rows to Git."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
fixtures = json.loads((ROOT/'tmp/week6_fixtures.json').read_text())
folder = ROOT/'tmp/week6_demo'
folder.mkdir(exist_ok=True)
for dataset, samples in fixtures.items():
    rows = [{k: v for k, v in sample.items() if k not in ['dataset', 'expected']} for sample in samples]
    (folder/f'features_{dataset}.json').write_text(json.dumps(rows[1]['features'], indent=2), encoding='utf-8')
    (folder/f'single_{dataset}.json').write_text(json.dumps({'dataset': dataset, **rows[1]}, indent=2), encoding='utf-8')
    (folder/f'batch_{dataset}.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')
    fields = list(rows[0]['features'])+['ground_truth']
    with (folder/f'flows_{dataset}.csv').open('w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({**row['features'], 'ground_truth': row['ground_truth']})
print('Exported ignored local benchmark replay JSON/CSV under tmp/week6_demo/. These are not live traffic.')
