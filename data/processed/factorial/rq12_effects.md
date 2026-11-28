# RQ1–RQ2: factor effects on log latency

Model: `np.log(y) ~ C(model) + C(arch, Treatment('x86_64')) + C(pack, Treatment('zip')) + C(mem) + C(arch, Treatment('x86_64')):C(mem) + C(pack, Treatment('zip')):C(model) + C(session, Treatment('first session'))`, OLS, cluster-robust standard errors by run; ratios exp(b). Architecture and packaging effects are averaged over the levels of the factor they interact with. Equivalence: 90 % CI inside [0.90; 1.10] (TOST, α = 0.05).

## Cold start (Init + Duration)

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

## Warm latency (Duration)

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

## Robustness (non-parametric, Holm-adjusted within each outcome and test)

| Outcome | Test | Cells | Significant (Holm, 0.05) | Cliff's δ range |
|---|---|---:|---:|---:|
| cold | Mann-Whitney arm64 vs x86_64 | 24 | 24 | -1.00 to -0.88 |
| cold | Mann-Whitney container vs zip | 24 | 24 | -1.00 to -0.69 |
| cold | Kruskal-Wallis across memory | 12 | 12 | – |
| warm | Mann-Whitney arm64 vs x86_64 | 24 | 19 | -1.00 to 1.00 |
| warm | Mann-Whitney container vs zip | 24 | 12 | -0.94 to 0.59 |
| warm | Kruskal-Wallis across memory | 12 | 10 | – |
