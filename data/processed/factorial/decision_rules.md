# Decision rule per model (zip half)

Cheapest configuration meeting T (cold p50 ≤ 2,000 ms, warm p95 ≤ 200 ms) at c = 1 %; selection stability from 10,000 bootstrap resamples (seed 20261129).

## M1 gradient-boosted tree
- Recommended: **m1-arm-zip-512** (cold p50 645.0 ms, warm p95 2.0 ms, USD 0.000256 per 1,000 requests at c = 1 %); selected in 100.0 % of resamples.
- Next cheapest meeting T: m1-x86-zip-512, +13.2 % cost.
- Sensitivity, c = 10 %: m1-arm-zip-512 (stability 100.0 %)
- Sensitivity, cold limit 1,000 ms: m1-arm-zip-512 (stability 100.0 %)
- Sensitivity, cold limit 5,000 ms: m1-arm-zip-512 (stability 100.0 %)
- Sensitivity, cold p95 <= 2,000 ms (not registered): m1-arm-zip-512 (stability 100.0 %)
- Sensitivity, x86_64 only, p50 (exploratory): m1-x86-zip-512 (stability 100.0 %)
- Sensitivity, x86_64 only, cold p95 (exploratory): m1-x86-zip-512 (stability 100.0 %)

## M2 MobileNetV2
- Recommended: **m2-arm-zip-512** (cold p50 869.2 ms, warm p95 74.1 ms, USD 0.000672 per 1,000 requests at c = 1 %); selected in 100.0 % of resamples.
- Next cheapest meeting T: m2-arm-zip-1024, +7.3 % cost.
- Sensitivity, c = 10 %: m2-arm-zip-512 (stability 100.0 %)
- Sensitivity, cold limit 1,000 ms: m2-arm-zip-512 (stability 100.0 %)
- Sensitivity, cold limit 5,000 ms: m2-arm-zip-512 (stability 100.0 %)
- Sensitivity, cold p95 <= 2,000 ms (not registered): m2-arm-zip-512 (stability 100.0 %)
- Sensitivity, x86_64 only, p50 (exploratory): m2-x86-zip-1024 (stability 98.5 %)
- Sensitivity, x86_64 only, cold p95 (exploratory): m2-x86-zip-1024 (stability 98.5 %)

## M3 DistilBERT int8
- Recommended: **m3-arm-zip-512** (cold p50 1,404.8 ms, warm p95 26.6 ms, USD 0.000448 per 1,000 requests at c = 1 %); selected in 100.0 % of resamples.
- Next cheapest meeting T: m3-arm-zip-1024, +11.7 % cost.
- Sensitivity, c = 10 %: m3-arm-zip-512 (stability 100.0 %)
- Sensitivity, cold limit 1,000 ms: none meets the limit
- Sensitivity, cold limit 5,000 ms: m3-arm-zip-512 (stability 100.0 %)
- Sensitivity, cold p95 <= 2,000 ms (not registered): m3-arm-zip-512 (stability 100.0 %)
- Sensitivity, x86_64 only, p50 (exploratory): m3-x86-zip-1024 (stability 100.0 %)
- Sensitivity, x86_64 only, cold p95 (exploratory): m3-x86-zip-1769 (stability 37.5 %)
