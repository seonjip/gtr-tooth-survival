"""Figures: flow chart of study selection (Fig 1) and Kaplan-Meier curves (Fig 2 and Fig 3).

Usage: python python/04_figures.py
Run after R/03_survival_analysis.R. Reads output/cohort_flow.csv, output/cohort_summary.csv,
output/km_curves.csv, output/logrank.csv and data/flow_chart_counts.csv; writes output/Fig1.tif,
output/Fig2.tif and output/Fig3.tif (600 dpi, LZW compression).
"""
import io
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch
from PIL import Image

OUT = Path("output")
SCREENING = Path("data") / "flow_chart_counts.csv"
COLORS = ["#6baed6", "#2171b5", "#08306b"]
STYLES = [(0, (1, 1.4)), (0, (5, 2)), "solid"]
WIDTHS = [1.6, 1.6, 2.1]

plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
    "font.size": 9, "axes.labelsize": 9, "axes.titlesize": 9, "legend.fontsize": 8,
    "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.frameon": False,
    "axes.linewidth": 0.6, "lines.linewidth": 1.5, "patch.linewidth": 0.6,
    "xtick.direction": "out", "ytick.direction": "out", "xtick.major.size": 3, "ytick.major.size": 3,
    "xtick.major.width": 0.6, "ytick.major.width": 0.6,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": False, "figure.dpi": 200,
})


def save(fig, name):
    """Write an RGB TIFF without an alpha channel at 600 dpi with LZW compression."""
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=600, bbox_inches="tight")
    plt.close(fig)
    buffer.seek(0)
    Image.open(buffer).convert("RGB").save(OUT / name, compression="tiff_lzw", dpi=(600, 600))
    print("written", OUT / name)


# ---------------------------------------------------------------- Fig 1: flow chart
LINE = 9 * 1.38 / 72  # line height in inches for 9 pt text
PAD = 0.11            # inner margin of a box in inches


def text_width(fig, text, size, weight, style):
    t = fig.text(0, 0, text, fontsize=size, fontweight=weight, fontstyle=style)
    width = t.get_window_extent(renderer=fig.canvas.get_renderer()).width / fig.dpi
    t.remove()
    return width


def wrap(fig, text, size, max_width, weight, style):
    lines, current = [], ""
    for word in text.split():
        trial = (current + " " + word).strip()
        if text_width(fig, trial, size, weight, style) <= max_width or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    return lines + [current]


def layout(fig, x0, x1, items):
    """Wrap the items of a box. items: (text, size, weight, style, gap above in inches)."""
    lines = []
    for text, size, weight, style, gap in items:
        for k, part in enumerate(wrap(fig, text, size, (x1 - x0) - 2 * PAD, weight, style)):
            lines.append((part, size, weight, style, gap if k == 0 else 0))
    height = 2 * PAD + sum(LINE * size / 9 + gap for _, size, _, _, gap in lines)
    return lines, height


def box(ax, x0, x1, top, items, align="center"):
    """Draw a box whose upper edge is at `top`; return the position of its lower edge."""
    lines, height = layout(ax.figure, x0, x1, items)
    ax.add_patch(FancyBboxPatch((x0, top - height), x1 - x0, height, boxstyle="round,pad=0,rounding_size=0.06",
                                fc="white", ec="black", lw=1.0))
    y = top - PAD
    for text, size, weight, style, gap in lines:
        y -= gap
        ax.text((x0 + x1) / 2 if align == "center" else x0 + PAD, y, text, fontsize=size, fontweight=weight,
                fontstyle=style, ha=align, va="top")
        y -= LINE * size / 9
    return top - height


def flow_chart() -> None:
    value = lambda path: pd.read_csv(path).set_index("measure")["value"]
    flow, summary, screening = value(OUT / "cohort_flow.csv"), value(OUT / "cohort_summary.csv"), value(SCREENING)
    excluded = [int(screening[k]) for k in ("excluded_incomplete_records", "excluded_extraction_before_12_months",
                                            "excluded_followup_below_12_months")]
    identified = int(flow["eligible_patients"]) + sum(excluded)
    bold, plain = (9, "bold", "normal"), (9, "normal", "normal")

    width, height = 7.0, 5.3
    fig = plt.figure(figsize=(width, height))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set(xlim=(0, width), ylim=(0, height))
    ax.axis("off")
    main0, main1, side0, side1 = 0.12, 4.32, 4.62, 6.88
    middle, gap = (main0 + main1) / 2, 0.95

    bottom1 = box(ax, main0, main1, height - 0.1, [
        ("Patients identified from departmental records of periodontal regenerative surgery by a single operator", *bold, 0),
        ("Seoul National University Dental Hospital", *plain, 0.02),
        ("January 2010 – December 2019", *plain, 0),
        (f"(n = {identified} patients)", *bold, 0.02),
        ("Eligibility: age ≥ 20 years; non-mobile teeth with an intrabony defect; complete records; ≥ 12 months of "
         "follow-up and periodontal maintenance. Screening was conducted at the patient level.", 8, "normal", "italic", 0.07),
    ])
    top2 = bottom1 - gap
    bottom2 = box(ax, main0, main1, top2, [
        ("Teeth from patients meeting eligibility criteria", *bold, 0),
        (f"{int(flow['eligible_teeth'])} teeth in {int(flow['eligible_patients'])} patients", *bold, 0)])
    top3 = bottom2 - gap
    box(ax, main0, main1, top3, [
        ("Teeth included in survival analysis", *bold, 0),
        (f"{int(summary['teeth'])} teeth in {int(summary['patients'])} patients", *bold, 0),
        (f"(mean {summary['teeth_per_patient_mean']:.2f} teeth per patient, range "
         f"{int(summary['teeth_per_patient_min'])}–{int(summary['teeth_per_patient_max'])})", *plain, 0.02),
        ("Survival assessed as of August 2025", *plain, 0)])

    arrow = dict(arrowstyle="-|>", lw=1.0, color="black", mutation_scale=10, shrinkA=0, shrinkB=0)
    side_boxes = [
        ((bottom1 + top2) / 2, [
            (f"Excluded (n = {sum(excluded)} patients)", *bold, 0),
            (f"I. Incomplete records (n = {excluded[0]})", *plain, 0.02),
            (f"II. At least one treated tooth extracted before 12 months (n = {excluded[1]})", *plain, 0),
            (f"III. Follow-up < 12 months (n = {excluded[2]})", *plain, 0)]),
        ((bottom2 + top3) / 2, [
            (f"Excluded (n = {int(flow['teeth_without_membrane'])} teeth)", *bold, 0),
            ("No barrier membrane placed; bone grafting only, not GTR", *plain, 0.02)]),
    ]
    for center, items in side_boxes:  # each side box is centered on its arrow
        box(ax, side0, side1, center + layout(fig, side0, side1, items)[1] / 2, items, align="left")
        ax.annotate("", xy=(side0, center), xytext=(middle, center), arrowprops=arrow)
    for start, end in [(bottom1, top2), (bottom2, top3)]:
        ax.annotate("", xy=(middle, end), xytext=(middle, start), arrowprops=arrow)
    save(fig, "Fig1.tif")


# ---------------------------------------------------------------- Fig 2 and Fig 3: Kaplan-Meier curves
def panel(ax, curves, logrank, grouping, levels, title):
    for i, (level, label) in enumerate(levels):
        c = curves[(curves["grouping"] == grouping) & (curves["group"] == level)].sort_values("time")
        ax.step(np.r_[0, c["time"]], np.r_[1, c["survival"]], where="post", color=COLORS[i], ls=STYLES[i],
                lw=WIDTHS[i], label=f"{label} (n = {int(c['n_risk'].iloc[0])})")
    ax.set(xlim=(-4, 184), ylim=(0, 1.04), xticks=range(0, 181, 30), yticks=np.linspace(0, 1, 6),
           xlabel="Time since surgery (months)")
    ax.legend(loc="lower left", title=title, alignment="left", handlelength=2.6,
              borderaxespad=0.3).get_title().set_fontweight("bold")
    p = logrank.set_index("grouping").loc[grouping, "p"]
    ax.text(0.98, 0.03, "Log-rank P < 0.001" if p < 0.001 else f"Log-rank P = {p:.3f}",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=8)


def survival_curves() -> None:
    curves, logrank = pd.read_csv(OUT / "km_curves.csv"), pd.read_csv(OUT / "logrank.csv")

    fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 3.3), sharey=True)
    panel(a, curves, logrank, "probing_depth",
          [("4-6 mm", "4–6 mm"), ("7-9 mm", "7–9 mm"), (">=10 mm", "≥10 mm")], "Initial probing depth")
    panel(b, curves, logrank, "tooth_position", [(x, x) for x in ("Anterior", "Premolar", "Molar")], "Tooth position")
    a.set_ylabel("Cumulative tooth survival")
    b.tick_params(labelleft=False)
    for ax, letter, x in [(a, "A", -0.16), (b, "B", -0.06)]:
        ax.text(x, 1.02, letter, transform=ax.transAxes, fontsize=10, fontweight="bold", va="bottom", ha="left")
    fig.subplots_adjust(wspace=0.12)
    save(fig, "Fig2.tif")

    fig, ax = plt.subplots(figsize=(4.2, 3.5))
    panel(ax, curves, logrank, "furcation",
          [(x, x) for x in ("Non-molar", "Molar without FI", "Molar with FI")], "Tooth type and furcation")
    ax.set_ylabel("Cumulative tooth survival")
    save(fig, "Fig3.tif")


if __name__ == "__main__":
    flow_chart()
    survival_curves()
