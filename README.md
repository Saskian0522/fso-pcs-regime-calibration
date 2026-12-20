# Data and code for the FSO-PCS residual-quantile calibration study

**Manuscript:** *Frame-Level SNR Prediction and Regime-Conditioned Residual-Quantile Back-off for Probabilistic Constellation Shaping in Free-Space Optical Links*  
**Authors:** Ke Zhang, Xiaofang Zhang, Qianwu Zhang (corresponding author: zhangqianwu@shu.edu.cn)  
**Journal:** Optics Communications (manuscript submitted for consideration, 2026)

This is the public data and code archive supporting the manuscript. It contains the numerical simulation outputs, trained-model inputs and predictions, final summary tables, final figure artwork, and the MATLAB/Python analysis code used to obtain the reported results. The study is a numerical simulation study of free-space optical (FSO) links; it does not contain human-subject or experimental data.

Repository: <https://github.com/Saskian0522/fso-pcs-regime-calibration>

## Key results represented in the archive

At the operating coverage level `q_cal = 0.90`, the per-regime residual-quantile back-off gives a whole-frame failure rate of **16.0%** and a goodput of **3.015 bit per complex symbol**, compared with **26.1%** for GRU point prediction. The label-free global-quantile and sigma-normalized comparison baselines give **19.4%** and **20.6%** failure, respectively; they are comparison references, not part of the proposed method. The per-regime method assumes that the turbulence-regime label is known; online regime identification is future work.

In the ideal-CCDM PAS-DVB-S2 decoding comparison, the pooled gain of PCS over MCS is **17.3%** over 540 test frames, with identical overall success rates of **61.1%**. The mean of the 20 realization-level relative gains is **+3.7%** (95% CI [-8.6%, +16.0%]); the pooled number should not be read as a typical realization gain. These results and their scope statements are documented in the manuscript.

## Repository layout

| Path | Contents |
|---|---|
| `figures_final/` | Authoritative final artwork for Figs. 1-9 (PDF vector files; PNG previews where supplied). Recovered from the final submission package. |
| `final_tables/` | Tables 1-5 transcribed from the final manuscript as UTF-8 CSV for convenient inspection. |
| `交付代码/09_口径统一/` | Final analysis/re-calculation code and the result directories `结果_20dB/`, `结果_valselect/`, `结果_sym/`, `结果_sym_control/`, `结果_PAS/`, `结果_20dB_fixedv_qcal/`, `结果_V4_30dB/`. The final decoding results are in `结果_sym/`. |
| `交付代码/07_数据与结果/` | 100 phase-screen/channel realizations (4 turbulence regimes x 25), the GRU dataset and saved predictions (`02_数据集与训练/`), and process/statistics tables. |
| `交付代码/01_信道与数据集/` ... `交付代码/06_成图/`, `08_审稿复算/` | MATLAB pipeline for phase screens, dataset construction, predictor training/ablation, entropy-table construction, closed-loop back-off, decoding checks and figure generation. |
| `交付代码/定稿改版/` | Final Python plotting scripts (`make_figs_unified.py`, `make_figs_sym.py`, `make_fig3_ab.py`). |
| `修改V3/data/`, `修改V3/tables/`, `修改V3/tables_V4/` | Upstream per-frame predictor state, entropy-table inputs, and the final predictor/table snapshots used by the final plotting scripts. |
| `docs/DATA_GUIDE.md` | Detailed pointer to the authoritative files for each final figure/table and important provenance caveats. |
| `交付代码/fix_root_path.m`, `交付代码/set_root.m` | Helpers for replacing the original local Windows root path in the MATLAB sources after cloning. |

## Reproducing figure/table checks (Python, recommended first)

The included data are sufficient to inspect the final results without rerunning any channel simulation.

```bash
python -m pip install -r requirements.txt
python 交付代码/定稿改版/make_fig3_ab.py
python 交付代码/定稿改版/make_figs_unified.py
python 交付代码/定稿改版/make_figs_sym.py
```

- `make_fig3_ab.py` regenerates the final two-panel Fig. 3 from `修改V3/tables/ablation_18.csv`.
- `make_figs_unified.py` regenerates the final-styled Figs. 2-6 and 9 from the archived calibration/prediction data.
- `make_figs_sym.py` regenerates the final Fig. 7 from `交付代码/09_口径统一/结果_sym/`.
- **Use `figures_final/` as the authoritative artwork.** Final Fig. 1 and Fig. 8 received later artwork/layout revisions after the last automated generation; the scripts do not overwrite those final files. The final Fig. 8 plotted quantities are in `结果_sym/` and `结果_sym_control/`, and the final artwork is in `figures_final/Fig8.*`.
- The plotting scripts derive the repository root relative to their own location, so they run from a clone without editing a drive letter.

For MATLAB, use R2025b with Deep Learning Toolbox; the DVB-S2 decoding checks additionally use the Communications Toolbox (`dvbs2ldpc`, `ldpcDecode`). The MATLAB sources contain the original local root path from the workstation used for the study. To relocate them, from MATLAB run

```matlab
addpath(fullfile(pwd,'交付代码'));
fix_root_path(pwd, true);   % writes a .bak_root backup before replacing paths
```

The `.m` files are a research-code archive rather than a single packaged application; some scripts are exploratory variants retained for provenance. The final evidence is the set of result tables/figure files identified in `docs/DATA_GUIDE.md`.

## Data notes and scope

- The channel is a phase-screen numerical model with weak/moderate/strong/very-strong regimes. Regime labels are assumed known for the per-regime calibration; the global-quantile and sigma-normalized margins are label-free comparison baselines.
- The main evaluation at `q_cal = 0.90` uses the per-regime empirical validation-residual quantiles. The final decoding selection uses `q_PCS = 0.90` and `q_MCS = 0.82`; these are validation-selected decoding operating points, not the same quantity as `q_cal`.
- The decoding chain uses ideal constant-composition distribution matching (CCDM). The pooled +17.3% is a system-level result; the 20-realization mean is +3.7%.
- `交付代码/09_口径统一/` and `07_数据与结果/` contain intermediate CSVs from earlier revisions (names such as `oldq`, `d06`, `backup`, `V3_*`). Do not use those as final numbers. The final summary values are in `final_tables/`, and the final figure files are in `figures_final/`.
- All quantities are numerical/simulation results. No code in this repository contains the confidential submission-system credentials or reviewer materials.

## Citation and contact

If you use these data or code, please cite the associated manuscript (bibliographic details will be updated after publication) and this repository. Correspondence: Qianwu Zhang, Shanghai University, zhangqianwu@shu.edu.cn.

No reuse license has been assigned in this snapshot; please contact the corresponding author for reuse permissions.
