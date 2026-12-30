#!/usr/bin/env python3
"""Generate warm-editorial publication figure for the Big Three Rus' Chronicles Astronomical Audit."""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

def main():
    solar = pd.read_csv("results/solar_eclipses_audit.csv")
    lunar = pd.read_csv("results/lunar_eclipses_audit.csv")
    vis = solar[solar["visible_at_city"] == True].copy()
    dedup = vis.drop_duplicates(subset=["city", "true_julian_date"]).copy()

    # Load eVolv2k_v4 1060-1440 CE (NH + Tropical: lat >= -20)
    evolv_yrs, evolv_vssi = [], []
    with open("raw_sources/evolv2k_v4.tab") as f:
        lines = f.read().splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith("*/")) + 2
    for l in lines[start:]:
        c = l.split("\t")
        if len(c) < 11: continue
        try:
            yr, lat, vssi = int(float(c[0])), float(c[4]), float(c[7])
        except ValueError:
            continue
        if 1060 <= yr <= 1440 and lat >= -20.0:
            evolv_yrs.append(yr)
            evolv_vssi.append(vssi)

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "axes.facecolor": "#FAF6EE",
        "figure.facecolor": "#FAF6EE",
        "axes.edgecolor": "#4A453E",
        "axes.labelcolor": "#2B2620",
        "xtick.color": "#2B2620",
        "ytick.color": "#2B2620",
    })

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11.5, 8.4), gridspec_kw={"height_ratios": [1.05, 1.0]})
    fig.subplots_adjust(hspace=0.42, top=0.88, bottom=0.10, left=0.21, right=0.95)

    # Panel A: Chronicler qualitative severity tier vs exact JPL DE422 local magnitude
    tier_labels = {
        1: "Tier 1: Unqualified\n'sign in the sun'",
        2: "Tier 2: Crescent /\n'moon of 3–5 days'",
        3: "Tier 3: 'Totally perished' /\nstars visible",
    }
    colors = {1: "#7E8C99", 2: "#C87A2B", 3: "#A62B2B"}
    rng = np.random.default_rng(42)

    ax1.axvline(1.0, color="#A62B2B", ls="--", lw=1.2, alpha=0.65, label="Totality threshold (Mag = 1.00)")
    for t in [1, 2, 3]:
        sub = dedup[dedup["severity_tier"] == t]
        jitter = rng.uniform(-0.10, 0.10, size=len(sub))
        ax1.scatter(sub["vis_mag"], t + jitter, s=72, color=colors[t], edgecolors="#2B2620", lw=0.7, zorder=4)
        med = float(np.median(sub["vis_mag"]))
        ax1.plot([med, med], [t - 0.24, t + 0.24], color="#2B2620", lw=2.4, zorder=5)

    # Annotate key points
    ax1.annotate("1122 Mar 10 (Kiev)\nMag 0.352, Alt 8.1°", xy=(0.3519, 1.0), xytext=(0.40, 1.45),
                 fontsize=8.5, arrowprops=dict(arrowstyle="->", color="#4A453E", lw=0.9))
    ax1.annotate("1187 Sep 4 (Galich)\nMag 1.008 (TOTAL)", xy=(1.0076, 3.0), xytext=(0.74, 3.25),
                 fontsize=8.5, fontweight="bold", color="#A62B2B",
                 arrowprops=dict(arrowstyle="->", color="#A62B2B", lw=0.9))
    ax1.annotate("1124 & 1185 (Novgorod)\nMag 1.004, 1.019", xy=(1.0189, 2.95), xytext=(0.74, 2.65),
                 fontsize=8.5, color="#A62B2B",
                 arrowprops=dict(arrowstyle="->", color="#A62B2B", lw=0.9))

    ax1.set_yticks([1, 2, 3])
    ax1.set_yticklabels([tier_labels[1], tier_labels[2], tier_labels[3]], fontsize=9.5)
    ax1.set_xlim(0.28, 1.08)
    ax1.set_ylim(0.55, 3.55)
    ax1.set_xlabel("Exact JPL DE422 + HMNAO 2021 Local Solar Eclipse Magnitude at Chronicler's City", fontsize=10)
    ax1.set_title("A. Rus' Solar Eclipse Wording vs. Local Magnitude (37/38 Compatible; city p=0.0018, stratified p=0.135)",
                  fontsize=9.4, fontweight="bold", loc="left", pad=8)
    ax1.grid(axis="x", alpha=0.3, color="#B8B0A0")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Panel B: Lunar eclipses & sky-darkening records vs eVolv2k_v4 stratospheric sulfur injections
    ax2.bar(evolv_yrs, evolv_vssi, width=2.2, color="#8A7E6E", alpha=0.65, label="eVolv2k v4 volcanic sulfur injection (NH + Tropical, Tg S)")

    # Plot lunar eclipses as vertical markers
    for _, row in lunar.iterrows():
        yr = int(str(row["true_julian_ut_date"]).split("-")[0])
        is_dark_samalas = (row["id"] == "L08")
        is_ctrl_1360 = (row["id"] == "L09")
        c = "#A62B2B" if is_dark_samalas else ("#2A6F97" if is_ctrl_1360 else "#D4882A")
        ax2.axvline(yr, color=c, ls=":" if not (is_dark_samalas or is_ctrl_1360) else "-", lw=1.6 if (is_dark_samalas or is_ctrl_1360) else 1.0, alpha=0.85)

    # Plot sky-veil markers (1223, 1384, 1430) explicitly
    ax2.scatter([1223, 1384, 1430], [2.5, 2.5, 2.5], marker="^", s=70, color="#2B2620", zorder=6, label="Multi-day sky-darkening / wildfire-smoke records (1223, 1384, 1430)")

    # Annotate key volcanic & control matches
    ax2.annotate("1257 Samalas (59.4 Tg S)\n→ Novgorod 1258 Nov 12?\n(candidate; L=0 unconfirmed)",
                 xy=(1257, 59.42), xytext=(1268, 49.0), fontsize=8.3, fontweight="bold", color="#A62B2B",
                 arrowprops=dict(arrowstyle="->", color="#A62B2B", lw=1.1))
    ax2.annotate("1200 NH (3.3 Tg S)\n→ Laurentian 1200 Dec 22",
                 xy=(1200, 3.29), xytext=(1140, 26.0), fontsize=8.5, color="#2B2620",
                 arrowprops=dict(arrowstyle="->", color="#4A453E", lw=0.9))
    ax2.annotate("1360 Nov 23 (Novgorod)\n'dark blood' (кровию)\n0 eVolv2k (1346–1377)",
                 xy=(1360, 1.5), xytext=(1366, 38.0), fontsize=8.1, fontweight="bold", color="#2A6F97",
                 arrowprops=dict(arrowstyle="->", color="#2A6F97", lw=1.1))
    ax2.annotate("1223 & 1430: explicit\nforest/soil wildfire smoke",
                 xy=(1430, 3.5), xytext=(1380, 16.0), fontsize=7.8, color="#5A5247",
                 arrowprops=dict(arrowstyle="->", color="#5A5247", lw=0.8))

    ax2.set_xlim(1060, 1445)
    ax2.set_ylim(0, 82)
    ax2.set_xlabel("Julian Year (CE)", fontsize=10)
    ax2.set_ylabel("eVolv2k v4 VSSI (Tg S)", fontsize=10)
    ax2.set_title("B. Rus' Lunar Eclipses (10) & Sky Veils (3) vs. eVolv2k v4 Volcanic Forcing (1060–1440 CE)",
                  fontsize=11, fontweight="bold", loc="left", pad=8)
    ax2.grid(axis="y", alpha=0.3, color="#B8B0A0")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(loc="upper left", frameon=True, facecolor="#FAF6EE", edgecolor="none", framealpha=0.92, fontsize=8.5)

    fig.suptitle("Astronomical Audit of the Big Three Medieval East Slavic Chronicles (PSRL Vols. 1–3, 1064–1430 CE)",
                 fontsize=13, fontweight="bold", y=0.96, color="#1F1B16")
    fig.text(0.95, 0.015, "@rpinho_sci  |  JPL DE422 + HMNAO 2021 + eVolv2k v4", ha="right", fontsize=8, color="#7A7267")

    out = "figures/rus_chronicles_eclipse_audit.png"
    fig.savefig(out, dpi=220)
    plt.close(fig)
    print(f"Saved {out}")

if __name__ == "__main__":
    main()
