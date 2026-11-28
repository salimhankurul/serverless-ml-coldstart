# Cold start and cost of serverless ML inference on AWS Lambda: ARM64 versus x86

Measurement code, infrastructure templates and raw logs for a full-factorial benchmark of ML inference on AWS Lambda. The factors are model size, architecture (arm64 / x86_64), packaging (zip / container image) and memory (512–10,240 MB).

## Layout

| Path | Content |
|---|---|
| `src/handler.py` | One Lambda handler for all models (`model/spec.json`); imports and model loading run in the INIT phase |
| `models/` | M1 (trained by `scripts/build_m1.py`, committed), M2 and M3 (downloaded by `scripts/fetch_model.sh`, SHA-256 checked) |
| `infra/template.yaml` | AWS SAM template, one configuration per stack (function, role, log group) |
| `scripts/build_m1.py` | Trains M1 (gradient-boosted tree) and exports it to ONNX; deterministic |
| `scripts/fetch_model.sh` | Downloads the model files and checks their SHA-256 |
| `scripts/build_zip.sh` | Builds the zip package for a model and an architecture |
| `scripts/deploy.sh` | Uploads the package and deploys one configuration |
| `scripts/cleanup.sh` | Deletes every project resource and verifies that nothing is left |
| `scripts/inventory.sh` | Full account inventory for a before/after diff (contains the account ID; keep it outside the repository) |
| `bench/driver.py` | Forced cold starts and warm invocations; writes raw JSONL |
| `bench/run_factorial.py` | Runs configurations in seeded random order: deploy, measure, CloudWatch cross-check, delete stack; logs the schedule |
| `bench/analyze.py` | Parses REPORT lines; computes Table 1/2 fields, bootstrap CIs and cost |
| `bench/report.py` | Table 1, Table 2, bootstrap selection stability, decision rule per model, Pareto plot |
| `bench/prices.json` | Dated AWS Lambda list prices |
| `data/raw/` | Pilot: unchanged driver output and CloudWatch REPORT export |
| `data/raw/factorial/` | Factorial: driver JSONL and CloudWatch export per configuration, `schedule.csv` (run order, worker, UTC times) |
| `data/processed/` | Pilot summary; `data/processed/factorial/` holds the factorial tables |
| `docs/` | Pilot report, deviation log, first results, figures |

## Reproduce one configuration

```bash
python3.11 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
scripts/fetch_model.sh m3_distilbert       # downloads and verifies SHA-256 (m1_gbt: verifies the committed file)
scripts/build_zip.sh m3_distilbert x86_64
scripts/deploy.sh m3_distilbert x86_64 512
.venv/bin/python bench/driver.py --function-name citf7001-m3-x86-zip-512 \
    --config-id m3-x86-zip-512 --cold 30 --warm 100 --out data/raw/<file>.jsonl
.venv/bin/python bench/analyze.py data/raw/*.jsonl --out-dir data/processed
scripts/cleanup.sh            # always run; prints RESULT: CLEAN when nothing is left
```

## Reproduce the zip half (24 configurations, memory ≤ 3,008 MB)

```bash
for m in m1_gbt m2_mobilenetv2 m3_distilbert; do scripts/fetch_model.sh $m;
  for a in x86_64 arm64; do scripts/build_zip.sh $m $a; done; done
.venv/bin/python bench/run_factorial.py --models m1_gbt m2_mobilenetv2 m3_distilbert \
    --archs x86_64 arm64 --mems 512 1024 1769 3008 --seed 20261129 --workers 3 \
    --session zip-s1 --out-dir data/raw/factorial
.venv/bin/python bench/analyze.py data/raw/factorial/*.jsonl --out-dir data/processed/factorial
.venv/bin/python bench/report.py --processed data/processed/factorial --fig docs/figures/pareto_zip.png
scripts/cleanup.sh
```

AWS credentials come from the profile set in `scripts/env.sh` (default `personal`); the region defaults to `eu-central-1`.
