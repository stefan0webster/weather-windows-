"""
Weather-window analysis for the Spittal-Peterhead HVDC subsea cable lay.

What it does
  1. Workability   - share of hours inside the lay limit, by month and site.
  2. Windows       - chance that each weather-restricted operation could start
                     (a run of at least TR hours inside its limits) at a random
                     hour in each month, and the mean wait for the next one.
  3. Campaign      - steps the whole lay campaign (pull-in, lay legs, joint,
                     pull-in) through every year of the hindcast, starting on
                     the 1st of each month; reports P50/P90 duration.
  4. Sensitivity   - repeats 3 with each assumption varied, to see whether the
                     best start month still holds.

Method: DNV weather-restricted operations. An operation with reference period
TR = duration + contingency may start only if Hs stays below alpha x design Hs
(and wind below its limit) for TR hours. The hindcast stands in for the
forecast; the alpha factor allows for forecast error.

Usage:  python analysis.py [--data data] [--out results]
"""
import argparse
import copy
import math
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import config as C

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


# --------------------------------------------------------------------------
# Settings (a plain dict so sensitivity cases can copy and change it)
# --------------------------------------------------------------------------
def base_settings():
    return {
        "operations": copy.deepcopy(C.OPERATIONS),
        "lay_rate": C.LAY_RATE_KM_PER_H,
        "joint_at_km": C.JOINT_AT_KM,
        "apply_alpha": C.APPLY_ALPHA,
    }


def alpha(tr_h, hs_design, apply_alpha=True):
    """DNV alpha factor for reference period tr_h and design Hs."""
    if not apply_alpha:
        return 1.0
    if tr_h > max(C.ALPHA_TABLE):
        raise ValueError(f"TR = {tr_h} h is over 72 h: not a weather-restricted "
                         "operation, so it must be designed for seasonal extremes.")
    col = 0 if hs_design <= 2 else (1 if hs_design <= 4 else 2)
    for bound in sorted(C.ALPHA_TABLE):
        if tr_h <= bound:
            return C.ALPHA_TABLE[bound][col]


def site_for_km(km):
    for a, b, site in C.SITE_BY_KM:
        if a <= km <= b:
            return site
    raise ValueError(km)


# --------------------------------------------------------------------------
# Data
# --------------------------------------------------------------------------
def load_data(data_dir):
    idx = pd.date_range(f"{C.START_YEAR}-01-01 00:00", f"{C.END_YEAR}-12-31 23:00", freq="h")
    data = {}
    for name in C.SITES:
        df = pd.read_csv(Path(data_dir) / f"{name}.csv", parse_dates=["time"])
        df = df.drop_duplicates("time").set_index("time").sort_index().reindex(idx)
        data[name] = {"hs": df["hs_m"].to_numpy(float), "wind": df["wind_ms"].to_numpy(float)}
        gaps = np.isnan(data[name]["hs"]).mean()
        if gaps > 0.01:
            print(f"Note: {name} has {gaps:.1%} missing wave hours (treated as unworkable).")
    return idx, data


# --------------------------------------------------------------------------
# Window machinery
# --------------------------------------------------------------------------
def run_length(ok):
    """Number of consecutive workable hours starting at each hour."""
    n = len(ok)
    bad = np.flatnonzero(~ok)
    j = np.searchsorted(bad, np.arange(n))
    next_bad = np.where(j < len(bad), bad[np.minimum(j, len(bad) - 1)], n)
    return next_bad - np.arange(n)


class Windows:
    """Caches, for each (site, Hs limit, wind limit, TR), the hours a window starts."""

    def __init__(self, data):
        self.data = data
        self.cache = {}

    def starts(self, site, hs_lim, wind_lim, tr):
        key = (site, round(hs_lim, 3), wind_lim, tr)
        if key not in self.cache:
            d = self.data[site]
            with np.errstate(invalid="ignore"):
                ok = (d["hs"] <= hs_lim) & (d["wind"] <= wind_lim)  # NaN -> False
            self.cache[key] = np.flatnonzero(run_length(ok) >= tr)
        return self.cache[key]


# --------------------------------------------------------------------------
# Campaign
# --------------------------------------------------------------------------
def build_campaign(s):
    """Ordered list of steps: name, operation, site, duration (h), TR (h), Hs limit, wind limit."""
    ops, rate, joint_km = s["operations"], s["lay_rate"], s["joint_at_km"]

    def step(name, op, site, dur):
        o = ops[op]
        tr = int(math.ceil(dur + o["contingency_h"] * dur / o["duration_h"]))
        hs_lim = alpha(tr, o["hs_design_m"], s["apply_alpha"]) * o["hs_design_m"]
        return {"name": name, "op": op, "site": site, "dur": int(dur), "tr": tr,
                "hs_lim": hs_lim, "wind_lim": o["wind_max_ms"]}

    steps = [step("Pull-in, Sinclair's Bay", "pull_in", "north", ops["pull_in"]["duration_h"])]
    sections = [(0.0, joint_km), (joint_km, C.ROUTE_KM)] if joint_km else [(0.0, C.ROUTE_KM)]
    leg_km = rate * ops["lay_leg"]["duration_h"]
    for i, (a, b) in enumerate(sections):
        km = a
        while km < b - 1e-9:
            seg = min(leg_km, b - km)
            dur = math.ceil(seg / rate)
            steps.append(step(f"Lay km {km:.0f}-{km + seg:.0f}", "lay_leg", site_for_km(km + seg / 2), dur))
            km += seg
        if joint_km and i == 0:
            steps.append(step("Offshore joint", "joint", site_for_km(joint_km), ops["joint"]["duration_h"]))
    steps.append(step("Pull-in, Rattray Head", "pull_in", "south", ops["pull_in"]["duration_h"]))
    return steps


def simulate(t0, steps, win):
    """Hours from t0 until the campaign finishes, or None if it runs past the data."""
    t = t0
    for st in steps:
        starts = win.starts(st["site"], st["hs_lim"], st["wind_lim"], st["tr"])
        k = np.searchsorted(starts, t)
        if k == len(starts):
            return None
        t = starts[k] + st["dur"]
    return t - t0


def campaign_table(idx, win, s):
    steps = build_campaign(s)
    work_h = sum(st["dur"] for st in steps)
    rows = []
    for year in range(C.START_YEAR, C.END_YEAR + 1):
        for m in C.START_MONTHS:
            t0 = idx.get_loc(pd.Timestamp(year, m, 1))
            h = simulate(t0, steps, win)
            if h is not None:
                rows.append({"year": year, "month": m, "days": h / 24, "wait_days": (h - work_h) / 24})
    df = pd.DataFrame(rows)
    summary = df.groupby("month")["days"].agg(
        n="count", p50=lambda x: x.quantile(0.5), p90=lambda x: x.quantile(0.9), mean="mean")
    summary.index = [MONTHS[i - 1] for i in summary.index]
    return df, summary, work_h / 24, steps


# --------------------------------------------------------------------------
# Window statistics
# --------------------------------------------------------------------------
def window_stats(idx, win, s):
    """P(window can start) and mean wait (h), by month, for each distinct operation."""
    steps = build_campaign(s)
    picks = {}
    for st in steps:  # first full-length occurrence of each (op, site)
        key = (st["op"], st["site"])
        if key not in picks and st["dur"] == s["operations"][st["op"]]["duration_h"]:
            picks[key] = st
    labels = {"pull_in": "Pull-in", "lay_leg": "Lay (12 h leg)", "joint": "Offshore joint"}
    month = idx.month.to_numpy()
    rows = []
    for (op, site), st in picks.items():
        starts = win.starts(site, st["hs_lim"], st["wind_lim"], st["tr"])
        can_start = np.zeros(len(idx), bool)
        can_start[starts] = True
        k = np.searchsorted(starts, np.arange(len(idx)))
        wait = np.where(k < len(starts), starts[np.minimum(k, len(starts) - 1)] - np.arange(len(idx)), np.nan)
        for m in range(1, 13):
            sel = month == m
            rows.append({"operation": f"{labels[op]} ({C.SITES[site]['label']})", "op": op, "site": site,
                         "TR_h": st["tr"], "hs_limit_m": round(st["hs_lim"], 2),
                         "month": MONTHS[m - 1], "p_window": can_start[sel].mean(),
                         "mean_wait_h": np.nanmean(wait[sel])})
    return pd.DataFrame(rows)


def workability(idx, data, s):
    """Share of hours with Hs and wind inside the lay leg's operational limit."""
    st = next(x for x in build_campaign(s) if x["op"] == "lay_leg")
    month = idx.month.to_numpy()
    out = {}
    for site, d in data.items():
        with np.errstate(invalid="ignore"):
            ok = (d["hs"] <= st["hs_lim"]) & (d["wind"] <= st["wind_lim"])
        out[C.SITES[site]["label"]] = [ok[month == m].mean() for m in range(1, 13)]
    return pd.DataFrame(out, index=MONTHS), st["hs_lim"]


# --------------------------------------------------------------------------
# Sensitivity
# --------------------------------------------------------------------------
def sensitivity_cases():
    cases = {"Base case": base_settings()}

    def variant(label, fn):
        s = base_settings()
        fn(s)
        cases[label] = s

    variant("No alpha factor (perfect forecast)", lambda s: s.update(apply_alpha=False))
    variant("Lay design Hs 2.0 m", lambda s: s["operations"]["lay_leg"].update(hs_design_m=2.0))
    variant("Lay design Hs 3.0 m", lambda s: s["operations"]["lay_leg"].update(hs_design_m=3.0))
    variant("Joint design Hs 2.0 m", lambda s: s["operations"]["joint"].update(hs_design_m=2.0))
    variant("Pull-in design Hs 1.5 m", lambda s: s["operations"]["pull_in"].update(hs_design_m=1.5))
    variant("Pull-in design Hs 2.5 m", lambda s: s["operations"]["pull_in"].update(hs_design_m=2.5))
    variant("Lay rate 0.25 km/h", lambda s: s.update(lay_rate=0.25))
    variant("Lay rate 1.0 km/h", lambda s: s.update(lay_rate=1.0))
    variant("No offshore joint", lambda s: s.update(joint_at_km=None))
    return cases


# --------------------------------------------------------------------------
# Charts (static PNGs for the README)
# --------------------------------------------------------------------------
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600"]  # categorical slots 1-4, fixed order


def _style(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=INK2, labelsize=9, length=0)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def plot_windows(ws, path):
    # One line per operation at the site where it happens (all sites are in the CSV).
    shown = [("pull_in", "north"), ("lay_leg", "mid"), ("joint", "mid"), ("pull_in", "south")]
    fig, ax = plt.subplots(figsize=(8, 4.8), dpi=150)
    _style(ax)
    x = np.arange(12)
    for i, (op, site) in enumerate(shown):
        g = ws[(ws["op"] == op) & (ws["site"] == site)]
        if g.empty:
            continue
        y = g.set_index("month").loc[MONTHS, "p_window"].to_numpy() * 100
        label = f"{g['operation'].iloc[0]}: Hs < {g['hs_limit_m'].iloc[0]:.2f} m for {g['TR_h'].iloc[0]} h"
        ax.plot(x, y, color=SERIES[i], linewidth=2, marker="o", markersize=5, label=label)
    ax.set_xticks(x, MONTHS)
    ax.set_ylim(0, 100)
    ax.set_ylabel("Chance a window can start (%)", color=INK2, fontsize=9)
    ax.set_title("How often each operation has a workable weather window, by month",
                 loc="left", color=INK, fontsize=11)
    ax.legend(frameon=False, fontsize=8, labelcolor=INK, loc="lower center",
              bbox_to_anchor=(0.5, -0.32), ncol=2)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def plot_campaign(summary, work_days, path):
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    _style(ax)
    x = np.arange(len(summary))
    ax.vlines(x, summary["p50"], summary["p90"], color="#bdbdbd", linewidth=2, zorder=1)
    ax.scatter(x, summary["p50"], s=40, color=SERIES[0], zorder=2, label="P50 (typical year)",
               edgecolors="white", linewidths=1.5)
    ax.scatter(x, summary["p90"], s=40, color=SERIES[1], zorder=2, label="P90 (1 year in 10 is worse)",
               edgecolors="white", linewidths=1.5)
    ax.axhline(work_days, color=INK2, linewidth=1, linestyle="--")
    ax.annotate(f"No weather delay: {work_days:.0f} days", (x[-1], work_days), xytext=(0, 4),
                textcoords="offset points", ha="right", va="bottom", fontsize=8, color=INK2)
    ax.set_xticks(x, summary.index)
    ax.set_ylim(0, None)
    ax.set_ylabel("Campaign duration (days)", color=INK2, fontsize=9)
    ax.set_xlabel("Campaign start (1st of month)", color=INK2, fontsize=9)
    ax.set_title("Lay campaign duration by start month", loc="left", color=INK, fontsize=11)
    ax.legend(frameon=False, fontsize=8, labelcolor=INK, loc="lower center",
              bbox_to_anchor=(0.5, -0.3), ncol=2)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(Path(__file__).parent / "data"))
    ap.add_argument("--out", default=str(Path(__file__).parent / "results"))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    idx, data = load_data(args.data)
    win = Windows(data)
    base = base_settings()

    # 1-2. Workability and windows
    work, lay_lim = workability(idx, data, base)
    work.to_csv(out / "workability_by_month.csv", float_format="%.3f")
    ws = window_stats(idx, win, base)
    ws.to_csv(out / "window_probability_by_month.csv", index=False, float_format="%.3f")
    plot_windows(ws, out / "fig_window_probability.png")

    # 3. Campaign
    runs, summary, work_days, steps = campaign_table(idx, win, base)
    runs.to_csv(out / "campaign_runs.csv", index=False, float_format="%.2f")
    summary.to_csv(out / "campaign_by_start_month.csv", float_format="%.1f")
    plot_campaign(summary, work_days, out / "fig_campaign_duration.png")
    pd.DataFrame(steps).to_csv(out / "campaign_steps.csv", index=False, float_format="%.2f")

    # 4. Sensitivity
    sens = {}
    for label, s in sensitivity_cases().items():
        _, summ, wd, _ = campaign_table(idx, win, s)
        sens[label] = {"no-weather days": wd, **{f"P90 {m}": summ.loc[m, "p90"] for m in summ.index},
                       "best start (P90)": summ["p90"].idxmin(), "worst start (P90)": summ["p90"].idxmax()}
    sens_df = pd.DataFrame(sens).T
    sens_df.to_csv(out / "sensitivity_p90.csv", float_format="%.1f")

    # Summary
    best, worst = summary["p90"].idxmin(), summary["p90"].idxmax()
    lines = [
        "# Results summary",
        "",
        f"Hindcast: ERA5 {C.START_YEAR}-{C.END_YEAR}, hourly, 3 points along the route.",
        f"Campaign: {len(steps)} steps, {work_days:.1f} days of work with no weather delay.",
        f"Lay leg operational limit: Hs <= {lay_lim:.2f} m (design x alpha).",
        "",
        "## Campaign duration by start month (days)",
        "",
        summary.round(1).to_markdown(),
        "",
        f"Best start month (lowest P90): **{best}**, P50 {summary.loc[best, 'p50']:.0f} d, "
        f"P90 {summary.loc[best, 'p90']:.0f} d.",
        f"Worst start month (highest P90): **{worst}**, P50 {summary.loc[worst, 'p50']:.0f} d, "
        f"P90 {summary.loc[worst, 'p90']:.0f} d.",
        "",
        "## Does the best start month survive the sensitivity tests?",
        "",
        sens_df[["no-weather days", "best start (P90)", "worst start (P90)"]].to_markdown(),
        "",
    ]
    (out / "summary.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
