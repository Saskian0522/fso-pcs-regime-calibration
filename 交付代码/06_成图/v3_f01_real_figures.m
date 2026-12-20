function v3_f01_real_figures()
% V3_F01_REAL_FIGURES  【替换假图】用真实结果重画原 j08/j11 里由 randn 生成的图
%
%  被替换的假图（原 03_期刊统一绘图代码/j08_extra_figures.m、j11_review2.m）：
%    Fig26(b) "Bayesian optimization trajectory"  ← 手写数列，且 BO=back-off，概念冲突
%    Fig27    pred-vs-true 散点                    ← normrnd 生成
%    Fig28    分档误差箱线                          ← randn 生成
%    Fig29    NGMI 直方图                           ← randn 生成（本脚本不做，见 v3_f03）
%    Fig34    sigma 校准                            ← randn 生成
%  本脚本全部来自 results/ 里的真实 .mat，无任何随机造数（除必要的着色/抖动无）。
%
%  产出：figs/png|pdf/V3_F01..V3_F06，tables/V3_F01_*.csv

C = v3_config();
fprintf('\n===== V3_F01 真实图重画 =====\n');

%% ---------------- 读真实数据 ----------------
S  = load(C.fDS);   D  = S.D;
mu = D.normMu;  sd = D.normSd;
G4 = load(C.fGRU);
predE = G4.predDb(:);           % 5 种子集成均值预测 (dB)
trueE = G4.trueDb(:);
lid   = G4.lid(:);
n     = numel(trueE);
fprintf('test frames = %d, 集成 RMSE = %.4f dB\n', n, sqrt(mean((predE-trueE).^2)));

F = load(C.fFam);
Pall = F.Pall;                  % (1080,4,5) 归一化
names = F.names;
iGRU = find(cellfun(@(s) strcmpi(s,'GRU'), names));
if isempty(iGRU), [~,iGRU] = min(abs(F.params-657)); end
fprintf('GRU 是第 %d 个网络 (%s), params = %d\n', iGRU, names{iGRU}, F.params(iGRU));
% Pall 可能是"已还原的 dB"或"归一化值"，自动判别（否则会把 17.8 dB 当成 17.8 sigma）
pAll = Pall(:,:,iGRU);
if sqrt(mean((mean(pAll,2)-trueE).^2)) > 20
  pAll = pAll*sd + mu;          % 归一化 -> dB
  fprintf('   (Pall 判定为归一化值，已用 normMu/normSd 还原)\n');
else
  fprintf('   (Pall 判定为已还原 dB 值)\n');
end
sigE = std(pAll,0,2);           % 每帧跨种子离散度 (dB)
muE  = mean(pAll,2);
errE = muE - trueE;

%% ---------------- F01a: pred vs true 散点 ----------------
f = figure('Color','w','Position',[80 80 760 640]); ax = axes(f); hold(ax,'on');
for L = 1:4
  s = lid==L;
  scatter(ax, trueE(s), predE(s), 9, C.levelCols(L,:), 'filled', ...
    'MarkerFaceAlpha',0.42,'MarkerEdgeAlpha',0.15);
end
lim = [-13 6];
plot(ax, lim, lim, '--', 'Color', [.35 .35 .35], 'LineWidth',1.1);
r2 = 1 - sum((predE-trueE).^2)/sum((trueE-mean(trueE)).^2);
text(ax, lim(1)+0.6, lim(2)-0.9, sprintf('RMSE = %.2f dB\nMAE = %.2f dB\nR^2 = %.2f', ...
  sqrt(mean((predE-trueE).^2)), mean(abs(predE-trueE)), r2), 'FontSize',10);
xlabel(ax,'真实等效 SNR (dB)'); ylabel(ax,'GRU 一步预测 SNR (dB)');
xlim(ax,lim); ylim(ax,lim); axis(ax,'square');
legend(ax, C.levels, 'Location','southeast','Box','off','FontSize',9);
title(ax,'GRU 集成预测 vs 真实 SNR（测试集 1080 帧，真实数据）');
v3_style_axes(ax,C); v3_save(f,C,'V3_F01_PredScatter'); close(f);

%% ---------------- F01b: 分档误差箱线（真实） ----------------
f = figure('Color','w','Position',[80 80 700 440]); ax = axes(f); hold(ax,'on');
data = errE; grp = lid;
boxplot(ax, data, grp, 'Colors', C.levelCols, 'Symbol','o', 'Widths',0.55);
yline(ax, 0, '-', 'Color',[.4 .4 .4]);
set(ax,'XTickLabel',C.levels);
ylabel(ax,'预测误差 (pred - true, dB)');
title(ax,'GRU 一步预测误差分布（按湍流档，真实数据）');
v3_style_axes(ax,C); v3_save(f,C,'V3_F02_ErrorBox'); close(f);

% 真实分档统计
levRMSE = zeros(4,3);
for L = 1:4
  s = lid==L;
  levRMSE(L,:) = [sqrt(mean(errE(s).^2)), mean(abs(errE(s))), mean(sigE(s))];
end
T1 = table(C.levels', levRMSE(:,1), levRMSE(:,2), levRMSE(:,3), ...
  'VariableNames',{'level','RMSE_dB_ensemble','MAE_dB','sigma_mean_dB'});
writetable(T1, fullfile(C.outTab,'V3_F01_bylevel.csv'));
disp(T1);

%% ---------------- F01c: sigma 校准（真实）----------------
[rP,pP]  = corr(sigE, abs(errE), 'Type','Pearson');
[rS,pS]  = corr(sigE, abs(errE), 'Type','Spearman');

f = figure('Color','w','Position',[80 80 1120 430]);
ax1 = subplot(1,2,1); hold(ax1,'on');
for L = 1:4
  s = lid==L;
  scatter(ax1, sigE(s), abs(errE(s)), 9, C.levelCols(L,:), 'filled','MarkerFaceAlpha',0.40);
end
% 分箱均值（真实趋势）
edges = quantile(sigE, 0:0.1:1); edges = unique(edges);
bc = 0.5*(edges(1:end-1)+edges(2:end)); bm = zeros(size(bc));
for i = 1:numel(bc)
  s = sigE>=edges(i) & sigE<edges(i+1);
  if any(s), bm(i) = mean(abs(errE(s))); end
end
plot(ax1, bc, bm, '-o','Color',C.P.ink,'LineWidth',2,'MarkerFaceColor','w','MarkerSize',6);
xlabel(ax1,'多种子离散度 \sigma_t (dB)'); ylabel(ax1,'|一步预测误差| (dB)');
title(ax1,sprintf('(a) \\sigma 与误差相关：Pearson %.2f / Spearman %.2f',rP,rS));
legend(ax1, [C.levels, {'分箱均值'}], 'Location','northwest','Box','off','FontSize',8);
v3_style_axes(ax1,C);

ax2 = subplot(1,2,2); hold(ax2,'on');
ks = 1:0.25:5; cov = zeros(size(ks));
for i = 1:numel(ks), cov(i) = mean(abs(errE) <= ks(i)*sigE); end
plot(ax2, ks, 100*cov, '-','Color',C.P.green,'LineWidth',2);
plot(ax2, ks, 100*(1-2*normcdf(-ks)), '--','Color',[.45 .45 .45],'LineWidth',1.2);
xline(ax2,3,'-.','Color',C.P.red,'LineWidth',1.2);
xlabel(ax2,'k'); ylabel(ax2,'覆盖率 P(|e| \leq k\sigma) (%)');
title(ax2,'(b) \sigma 的覆盖率曲线（校准性检验）');
legend(ax2,{'实测覆盖率','高斯理想值','正文 k=3'},'Location','southeast','Box','off','FontSize',8);
ylim(ax2,[40 102]);
v3_style_axes(ax2,C);
v3_save(f,C,'V3_F03_SigmaCalib'); close(f);

fprintf('sigma 校准: Pearson=%.2f (p=%.1e), Spearman=%.2f; k=3 实测覆盖率=%.1f%%\n', ...
  rP, pP, rS, 100*mean(abs(errE) <= 3*sigE));

%% ---------------- F01d: k 敏感性（真实，替换假 BO 轨迹）----------------
Tk = readtable(C.fCSV8d);
levK = unique(Tk.level,'stable');
levK = cellstr(string(levK(:)));        % 统一成 4x1 cellstr，避免 table 行列不一致
fprintf('k 扫描档位：%s\n', strjoin(levK',', '));
f = figure('Color','w','Position',[80 80 1140 430]);
ax1 = subplot(1,2,1); hold(ax1,'on');
for i = 1:numel(levK)
  s = strcmp(Tk.level, levK{i});
  plot(ax1, Tk.k(s), Tk.netThroughput(s), '-o', 'Color', C.levelCols(i,:), ...
    'LineWidth',C.lw,'MarkerFaceColor',C.levelCols(i,:),'MarkerSize',4);
end
xline(ax1, C.kDefault, '--', 'Color',[.4 .4 .4],'LineWidth',1.1);
xlabel(ax1,'退避系数 k（\gamma=\mu-m-k\sigma）'); ylabel(ax1,'净吞吐 (bit/复符号)');
title(ax1,'(a) 净吞吐 vs k（真实扫描，非贝叶斯优化）');
legend(ax1, levK, 'Location','northeast','Box','off','FontSize',9);
v3_style_axes(ax1,C);

ax2 = subplot(1,2,2); hold(ax2,'on');
for i = 1:numel(levK)
  s = strcmp(Tk.level, levK{i});
  plot(ax2, Tk.k(s), Tk.ngmiViolPct(s), '-s', 'Color', C.levelCols(i,:), ...
    'LineWidth',C.lw,'MarkerFaceColor',C.levelCols(i,:),'MarkerSize',4);
end
xline(ax2, C.kDefault, '--', 'Color',[.4 .4 .4],'LineWidth',1.1);
xlabel(ax2,'退避系数 k'); ylabel(ax2,'整帧报废率 (%)');
title(ax2,'(b) 整帧报废率 vs k');
v3_style_axes(ax2,C);
v3_save(f,C,'V3_F04_kSensitivity'); close(f);

% 每档最优 k（真实）
nL = numel(levK);
kOpt = zeros(nL,1); tpOpt = zeros(nL,1); vOpt = zeros(nL,1);
fprintf('\n每档吞吐最优 k：\n');
for i = 1:nL
  s = strcmp(Tk.level, levK{i});
  kk = Tk.k(s);                     % 列向量
  vv = Tk.ngmiViolPct(s);           % 列向量
  [tb,ix] = max(Tk.netThroughput(s));
  kOpt(i) = kk(ix); tpOpt(i) = tb; vOpt(i) = vv(ix);
  fprintf('  %-12s k*=%.1f  throughput=%.4f  viol=%.2f%%\n', levK{i}, kOpt(i), tpOpt(i), vOpt(i));
end
T2 = table(levK, kOpt, tpOpt, vOpt, 'VariableNames',{'level','k_opt','throughput_opt','viol_pct_at_kopt'});
writetable(T2, fullfile(C.outTab,'V3_F01_k_optimum.csv'));

%% ---------------- F01e: 基线 RMSE（真实）----------------
Ta = readtable(fullfile(C.fBase11,'step11_arkf.csv'));
T5 = readtable(fullfile(C.fBase5,'step5_baseline_overall.csv'));
meth = [Ta.Method; T5.Method(strcmp(T5.Method,'GRU'))];
rmse = [Ta.RMSE_dB; T5.RMSE_dB(strcmp(T5.Method,'GRU'))];
[rmse, order] = sort(rmse,'descend'); meth = meth(order);
f = figure('Color','w','Position',[80 80 760 420]); ax = axes(f); hold(ax,'on');
b = barh(ax, rmse, 0.62, 'FaceColor','flat');
cols = {C.P.grey, C.P.khaki, C.P.orange, C.P.purple, C.P.red};
for i = 1:numel(rmse), b.CData(i,:) = cols{min(i,numel(cols))}; end
set(ax,'YTick',1:numel(meth),'YTickLabel',meth);
xlabel(ax,'测试集总体 RMSE (dB)'); xlim(ax,[0 3.2]);
for i = 1:numel(rmse)
  text(ax, rmse(i)+0.05, i, sprintf('%.2f',rmse(i)), 'FontSize',9);
end
title(ax,'预测精度基线对比（真实数据，同一测试集）');
v3_style_axes(ax,C); v3_save(f,C,'V3_F05_BaselineRMSE'); close(f);

%% ---------------- 汇总落盘 ----------------
T3 = table(meth, rmse, 'VariableNames',{'method','RMSE_dB'});
writetable(T3, fullfile(C.outTab,'V3_F01_baseline_rmse.csv'));
T4 = table(sigE, abs(errE), lid, errE, 'VariableNames',{'sigma_dB','abs_err_dB','level','err_dB'});
writetable(T4, fullfile(C.outTab,'V3_F01_sigma_frames.csv'));
save(fullfile(C.dataDir,'v3_f01_state.mat'),'sigE','muE','errE','predE','trueE','lid','rP','rS');
fprintf('===== V3_F01 完成：5 张真实图 + 3 张表 =====\n');
end
