# Decision rule per model

Cheapest configuration meeting T (cold p50 ≤ 2,000 ms, warm p95 ≤ 200 ms) at c = 1 %; selection stability from 10,000 bootstrap resamples (seed 20261129).

## M1 gradient-boosted tree
- Recommended: **m1-arm-img-512** (cold p50 517.6 ms, warm p95 1.4 ms, USD 0.000248 per 1,000 requests at c = 1 %); selected in 100.0 % of resamples.
- Next cheapest meeting T: m1-arm-zip-512, +3.2 % cost.
- Sensitivity, c = 10 %: m1-arm-img-512 (stability 100.0 %)
- Sensitivity, cold limit 1,000 ms: m1-arm-img-512 (stability 100.0 %)
- Sensitivity, cold limit 5,000 ms: m1-arm-img-512 (stability 100.0 %)
- Sensitivity, cold p95 <= 2,000 ms (not registered): m1-arm-img-512 (stability 100.0 %)
- Sensitivity, x86_64 only, p50 (exploratory): m1-x86-img-512 (stability 100.0 %)
- Sensitivity, x86_64 only, cold p95 (exploratory): m1-x86-img-512 (stability 100.0 %)
- Sensitivity, x86_64 zip only, p50 (exploratory): m1-x86-zip-512 (stability 100.0 %)
- Sensitivity, x86_64 zip only, cold p95 (exploratory): m1-x86-zip-512 (stability 100.0 %)

## M2 MobileNetV2
- Recommended: **m2-arm-img-512** (cold p50 649.9 ms, warm p95 70.4 ms, USD 0.000671 per 1,000 requests at c = 1 %); selected in 80.9 % of resamples.
- Next cheapest meeting T: m2-arm-zip-512, +0.6 % cost.
- Sensitivity, c = 10 %: m2-arm-img-512 (stability 100.0 %)
- Sensitivity, cold limit 1,000 ms: m2-arm-img-512 (stability 80.9 %)
- Sensitivity, cold limit 5,000 ms: m2-arm-img-512 (stability 80.9 %)
- Sensitivity, cold p95 <= 2,000 ms (not registered): m2-arm-img-512 (stability 80.9 %)
- Sensitivity, x86_64 only, p50 (exploratory): m2-x86-img-1769 (stability 73.8 %)
- Sensitivity, x86_64 only, cold p95 (exploratory): m2-x86-img-1769 (stability 73.8 %)
- Sensitivity, x86_64 zip only, p50 (exploratory): m2-x86-zip-1024 (stability 99.7 %)
- Sensitivity, x86_64 zip only, cold p95 (exploratory): m2-x86-zip-1024 (stability 99.7 %)

## M3 DistilBERT int8
- Recommended: **m3-arm-img-512** (cold p50 800.5 ms, warm p95 25.9 ms, USD 0.000405 per 1,000 requests at c = 1 %); selected in 100.0 % of resamples.
- Next cheapest meeting T: m3-arm-img-1024, +4.2 % cost.
- Sensitivity, c = 10 %: m3-arm-img-512 (stability 100.0 %)
- Sensitivity, cold limit 1,000 ms: m3-arm-img-512 (stability 100.0 %)
- Sensitivity, cold limit 5,000 ms: m3-arm-img-512 (stability 100.0 %)
- Sensitivity, cold p95 <= 2,000 ms (not registered): m3-arm-img-512 (stability 100.0 %)
- Sensitivity, x86_64 only, p50 (exploratory): m3-x86-img-1769 (stability 77.0 %)
- Sensitivity, x86_64 only, cold p95 (exploratory): m3-x86-img-1769 (stability 77.0 %)
- Sensitivity, x86_64 zip only, p50 (exploratory): m3-x86-zip-1024 (stability 88.4 %)
- Sensitivity, x86_64 zip only, cold p95 (exploratory): m3-x86-zip-1024 (stability 86.2 %)
