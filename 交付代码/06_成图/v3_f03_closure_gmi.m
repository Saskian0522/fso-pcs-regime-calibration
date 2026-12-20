function v3_f03_closure_gmi()
% V3_F03_CLOSURE_GMI  【核心补丁 2】用实测可达熵表重跑闭环，并与原香农口径对照
%
%  决策规则（读法B：与本文式(13) net=H*r 一致的"编码调制净速率"口径）
%     h_pick = min(m, h_ach(gamma)/r)        % 目标熵
%     成功   <=> r*h_pick <= h_ach(t)  且  t >= snrHard
%     净吞吐 = h_pick * r
%  失败四分解：
%     hardOut  : t < snrHard                       （物理失锁，各方法相同）
%     pcsFloor : h_ach(t) < r*hMin                 （真实信道连最低熵都撑不起，各方法相同）
%     unavail  : 可维持但 h_ach(gamma) < r*hMin    （预测过低、主动不发，可恢复）
%     viol     : 可维持、决定发，但 r*h_pick > h_ach(t)（预测冒进，整帧报废）
%
%  同时给出：
%   (a) 原香农口径（eta=0.92）的同一套结果，用于"结论对表替换是否稳健"的对照；
%   (b) 退避系数 k 的实测扫描；
%   (c) 滞后一帧的代价（Persistence = 用 t-1 决策）。
%
%  产出：tables/V3_F03_closure_meas.csv / _proxy.csv / _ksweep.csv / _lag.csv / _overall.csv
%        figs/V3_F08..V3_F12, data/v3_f03_closure.mat

C = v3_config();
fprintf('\n===== V3_F03 闭环重跑（实测熵表 vs 香农近似）=====\n');
G = load(fullfile(C.dataDir,'v3_f02_gmi.mat'));
F = load(C.fFam);  S = load(C.fDS);  D = S.D;
mu = D.normMu; sd = D.normSd;

%% ---------------- 逐帧输入 ----------------
iGRU = find(cellfun(@(s) strcmpi(s,'GRU'), F.names)); if isempty(iGRU), iGRU = 1; end
pAll    = F.Pall(:,:,iGRU);                 % (1080,5) dB
muPred  = mean(pAll,2);
sigPred = std(pAll,0,2);
trueDb  = F.trueDb(:);
lid     = F.testLid(:);
persDb  = D.test.X(:,D.W)*sd + mu;          % 上一帧 SNR（Persistence）

% 一致性检查（step8b 与 step10 必须是同一测试集同一顺序）
e1 = D.test.y*sd + mu;
if max(abs(e1-trueDb)) > 1e-6
  error('测试集顺序不一致：D.test 与 step10_preds 的 trueDb 对不上，请检查。');
end
n = numel(trueDb);
fprintf('测试帧 %d（4 档 x 270），Persistence/GRU 输入校验通过\n', n);

%% ---------------- 两个熵表 ----------------
hach_meas  = @(s) min(max(interp1(G.Sf,G.hf, min(max(s,G.Sf(1)),G.Sf(end)),'linear','extrap'),0), C.m);
hach_proxy = @(s) min(C.eta0*log2(1+10.^(s/10)), C.m);

r = C.rFEC; m = C.m; hMin = C.hMin0; margin = C.margin; hard = C.snrHard;
methods = {'Fixed','Persistence','GRU','GRU-BO','Genie'};
nM = numel(methods);

%% ---------------- 主计算 ----------------
for which = 1:2
  if which == 1
    hach = hach_meas;  tag = 'meas';  etaUsed = G.etaM;  floorSnr = G.snrMin_v3;
  else
    hach = hach_proxy; tag = 'proxy'; etaUsed = C.eta0; floorSnr = G.snrMin_v2;
  end
  gamma = zeros(n,nM);
  gamma(:,1) = C.fixedSnr;
  gamma(:,2) = persDb - margin;
  gamma(:,3) = muPred - margin;
  gamma(:,4) = muPred - margin - C.kDefault*sigPred;
  gamma(:,5) = trueDb;

  net = zeros(n,nM); hardOut = net; floorOut = net; unav = net; viol = net; hPick = net;
  for im = 1:nM
    [net(:,im),hardOut(:,im),floorOut(:,im),unav(:,im),viol(:,im),hPick(:,im)] = ...
      run_closure(gamma(:,im), trueDb, hach, r, m, hMin, hard);
  end
  [tp,ho,po,uv,vl,tf] = agg(net,hardOut,floorOut,unav,viol,lid,4);

  % 落盘（分档）
  rows = {};
  levKey = C.levelKeys;
  for L = 1:4
    for im = 1:nM
      rows(end+1,:) = {levKey{L}, methods{im}, tp(L,im), ho(L,im), po(L,im), vl(L,im), uv(L,im), tf(L,im)}; %#ok<AGROW>
    end
  end
  T = cell2table(rows,'VariableNames',{'level','method','netThroughput','hardOutagePct', ...
    'pcsFloorPct','violPct','unavailPct','totalFailPct'});
  writetable(T, fullfile(C.outTab, sprintf('V3_F03_closure_%s.csv',tag)));
  if which == 1
    Tm = T; tpM = tp; hoM=ho; poM=po; uvM=uv; vlM=vl; tfM=tf; hPickM = hPick; netM = net;
    overallM = mean(net,1);  floorSnrM = floorSnr; etaM = etaUsed;
  else
    Tp = T; tpP = tp; hoP=ho; poP=po; uvP=uv; vlP=vl; tfP=tf; hPickP = hPick; netP = net;
    overallP = mean(net,1);  floorSnrP = floorSnr; etaP = etaUsed;
  end
  fprintf('\n--- [%s] 总体净吞吐（1080 帧平均）---\n', tag);
  for im = 1:nM
    fprintf('  %-12s %.4f bit/sym\n', methods{im}, mean(net(:,im)));
  end
end

%% ---------------- 汇总表 ----------------
Tot = table(methods', overallP', overallM', (overallM'-overallP')./max(overallP',1e-9)*100, ...
  'VariableNames',{'method','net_rate_proxy','net_rate_meas','change_pct'});
disp(Tot);
writetable(Tot, fullfile(C.outTab,'V3_F03_overall.csv'));

% 关键结论数字
iS = strcmp(methods,'strong'); %#ok<NASGU>
strongRow = 3;  % 分档顺序 weak/moderate/strong/very_strong
fprintf('\n【结论复核】strong 档净吞吐：\n');
for im = 1:nM
  fprintf('  %-12s  proxy %.4f -> measured %.4f   (viol: %.1f%% -> %.1f%%)\n', ...
    methods{im}, tpP(strongRow,im), tpM(strongRow,im), vlP(strongRow,im), vlM(strongRow,im));
end
fprintf('\n【结论复核】全档整帧报废率（GRU -> GRU-BO）：strong  %.1f%% -> %.1f%%\n', ...
  vlM(strongRow,3), vlM(strongRow,4));

%% ---------------- k 扫描（实测表） ----------------
kList = 0:0.5:6; nK = numel(kList);
tpK = zeros(4,nK); vlK = zeros(4,nK);
for ik = 1:nK
  g = muPred - margin - kList(ik)*sigPred;
  [nt,ho_,po_,uv_,vl_,hp_] = run_closure(g, trueDb, hach_meas, r, m, hMin, hard); %#ok<ASGLU>
  [a1,~,~,~,a2,~] = agg(nt,ho_,po_,uv_,vl_,lid,4);
  tpK(:,ik) = a1; vlK(:,ik) = a2;
end
Tk = table(repmat(C.levelKeys',nK,1), reshape(repmat(kList,4,1),[],1), tpK(:), vlK(:), ...
  'VariableNames',{'level','k','netThroughput','violPct'});
writetable(Tk, fullfile(C.outTab,'V3_F03_ksweep.csv'));

%% ---------------- 滞后一帧代价 ----------------
lag = table(C.levelKeys', tpM(:,3), tpM(:,2), tpM(:,1), tpM(:,5), ...
  'VariableNames',{'level','GRU_onestep','Persistence_lag1','Fixed','Genie'});
lag.gainGRU_vs_lag1_pct = 100*(lag.GRU_onestep-lag.Persistence_lag1)./max(lag.Persistence_lag1,1e-9);
disp(lag);
writetable(lag, fullfile(C.outTab,'V3_F03_lag.csv'));

save(fullfile(C.dataDir,'v3_f03_closure.mat'),'tpM','hoM','poM','uvM','vlM','tfM', ...
  'tpP','hoP','poP','uvP','vlP','tfP','methods','kList','tpK','vlK','overallM','overallP', ...
  'floorSnrM','floorSnrP','etaM','etaP','lag');


%% ---------------- 常数裕量 delta 扫描：等越限率下的效率前沿 ----------------
dList = 0:0.25:7; nD = numel(dList);
tpD = zeros(4,nD); vlD = zeros(4,nD);
for id = 1:nD
  g = muPred - margin - dList(id);              % 只减常数裕量，不含 sigma 项
  [nt,ho_,po_,uv_,vl_,hp_] = run_closure(g, trueDb, hach_meas, r, m, hMin, hard); %#ok<ASGLU>
  [a1,~,~,~,a2,~] = agg(nt,ho_,po_,uv_,vl_,lid,4);
  tpD(:,id) = a1; vlD(:,id) = a2;
end
writetable(table(repmat(C.levelKeys',nD,1), reshape(repmat(dList,4,1),[],1), ...
  tpD(:), vlD(:), 'VariableNames',{'level','delta_dB','netThroughput','violPct'}), ...
  fullfile(C.outTab,'V3_F03_deltasweep.csv'));

% 等越限比较：以 k=3 各档越限率为目标，在常数裕量族里找最接近的 delta
ik3 = find(abs(kList-C.kDefault) < 1e-9, 1);
cmp = zeros(4,5);
for L = 1:4
  tgt = vlK(L,ik3);
  [~,jd] = min(abs(vlD(L,:) - tgt));
  cmp(L,:) = [tpK(L,ik3), vlK(L,ik3), dList(jd), tpD(L,jd), vlD(L,jd)];
end
Tcmp = table(C.levelKeys', cmp(:,1), cmp(:,2), cmp(:,3), cmp(:,4), cmp(:,5), ...
  'VariableNames',{'level','sigmaBO_net','sigmaBO_violPct','deltaMatched_dB','constMargin_net','constMargin_violPct'});
Tcmp.gainSigma_vs_const_pct = 100*(Tcmp.sigmaBO_net-Tcmp.constMargin_net)./max(Tcmp.constMargin_net,1e-9);
disp(Tcmp);
writetable(Tcmp, fullfile(C.outTab,'V3_F03_matched_violation.csv'));


%% ---------------- 公平前沿：(m0,k) 二维族 vs 常数裕量族 ----------------
% 原稿图12 把 sigma 族写成 gamma=mu-0.5-k*sigma，offset 被钉死在 0.5 dB，
% 与可自由取 delta 的常数裕量族不可比（这是"sigma 优势只有3.9%"的直接原因）。
% 这里让两族都可自由取偏移：sigma 族 = (m0,k)，常数族 = delta。
m0List = 0:0.5:2;  kL2 = 0:0.5:6;
VI = zeros(4,numel(m0List),numel(kL2));  NT = VI;
for i0 = 1:numel(m0List)
  for ik = 1:numel(kL2)
    g = muPred - m0List(i0) - kL2(ik)*sigPred;
    [nt,ho_,po_,uv_,vl_,hp_] = run_closure(g, trueDb, hach_meas, r, m, hMin, hard); %#ok<ASGLU>
    [a1,~,~,~,a2,~] = agg(nt,ho_,po_,uv_,vl_,lid,4);
    VI(:,i0,ik) = a2;  NT(:,i0,ik) = a1;
  end
end
vgrid = 0:0.5:45; nV = numel(vgrid);
envS = nan(4,nV); envD = nan(4,nV);
for L = 1:4
  vi = reshape(VI(L,:,:),[],1); nt = reshape(NT(L,:,:),[],1);
  for iv = 1:nV
    s = vi <= vgrid(iv);
    if any(s), envS(L,iv) = max(nt(s)); end
    s2 = vlD(L,:) <= vgrid(iv);
    if any(s2), envD(L,iv) = max(tpD(L,s2)); end
  end
end
% 等越限率处的相对增益
rowsC = {};
for L = 1:4
  for iv = 1:nV
    if ~isnan(envS(L,iv)) && ~isnan(envD(L,iv)) && envD(L,iv) > 0.02
      rowsC(end+1,:) = {C.levelKeys{L}, vgrid(iv), envS(L,iv), envD(L,iv), ...
        100*(envS(L,iv)-envD(L,iv))/envD(L,iv)}; %#ok<AGROW>
    end
  end
end
Tenv = cell2table(rowsC,'VariableNames',{'level','violPct','sigmaFamily_net','constFamily_net','gain_pct'});
writetable(Tenv, fullfile(C.outTab,'V3_F03_frontier_envelope.csv'));
fprintf('\n【公平前沿】(m0,k) 二维 sigma 族 vs 常数裕量族，等越限率下净吞吐相对增益：\n');
for L = 1:4
  s = strcmp(Tenv.level, C.levelKeys{L}) & Tenv.violPct <= 15;
  if any(s)
    fprintf('  %-12s 越限<=15%% 区间内 平均 %+.2f%%，最大 %+.2f%%，最小 %+.2f%%\n', ...
      C.levelKeys{L}, mean(Tenv.gain_pct(s)), max(Tenv.gain_pct(s)), min(Tenv.gain_pct(s)));
  end
end
save(fullfile(C.dataDir,'v3_f03_frontier.mat'),'m0List','kL2','VI','NT','vgrid','envS','envD');

%% ================= 图（英文） =================
% ---- F08: 分档净吞吐（实测表）----
f = figure('Color','w','Position',[80 80 900 460]); ax = axes(f); hold(ax,'on');
b = bar(ax, tpM, 0.86, 'grouped');
cols = [C.P.grey; C.P.sky; C.P.orange; C.P.red; C.P.blue];
for im = 1:nM, b(im).FaceColor = cols(im,:); b(im).EdgeColor = 'none'; end
set(ax,'XTick',1:4,'XTickLabel',C.levelKeys);
xlabel(ax,'Turbulence regime'); ylabel(ax,'Net throughput (bit/complex symbol)');
legend(ax, methods,'Location','northeast','Box','off','FontSize',9);
title(ax,'Closed-loop net throughput with the measured entropy table');
v3_style_axes(ax,C); v3_save(f,C,'V3_F08_ClosureMeas'); close(f);

% ---- F09: 帧去向分解（strong 档，实测表）----
f = figure('Color','w','Position',[80 80 900 460]); ax = axes(f); hold(ax,'on');
fate = [100-hoM(3,:)'-poM(3,:)'-uvM(3,:)'-vlM(3,:)', hoM(3,:)', poM(3,:)', uvM(3,:)', vlM(3,:)'];
bb = bar(ax, fate, 0.82, 'stacked');
cc = {C.P.green, C.P.purple, P_pale(C.P.khaki), C.P.sky, C.P.red};
for i = 1:5, bb(i).FaceColor = cc{i}; bb(i).EdgeColor = 'none'; end
set(ax,'XTick',1:nM,'XTickLabel',methods);
ylabel(ax,'Frame share (%)'); ylim(ax,[0 100]);
legend(ax,{'Success','Hard outage','PCS floor','Withheld (recoverable)','Frame waste (viol.)'}, ...
  'Location','northeastoutside','Box','off','FontSize',8);
title(ax,'Frame fate in the strong regime (measured table)');
v3_style_axes(ax,C); v3_save(f,C,'V3_F09_FrameFate'); close(f);

% ---- F10: k 扫描（实测表）----
f = figure('Color','w','Position',[80 80 1150 440]);
ax1 = subplot(1,2,1); hold(ax1,'on');
for L = 1:4, plot(ax1,kList,tpK(L,:),'-o','Color',C.levelCols(L,:),'LineWidth',C.lw, ...
    'MarkerFaceColor',C.levelCols(L,:),'MarkerSize',4); end
xline(ax1,C.kDefault,'--','Color',[.4 .4 .4]);
xlabel(ax1,'Back-off coefficient k'); ylabel(ax1,'Net throughput (bit/sym)');
title(ax1,'(a) Throughput vs k (measured table)');
legend(ax1,C.levelKeys,'Location','northeast','Box','off','FontSize',8);
v3_style_axes(ax1,C);
ax2 = subplot(1,2,2); hold(ax2,'on');
for L = 1:4, plot(ax2,kList,vlK(L,:),'-s','Color',C.levelCols(L,:),'LineWidth',C.lw, ...
    'MarkerFaceColor',C.levelCols(L,:),'MarkerSize',4); end
xline(ax2,C.kDefault,'--','Color',[.4 .4 .4]);
xlabel(ax2,'Back-off coefficient k'); ylabel(ax2,'Frame-waste rate (%)');
title(ax2,'(b) Frame waste vs k');
v3_style_axes(ax2,C); v3_save(f,C,'V3_F10_ksweep'); close(f);

% ---- F11: 代理 vs 实测（总体）----
f = figure('Color','w','Position',[80 80 880 440]); ax = axes(f); hold(ax,'on');
Y = [overallP(:) overallM(:)];
b2 = bar(ax, Y, 0.85, 'grouped');
b2(1).FaceColor = C.P.grey; b2(2).FaceColor = C.P.red;
set(ax,'XTick',1:nM,'XTickLabel',methods);
ylabel(ax,'Net throughput (bit/sym, all 1080 frames)');
legend(ax,{sprintf('Shannon proxy \\eta=%.2f (v2)',etaP),sprintf('Measured GMI table \\eta=%.2f (v3)',etaM)}, ...
  'Location','northeast','Box','off','FontSize',9);
title(ax,'Robustness check: replacing the entropy table');
v3_style_axes(ax,C); v3_save(f,C,'V3_F11_ProxyVsMeas'); close(f);

% ---- F12: 滞后代价 ----
f = figure('Color','w','Position',[80 80 800 440]); ax = axes(f); hold(ax,'on');
X = [lag.Persistence_lag1 lag.GRU_onestep lag.Genie]';
bb2 = bar(ax, X', 0.85, 'grouped');
bb2(1).FaceColor = C.P.sky; bb2(2).FaceColor = C.P.red; bb2(3).FaceColor = C.P.blue;
set(ax,'XTick',1:4,'XTickLabel',C.levelKeys);
ylabel(ax,'Net throughput (bit/sym)');
legend(ax,{'Decide on last frame (1-frame lag)','One-step GRU prediction','Genie (true SNR)'}, ...
  'Location','northeast','Box','off','FontSize',9);
title(ax,'Cost of a one-frame decision delay');
v3_style_axes(ax,C); v3_save(f,C,'V3_F12_LagCost'); close(f);

% ---- F13: 效率前沿（越限率-吞吐平面，σ 退避 vs 常数裕量）----
f = figure('Color','w','Position',[60 60 1180 760]);
for L = 1:4
  ax = subplot(2,2,L); hold(ax,'on');
  plot(ax, vlD(L,:), tpD(L,:), '-o', 'Color', C.P.grey, 'LineWidth',1.4, ...
    'MarkerSize',4, 'MarkerFaceColor',C.P.grey);
  plot(ax, vlK(L,:), tpK(L,:), '-s', 'Color', C.levelCols(L,:), 'LineWidth',1.9, ...
    'MarkerSize',5, 'MarkerFaceColor',C.levelCols(L,:));
  plot(ax, cmp(L,2), cmp(L,1), 'p', 'MarkerSize',12, 'MarkerFaceColor',C.P.blue, ...
    'MarkerEdgeColor','none');
  plot(ax, cmp(L,5), cmp(L,4), 'h', 'MarkerSize',11, 'MarkerFaceColor',C.P.orange, ...
    'MarkerEdgeColor','none');
  xlabel(ax,'Frame-waste rate (%)'); ylabel(ax,'Net throughput (bit/sym)');
  title(ax, sprintf('(%c) %s', 'a'+L-1, C.levelKeys{L}));
  if L == 1
    legend(ax,{'Constant margin \delta','\sigma back-off k','Matched: \sigma back-off','Matched: const margin'}, ...
      'Location','northeast','Box','off','FontSize',8);
  end
  v3_style_axes(ax,C);
end
sgtitle('Efficiency frontier at matched frame-waste rates (measured GMI table)');
v3_save(f,C,'V3_F13_Frontier'); close(f);

fprintf('\n===== V3_F03 完成 =====\n');
end

%% ================= 子函数 =================
function [net,hardOut,floorOut,unav,viol,hPick] = run_closure(gamma, t, hach, r, m, hMin, hard)
net = zeros(size(t)); hardOut = net; floorOut = net; unav = net; viol = net;
hPick = min(m, hach(gamma));
for i = 1:numel(t)
  if t(i) < hard
    hardOut(i) = 1; continue;
  end
  if hach(t(i)) < hMin
    floorOut(i) = 1; continue;
  end
  if hach(gamma(i)) < hMin
    unav(i) = 1; continue;
  end
  hp = hPick(i);
  if hp > hach(t(i))
    viol(i) = 1;
  else
    net(i) = hp*r;
  end
end
end

function [tp,ho,po,uv,vl,tf] = agg(net,hard,fl,un,vi,lid,nL)
tp = zeros(nL,size(net,2)); ho=tp; po=tp; uv=tp; vl=tp; tf=tp;
for L = 1:nL
  s = lid == L;
  tp(L,:) = mean(net(s,:),1);
  ho(L,:) = 100*mean(hard(s,:),1);
  po(L,:) = 100*mean(fl(s,:),1);
  uv(L,:) = 100*mean(un(s,:),1);
  vl(L,:) = 100*mean(vi(s,:),1);
  tf(L,:) = ho(L,:)+po(L,:)+uv(L,:)+vl(L,:);
end
end

function c = P_pale(c)
c = 0.75*c + 0.25;
end




