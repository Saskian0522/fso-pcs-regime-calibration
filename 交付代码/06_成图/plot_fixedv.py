# -*- coding: utf-8 -*-
"""固定风速 vs 现设定：逐档可预测性对照
   数据：fixedv_stats.csv（新仿真, v=0.5 m/s） 与 tables/Q1_stats.csv（现设定）
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams["font.family"] = "Arial"
matplotlib.rcParams["axes.unicode_minus"] = False
matplotlib.rcParams["font.size"] = 8.6
import matplotlib.pyplot as plt

OUT = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\修改V3\11月25日"
V3  = r"D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\修改V3"

fx = pd.read_csv(os.path.join(OUT, "fixedv_stats.csv"), encoding="utf-8-sig")
# 现设定统计量（单种子口径，与 fixed-v 单种子可比；由数据直接计算）
rmse_cur0 = [0.398, 3.024, 2.854, 1.445]
rho_cur0  = [0.424, 0.665, 0.755, 0.882]
tau_cur0  = [1.7, 2.9, 3.9, 4.1]

labs = ["weak\n$r_0$=20mm", "moderate\n5mm", "strong\n2mm", "very strong\n1mm"]
x = np.arange(4)

# 现设定：RMSE 用表 2 的 5 种子集成值；rho1 用 Q1 统计
rmse_cur = rmse_cur0
rho_cur  = np.array(rho_cur0)
tau_cur  = np.array(tau_cur0)
rmse_fx  = fx["RMSE_GRU"].values
rho_fx   = fx["rho1"].values
tau_fx   = fx["tau_c_frames"].values

C1, C2 = "#9AA9B4", "#C0392B"

fig, axes = plt.subplots(1, 3, figsize=(7.4, 2.9))

# (a) RMSE
ax = axes[0]
ax.plot(x, rmse_cur, "-o", color=C1, lw=1.8, ms=5, label="current setup\n$v=r_0/\\tau_c$ (0.50→0.059 m/s)")
ax.plot(x, rmse_fx,  "-s", color=C2, lw=2.1, ms=5.5, label="fixed wind\n$v=0.5$ m/s")
ax.set_xticks(x); ax.set_xticklabels(labs, fontsize=6.8)
ax.set_ylabel("One-step RMSE (dB)", fontsize=7.8)
ax.set_title("(a) Prediction error", fontsize=8.6)
ax.set_ylim(0, 4.6)
ax.grid(alpha=0.2, lw=0.5); ax.set_axisbelow(True)
for sp in ("top", "right"): ax.spines[sp].set_visible(False)
ax.legend(fontsize=5.8, frameon=False, loc="upper left")

# (b) rho1
ax = axes[1]
ax.plot(x, rho_cur, "-o", color=C1, lw=1.8, ms=5)
ax.plot(x, rho_fx,  "-s", color=C2, lw=2.1, ms=5.5)
ax.set_xticks(x); ax.set_xticklabels(labs, fontsize=6.8)
ax.set_ylabel("Lag-1 autocorrelation $\\rho_1$", fontsize=7.8)
ax.set_title("(b) Persistence", fontsize=8.6)
ax.set_ylim(0.15, 0.95)
ax.grid(alpha=0.2, lw=0.5); ax.set_axisbelow(True)
for sp in ("top", "right"): ax.spines[sp].set_visible(False)


# (c) tau_c
ax = axes[2]
ax.plot(x, tau_cur, "-o", color=C1, lw=1.8, ms=5)
ax.plot(x, tau_fx,  "-s", color=C2, lw=2.1, ms=5.5)
ax.set_xticks(x); ax.set_xticklabels(labs, fontsize=6.8)
ax.set_ylabel("Coherence time (frames)", fontsize=7.8)
ax.set_title("(c) Fading speed", fontsize=8.6)
ax.set_ylim(0, 4.6)
ax.grid(alpha=0.2, lw=0.5); ax.set_axisbelow(True)
for sp in ("top", "right"): ax.spines[sp].set_visible(False)

fig.tight_layout(w_pad=0.8)
for ext in ("png", "pdf", "svg"):
    fig.savefig(os.path.join(OUT, "FixedV_vs_current." + ext), dpi=400 if ext == "png" else None)
plt.close(fig)
print("saved FixedV_vs_current")


