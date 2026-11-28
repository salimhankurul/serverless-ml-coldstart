"""RQ1-RQ2 (factor effects, equivalence, robustness) and RQ4 (prediction) from processed data.

RQ1-RQ2: OLS on log latency with model, architecture, packaging and memory (categorical) as main
effects, the registered interactions architecture x memory and packaging x model, and the
measurement session as a block. Standard errors are cluster-robust by run (one configuration in one
session), because the calls of one run are not independent. Architecture and packaging effects are
averaged over the levels of the factor they interact with and reported as ratios exp(b) with 95 %
CIs; equivalence uses two one-sided tests (TOST) with the +-10 % margin (ratio 0.90-1.10), i.e. the
90 % CI must lie inside the margin. Robustness: Mann-Whitney (arm64 vs x86_64; zip vs container)
per cell and Kruskal-Wallis across memory, with Cliff's delta and Holm adjustment.

RQ4: predict log cold-start time from memory, architecture, packaging, model size and package size
with linear regression and a random forest; grouped 5-fold CV with configurations as groups; MAE
and MAPE (ms scale) against a mean-only and a per-model-mean baseline.

Usage: .venv/bin/python bench/models.py --processed data/processed/factorial \
           --packages data/raw/factorial/packages.json
"""
import argparse
import json
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import GroupKFold
from statsmodels.stats.multitest import multipletests

SEED = 20261129
MARGIN = (0.90, 1.10)
MODEL_BYTES = {"m1": 1_097_558, "m2": 13_964_571, "m3": 67_581_197}
PACK_NAME = {"zip": "zip", "img": "container"}
# References: x86_64, zip, 512 MB, M1 and the first session (set at fit time).
FORMULA = ("np.log(y) ~ C(model) + C(arch, Treatment('x86_64')) + C(pack, Treatment('zip')) + C(mem) "
           "+ C(arch, Treatment('x86_64')):C(mem) + C(pack, Treatment('zip')):C(model) "
           "+ C(session, Treatment('{ref_session}'))")


def load(processed):
    df = pd.read_csv(processed / "invocations.csv")
    parts = df["config_id"].str.split("-", expand=True)
    df["model"], df["pack"], df["mem"] = parts[0], parts[2], parts[3].astype(int)
    df["arch"] = df["architecture"]
    df["run"] = df["run_id"]
    return df


def contrast(names, terms):
    """Vector selecting a linear combination {name_substring_all: weight} of coefficients."""
    v = np.zeros(len(names))
    for keys, w in terms:
        hits = [i for i, n in enumerate(names) if all(k in n for k in keys)
                and n.count(":") == sum(1 for k in keys if k.startswith("C(")) - 1]
        if len(hits) != 1:
            raise ValueError(f"contrast {keys} matched {[names[i] for i in hits]}")
        v[hits[0]] += w
    return v


def effect(fit, vec, label):
    t = fit.t_test(vec)
    b, se, df_t = float(t.effect[0]), float(t.sd[0][0]), float(t.df_denom)
    q975, q95 = stats.t.ppf(0.975, df_t), stats.t.ppf(0.95, df_t)
    lo_m, hi_m = np.log(MARGIN[0]), np.log(MARGIN[1])
    p_tost = max(1 - stats.t.cdf((b - lo_m) / se, df_t), stats.t.cdf((b - hi_m) / se, df_t))
    lo90, hi90 = np.exp(b - q95 * se), np.exp(b + q95 * se)
    return {"effect": label, "ratio": np.exp(b), "ci95_lo": np.exp(b - q975 * se),
            "ci95_hi": np.exp(b + q975 * se), "ci90_lo": lo90, "ci90_hi": hi90,
            "p_difference": float(t.pvalue), "p_tost": float(p_tost),
            "equivalent_10pct": bool(lo90 > MARGIN[0] and hi90 < MARGIN[1])}


def rq12(df, outcome):
    d = df[df["phase"] == outcome].copy()
    d["y"] = d["cold_start_ms"] if outcome == "cold" else d["duration_ms"]
    ref_session = d.sort_values("utc")["session"].iloc[0]
    fit = smf.ols(FORMULA.format(ref_session=ref_session), data=d).fit(
        cov_type="cluster", cov_kwds={"groups": d["run"]}, use_t=True)
    names = list(fit.params.index)
    A, M, P, MO = ("C(arch, Treatment('x86_64'))[T.arm64]", "C(mem)[T.",
                   "C(pack, Treatment('zip'))[T.img]", "C(model)[T.")
    mems = sorted(d["mem"].unique())
    models = sorted(d["model"].unique())
    rows = []
    # Architecture (arm64 / x86_64): averaged over memory, and at each memory size
    avg = [((A,), 1.0)] + [((A, f"{M}{m}]"), 1 / len(mems)) for m in mems[1:]]
    rows.append(effect(fit, contrast(names, avg), "arm64 / x86_64 (mean over memory)"))
    for m in mems:
        terms = [((A,), 1.0)] + ([((A, f"{M}{m}]"), 1.0)] if m != mems[0] else [])
        rows.append(effect(fit, contrast(names, terms), f"arm64 / x86_64 at {m:,} MB"))
    # Packaging (container / zip): averaged over models, and per model
    if "img" in set(d["pack"]):
        avg = [((P,), 1.0)] + [((P, f"{MO}{mo}]"), 1 / len(models)) for mo in models[1:]]
        rows.append(effect(fit, contrast(names, avg), "container / zip (mean over models)"))
        for mo in models:
            terms = [((P,), 1.0)] + ([((P, f"{MO}{mo}]"), 1.0)] if mo != models[0] else [])
            rows.append(effect(fit, contrast(names, terms), f"container / zip, {mo.upper()}"))
    # Memory (vs 512 MB), averaged over architecture
    for m in mems[1:]:
        terms = [((f"{M}{m}]",), 1.0), ((A, f"{M}{m}]"), 0.5)]
        rows.append(effect(fit, contrast(names, terms), f"{m:,} MB / 512 MB (mean over arch.)"))
    # Model (vs M1), averaged over packaging
    for mo in models[1:]:
        terms = [((f"{MO}{mo}]",), 1.0)] + ([((P, f"{MO}{mo}]"), 0.5)] if "img" in set(d["pack"]) else [])
        rows.append(effect(fit, contrast(names, terms), f"{mo.upper()} / M1 (mean over packaging)"))
    # Session block
    for n in names:
        if n.startswith("C(session"):
            rows.append(effect(fit, contrast(names, [((n,), 1.0)]),
                               f"session {n.split('[T.')[1][:-1]} / {ref_session}"))
    return fit, pd.DataFrame(rows), len(d), d["run"].nunique()


def cliffs_delta(a, b):
    a, b = np.asarray(a)[:, None], np.asarray(b)[None, :]
    return float(((a > b).sum() - (a < b).sum()) / (a.size * b.size))


def robustness(df):
    out = []
    for outcome in ("cold", "warm"):
        d = df[df["phase"] == outcome]
        y = d["cold_start_ms"] if outcome == "cold" else d["duration_ms"]
        d = d.assign(y=y)
        packs = sorted(d["pack"].unique())
        for mo, pk, mem in product(sorted(d["model"].unique()), packs, sorted(d["mem"].unique())):
            c = d[(d.model == mo) & (d.pack == pk) & (d.mem == mem)]
            a, x = c[c.arch == "arm64"]["y"], c[c.arch == "x86_64"]["y"]
            if len(a) and len(x):
                out.append({"outcome": outcome, "test": "Mann-Whitney arm64 vs x86_64",
                            "cell": f"{mo}-{PACK_NAME[pk]}-{mem}", "n1": len(a), "n2": len(x),
                            "p": stats.mannwhitneyu(a, x).pvalue, "cliffs_delta": cliffs_delta(a, x)})
        if len(packs) > 1:
            for mo, ar, mem in product(sorted(d["model"].unique()), ("arm64", "x86_64"), sorted(d["mem"].unique())):
                c = d[(d.model == mo) & (d.arch == ar) & (d.mem == mem)]
                z, i = c[c.pack == "zip"]["y"], c[c.pack == "img"]["y"]
                if len(z) and len(i):
                    out.append({"outcome": outcome, "test": "Mann-Whitney container vs zip",
                                "cell": f"{mo}-{ar}-{mem}", "n1": len(i), "n2": len(z),
                                "p": stats.mannwhitneyu(i, z).pvalue, "cliffs_delta": cliffs_delta(i, z)})
        for mo, ar, pk in product(sorted(d["model"].unique()), ("arm64", "x86_64"), packs):
            c = d[(d.model == mo) & (d.arch == ar) & (d.pack == pk)]
            groups = [g["y"].values for _, g in c.groupby("mem")]
            if len(groups) > 1:
                out.append({"outcome": outcome, "test": "Kruskal-Wallis across memory",
                            "cell": f"{mo}-{ar}-{PACK_NAME[pk]}", "n1": len(c), "n2": len(groups),
                            "p": stats.kruskal(*groups).pvalue, "cliffs_delta": np.nan})
    r = pd.DataFrame(out)
    r["p_holm"] = np.nan
    for key, g in r.groupby(["outcome", "test"]):
        r.loc[g.index, "p_holm"] = multipletests(g["p"], method="holm")[1]
    return r


def rq4(df, packages):
    d = df[df["phase"] == "cold"].copy()
    d["model_bytes"] = d["model"].map(MODEL_BYTES)
    d["package_bytes"] = [packages[f"{m}-{a}-{p}"] for m, a, p in zip(d.model, d.arch, d.pack)]
    d["arm"] = (d["arch"] == "arm64").astype(int)
    d["container"] = (d["pack"] == "img").astype(int)
    d["log2_mem"] = np.log2(d["mem"])
    X_lr = d[["log2_mem", "arm", "container", "model_bytes", "package_bytes"]].to_numpy(float)
    X_rf = d[["mem", "arm", "container", "model_bytes", "package_bytes"]].to_numpy(float)
    y = d["cold_start_ms"].to_numpy(float)
    ly, groups, model_lab = np.log(y), d["config_id"].to_numpy(), d["model"].to_numpy()
    preds = {k: np.zeros_like(y) for k in ("mean-only baseline", "per-model mean baseline",
                                           "linear regression", "random forest")}
    for tr, te in GroupKFold(n_splits=5).split(X_lr, ly, groups):
        preds["mean-only baseline"][te] = ly[tr].mean()
        means = pd.Series(ly[tr]).groupby(model_lab[tr]).mean()
        preds["per-model mean baseline"][te] = [means.get(m, ly[tr].mean()) for m in model_lab[te]]
        preds["linear regression"][te] = LinearRegression().fit(X_lr[tr], ly[tr]).predict(X_lr[te])
        rf = RandomForestRegressor(n_estimators=500, min_samples_leaf=5, random_state=SEED, n_jobs=-1)
        preds["random forest"][te] = rf.fit(X_rf[tr], ly[tr]).predict(X_rf[te])
    rows = []
    for k, p in preds.items():
        e = np.abs(np.exp(p) - y)
        rows.append({"model": k, "MAE_ms": e.mean(), "MAPE_pct": 100 * (e / y).mean()})
    return pd.DataFrame(rows), len(d), d["config_id"].nunique()


def fmt_effects(t):
    lines = ["| Effect | Ratio | 95 % CI | 90 % CI (TOST) | p (difference) | p (TOST, ±10 %) | Equivalent |",
             "|---|---:|---:|---:|---:|---:|:-:|"]
    for _, r in t.iterrows():
        lines.append(f"| {r.effect} | {r.ratio:.3f} | [{r.ci95_lo:.3f}; {r.ci95_hi:.3f}] | "
                     f"[{r.ci90_lo:.3f}; {r.ci90_hi:.3f}] | {r.p_difference:.2g} | {r.p_tost:.2g} | "
                     f"{'yes' if r.equivalent_10pct else 'no'} |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--processed", type=Path, required=True)
    ap.add_argument("--packages", type=Path, required=True)
    args = ap.parse_args()
    df = load(args.processed)
    packages = json.loads(args.packages.read_text())
    out = args.processed

    md = ["# RQ1–RQ2: factor effects on log latency", "",
          f"Model: `{FORMULA.format(ref_session='first session')}`, OLS, cluster-robust standard errors by run; ratios exp(b). "
          "Architecture and packaging effects are averaged over the levels of the factor they interact with. "
          f"Equivalence: 90 % CI inside [{MARGIN[0]:.2f}; {MARGIN[1]:.2f}] (TOST, α = 0.05).", ""]
    all_eff = []
    for outcome, title in (("cold", "Cold start (Init + Duration)"), ("warm", "Warm latency (Duration)")):
        fit, eff, n, n_runs = rq12(df, outcome)
        eff.insert(0, "outcome", outcome)
        all_eff.append(eff)
        md += [f"## {title}", "", f"n = {n:,} calls in {n_runs} runs; R² = {fit.rsquared:.3f}.", "",
               fmt_effects(eff), ""]
    pd.concat(all_eff).to_csv(out / "rq12_effects.csv", index=False)

    rob = robustness(df)
    rob.to_csv(out / "robustness_tests.csv", index=False)
    md += ["## Robustness (non-parametric, Holm-adjusted within each outcome and test)", "",
           "| Outcome | Test | Cells | Significant (Holm, 0.05) | Cliff's δ range |", "|---|---|---:|---:|---:|"]
    for (o, t), g in rob.groupby(["outcome", "test"], sort=False):
        dr = "–" if g["cliffs_delta"].isna().all() else f"{g['cliffs_delta'].min():.2f} to {g['cliffs_delta'].max():.2f}"
        md.append(f"| {o} | {t} | {len(g)} | {(g['p_holm'] < 0.05).sum()} | {dr} |")
    (out / "rq12_effects.md").write_text("\n".join(md) + "\n")

    pred, n, n_cfg = rq4(df, packages)
    pred.to_csv(out / "rq4_prediction.csv", index=False)
    md4 = ["# RQ4: predicting cold-start time from the configuration", "",
           f"Grouped 5-fold cross-validation, {n:,} cold starts in {n_cfg} configurations (groups); "
           "features: memory, architecture, packaging, model size, package size; target log cold-start "
           "time; errors on the ms scale.", "",
           "| Predictor | MAE (ms) | MAPE (%) |", "|---|---:|---:|"]
    for _, r in pred.iterrows():
        md4.append(f"| {r.model} | {r.MAE_ms:,.1f} | {r.MAPE_pct:.1f} |")
    (out / "rq4_prediction.md").write_text("\n".join(md4) + "\n")
    print("\n".join(md))
    print()
    print("\n".join(md4))


if __name__ == "__main__":
    main()
