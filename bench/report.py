"""RQ3 report from processed data: Table 1 (latency), Table 2 (cost, target T, Pareto),
bootstrap selection stability, decision rule per model and the cost-latency Pareto plot.

Selection rule (registered): per model, the cheapest configuration by cost per 1,000 requests at
cold-start share c = 1 % among those that meet T (cold p50 <= 2,000 ms and warm p95 <= 200 ms).
Selection stability: share of bootstrap resamples (calls resampled within each configuration,
10,000 resamples, fixed seed) in which each configuration is selected. Sensitivity variants:
c = 10 %, cold limits 1,000 / 5,000 ms, and cold p95 instead of p50 (not registered; shown because
the pilot configuration met T on p50 but would fail on p95).

Usage: .venv/bin/python bench/report.py --processed data/processed/factorial \
           --fig docs/figures/pareto_zip.png
"""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

SEED = 20261129
N_BOOT = 10_000
WARM_P95_LIMIT = 200.0
MODEL_NAMES = {"m1": "M1 gradient-boosted tree", "m2": "M2 MobileNetV2", "m3": "M3 DistilBERT int8"}
PACK_NAME = {"zip": "zip", "img": "container"}
# variant -> (cold statistic, cold limit ms, cold-start share, config-id filter substring or None)
VARIANTS = {
    "primary (p50 <= 2,000 ms, c = 1 %)": ("p50", 2000.0, 0.01, None),
    "c = 10 %": ("p50", 2000.0, 0.10, None),
    "cold limit 1,000 ms": ("p50", 1000.0, 0.01, None),
    "cold limit 5,000 ms": ("p50", 5000.0, 0.01, None),
    "cold p95 <= 2,000 ms (not registered)": ("p95", 2000.0, 0.01, None),
    "x86_64 only, p50 (exploratory)": ("p50", 2000.0, 0.01, "-x86-"),
    "x86_64 only, cold p95 (exploratory)": ("p95", 2000.0, 0.01, "-x86-"),
    "x86_64 zip only, p50 (exploratory)": ("p50", 2000.0, 0.01, "-x86-zip-"),
    "x86_64 zip only, cold p95 (exploratory)": ("p95", 2000.0, 0.01, "-x86-zip-"),
}


def fnum(x, nd=1):
    return f"{x:,.{nd}f}"


def load(processed):
    inv = list(csv.DictReader((processed / "invocations.csv").open()))
    summ = list(csv.DictReader((processed / "summary.csv").open()))
    calls = defaultdict(lambda: {"cold": [], "cold_cost": [], "warm": [], "warm_cost": []})
    for r in inv:
        c = calls[r["config_id"]]
        if r["phase"] == "cold":
            c["cold"].append(float(r["cold_start_ms"]))
            c["cold_cost"].append(float(r["cost_usd"]))
        elif r["phase"] == "warm":
            c["warm"].append(float(r["duration_ms"]))
            c["warm_cost"].append(float(r["cost_usd"]))
    for s in summ:
        for k, v in s.items():
            try:
                s[k] = float(v) if k not in ("config_id", "model", "packaging", "architecture",
                                             "run_ids", "first_utc", "last_utc", "meets_T") else v
            except ValueError:
                pass
        s["meets_T"] = s["meets_T"] == "True"
    return summ, {k: {kk: np.array(vv) for kk, vv in v.items()} for k, v in calls.items()}


def point_stats(c):
    return {"p50": float(np.median(c["cold"])), "p95": float(np.percentile(c["cold"], 95)),
            "warm_p95": float(np.percentile(c["warm"], 95)),
            "cold_cost": float(c["cold_cost"].mean()), "warm_cost": float(c["warm_cost"].mean())}


def cost_per_1000(st, share):
    return 1000 * ((1 - share) * st["warm_cost"] + share * st["cold_cost"])


def select(configs, stats, variant):
    stat, limit, share, arch = VARIANTS[variant]
    configs = [c for c in configs if arch is None or arch in c]
    ok = [c for c in configs if stats[c][stat] <= limit and stats[c]["warm_p95"] <= WARM_P95_LIMIT]
    return min(ok, key=lambda c: cost_per_1000(stats[c], share)) if ok else None


def boot_stats(c, rng):
    nc, nw = len(c["cold"]), len(c["warm"])
    ic = rng.integers(0, nc, size=(N_BOOT, nc))
    iw = rng.integers(0, nw, size=(N_BOOT, nw))
    return {"p50": np.median(c["cold"][ic], axis=1), "p95": np.percentile(c["cold"][ic], 95, axis=1),
            "warm_p95": np.percentile(c["warm"][iw], 95, axis=1),
            "cold_cost": c["cold_cost"][ic].mean(axis=1), "warm_cost": c["warm_cost"][iw].mean(axis=1)}


def stability(configs, boot, variant):
    stat, limit, share, arch = VARIANTS[variant]
    configs = [c for c in configs if arch is None or arch in c]
    cost = np.vstack([1000 * ((1 - share) * boot[c]["warm_cost"] + share * boot[c]["cold_cost"])
                      for c in configs])
    ok = np.vstack([(boot[c][stat] <= limit) & (boot[c]["warm_p95"] <= WARM_P95_LIMIT) for c in configs])
    cost = np.where(ok, cost, np.inf)
    pick = np.argmin(cost, axis=0)
    none = ~ok.any(axis=0)
    shares = {c: float(np.mean((pick == i) & ~none)) for i, c in enumerate(configs)}
    shares["(none meets T)"] = float(np.mean(none))
    return shares


def pareto(configs, stats, share=0.01):
    out = set()
    for a in configs:
        xa, ya = stats[a]["p50"], cost_per_1000(stats[a], share)
        dominated = any(
            stats[b]["p50"] <= xa and cost_per_1000(stats[b], share) <= ya
            and (stats[b]["p50"] < xa or cost_per_1000(stats[b], share) < ya)
            for b in configs if b != a)
        if not dominated:
            out.add(a)
    return out


def plot(summ, stats, by_model, selected, stab, front, fig_path):
    """Small multiples: one column per model, one row per packaging, shared axes.
    The Pareto front is computed per model over both packagings; each panel draws its part."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.ticker import FuncFormatter

    ink, ink2, grid, axis = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
    color = {"arm64": "#257de0", "x86_64": "#f47230"}
    marker = {"arm64": "o", "x86_64": "s"}
    plt.rcParams.update({"font.size": 9, "axes.edgecolor": axis, "axes.labelcolor": ink2,
                         "xtick.color": ink2, "ytick.color": ink2, "text.color": ink})
    s_by = {s["config_id"]: s for s in summ}
    models = sorted(by_model)
    packs = [p for p in ("zip", "img") if any(s["packaging"] == p for s in summ)]
    fig, axes = plt.subplots(len(packs), len(models), figsize=(4.1 * len(models), 3.7 * len(packs) + 0.5),
                             sharex=True, sharey=True, squeeze=False)
    ymax = max(cost_per_1000(stats[c], 0.01) for c in stats) * 1.12
    xmax = max(max(stats[c]["p50"] for c in stats) * 1.08, 2300)
    panels = []
    for r, pk in enumerate(packs):
        for col, m in enumerate(models):
            ax = axes[r][col]
            cfgs = [c for c in by_model[m] if s_by[c]["packaging"] == pk]
            panels.append((ax, cfgs))
            ax.grid(True, color=grid, linewidth=0.6)
            ax.set_axisbelow(True)
            for side in ("top", "right"):
                ax.spines[side].set_visible(False)
            ax.axvline(2000, color=ink2, linewidth=1, linestyle=(0, (4, 3)))
            ax.text(2010, ymax * 0.985, "T = 2,000 ms", color=ink2, fontsize=7.5, va="top", ha="left")
            fr = sorted([c for c in front[m] if c in cfgs], key=lambda c: stats[c]["p50"])
            if fr:
                ax.plot([stats[c]["p50"] for c in fr], [cost_per_1000(stats[c], 0.01) for c in fr],
                        color=ink2, linewidth=1.2, zorder=2)
            for c in cfgs:
                s, a = s_by[c], s_by[c]["architecture"]
                x, y = stats[c]["p50"], cost_per_1000(stats[c], 0.01)
                ax.errorbar(x, y, xerr=[[x - s["cold_p50_ci95_lo"]], [s["cold_p50_ci95_hi"] - x]],
                            fmt="none", ecolor=color[a], elinewidth=1, capsize=0, zorder=3)
                ax.scatter(x, y, s=46, marker=marker[a], color=color[a], edgecolors="white",
                           linewidths=1.5, zorder=4)
            sel = selected[m]
            if sel in cfgs:
                xs, ys = stats[sel]["p50"], cost_per_1000(stats[sel], 0.01)
                ax.scatter(xs, ys, s=190, facecolors="none", edgecolors=ink, linewidths=1.3, zorder=5)
                ax.annotate(f"cheapest meeting T\nselected in {stab[m][sel] * 100:.0f} % of resamples",
                            (xs, ys), xytext=(0, -16), textcoords="offset points", ha="center", va="top",
                            fontsize=7.5, color=ink)
            ax.set_title(f"{MODEL_NAMES.get(m, m)} · {'container image' if pk == 'img' else 'zip'}",
                         fontsize=9.5, color=ink, loc="left")
            if r == len(packs) - 1:
                ax.set_xlabel("Median cold start, Init + Duration (ms)")
        axes[r][0].set_ylabel("Cost per 1,000 requests\nat c = 1 % (USD)")
    axes[0][0].set_xlim(0, xmax)
    axes[0][0].set_ylim(0, ymax)
    axes[0][0].yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.4f}"))
    handles = [Line2D([], [], marker="o", color=color["arm64"], linestyle="", markersize=7,
                      markeredgecolor="white", label="arm64 (Graviton2)"),
               Line2D([], [], marker="s", color=color["x86_64"], linestyle="", markersize=7,
                      markeredgecolor="white", label="x86_64"),
               Line2D([], [], color=ink2, linewidth=1.2, label="Pareto front (per model, both packagings)"),
               Line2D([], [], color=ink2, linewidth=1, linestyle=(0, (4, 3)), label="Target T (cold p50)"),
               Line2D([], [], marker="o", markerfacecolor="none", markeredgecolor=ink, linestyle="",
                      markersize=10, label="Cheapest meeting T")]
    fig.legend(handles=handles, loc="lower center", ncol=len(handles), frameon=False, fontsize=8,
               bbox_to_anchor=(0.5, 0.0))
    fig.tight_layout(rect=(0, 0.045, 1, 1))
    fig.canvas.draw()

    # Memory labels in one column per architecture: arm64 left of its leftmost point, x86_64
    # right of its rightmost point; labels closer than 11 px are pushed apart; thin leaders.
    min_gap_px, pt_per_px = 11, 72 / fig.dpi
    for ax, cfgs in panels:
        for arch, side, ha in (("arm64", -1, "right"), ("x86_64", 1, "left")):
            pts = []
            for c in cfgs:
                if s_by[c]["architecture"] != arch:
                    continue
                xy = (stats[c]["p50"], cost_per_1000(stats[c], 0.01))
                xpx, ypx = ax.transData.transform(xy)
                pts.append([ypx, xpx, xy, int(s_by[c]["memory_mb"])])
            if not pts:
                continue
            col_px = (max(p[1] for p in pts) if side > 0 else min(p[1] for p in pts)) + side * 9
            pts.sort(key=lambda t: t[0])
            placed = []
            for ypx, xpx, xy, mem in pts:
                y_new = max(ypx, placed[-1] + min_gap_px) if placed else ypx
                placed.append(y_new)
                off = ((col_px - xpx) * pt_per_px, (y_new - ypx) * pt_per_px)
                far = abs(col_px - xpx) > 12 or y_new - ypx > 1
                ax.annotate(f"{mem:,}", xy, xytext=off, textcoords="offset points", ha=ha, va="center",
                            fontsize=7.5, color=ink2,
                            arrowprops=dict(arrowstyle="-", color=axis, linewidth=0.6, shrinkA=1,
                                            shrinkB=4) if far else None)
    fig_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(fig_path, dpi=200)
    print(f"wrote {fig_path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--processed", type=Path, required=True)
    ap.add_argument("--fig", type=Path, required=True)
    args = ap.parse_args()
    summ, calls = load(args.processed)
    stats = {c: point_stats(v) for c, v in calls.items()}
    by_model = defaultdict(list)
    for s in summ:
        by_model[s["model"]].append(s["config_id"])

    rng = np.random.default_rng(SEED)
    boot = {c: boot_stats(calls[c], rng) for s in summ for c in [s["config_id"]]}
    selected, stab_all, front = {}, {}, {}
    for m, cfgs in by_model.items():
        front[m] = pareto(cfgs, stats)
        for v in VARIANTS:
            selected[(m, v)] = select(cfgs, stats, v)
            stab_all[(m, v)] = stability(cfgs, boot, v)
    primary = next(iter(VARIANTS))

    out = args.processed
    # Table 1 - latency per configuration (layout as registered in the midterm file)
    t1 = ["| Model | Arch. | Pack. | Mem. (MB) | n cold / warm | Cold p50 [95 % CI] | Cold p95 | Warm p50 | Warm p95 | Warm p99 |",
          "|---|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for s in summ:
        t1.append(f"| {s['model'].upper()} | {s['architecture']} | {PACK_NAME[s['packaging']]} | {int(s['memory_mb']):,} | "
                  f"{int(s['n_cold'])} / {int(s['n_warm'])} | {fnum(s['cold_p50_ms'])} "
                  f"[{fnum(s['cold_p50_ci95_lo'])}; {fnum(s['cold_p50_ci95_hi'])}] | {fnum(s['cold_p95_ms'])} | "
                  f"{fnum(s['warm_p50_ms'])} | {fnum(s['warm_p95_ms'])} | {fnum(s['warm_p99_ms'])} |")
    (out / "table1_latency.md").write_text("\n".join(t1) + "\n")

    # Table 2 - cost, target, Pareto, selection stability
    t2 = ["| Model | Arch. | Pack. | Mem. (MB) | Cost, c = 1 % | Cost, c = 10 % | Meets T | Cold p95 ≤ 2,000 ms | Pareto-optimal | Selection stability |",
          "|---|---|---|---:|---:|---:|:-:|:-:|:-:|---:|"]
    rows2 = []
    for s in summ:
        c, m = s["config_id"], s["model"]
        sh = stab_all[(m, primary)][c]
        is_sel = selected[(m, primary)] == c
        t2.append(f"| {m.upper()} | {s['architecture']} | {PACK_NAME[s['packaging']]} | {int(s['memory_mb']):,} | "
                  f"{cost_per_1000(stats[c], 0.01):.6f} | {cost_per_1000(stats[c], 0.10):.6f} | "
                  f"{'yes' if s['meets_T'] else 'no'} | {'yes' if stats[c]['p95'] <= 2000 else 'no'} | "
                  f"{'yes' if c in front[m] else '–'} | {sh * 100:.1f} %{' ← selected' if is_sel else ''} |")
        rows2.append({"config_id": c, "model": m, "architecture": s["architecture"],
                      "packaging": s["packaging"], "memory_mb": int(s["memory_mb"]),
                      "cost_per_1000_c1_usd": cost_per_1000(stats[c], 0.01),
                      "cost_per_1000_c10_usd": cost_per_1000(stats[c], 0.10),
                      "meets_T": s["meets_T"], "cold_p95_le_2000": stats[c]["p95"] <= 2000,
                      "pareto_optimal": c in front[m], "selection_stability_primary": sh,
                      "selected_primary": is_sel})
    (out / "table2_cost.md").write_text("\n".join(t2) + "\n")
    with (out / "table2_cost.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows2[0].keys()))
        w.writeheader()
        w.writerows(rows2)

    # Selection stability, all variants
    with (out / "selection_stability.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["variant", "model", "config_id", "share_selected", "selected_on_full_sample"])
        for (m, v), shares in sorted(stab_all.items()):
            for c, sh in sorted(shares.items(), key=lambda kv: -kv[1]):
                w.writerow([v, m, c, round(sh, 4), selected[(m, v)] == c])

    # Decision rule per model
    lines = ["# Decision rule per model", "",
             "Cheapest configuration meeting T (cold p50 ≤ 2,000 ms, warm p95 ≤ 200 ms) at c = 1 %; "
             f"selection stability from {N_BOOT:,} bootstrap resamples (seed {SEED}).", ""]
    for m in sorted(by_model):
        cfgs, sel = by_model[m], selected[(m, primary)]
        lines.append(f"## {MODEL_NAMES.get(m, m)}")
        if not sel:
            lines.append("- No configuration meets T.")
        else:
            others = [c for c in cfgs if c != sel and stats[c]["p50"] <= 2000
                      and stats[c]["warm_p95"] <= WARM_P95_LIMIT]
            alt = min(others, key=lambda c: cost_per_1000(stats[c], 0.01)) if others else None
            prem = (cost_per_1000(stats[alt], 0.01) / cost_per_1000(stats[sel], 0.01) - 1) if alt else None
            lines.append(f"- Recommended: **{sel}** (cold p50 {fnum(stats[sel]['p50'])} ms, warm p95 "
                         f"{fnum(stats[sel]['warm_p95'])} ms, USD {cost_per_1000(stats[sel], 0.01):.6f} per 1,000 "
                         f"requests at c = 1 %); selected in {stab_all[(m, primary)][sel] * 100:.1f} % of resamples.")
            if alt:
                lines.append(f"- Next cheapest meeting T: {alt}, {prem * 100:+.1f} % cost.")
        for v in list(VARIANTS)[1:]:
            sv = selected[(m, v)]
            lines.append(f"- Sensitivity, {v}: {sv or 'none meets the limit'}"
                         + (f" (stability {stab_all[(m, v)][sv] * 100:.1f} %)" if sv else ""))
        lines.append("")
    (out / "decision_rules.md").write_text("\n".join(lines))
    print("\n".join(lines))

    plot(summ, stats, by_model, {m: selected[(m, primary)] for m in by_model},
         {m: stab_all[(m, primary)] for m in by_model}, front, args.fig)
    (out / "report_meta.json").write_text(json.dumps(
        {"seed": SEED, "n_boot": N_BOOT, "warm_p95_limit_ms": WARM_P95_LIMIT,
         "variants": {k: list(v) for k, v in VARIANTS.items()}}, indent=1))


if __name__ == "__main__":
    main()
