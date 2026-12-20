# -*- coding: utf-8 -*-
"""新图 13：合并 (a) 等失败率成对柱 + (b) 判据偏差敏感性"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams["font.family"] = "Arial"
matplotlib.rcParams["axes.unicode_minus"] = False
matplotlib.rcParams["font.size"] = 8.4
import matplotlib.pyplot as plt

V3 = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\修改V3"
TAB = os.path.join(V3, "tables")
OUT = os.path.join(V3, "11月25日")

mf = pd.read_csv(os.path.join(TAB, "V3_F05_matched_fail.csv"), encoding="utf-8-sig")
dl = pd.read_csv(os.path.join(TAB, "Fig12_delta_sweep.csv"), encoding="utf-8-sig")

name_map = {"weak": "weak", "moderate": "mod.", "strong": "strong", "very_strong": "v.strong"}
lv = [name_map[x] for x in mf.level]
const_g, bo_g = mf.const_net.values, mf.sigmaBO_net.values
const_f, bo_f, gain = mf.const_failPct.values, mf.sigmaBO_failPct.values, mf.gain_pct.values

fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.0), gridspec_kw={"width_ratios": [1.15, 1]})

# ---------- (a) 等失败率成对柱 ----------
ax = axes[0]
x = np.arange(len(lv)); w = 0.34
ax.bar(x - w/2, const_g, w, color="#9AA9B4", edgecolor="#3A3A3A", lw=0.5,
       label="Best per-regime constant margin")
ax.bar(x + w/2, bo_g, w, color="#C0392B", edgecolor="#3A3A3A", lw=0.5,
       label="GRU + back-off (k = 3)")
for i in range(len(lv)):
    ax.text(i - w/2, const_g[i] + 0.05, "%.3f" % const_g[i], ha="center", fontsize=6.5)
    ax.text(i + w/2, bo_g[i] + 0.05, "%.3f" % bo_g[i], ha="center", fontsize=6.5)
    ax.text(i, max(const_g[i], bo_g[i]) + 0.30, "%+.1f%%" % gain[i], ha="center",
            fontsize=7.2, fontweight="bold",
            color="#C0392B" if gain[i] > 0 else "#444444")
ax.set_xticks(x)
ax.set_xticklabels(["%s\n(%.1f%% / %.1f%%)" % (lv[i], const_f[i], bo_f[i]) for i in range(len(lv))],
                   fontsize=6.8)
ax.set_ylabel("Goodput at matched failure rate (bit/sym)", fontsize=7.4)
ax.set_title("(a) Equal-failure-rate comparison", fontsize=8.5)
ax.set_ylim(0, max(bo_g.max(), const_g.max()) * 1.34)
ax.grid(axis="y", alpha=0.2, lw=0.5); ax.set_axisbelow(True)
for sp in ("top", "right"): ax.spines[sp].set_visible(False)
ax.legend(fontsize=6.3, frameon=False, loc="upper right")

# ---------- (b) 判据偏差敏感性 ----------
ax = axes[1]
ax.plot(dl.delta_dB, dl.goodput_backoff, "-", color="#C0392B", lw=1.8, label="GRU + back-off")
ax.plot(dl.delta_dB, dl.goodput_point, "-", color="#E8A33D", lw=1.6, label="GRU point")
ax2 = ax.twinx()
ax2.plot(dl.delta_dB, dl.gap, "--", color="#777777", lw=1.2, label="gap")
ax2.axhline(0, color="#AAAAAA", lw=0.8)
ax2.set_ylabel("Gap (bit/sym)", fontsize=7.4, color="#555555")
ax2.tick_params(axis="y", colors="#555555", labelsize=7.0)

# 锚定带与零交叉
ax.axvspan(-0.75, -0.35, color="#C0392B", alpha=0.08, lw=0)
ax.text(-0.55, 0.34, "LDPC anchor\n0.35–0.75 dB", fontsize=5.8, color="#777777", ha="center")
i0 = np.argmax(dl.gap.values < 0)
if i0 > 0:
    xz = np.interp(0, [dl.gap.values[i0-1], dl.gap.values[i0]],
                   [dl.delta_dB.values[i0-1], dl.delta_dB.values[i0]])
    ax2.plot([xz], [0], "o", ms=5.5, mfc="white", mec="#C0392B", mew=1.4, zorder=6)
    ax2.annotate("gap = 0\nat %.2f dB" % xz, (xz, 0), textcoords="offset points",
                 xytext=(10, 22), fontsize=6.0, color="#C0392B")
ax.set_xlabel("Criterion bias $\\delta$ (dB)", fontsize=7.6)
ax.set_ylabel("Goodput (bit/sym)", fontsize=7.6)
ax.set_title("(b) Sensitivity to criterion bias", fontsize=8.5)
ax.grid(alpha=0.2, lw=0.5); ax.set_axisbelow(True)
for sp in ("top",): ax.spines[sp].set_visible(False)
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, fontsize=6.2, frameon=False, loc="upper left", ncol=1)

fig.tight_layout(w_pad=1.0)
for ext in ("png", "pdf"):
    fig.savefig(os.path.join(OUT, "Fig13_merged_v2." + ext), dpi=400 if ext == "png" else None)
plt.close(fig)
print("saved Fig13_merged_v2")

