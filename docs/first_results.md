# First analysis results – 48 configurations (zip and container image)

**Runs:** two sessions on the night of 28/29 November 2026, AWS Lambda eu-central-1, python3.12 (zip) and the AWS Python 3.12 base image (container), ONNX Runtime 1.32.0.
- Session zip-s1, 21:26–21:55 UTC: the 24 zip configurations.
- Session s2, 22:26–23:20 UTC: the 24 container-image configurations and a second run of all 24 zip configurations, mixed in one random order, so that packaging is not confounded with the session.

**Design covered:** 48 configurations = 3 models × 2 architectures × 2 packagings × 4 memory sizes (512, 1,024, 1,769, 3,008 MB). 10,240 MB is missing because the account does not allow memory above 3,008 MB (deviation #13).
**Protocol:** as registered (one discarded call after each deployment, 30 forced cold starts and 100 warm calls per run). Zip configurations were run twice (60 cold / 200 warm calls), container configurations once (30 / 100). Run order and timestamps: `data/raw/factorial/schedule_*.csv`.

**Data quality.** 72 runs, 9,432 invocations, 0 function errors, 0 cold attempts without Init Duration. All REPORT lines captured by the driver were found unchanged in the CloudWatch export of their run. INIT was billed in 2,160 of 2,160 cold starts, for zip and container images alike. Measured cost at list price: USD 0.055.
**Clean-up.** Each stack was deleted after its run; `scripts/cleanup.sh` removed the artifact bucket and the image repository and reported `RESULT: CLEAN`; a full account inventory after the night was identical to the one taken before the first session.

**Limits of these results.** All data come from one night, so the session (not the day, deviation #10) is the block factor, and day and time-of-day effects cannot be estimated yet (deviations #14 and #18). Container images were built without Docker (deviation #19).

## Models and packages

| Model | ONNX file | Zip package arm64 / x86_64 | Container image arm64 / x86_64 (compressed, incl. base) |
|---|---|---|---|
| M1 gradient-boosted tree (600 trees, depth 6; Breast Cancer Wisconsin) | 1,097,558 bytes | 38.5 / 43.4 MB | 234.8 / 243.9 MB |
| M2 MobileNetV2 1.0 (ONNX Model Zoo, opset 12) | 13,964,571 bytes | 51.3 / 56.2 MB | 248.5 / 257.7 MB |
| M3 DistilBERT SST-2, int8 | 67,581,197 bytes | 90.4 / 95.2 MB | 304.7 / 313.5 MB |

## Table 1. Latency per configuration (ms)

Cold start = Init Duration + Duration of the first call. CI = 95 % percentile bootstrap (10,000 resamples, seed 20261118); percentiles use linear interpolation. Zip rows pool both sessions. CIs of cold p95 and warm p95 are in `data/processed/factorial/summary.csv`.

| Model | Arch. | Pack. | Mem. (MB) | n cold / warm | Cold p50 [95 % CI] | Cold p95 | Warm p50 | Warm p95 | Warm p99 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| M1 | arm64 | container | 512 | 30 / 100 | 517.6 [505.0; 529.4] | 566.2 | 1.3 | 1.4 | 3.1 |
| M1 | arm64 | container | 1,024 | 30 / 100 | 515.4 [512.1; 522.2] | 643.9 | 1.7 | 1.8 | 2.0 |
| M1 | arm64 | container | 1,769 | 30 / 100 | 513.3 [507.5; 525.2] | 572.0 | 1.7 | 1.9 | 2.8 |
| M1 | arm64 | container | 3,008 | 30 / 100 | 491.6 [483.5; 511.5] | 533.0 | 1.7 | 1.9 | 2.2 |
| M1 | x86_64 | container | 512 | 30 / 100 | 694.2 [684.3; 718.5] | 808.4 | 1.7 | 2.1 | 5.9 |
| M1 | x86_64 | container | 1,024 | 30 / 100 | 702.5 [689.5; 724.8] | 767.1 | 1.7 | 2.3 | 3.5 |
| M1 | x86_64 | container | 1,769 | 30 / 100 | 713.9 [706.8; 731.7] | 767.2 | 1.7 | 2.3 | 5.9 |
| M1 | x86_64 | container | 3,008 | 30 / 100 | 646.0 [638.3; 665.1] | 762.4 | 1.7 | 2.1 | 2.6 |
| M1 | arm64 | zip | 512 | 60 / 200 | 638.1 [629.4; 646.2] | 662.5 | 1.8 | 2.0 | 2.5 |
| M1 | arm64 | zip | 1,024 | 60 / 200 | 636.4 [625.4; 644.3] | 673.4 | 1.6 | 2.0 | 2.5 |
| M1 | arm64 | zip | 1,769 | 60 / 200 | 641.4 [633.3; 645.2] | 682.9 | 1.8 | 2.0 | 2.2 |
| M1 | arm64 | zip | 3,008 | 60 / 200 | 607.7 [601.4; 612.3] | 739.1 | 1.7 | 2.0 | 2.6 |
| M1 | x86_64 | zip | 512 | 60 / 200 | 856.0 [847.0; 865.2] | 903.8 | 1.7 | 2.6 | 6.0 |
| M1 | x86_64 | zip | 1,024 | 60 / 200 | 853.4 [848.3; 859.9] | 898.7 | 1.7 | 2.3 | 5.6 |
| M1 | x86_64 | zip | 1,769 | 60 / 200 | 859.6 [854.7; 864.7] | 912.7 | 1.7 | 2.1 | 5.2 |
| M1 | x86_64 | zip | 3,008 | 60 / 200 | 775.7 [772.3; 780.6] | 823.5 | 1.7 | 2.6 | 8.8 |
| M2 | arm64 | container | 512 | 30 / 100 | 649.9 [640.7; 667.1] | 796.5 | 63.3 | 70.4 | 81.6 |
| M2 | arm64 | container | 1,024 | 30 / 100 | 617.5 [609.1; 627.4] | 762.0 | 29.8 | 38.7 | 39.0 |
| M2 | arm64 | container | 1,769 | 30 / 100 | 605.6 [587.3; 619.0] | 715.7 | 24.0 | 27.8 | 29.5 |
| M2 | arm64 | container | 3,008 | 30 / 100 | 566.5 [556.5; 575.9] | 596.0 | 19.2 | 19.6 | 19.9 |
| M2 | x86_64 | container | 512 | 30 / 100 | 885.9 [864.7; 903.4] | 974.9 | 60.6 | 83.6 | 88.9 |
| M2 | x86_64 | container | 1,024 | 30 / 100 | 821.3 [803.6; 836.3] | 928.2 | 21.2 | 26.1 | 30.3 |
| M2 | x86_64 | container | 1,769 | 30 / 100 | 790.2 [782.6; 810.5] | 875.5 | 8.3 | 9.0 | 10.2 |
| M2 | x86_64 | container | 3,008 | 30 / 100 | 756.9 [733.2; 785.0] | 831.0 | 8.8 | 10.6 | 13.5 |
| M2 | arm64 | zip | 512 | 60 / 200 | 861.9 [856.5; 866.9] | 898.0 | 61.8 | 74.3 | 82.0 |
| M2 | arm64 | zip | 1,024 | 60 / 200 | 819.2 [809.6; 823.0] | 856.7 | 30.0 | 39.1 | 47.2 |
| M2 | arm64 | zip | 1,769 | 60 / 200 | 802.5 [788.4; 813.9] | 843.4 | 23.9 | 28.3 | 30.3 |
| M2 | arm64 | zip | 3,008 | 60 / 200 | 755.3 [750.8; 762.0] | 790.3 | 19.5 | 20.5 | 21.5 |
| M2 | x86_64 | zip | 512 | 60 / 200 | 1,173.4 [1,163.5; 1,184.8] | 1,253.0 | 59.4 | 81.7 | 88.5 |
| M2 | x86_64 | zip | 1,024 | 60 / 200 | 1,095.6 [1,090.4; 1,109.5] | 1,166.0 | 21.3 | 26.4 | 41.0 |
| M2 | x86_64 | zip | 1,769 | 60 / 200 | 1,073.1 [1,059.0; 1,075.2] | 1,114.7 | 8.9 | 10.8 | 17.9 |
| M2 | x86_64 | zip | 3,008 | 60 / 200 | 982.5 [978.4; 989.6] | 1,072.9 | 8.6 | 9.1 | 10.3 |
| M3 | arm64 | container | 512 | 30 / 100 | 800.5 [787.9; 823.0] | 1,088.2 | 22.0 | 25.9 | 28.7 |
| M3 | arm64 | container | 1,024 | 30 / 100 | 777.4 [756.4; 791.0] | 810.3 | 8.8 | 9.6 | 9.9 |
| M3 | arm64 | container | 1,769 | 30 / 100 | 785.4 [776.4; 807.0] | 1,029.9 | 8.5 | 9.0 | 9.6 |
| M3 | arm64 | container | 3,008 | 30 / 100 | 755.6 [745.5; 774.0] | 853.9 | 8.7 | 9.2 | 9.5 |
| M3 | x86_64 | container | 512 | 30 / 100 | 1,224.0 [1,200.3; 1,255.6] | 1,354.8 | 79.3 | 112.3 | 123.4 |
| M3 | x86_64 | container | 1,024 | 30 / 100 | 1,137.1 [1,106.0; 1,154.4] | 1,256.9 | 23.0 | 43.2 | 44.9 |
| M3 | x86_64 | container | 1,769 | 30 / 100 | 1,113.6 [1,099.0; 1,139.5] | 1,247.3 | 10.3 | 12.1 | 22.4 |
| M3 | x86_64 | container | 3,008 | 30 / 100 | 1,057.5 [1,039.4; 1,086.1] | 1,201.8 | 10.6 | 29.9 | 45.1 |
| M3 | arm64 | zip | 512 | 60 / 200 | 1,394.2 [1,386.3; 1,405.0] | 1,430.1 | 23.6 | 28.1 | 28.8 |
| M3 | arm64 | zip | 1,024 | 60 / 200 | 1,368.2 [1,359.8; 1,381.8] | 1,411.9 | 8.7 | 9.1 | 10.2 |
| M3 | arm64 | zip | 1,769 | 60 / 200 | 1,369.0 [1,354.2; 1,375.3] | 1,410.8 | 8.7 | 9.3 | 9.9 |
| M3 | arm64 | zip | 3,008 | 60 / 200 | 1,314.3 [1,306.8; 1,323.7] | 1,391.0 | 8.6 | 9.1 | 9.5 |
| M3 | x86_64 | zip | 512 | 60 / 200 | 1,957.0 [1,942.6; 1,970.8] | 2,064.2 | 67.3 | 97.6 | 125.0 |
| M3 | x86_64 | zip | 1,024 | 60 / 200 | 1,877.3 [1,866.8; 1,890.7] | 1,962.2 | 22.8 | 43.6 | 62.3 |
| M3 | x86_64 | zip | 1,769 | 60 / 200 | 1,844.6 [1,836.2; 1,859.2] | 1,916.0 | 10.3 | 10.8 | 18.5 |
| M3 | x86_64 | zip | 3,008 | 60 / 200 | 1,742.2 [1,736.5; 1,747.9] | 1,788.6 | 10.3 | 11.2 | 27.7 |

## Table 2. Cost per 1,000 requests (USD), target T and Pareto front

T: cold p50 ≤ 2,000 ms and warm p95 ≤ 200 ms. Cost at cold-start share c with the list prices of `bench/prices.json`. Pareto-optimal: no other configuration of the same model (either packaging) has both lower cold p50 and lower cost at c = 1 %. Selection stability: share of 10,000 bootstrap resamples (calls resampled within each configuration, seed 20261129) in which the configuration is the cheapest one meeting T.

| Model | Arch. | Pack. | Mem. (MB) | Cost, c = 1 % | Cost, c = 10 % | Meets T | Cold p95 ≤ 2,000 ms | Pareto-optimal | Selection stability |
|---|---|---|---:|---:|---:|:-:|:-:|:-:|---:|
| M1 | arm64 | container | 512 | 0.000248 | 0.000556 | yes | yes | yes | 100.0 % ← selected |
| M1 | arm64 | container | 1,024 | 0.000297 | 0.000930 | yes | yes | yes | 0.0 % |
| M1 | arm64 | container | 1,769 | 0.000366 | 0.001438 | yes | yes | yes | 0.0 % |
| M1 | arm64 | container | 3,008 | 0.000477 | 0.002249 | yes | yes | yes | 0.0 % |
| M1 | x86_64 | container | 512 | 0.000277 | 0.000806 | yes | yes | – | 0.0 % |
| M1 | x86_64 | container | 1,024 | 0.000353 | 0.001411 | yes | yes | – | 0.0 % |
| M1 | x86_64 | container | 1,769 | 0.000469 | 0.002313 | yes | yes | – | 0.0 % |
| M1 | x86_64 | container | 3,008 | 0.000627 | 0.003535 | yes | yes | – | 0.0 % |
| M1 | arm64 | zip | 512 | 0.000256 | 0.000635 | yes | yes | – | 0.0 % |
| M1 | arm64 | zip | 1,024 | 0.000310 | 0.001056 | yes | yes | – | 0.0 % |
| M1 | arm64 | zip | 1,769 | 0.000395 | 0.001725 | yes | yes | – | 0.0 % |
| M1 | arm64 | zip | 3,008 | 0.000520 | 0.002665 | yes | yes | – | 0.0 % |
| M1 | x86_64 | zip | 512 | 0.000290 | 0.000929 | yes | yes | – | 0.0 % |
| M1 | x86_64 | zip | 1,024 | 0.000378 | 0.001649 | yes | yes | – | 0.0 % |
| M1 | x86_64 | zip | 1,769 | 0.000512 | 0.002744 | yes | yes | – | 0.0 % |
| M1 | x86_64 | zip | 3,008 | 0.000694 | 0.004112 | yes | yes | – | 0.0 % |
| M2 | arm64 | container | 512 | 0.000671 | 0.001024 | yes | yes | yes | 80.9 % ← selected |
| M2 | arm64 | container | 1,024 | 0.000690 | 0.001387 | yes | yes | yes | 0.8 % |
| M2 | arm64 | container | 1,769 | 0.000906 | 0.002126 | yes | yes | yes | 0.0 % |
| M2 | arm64 | container | 3,008 | 0.001189 | 0.003090 | yes | yes | yes | 0.0 % |
| M2 | x86_64 | container | 512 | 0.000753 | 0.001384 | yes | yes | – | 0.0 % |
| M2 | x86_64 | container | 1,024 | 0.000686 | 0.001860 | yes | yes | – | 3.7 % |
| M2 | x86_64 | container | 1,769 | 0.000680 | 0.002711 | yes | yes | – | 1.0 % |
| M2 | x86_64 | container | 3,008 | 0.001032 | 0.004349 | yes | yes | – | 0.0 % |
| M2 | arm64 | zip | 512 | 0.000675 | 0.001155 | yes | yes | – | 13.7 % |
| M2 | arm64 | zip | 1,024 | 0.000725 | 0.001644 | yes | yes | – | 0.0 % |
| M2 | arm64 | zip | 1,769 | 0.000939 | 0.002518 | yes | yes | – | 0.0 % |
| M2 | arm64 | zip | 3,008 | 0.001272 | 0.003822 | yes | yes | – | 0.0 % |
| M2 | x86_64 | zip | 512 | 0.000769 | 0.001603 | yes | yes | – | 0.0 % |
| M2 | x86_64 | zip | 1,024 | 0.000737 | 0.002356 | yes | yes | – | 0.0 % |
| M2 | x86_64 | zip | 1,769 | 0.000783 | 0.003509 | yes | yes | – | 0.0 % |
| M2 | x86_64 | zip | 3,008 | 0.001107 | 0.005433 | yes | yes | – | 0.0 % |
| M3 | arm64 | container | 512 | 0.000405 | 0.000905 | yes | yes | yes | 100.0 % ← selected |
| M3 | arm64 | container | 1,024 | 0.000422 | 0.001309 | yes | yes | yes | 0.0 % |
| M3 | arm64 | container | 1,769 | 0.000597 | 0.002287 | yes | yes | – | 0.0 % |
| M3 | arm64 | container | 3,008 | 0.000853 | 0.003525 | yes | yes | yes | 0.0 % |
| M3 | x86_64 | container | 512 | 0.000938 | 0.001797 | yes | yes | – | 0.0 % |
| M3 | x86_64 | container | 1,024 | 0.000862 | 0.002529 | yes | yes | – | 0.0 % |
| M3 | x86_64 | container | 1,769 | 0.000849 | 0.003737 | yes | yes | – | 0.0 % |
| M3 | x86_64 | container | 3,008 | 0.001352 | 0.006016 | yes | yes | – | 0.0 % |
| M3 | arm64 | zip | 512 | 0.000448 | 0.001262 | yes | yes | – | 0.0 % |
| M3 | arm64 | zip | 1,024 | 0.000500 | 0.002106 | yes | yes | – | 0.0 % |
| M3 | arm64 | zip | 1,769 | 0.000721 | 0.003508 | yes | yes | – | 0.0 % |
| M3 | arm64 | zip | 3,008 | 0.001069 | 0.005678 | yes | yes | – | 0.0 % |
| M3 | x86_64 | zip | 512 | 0.000962 | 0.002373 | yes | no | – | 0.0 % |
| M3 | x86_64 | zip | 1,024 | 0.000943 | 0.003702 | yes | yes | – | 0.0 % |
| M3 | x86_64 | zip | 1,769 | 0.001048 | 0.005779 | yes | yes | – | 0.0 % |
| M3 | x86_64 | zip | 3,008 | 0.001603 | 0.009225 | yes | yes | – | 0.0 % |

## Figure 1. Cost–latency Pareto plot

![Cost–latency Pareto plot, 48 configurations](figures/pareto.png)

Rows: zip (top) and container image (bottom); columns: models. Horizontal bars (mostly hidden by the markers) are the 95 % CIs of the median cold start. The Pareto front is computed per model over both packagings; no zip configuration is on it.

## RQ3. Selection stability and sensitivity

Selected configuration on the full sample, with the share of bootstrap resamples that select it; other configurations selected in ≥ 1 % of resamples follow.

| Variant | M1 | M2 | M3 |
|---|---|---|---|
| primary (p50 <= 2,000 ms, c = 1 %) | m1-arm-img-512 (100.0 %) | m2-arm-img-512 (80.9 %); m2-arm-zip-512 13.7 %, m2-x86-img-1024 3.7 %, m2-x86-img-1769 1.0 % | m3-arm-img-512 (100.0 %) |
| c = 10 % | m1-arm-img-512 (100.0 %) | m2-arm-img-512 (100.0 %) | m3-arm-img-512 (100.0 %) |
| cold limit 1,000 ms | m1-arm-img-512 (100.0 %) | m2-arm-img-512 (80.9 %); m2-arm-zip-512 13.7 %, m2-x86-img-1024 3.7 %, m2-x86-img-1769 1.0 % | m3-arm-img-512 (100.0 %) |
| cold limit 5,000 ms | m1-arm-img-512 (100.0 %) | m2-arm-img-512 (80.9 %); m2-arm-zip-512 13.7 %, m2-x86-img-1024 3.7 %, m2-x86-img-1769 1.0 % | m3-arm-img-512 (100.0 %) |
| cold p95 <= 2,000 ms (not registered) | m1-arm-img-512 (100.0 %) | m2-arm-img-512 (80.9 %); m2-arm-zip-512 13.7 %, m2-x86-img-1024 3.7 %, m2-x86-img-1769 1.0 % | m3-arm-img-512 (100.0 %) |
| x86_64 only, p50 (exploratory) | m1-x86-img-512 (100.0 %) | m2-x86-img-1769 (73.8 %); m2-x86-img-1024 26.2 % | m3-x86-img-1769 (77.0 %); m3-x86-img-1024 23.1 % |
| x86_64 only, cold p95 (exploratory) | m1-x86-img-512 (100.0 %) | m2-x86-img-1769 (73.8 %); m2-x86-img-1024 26.2 % | m3-x86-img-1769 (77.0 %); m3-x86-img-1024 23.1 % |
| x86_64 zip only, p50 (exploratory) | m1-x86-zip-512 (100.0 %) | m2-x86-zip-1024 (99.7 %) | m3-x86-zip-1024 (88.4 %); m3-x86-zip-512 11.6 % |
| x86_64 zip only, cold p95 (exploratory) | m1-x86-zip-512 (100.0 %) | m2-x86-zip-1024 (99.7 %) | m3-x86-zip-1024 (86.2 %); m3-x86-zip-1769 13.4 % |

**Decision rule per model (memory ≤ 3,008 MB).** For all three models, **arm64 with a container image and 512 MB** is the cheapest configuration that meets T. It is selected in 100 % of resamples for M1 and M3 and in 80.9 % for M2, where arm64 zip 512 MB (13.7 %) costs only 0.6 % more. The next cheapest configuration that meets T costs 3.2 % (M1, arm64 zip 512 MB), 0.6 % (M2, arm64 zip 512 MB) and 4.2 % (M3, arm64 container 1,024 MB) more. The rule is the same for c = 10 % and for cold limits of 1,000 and 5,000 ms.

**Median versus p95.** The pilot configuration m3-x86-zip-512 (60 cold starts over two sessions) has cold p50 1,957.0 ms [1,942.6; 1,970.8] and cold p95 2,064.2 ms [2,008.0; 2,069.5]: it meets T on the median, but its p95 is above 2,000 ms even at the lower CI bound. It is the only configuration whose p95 exceeds 2,000 ms. Because arm64 and container images are cheaper and faster, a p95 rule does not change the main selection. Within the x86_64 zip configurations, the registered p50 rule selects 1,024 MB in 88.4 % of resamples (512 MB in 11.6 %), and a p95 rule selects 1,024 MB in 86.2 % (1,769 MB in 13.4 %).

## RQ1–RQ2. Factor effects

Model: `np.log(y) ~ C(model) + C(arch, Treatment('x86_64')) + C(pack, Treatment('zip')) + C(mem) + C(arch, Treatment('x86_64')):C(mem) + C(pack, Treatment('zip')):C(model) + C(session, Treatment('first session'))`, OLS, cluster-robust standard errors by run; ratios exp(b). Architecture and packaging effects are averaged over the levels of the factor they interact with. Equivalence: 90 % CI inside [0.90; 1.10] (TOST, α = 0.05).

### Cold start (Init + Duration)

n = 2,160 calls in 72 runs; R² = 0.954.

| Effect | Ratio | 95 % CI | 90 % CI (TOST) | p (difference) | p (TOST, ±10 %) | Equivalent |
|---|---:|---:|---:|---:|---:|:-:|
| arm64 / x86_64 (mean over memory) | 0.734 | [0.726; 0.743] | [0.727; 0.741] | 1.2e-58 | 1 | no |
| arm64 / x86_64 at 512 MB | 0.722 | [0.700; 0.745] | [0.704; 0.741] | 2.7e-32 | 1 | no |
| arm64 / x86_64 at 1,024 MB | 0.722 | [0.706; 0.739] | [0.709; 0.736] | 8.5e-41 | 1 | no |
| arm64 / x86_64 at 1,769 MB | 0.739 | [0.726; 0.754] | [0.728; 0.751] | 9.2e-44 | 1 | no |
| arm64 / x86_64 at 3,008 MB | 0.753 | [0.738; 0.767] | [0.741; 0.765] | 2.4e-41 | 1 | no |
| container / zip (mean over models) | 0.725 | [0.714; 0.736] | [0.716; 0.734] | 1.5e-51 | 1 | no |
| container / zip, M1 | 0.831 | [0.811; 0.852] | [0.814; 0.848] | 1e-23 | 1 | no |
| container / zip, M2 | 0.759 | [0.742; 0.778] | [0.745; 0.775] | 6.5e-35 | 1 | no |
| container / zip, M3 | 0.604 | [0.588; 0.620] | [0.590; 0.617] | 2e-48 | 1 | no |
| 1,024 MB / 512 MB (mean over arch.) | 0.956 | [0.938; 0.974] | [0.941; 0.971] | 1.1e-05 | 1.2e-08 | yes |
| 1,769 MB / 512 MB (mean over arch.) | 0.958 | [0.941; 0.975] | [0.944; 0.973] | 1.1e-05 | 9.2e-10 | yes |
| 3,008 MB / 512 MB (mean over arch.) | 0.903 | [0.886; 0.919] | [0.889; 0.916] | 2e-17 | 0.38 | no |
| M2 / M1 (mean over packaging) | 1.224 | [1.204; 1.244] | [1.207; 1.240] | 1.6e-36 | 1 | no |
| M3 / M1 (mean over packaging) | 1.860 | [1.828; 1.893] | [1.833; 1.888] | 2.1e-67 | 1 | no |
| session s2 / zip-s1 | 0.989 | [0.977; 1.002] | [0.979; 1.000] | 0.088 | 2.3e-27 | yes |

### Warm latency (Duration)

n = 7,200 calls in 72 runs; R² = 0.884.

| Effect | Ratio | 95 % CI | 90 % CI (TOST) | p (difference) | p (TOST, ±10 %) | Equivalent |
|---|---:|---:|---:|---:|---:|:-:|
| arm64 / x86_64 (mean over memory) | 0.958 | [0.794; 1.156] | [0.819; 1.121] | 0.65 | 0.26 | no |
| arm64 / x86_64 at 512 MB | 0.685 | [0.410; 1.144] | [0.446; 1.052] | 0.15 | 0.85 | no |
| arm64 / x86_64 at 1,024 MB | 0.788 | [0.586; 1.059] | [0.615; 1.009] | 0.11 | 0.81 | no |
| arm64 / x86_64 at 1,769 MB | 1.293 | [0.930; 1.799] | [0.981; 1.704] | 0.12 | 0.83 | no |
| arm64 / x86_64 at 3,008 MB | 1.206 | [0.870; 1.671] | [0.918; 1.584] | 0.26 | 0.71 | no |
| container / zip (mean over models) | 0.989 | [0.783; 1.248] | [0.814; 1.201] | 0.92 | 0.21 | no |
| container / zip, M1 | 0.950 | [0.637; 1.416] | [0.681; 1.326] | 0.8 | 0.39 | no |
| container / zip, M2 | 0.995 | [0.698; 1.419] | [0.740; 1.339] | 0.98 | 0.29 | no |
| container / zip, M3 | 1.022 | [0.715; 1.461] | [0.759; 1.378] | 0.9 | 0.34 | no |
| 1,024 MB / 512 MB (mean over arch.) | 0.537 | [0.400; 0.722] | [0.420; 0.688] | 8e-05 | 1 | no |
| 1,769 MB / 512 MB (mean over arch.) | 0.396 | [0.292; 0.537] | [0.307; 0.511] | 5.9e-08 | 1 | no |
| 3,008 MB / 512 MB (mean over arch.) | 0.382 | [0.282; 0.518] | [0.296; 0.493] | 2.1e-08 | 1 | no |
| M2 / M1 (mean over packaging) | 13.249 | [10.263; 17.104] | [10.702; 16.402] | 4.1e-31 | 1 | no |
| M3 / M1 (mean over packaging) | 8.930 | [6.916; 11.531] | [7.213; 11.057] | 7.5e-27 | 1 | no |
| session s2 / zip-s1 | 1.011 | [0.808; 1.266] | [0.838; 1.220] | 0.92 | 0.23 | no |

### Robustness (non-parametric, Holm-adjusted within each outcome and test)

| Outcome | Test | Cells | Significant (Holm, 0.05) | Cliff's δ range |
|---|---|---:|---:|---:|
| cold | Mann-Whitney arm64 vs x86_64 | 24 | 24 | -1.00 to -0.88 |
| cold | Mann-Whitney container vs zip | 24 | 24 | -1.00 to -0.69 |
| cold | Kruskal-Wallis across memory | 12 | 12 | – |
| warm | Mann-Whitney arm64 vs x86_64 | 24 | 19 | -1.00 to 1.00 |
| warm | Mann-Whitney container vs zip | 24 | 12 | -0.94 to 0.59 |
| warm | Kruskal-Wallis across memory | 12 | 10 | – |

**Summary.**
1. **Architecture.** Cold start on arm64 was 27 % shorter than on x86_64 (ratio 0.734 [0.726; 0.743]), at every memory size (0.72–0.75), so the effect is far outside the ±10 % equivalence margin. For warm latency, the point estimates favour arm64 at 512–1,024 MB and x86_64 at 1,769–3,008 MB, but none of these differences is significant; averaged over memory, the ratio is 0.958 [0.794; 1.156], neither different nor equivalent.
2. **Packaging.** Container images started 27 % faster than zip packages (0.725 [0.714; 0.736]); the advantage grows with model size (M1 0.831, M2 0.759, M3 0.604). Warm latency did not differ (0.989 [0.783; 1.248]), but the CI is too wide for equivalence.
3. **Memory.** Cold start changed little with memory: 1,024 and 1,769 MB are equivalent to 512 MB within ±10 % (0.956, 0.958), and 3,008 MB is 10 % faster (0.903 [0.886; 0.919]). Warm latency fell to 0.54, 0.40 and 0.38 of the 512 MB value.
4. **Session.** The two sessions are equivalent for cold start (0.989 [0.977; 1.002], TOST p < 0.001).
5. The non-parametric tests agree for cold start: all 24 architecture cells and all 24 packaging cells differ after Holm adjustment (Cliff's δ from −1.00 to −0.69).

## RQ4. Predicting cold-start time

Grouped 5-fold cross-validation, 2,160 cold starts in 48 configurations (groups); features: memory, architecture, packaging, model size, package size; target log cold-start time; errors on the ms scale.

| Predictor | MAE (ms) | MAPE (%) |
|---|---:|---:|
| mean-only baseline | 303.4 | 30.9 |
| per-model mean baseline | 195.5 | 20.4 |
| linear regression | 164.8 | 17.2 |
| random forest | 59.4 | 6.5 |

The random forest predicts the cold-start time of unseen configurations with a mean absolute percentage error of 6.5 % (59 ms), against 20.4 % for the per-model mean and 30.9 % for the overall mean. The linear model (17.2 %) is only slightly better than the per-model mean, which suggests that the factors interact (for example packaging × model size).

## Other observations

- The median cold start seen by the client was 182–585 ms above Init + Duration (driver on a laptop in Istanbul, deviation #3).
- Both parts of INIT measured inside the function, library import and model loading, were faster on arm64 and in container images (`fn_import_ms`, `fn_load_ms` in `invocations.csv`). For M3, for example, model loading took a median of 264 ms (arm64) / 427 ms (x86_64) in a container image against 762 / 1,054 ms from the zip package; library import took 386 / 491 ms against 508 / 657 ms.

## Reproduce

See `README.md`, section "Reproduce the factorial". Analysis only: `bench/analyze.py`, `bench/report.py` and `bench/models.py` on `data/raw/factorial/*.jsonl`.
