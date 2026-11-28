"""Print the summary numbers quoted in docs/first_results.md and the e-mail, computed from the
processed data, so every number in the text can be traced to the data.

Usage: .venv/bin/python bench/facts.py --processed data/processed/factorial
"""
import argparse
import json
from pathlib import Path

import pandas as pd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--processed", type=Path, required=True)
    args = ap.parse_args()
    P = args.processed
    S = pd.read_csv(P / "summary.csv")
    inv = pd.read_csv(P / "invocations.csv")
    S["mem"] = S["memory_mb"]
    f = {}
    f["configs"] = len(S)
    f["invocations"] = len(inv)
    f["runs"] = inv["run_id"].nunique()
    f["sessions"] = sorted(inv["session"].unique())
    f["errors"] = int(S["n_errors"].sum())
    f["cold_attempts_without_init"] = int(S["n_cold_attempts_without_init"].sum())
    cold = inv[inv["phase"] == "cold"]
    f["cold_starts"] = len(cold)
    f["init_billed"] = f"{int(cold['billed_includes_init'].sum())}/{len(cold)}"
    f["measured_cost_usd"] = round(float(S["measured_cost_all_invocations_usd"].sum()), 4)
    span = inv.groupby("session")["utc"].agg(["min", "max"])
    f["session_span_utc"] = {k: [v["min"][:19], v["max"][:19]] for k, v in span.iterrows()}

    def ratio_range(a_sel, b_sel, col="cold_p50_ms"):
        r = []
        for _, a in S[a_sel].iterrows():
            key = {k: a[k] for k in ("model", "packaging", "architecture", "mem")}
            key.update(b_sel)
            b = S[(S.model == key["model"]) & (S.packaging == key["packaging"])
                  & (S.architecture == key["architecture"]) & (S.mem == key["mem"])]
            if len(b):
                r.append(1 - a[col] / float(b[col].iloc[0]))
        return [round(100 * min(r), 1), round(100 * max(r), 1)] if r else None

    for pk in sorted(S.packaging.unique()):
        f[f"arm_shorter_than_x86_cold_p50_pct_{pk}"] = ratio_range(
            (S.architecture == "arm64") & (S.packaging == pk), {"architecture": "x86_64"})
    if "img" in set(S.packaging):
        f["container_shorter_than_zip_cold_p50_pct"] = ratio_range(S.packaging == "img", {"packaging": "zip"})
        f["container_shorter_than_zip_by_model"] = {
            m: ratio_range((S.packaging == "img") & (S.model == m), {"packaging": "zip"})
            for m in sorted(S.model.unique())}
        f["container_vs_zip_warm_p50_pct"] = ratio_range(S.packaging == "img", {"packaging": "zip"}, "warm_p50_ms")
    mem_change = []
    for (m, a, pk), g in S.groupby(["model", "architecture", "packaging"]):
        lo = g[g.mem == g.mem.min()]["cold_p50_ms"].iloc[0]
        hi = g[g.mem == g.mem.max()]["cold_p50_ms"].iloc[0]
        mem_change.append(round(100 * (1 - hi / lo), 1))
    f["cold_p50_reduction_512_to_3008_pct_range"] = [min(mem_change), max(mem_change)]
    meets = S[S["meets_T"]]
    f["configs_meeting_T"] = f"{len(meets)}/{len(S)}"
    f["cold_p95_fail"] = S[S["cold_p95_ms"] > 2000]["config_id"].tolist()
    f["client_minus_platform_cold_p50_ms"] = [round(float((S.cold_client_p50_ms - S.cold_p50_ms).min())),
                                             round(float((S.cold_client_p50_ms - S.cold_p50_ms).max()))]
    pilot = S[S.config_id == "m3-x86-zip-512"]
    if len(pilot):
        p = pilot.iloc[0]
        f["pilot_config_again"] = {k: round(float(p[k]), 1) for k in
                                   ("cold_p50_ms", "cold_p50_ci95_lo", "cold_p50_ci95_hi", "cold_p95_ms")}
    print(json.dumps(f, indent=1))
    for fn in ("decision_rules.md", "rq12_effects.md", "rq4_prediction.md"):
        if (P / fn).exists():
            print("\n" + (P / fn).read_text())


if __name__ == "__main__":
    main()
