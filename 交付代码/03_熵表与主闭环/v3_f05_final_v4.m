function v3_f05_final_v4()
% V3_F05_FINAL  【最终数字】用与主结果同源的 sigma 重跑闭环 + 波形图
%
%  依赖：data/v3_sigma_step4.mat（v3_f04 产出的 step4 同源逐种子预测）
%        data/v3_f02_gmi.mat      （实测可达熵表）
%  产出：tables/V3_F05_*.csv，figs/V3_F08/F09/F10/F12/F13/F15..F17
%
%  与上一版的差别：sigma 从 step10 的 5 个 net 换成 step4 的 5 个 net（与表 2、step8b 同源），
%  中位 sigma 由 0.543 dB 降到 0.274 dB，退避强度随之更合理。

C = v3_config();
fprintf('\n===== V3_F05 最终闭环（同源 sigma）=====\n');
Sg4 = load(fullfile(C.dataDir,'v3_sigma_step4.mat'));
G   = load(fullfile(C.dataDir,'v3_f02_gmi.mat'));
D   = load(C.fDS); D = D.D;

hach = @(s) min(max(interp1(G.Sf,G.hf, min(max(s,G.Sf(1)),G.Sf(end)),'linear','extrap'),0), C.m);
r = C.rFEC; m = C.m; hMin = C.hMin0; hard = C.snrHard; margin = C.margin;

% ===== 口径 V4：建可达净速率表（R = H - (1-r)log2M，H in [2,log2M]）=====
TV4 = v4_pas_table(C.rFEC);

% ===== 产出隔离：图与 .mat 都写到 V4 目录，旧文件不动 =====
C.outFig = fullfile(C.root,'修改V3','figs_V4');
if ~exist(fullfile(C.outFig,'png'),'dir'), mkdir(fullfile(C.outFig,'png')); end
if ~exist(fullfile(C.outFig,'pdf'),'dir'), mkdir(fullfile(C.outFig,'pdf')); end
fprintf('[V4] 图输出 -> %s\n', C.outFig);

muTe = Sg4.muTe; sigTe = Sg4.sigTe; trueTe = Sg4.trueTe; lidTe = Sg4.lidTe;
persTe = Sg4.persTe; impTe = Sg4.impTe;

% ===== 标称 SNR 尺度：整条曲线平移（15 -> 30 dB），z-score 不变、网络复用 =====
sh = 0; if isfield(C,'snrShiftDB'), sh = C.snrShiftDB; end
if sh ~= 0
  trueTe = trueTe + sh;  muTe = muTe + sh;  persTe = persTe + sh;   % sigma 不变
  fprintf('[V4] 标称 SNR %+g dB（预测与真实同步平移；熵表按绝对 dB 查表）\n', sh);
end
n = numel(trueTe);
fprintf('测试帧 %d，集成 RMSE %.4f dB，sigma 中位 %.3f dB\n', ...
  n, sqrt(mean((muTe-trueTe).^2)), median(sigTe));

methods = {'Fixed','Persistence','GRU','GRU-BO','Genie'};
nM = numel(methods);
gamma = zeros(n,nM);
gamma(:,1) = C.fixedSnr + sh;   % 固定速率按同一链路预算平移（15dB标称下 8dB -> 30dB下 23dB）
gamma(:,2) = persTe - margin;
gamma(:,3) = muTe - margin;
gamma(:,4) = muTe - margin - C.kDefault*sigTe;
gamma(:,5) = trueTe;

net = zeros(n,nM); ho = net; po = net; uv = net; vl = net; hp = net;
for im = 1:nM
  [net(:,im),ho(:,im),po(:,im),uv(:,im),vl(:,im),hp(:,im)] = v4_closure(gamma(:,im), trueTe, TV4, hard);
end
[tp,TP_ho,TP_po,TP_uv,TP_vl,TP_tf] = agg(net,ho,po,uv,vl,lidTe,4);

fprintf('\n--- 分档净吞吐（bit/复符号）---\n');
disp(array2table(tp,'RowNames',C.levelKeys,'VariableNames',methods));
fprintf('--- 总体 ---\n');
for im = 1:nM, fprintf('  %-12s %.4f  (失败 %.1f%%, 报废 %.2f%%)\n', methods{im}, ...
    mean(net(:,im)), mean(ho(:,im)+po(:,im)+uv(:,im)+vl(:,im))*100, mean(vl(:,im))*100); end

rows = {};
for L = 1:4
  for im = 1:nM
    rows(end+1,:) = {C.levelKeys{L}, methods{im}, tp(L,im), TP_ho(L,im), TP_po(L,im), ...
      TP_vl(L,im), TP_uv(L,im), TP_tf(L,im)}; %#ok<AGROW>
  end
end
T = cell2table(rows,'VariableNames',{'level','method','netThroughput','hardPct', ...
  'pcsFloorPct','wastePct','withheldPct','totalFailPct'});
writetable(T, fullfile(C.outTabV4,'V3_F05_closure_final.csv'));
Tall = T;
Tall.overall = false(size(Tall,1),1);
Tot = table(methods', arrayfun(@(im) mean(net(:,im)), 1:nM)', ...
  arrayfun(@(im) 100*mean(ho(:,im)+po(:,im)+uv(:,im)+vl(:,im)), 1:nM)', ...
  arrayfun(@(im) 100*mean(vl(:,im)), 1:nM)', ...
  'VariableNames',{'method','netOverAll','failPct','wastePct'});
disp(Tot);
writetable(Tot, fullfile(C.outTabV4,'V3_F05_overall.csv'));

%% ---------- k 扫描 ----------
kL = 0:0.5:6; tpK = zeros(4,numel(kL)); vlK = tpK;
for ik = 1:numel(kL)
  g = muTe - margin - kL(ik)*sigTe;
  [nt,ho_,po_,uv_,vl_,hp_] = v4_closure(g, trueTe, TV4, hard); %#ok<ASGLU>
  [a1,~,~,~,a2,~] = agg(nt,ho_,po_,uv_,vl_,lidTe,4);
  tpK(:,ik) = a1; vlK(:,ik) = a2;
end
writetable(table(repmat(C.levelKeys',numel(kL),1), reshape(repmat(kL,4,1),[],1), tpK(:), vlK(:), ...
  'VariableNames',{'level','k','netThroughput','wastePct'}), fullfile(C.outTabV4,'V3_F05_ksweep.csv'));
fprintf('\n--- k 扫描最优 ---\n');
for L = 1:4
  [b,ib] = max(tpK(L,:));
  i3 = find(abs(kL-C.kDefault)<1e-9);
  fprintf('  %-12s k*=%.1f net=%.4f (waste %.2f%%) | k=3: net=%.4f waste=%.2f%%\n', ...
    C.levelKeys{L}, kL(ib), b, vlK(L,ib), tpK(L,i3), vlK(L,i3));
end

%% ---------- 滞后代价 ----------
lag = table(C.levelKeys', tp(:,3), tp(:,2), tp(:,1), tp(:,5), ...
  'VariableNames',{'level','GRU_onestep','Persistence_lag1','Fixed','Genie'});
lag.gain_pct = 100*(lag.GRU_onestep-lag.Persistence_lag1)./max(lag.Persistence_lag1,1e-9);
disp(lag);
writetable(lag, fullfile(C.outTabV4,'V3_F05_lag.csv'));

%% ---------- 常数裕量 delta 扫描 + 等失败率前沿 ----------
dL = 0:0.25:7; tpD = zeros(4,numel(dL)); vlD = tpD; flD = tpD;
for id = 1:numel(dL)
  g = muTe - dL(id);
  [nt,ho_,po_,uv_,vl_,hp_] = v4_closure(g, trueTe, TV4, hard); %#ok<ASGLU>
  [a1,~,~,~,a2,~] = agg(nt,ho_,po_,uv_,vl_,lidTe,4);
  tpD(:,id) = a1; vlD(:,id) = a2;
  for L = 1:4
    s = lidTe==L; flD(L,id) = 100*mean(ho_(s)+po_(s)+uv_(s)+vl_(s));
  end
end
flK = zeros(4,numel(kL));
for ik = 1:numel(kL)
  g = muTe - margin - kL(ik)*sigTe;
  [nt,ho_,po_,uv_,vl_,hp_] = v4_closure(g, trueTe, TV4, hard); %#ok<ASGLU>
  for L = 1:4
    s = lidTe==L; flK(L,ik) = 100*mean(ho_(s)+po_(s)+uv_(s)+vl_(s));
  end
end
cmp = zeros(4,6);
for L = 1:4
  i3 = find(abs(kL-C.kDefault)<1e-9);
  [~,jd] = min(abs(flD(L,:) - flK(L,3-2)));  % 占位
  [~,jd] = min(abs(flD(L,:) - flK(L,i3)));
  cmp(L,:) = [tpK(L,i3), flK(L,i3), dL(jd), tpD(L,jd), flD(L,jd), 100*(tpK(L,i3)-tpD(L,jd))./max(tpD(L,jd),1e-9)];
end
Tcmp = table(C.levelKeys', cmp(:,1), cmp(:,2), cmp(:,3), cmp(:,4), cmp(:,5), cmp(:,6), ...
  'VariableNames',{'level','sigmaBO_net','sigmaBO_failPct','deltaMatched_dB','const_net','const_failPct','gain_pct'});
disp(Tcmp);
writetable(Tcmp, fullfile(C.outTabV4,'V3_F05_matched_fail.csv'));

save(fullfile(C.dataDir,'v3_f05_final_v4.mat'),'tp','TP_ho','TP_po','TP_uv','TP_vl','TP_tf', ...
  'methods','net','kL','tpK','vlK','dL','tpD','vlD','flD','flK','cmp','Tot','lag');

%% ================= 图 =================
% F08 分档净吞吐
f = figure('Color','w','Position',[80 80 900 460]); ax = axes(f); hold(ax,'on');
bb = bar(ax, tp, 0.86, 'grouped');
cols = [C.P.grey; C.P.sky; C.P.orange; C.P.red; C.P.blue];
for im=1:nM, bb(im).FaceColor=cols(im,:); bb(im).EdgeColor='none'; end
set(ax,'XTick',1:4,'XTickLabel',C.levelKeys);
xlabel(ax,'Turbulence regime'); ylabel(ax,'Net throughput (bit/complex symbol)');
legend(ax,methods,'Location','northeast','Box','off','FontSize',9);
title(ax,'Closed-loop net throughput (measured entropy table, same-source \sigma)');
v3_style_axes(ax,C); v3_save(f,C,'V3_F08_ClosureMeas'); close(f);

% F09 strong 档帧去向
f = figure('Color','w','Position',[80 80 940 460]); ax = axes(f); hold(ax,'on');
fate = [100-TP_ho(3,:)'-TP_po(3,:)'-TP_uv(3,:)'-TP_vl(3,:), TP_ho(3,:)', TP_po(3,:)', TP_uv(3,:)', TP_vl(3,:)'];
bb = bar(ax, fate, 0.82, 'stacked');
cc = {C.P.green, C.P.purple, 0.75*C.P.khaki+0.25, C.P.sky, C.P.red};
for i=1:5, bb(i).FaceColor=cc{i}; bb(i).EdgeColor='none'; end
set(ax,'XTick',1:nM,'XTickLabel',methods);
ylabel(ax,'Frame share (%)'); ylim(ax,[0 100]);
legend(ax,{'Success','Hard outage','PCS floor','Withheld (recoverable)','Frame waste'}, ...
  'Location','northeastoutside','Box','off','FontSize',8);
title(ax,'Frame fate in the strong regime');
v3_style_axes(ax,C); v3_save(f,C,'V3_F09_FrameFate'); close(f);

% F10 k 扫描
f = figure('Color','w','Position',[80 80 1150 440]);
ax1=subplot(1,2,1); hold(ax1,'on');
for L=1:4, plot(ax1,kL,tpK(L,:),'-o','Color',C.levelCols(L,:),'LineWidth',C.lw,'MarkerFaceColor',C.levelCols(L,:),'MarkerSize',4); end
xline(ax1,C.kDefault,'--','Color',[.4 .4 .4]);
xlabel(ax1,'Back-off coefficient k'); ylabel(ax1,'Net throughput (bit/sym)');
title(ax1,'(a) Net throughput vs k'); legend(ax1,C.levelKeys,'Location','northeast','Box','off','FontSize',8);
v3_style_axes(ax1,C);
ax2=subplot(1,2,2); hold(ax2,'on');
for L=1:4, plot(ax2,kL,vlK(L,:),'-s','Color',C.levelCols(L,:),'LineWidth',C.lw,'MarkerFaceColor',C.levelCols(L,:),'MarkerSize',4); end
xline(ax2,C.kDefault,'--','Color',[.4 .4 .4]);
xlabel(ax2,'Back-off coefficient k'); ylabel(ax2,'Frame-waste rate (%)');
title(ax2,'(b) Frame waste vs k');
v3_style_axes(ax2,C); v3_save(f,C,'V3_F10_ksweep'); close(f);

% F12 滞后代价
f = figure('Color','w','Position',[80 80 800 440]); ax = axes(f); hold(ax,'on');
X = [lag.Persistence_lag1 lag.GRU_onestep lag.Genie]';
bb2 = bar(ax, X', 0.85, 'grouped');
bb2(1).FaceColor=C.P.sky; bb2(2).FaceColor=C.P.red; bb2(3).FaceColor=C.P.blue;
set(ax,'XTick',1:4,'XTickLabel',C.levelKeys);
ylabel(ax,'Net throughput (bit/sym)');
legend(ax,{'Decision on last frame (1-frame lag)','One-step GRU prediction','Genie'}, ...
  'Location','northeast','Box','off','FontSize',9);
title(ax,'Cost of a one-frame decision delay');
v3_style_axes(ax,C); v3_save(f,C,'V3_F12_LagCost'); close(f);

% F13 等失败率前沿
f = figure('Color','w','Position',[60 60 1160 760]);
for L=1:4
  ax=subplot(2,2,L); hold(ax,'on');
  plot(ax, flD(L,:), tpD(L,:), '-o','Color',C.P.grey,'LineWidth',1.4,'MarkerSize',4,'MarkerFaceColor',C.P.grey);
  plot(ax, flK(L,:), tpK(L,:), '-s','Color',C.levelCols(L,:),'LineWidth',1.9,'MarkerSize',5,'MarkerFaceColor',C.levelCols(L,:));
  plot(ax, cmp(L,5), cmp(L,4), 'h','MarkerSize',11,'MarkerFaceColor',C.P.orange,'MarkerEdgeColor','none');
  plot(ax, cmp(L,2), cmp(L,1), 'p','MarkerSize',12,'MarkerFaceColor',C.P.blue,'MarkerEdgeColor','none');
  xlabel(ax,'Total failure rate (%)'); ylabel(ax,'Net throughput (bit/sym)');
  title(ax,sprintf('(%c) %s','a'+L-1,C.levelKeys{L}));
  if L==1, legend(ax,{'Constant margin \delta','\sigma back-off k','Matched: \sigma','Matched: const'}, ...
      'Location','northeast','Box','off','FontSize',8); end
  v3_style_axes(ax,C);
end
sgtitle('Efficiency frontier at matched failure rates (same-source \sigma)');
v3_save(f,C,'V3_F13_Frontier'); close(f);

%% ================= 波形图（用户要求）=================
% 每档取一个"动态范围最大"的独立实现，画 54 帧连续波形：真实 / 预测 / 滞后一帧
f = figure('Color','w','Position',[60 60 1120 860]);
r0str = {'20','5','2','1'};
for L = 1:4
  ax = subplot(4,1,L); hold(ax,'on');
  ids = unique(impTe(lidTe==L));
  bestId = ids(1); bestStd = -inf;
  for ii = 1:numel(ids)
    s = (lidTe==L) & (impTe==ids(ii));
    if sum(s) < 10, continue; end
    sd_ = std(trueTe(s));
    if sd_ > bestStd, bestStd = sd_; bestId = ids(ii); end
  end
  s = (lidTe==L) & (impTe==bestId);
  idx = find(s);
  x = 1:numel(idx);
  plot(ax, x, trueTe(idx), '-k', 'LineWidth',1.8);
  plot(ax, x, persTe(idx), ':', 'Color', C.P.grey, 'LineWidth',1.4);
  plot(ax, x, muTe(idx), '-', 'Color', C.P.red, 'LineWidth',1.4);
  xlabel(ax,'Frame index within one realization');
  ylabel(ax,'SNR (dB)');
  title(ax, sprintf('%s (r_0 = %s mm)  realization #%d, RMSE = %.2f dB', ...
    strrep(C.levelKeys{L},'_',' '), r0str{L}, bestId, ...
    sqrt(mean((muTe(idx)-trueTe(idx)).^2))));
  if L==1
    legend(ax,{'True SNR','Last-frame (1-frame lag)','One-step GRU prediction'}, ...
      'Location','southwest','Box','off','FontSize',8);
  end
  v3_style_axes(ax,C);
end
sgtitle('One-step SNR prediction waveform (consecutive frames, independent realizations)');
v3_save(f,C,'V3_F15_Waveform'); close(f);

% 附：强湍流档把所有实现拼起来的长时间波形
f = figure('Color','w','Position',[80 80 1100 400]); ax = axes(f); hold(ax,'on');
idx = find(lidTe==3);
plot(ax, 1:numel(idx), trueTe(idx), '-k','LineWidth',1.2);
plot(ax, 1:numel(idx), muTe(idx), '-','Color',C.P.red,'LineWidth',1.0);
yline(ax, C.snrHard, '--', 'Color',C.P.blue, 'LineWidth',1.0);
xlabel(ax,'Frame index (all 5 test realizations concatenated)'); ylabel(ax,'SNR (dB)');
legend(ax,{'True SNR','GRU prediction','Hard-outage threshold (-10 dB)'},'Location','southeast','Box','off');
title(ax,'Strong turbulence: prediction over the whole test set');
v3_style_axes(ax,C); v3_save(f,C,'V3_F16_WaveformLong'); close(f);

% 附：分类图（帧去处与预测误差散点，替代被删的假直方图）
f = figure('Color','w','Position',[80 80 820 460]); ax = axes(f); hold(ax,'on');
gi = 4;  % GRU-BO
err = muTe - margin - C.kDefault*sigTe - trueTe;
cls = zeros(n,1); cls(vl(:,gi)==1) = 1; cls(uv(:,gi)==1) = 2; cls(po(:,gi)==1) = 3; cls(ho(:,gi)==1) = 4;
cc2 = {C.P.green,C.P.red,C.P.sky,0.75*C.P.khaki+0.25,C.P.purple};
names2 = {'Success','Frame waste','Withheld','PCS floor','Hard outage'};
for c = 0:4
  s = cls==c;
  if any(s), scatter(ax, trueTe(s), err(s), 12, cc2{c+1}, 'filled','MarkerFaceAlpha',0.5); end
end
xlabel(ax,'True SNR t (dB)'); ylabel(ax,'Decision margin \gamma - t (dB)');
legend(ax,names2,'Location','southwest','Box','off','FontSize',8);
title(ax,'GRU+3\sigma : where each frame ends up');
v3_style_axes(ax,C); v3_save(f,C,'V3_F17_FrameScatter'); close(f);

fprintf('\n===== V3_F05 完成 =====\n');
end

%% ============ 子函数 ============
function [net,hardOut,floorOut,unav,viol,hPick] = run_closure(gamma, t, hach, r, m, hMin, hard)
net = zeros(size(t)); hardOut = net; floorOut = net; unav = net; viol = net;
hPick = min(m, hach(gamma));
for i = 1:numel(t)
  if t(i) < hard, hardOut(i) = 1; continue; end
  if hach(t(i)) < hMin, floorOut(i) = 1; continue; end
  if hach(gamma(i)) < hMin, unav(i) = 1; continue; end
  hp = hPick(i);
  if hp > hach(t(i)), viol(i) = 1; else, net(i) = hp*r; end
end
end

function [tp,ho,po,uv,vl,tf] = agg(net,hard,fl,un,vi,lid,nL)
tp = zeros(nL,size(net,2)); ho=tp; po=tp; uv=tp; vl=tp; tf=tp;
for L = 1:nL
  s = lid==L;
  tp(L,:)=mean(net(s,:),1); ho(L,:)=100*mean(hard(s,:),1);
  po(L,:)=100*mean(fl(s,:),1); uv(L,:)=100*mean(un(s,:),1);
  vl(L,:)=100*mean(vi(s,:),1); tf(L,:)=ho(L,:)+po(L,:)+uv(L,:)+vl(L,:);
end
end


