# First analysis results – zip half of the factorial (session zip-s1)

**Run:** 2026-11-28 21:25–21:55 UTC (29 November 2026, 00:25–00:55 Istanbul time), AWS Lambda eu-central-1, python3.12, ONNX Runtime 1.32.0.
**Configurations:** 24 = 3 models × 2 architectures × zip × 4 memory sizes (512, 1,024, 1,769, 3,008 MB), run in random order (seed 20261129), three configurations at a time.
**Protocol:** as registered (one discarded call after deployment, 30 forced cold starts, 100 warm calls per configuration). Run order and timestamps: `data/raw/factorial/schedule.csv`.

**Data quality.** 3,144 invocations, 0 function errors, 0 cold attempts without Init Duration (no proactive initialisation seen). All 3,144 REPORT lines captured by the driver were found unchanged in the CloudWatch export of each configuration. INIT was billed in 720 of 720 cold starts (Billed Duration = Init Duration + Duration, rounded up). Measured cost at list price: USD 0.020.
**Clean-up.** Each stack was deleted after its run; `scripts/cleanup.sh` then reported `RESULT: CLEAN`, and a full account inventory after clean-up was identical to the one taken before the run.

**Not yet covered:** 10,240 MB (the account rejects memory above 3,008 MB, deviation #13), the container-image half, and the spread over ≥5 days and four time windows (deviation #14). All results below come from one session and are descriptive; the log-linear model with the day block, the TOST and RQ4 follow when more sessions exist.

## Models and packages

| Model | ONNX file | Zip package arm64 / x86_64 |
|---|---|---|
| M1 gradient-boosted tree (600 trees, depth 6; Breast Cancer Wisconsin) | 1,097,558 bytes | 38,528,718 / 43,421,965 bytes |
| M2 MobileNetV2 1.0 (ONNX Model Zoo, opset 12) | 13,964,571 bytes | 51,317,912 / 56,211,159 bytes |
| M3 DistilBERT SST-2, int8 | 67,581,197 bytes | 90,420,644 / 95,210,403 bytes |

## Table 1. Latency per configuration (ms)

Cold start = Init Duration + Duration of the first call. CI = 95 % percentile bootstrap (10,000 resamples, seed 20261118); percentiles use linear interpolation. CIs of cold p95 and warm p95 are in `data/processed/factorial/summary.csv`.

| Model | Arch. | Pack. | Mem. (MB) | n cold / warm | Cold p50 [95 % CI] | Cold p95 | Warm p50 | Warm p95 | Warm p99 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| M1 | arm64 | zip | 512 | 30 / 100 | 645.0 [639.9; 650.6] | 663.1 | 1.8 | 2.0 | 2.4 |
| M1 | arm64 | zip | 1,024 | 30 / 100 | 638.8 [618.4; 651.5] | 680.4 | 1.4 | 1.6 | 2.0 |
| M1 | arm64 | zip | 1,769 | 30 / 100 | 646.5 [643.0; 654.0] | 687.6 | 1.8 | 2.1 | 2.4 |
| M1 | arm64 | zip | 3,008 | 30 / 100 | 611.1 [606.1; 616.6] | 692.0 | 1.8 | 2.1 | 2.6 |
| M1 | x86_64 | zip | 512 | 30 / 100 | 860.7 [849.8; 868.6] | 933.3 | 1.7 | 2.1 | 2.8 |
| M1 | x86_64 | zip | 1,024 | 30 / 100 | 850.5 [847.4; 862.7] | 909.8 | 1.7 | 2.6 | 5.7 |
| M1 | x86_64 | zip | 1,769 | 30 / 100 | 858.3 [852.3; 864.1] | 903.7 | 1.7 | 2.0 | 4.6 |
| M1 | x86_64 | zip | 3,008 | 30 / 100 | 774.3 [769.9; 780.7] | 802.9 | 1.6 | 3.8 | 15.2 |
| M2 | arm64 | zip | 512 | 30 / 100 | 869.2 [859.6; 886.3] | 903.0 | 60.7 | 74.1 | 77.5 |
| M2 | arm64 | zip | 1,024 | 30 / 100 | 819.8 [807.9; 828.1] | 852.4 | 29.8 | 38.8 | 41.6 |
| M2 | arm64 | zip | 1,769 | 30 / 100 | 813.7 [793.5; 819.5] | 837.4 | 24.9 | 28.3 | 29.8 |
| M2 | arm64 | zip | 3,008 | 30 / 100 | 762.1 [752.0; 773.3] | 797.8 | 19.7 | 20.6 | 21.2 |
| M2 | x86_64 | zip | 512 | 30 / 100 | 1,178.9 [1,165.1; 1,197.5] | 1,251.0 | 60.2 | 81.2 | 85.3 |
| M2 | x86_64 | zip | 1,024 | 30 / 100 | 1,101.6 [1,088.4; 1,115.4] | 1,160.6 | 21.3 | 27.4 | 41.1 |
| M2 | x86_64 | zip | 1,769 | 30 / 100 | 1,073.8 [1,055.1; 1,078.2] | 1,110.0 | 9.1 | 11.7 | 29.0 |
| M2 | x86_64 | zip | 3,008 | 30 / 100 | 984.6 [973.7; 1,000.5] | 1,069.5 | 7.8 | 8.4 | 9.4 |
| M3 | arm64 | zip | 512 | 30 / 100 | 1,404.8 [1,393.0; 1,415.6] | 1,433.8 | 23.6 | 26.6 | 28.9 |
| M3 | arm64 | zip | 1,024 | 30 / 100 | 1,381.8 [1,356.8; 1,391.9] | 1,426.3 | 8.8 | 9.1 | 10.6 |
| M3 | arm64 | zip | 1,769 | 30 / 100 | 1,371.7 [1,360.6; 1,385.2] | 1,411.5 | 8.7 | 9.1 | 9.4 |
| M3 | arm64 | zip | 3,008 | 30 / 100 | 1,317.8 [1,310.7; 1,327.2] | 1,406.1 | 8.5 | 8.9 | 9.5 |
| M3 | x86_64 | zip | 512 | 30 / 100 | 1,957.0 [1,940.6; 1,975.7] | 2,030.0 | 79.4 | 100.2 | 102.3 |
| M3 | x86_64 | zip | 1,024 | 30 / 100 | 1,887.1 [1,861.4; 1,900.4] | 2,013.3 | 22.2 | 28.5 | 44.0 |
| M3 | x86_64 | zip | 1,769 | 30 / 100 | 1,854.0 [1,843.5; 1,875.0] | 1,916.8 | 10.4 | 11.2 | 19.4 |
| M3 | x86_64 | zip | 3,008 | 30 / 100 | 1,741.1 [1,731.5; 1,748.4] | 1,797.4 | 10.3 | 10.6 | 12.4 |

## Table 2. Cost per 1,000 requests (USD), target T and Pareto front

T: cold p50 ≤ 2,000 ms and warm p95 ≤ 200 ms. Cost at cold-start share c with the list prices of `bench/prices.json`. Pareto-optimal: no other configuration of the same model has both lower cold p50 and lower cost (c = 1 %). Selection stability: share of 10,000 bootstrap resamples (calls resampled within each configuration, seed 20261129) in which the configuration is the cheapest one meeting T.

| Model | Arch. | Pack. | Mem. (MB) | Cost, c = 1 % | Cost, c = 10 % | Meets T | Cold p95 ≤ 2,000 ms | Pareto-optimal | Selection stability |
|---|---|---|---:|---:|---:|:-:|:-:|:-:|---:|
| M1 | arm64 | zip | 512 | 0.000256 | 0.000639 | yes | yes | yes | 100.0 % ← selected |
| M1 | arm64 | zip | 1,024 | 0.000309 | 0.001050 | yes | yes | yes | 0.0 % |
| M1 | arm64 | zip | 1,769 | 0.000398 | 0.001749 | yes | yes | – | 0.0 % |
| M1 | arm64 | zip | 3,008 | 0.000520 | 0.002669 | yes | yes | yes | 0.0 % |
| M1 | x86_64 | zip | 512 | 0.000290 | 0.000938 | yes | yes | – | 0.0 % |
| M1 | x86_64 | zip | 1,024 | 0.000379 | 0.001648 | yes | yes | – | 0.0 % |
| M1 | x86_64 | zip | 1,769 | 0.000507 | 0.002725 | yes | yes | – | 0.0 % |
| M1 | x86_64 | zip | 3,008 | 0.000697 | 0.004105 | yes | yes | – | 0.0 % |
| M2 | arm64 | zip | 512 | 0.000672 | 0.001156 | yes | yes | yes | 100.0 % ← selected |
| M2 | arm64 | zip | 1,024 | 0.000722 | 0.001651 | yes | yes | yes | 0.0 % |
| M2 | arm64 | zip | 1,769 | 0.000961 | 0.002565 | yes | yes | yes | 0.0 % |
| M2 | arm64 | zip | 3,008 | 0.001278 | 0.003837 | yes | yes | yes | 0.0 % |
| M2 | x86_64 | zip | 512 | 0.000780 | 0.001618 | yes | yes | – | 0.0 % |
| M2 | x86_64 | zip | 1,024 | 0.000745 | 0.002368 | yes | yes | – | 0.0 % |
| M2 | x86_64 | zip | 1,769 | 0.000801 | 0.003538 | yes | yes | – | 0.0 % |
| M2 | x86_64 | zip | 3,008 | 0.001086 | 0.005423 | yes | yes | – | 0.0 % |
| M3 | arm64 | zip | 512 | 0.000448 | 0.001267 | yes | yes | yes | 100.0 % ← selected |
| M3 | arm64 | zip | 1,024 | 0.000501 | 0.002110 | yes | yes | yes | 0.0 % |
| M3 | arm64 | zip | 1,769 | 0.000720 | 0.003506 | yes | yes | yes | 0.0 % |
| M3 | arm64 | zip | 3,008 | 0.001074 | 0.005748 | yes | yes | yes | 0.0 % |
| M3 | x86_64 | zip | 512 | 0.000980 | 0.002392 | yes | no | – | 0.0 % |
| M3 | x86_64 | zip | 1,024 | 0.000883 | 0.003671 | yes | no | – | 0.0 % |
| M3 | x86_64 | zip | 1,769 | 0.001063 | 0.005870 | yes | yes | – | 0.0 % |
| M3 | x86_64 | zip | 3,008 | 0.001587 | 0.009213 | yes | yes | – | 0.0 % |

## Figure 1. Cost–latency Pareto plot

![Cost–latency Pareto plot of the zip half](figures/pareto_zip.png)

Horizontal bars (mostly hidden by the markers) are the 95 % CIs of the median cold start.

## Selection stability and sensitivity (RQ3)

Selected configuration on the full sample, with the share of bootstrap resamples that select it; other configurations selected in ≥ 1 % of resamples are listed.

| Variant | M1 | M2 | M3 |
|---|---|---|---|
| primary (p50 <= 2,000 ms, c = 1 %) | m1-arm-zip-512 (100.0 %) | m2-arm-zip-512 (100.0 %) | m3-arm-zip-512 (100.0 %) |
| c = 10 % | m1-arm-zip-512 (100.0 %) | m2-arm-zip-512 (100.0 %) | m3-arm-zip-512 (100.0 %) |
| cold limit 1,000 ms | m1-arm-zip-512 (100.0 %) | m2-arm-zip-512 (100.0 %) | none meets the limit |
| cold limit 5,000 ms | m1-arm-zip-512 (100.0 %) | m2-arm-zip-512 (100.0 %) | m3-arm-zip-512 (100.0 %) |
| cold p95 <= 2,000 ms (not registered) | m1-arm-zip-512 (100.0 %) | m2-arm-zip-512 (100.0 %) | m3-arm-zip-512 (100.0 %) |
| x86_64 only, p50 (exploratory) | m1-x86-zip-512 (100.0 %) | m2-x86-zip-1024 (98.5 %); also m2-x86-zip-512 1.5 % | m3-x86-zip-1024 (100.0 %) |
| x86_64 only, cold p95 (exploratory) | m1-x86-zip-512 (100.0 %) | m2-x86-zip-1024 (98.5 %); also m2-x86-zip-512 1.5 % | m3-x86-zip-1769 (37.5 %); also m3-x86-zip-1024 47.8 %, m3-x86-zip-3008 13.2 %, m3-x86-zip-512 1.6 % |

## Decision rule per model (zip, memory ≤ 3,008 MB)

- **M1, M2 and M3: arm64 with 512 MB** is the cheapest configuration that meets T, selected in 100 % of resamples. The next cheapest configuration meeting T costs 13.2 % (M1, x86_64 512 MB), 7.3 % (M2, arm64 1,024 MB) and 11.7 % (M3, arm64 1,024 MB) more.
- The rule does not change for c = 10 % or for a 5,000 ms cold limit. With a 1,000 ms cold limit, M3 has no configuration that qualifies, and M1 and M2 keep arm64 512 MB.

## Observations (one session, descriptive)

1. **Architecture.** At every model and memory size, the median cold start on arm64 was 21–28 % shorter than on x86_64. Both parts of INIT were faster on arm64: library import (median 470–513 ms vs 603–657 ms) and model loading (90–765 ms vs 154–1,057 ms).
2. **Memory.** Going from 512 to 3,008 MB shortened the median cold start by only 5–17 %. Warm latency fell sharply for M2 and M3 (warm p50 −64 % to −87 %) but not for M1 (about 2 ms at all sizes). As a result, 512 MB is the cheapest size for every model at c = 1 %.
3. **Pilot configuration measured again.** m3-x86-zip-512: cold p50 1,957.0 ms [1,940.6; 1,975.7] against 1,942.8 ms [1,936.1; 1,956.0] in the pilot. Cold p95 was 2,030.0 ms, so the configuration meets T on the median but would fail on p95. The same holds for m3-x86-zip-1024 (p95 2,013.3 ms).
4. **Sensitivity of the p95 rule.** When the choice is restricted to x86_64, the registered p50 rule selects m3-x86-zip-1024 in 100 % of resamples. A p95 rule selects m3-x86-zip-1769 on the full sample but in only 37.5 % of resamples (1,024 MB 47.8 %, 3,008 MB 13.2 %, 512 MB 1.6 %), so a p95-based choice is not stable with 30 cold starts per configuration.
5. **Client-side latency.** The median cold start seen by the client was 307–581 ms above Init + Duration (driver on a laptop in Istanbul, deviation #3).

## Reproduce

See `README.md` (section "Reproduce the zip half"). Analysis only: `bench/analyze.py` and `bench/report.py` on `data/raw/factorial/*.jsonl`.
