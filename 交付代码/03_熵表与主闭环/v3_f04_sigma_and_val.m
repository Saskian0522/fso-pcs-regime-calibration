function v3_f04_sigma_and_val(NOTRAIN)
% V3_F04_SIGMA_AND_VAL  【修正决策点①】用与主结果同一批网络算 sigma + 用验证集标定 k
%
%  上一版(a)只用了 step10 的 5 个网络算 sigma（与 step8b 用的 step4 网络不同），
%  且 (b) k 直接取 3、(c) 常数裕量在测试集上扫。三者都会让"sigma 退避是否更优"的结论失真。
%  本脚本一次修正：
%     1) 用 step4_gru_pred.mat 里真正的 5 个 net，在 test 与 val 上重算逐种子预测 -> sigma 与主结果同源；
%     2) k 与常数裕量 delta **都只在验证集上标定**，再在测试集上一次性评估（无测试集泄漏）；
%     3) 两种标定准则都给出：最小失败率 与 "失败率<=15% 下吞吐最大"；
%     4) 顺带重训一个 L2-H8（同 seed）拿真实训练曲线 info.TrainingLoss。
%
%  用法： v3_f04_sigma_and_val        % 重训 + 全部计算
%         v3_f04_sigma_and_val(true)  % 只有 true 时跳过重训

if nargin < 1, NOTRAIN = false; end
C = v3_config();
rng(20261104);
fprintf('\n===== V3_F04 同源 sigma + 验证集标定 =====\n');

S = load(C.fDS); D = S.D;
mu = D.normMu; sd = D.normSd;
G4 = load(C.fGRU); nets = G4.nets; nSeed = numel(nets);
fprintf('step4 nets: %d 个\n', nSeed);

%% ---------- 1) 同源逐种子预测（test + val）----------
Pte = zeros(numel(D.test.y), nSeed);
Pva = zeros(numel(D.val.y),  nSeed);
for s = 1:nSeed
  Pte(:,s) = predict(nets{s}, D.test.Xcell)*sd + mu;
  Pva(:,s) = predict(nets{s}, D.val.Xcell)*sd + mu;
  fprintf('  net %d/%d done\n', s, nSeed);
end
trueTe = D.test.y*sd + mu;  lidTe = D.test.lid;  impTe = D.test.imp;
trueVa = D.val.y*sd + mu;   lidVa = D.val.lid;

muTe = mean(Pte,2); sigTe = std(Pte,0,2);
muVa = mean(Pva,2); sigVa = std(Pva,0,2);
persTe = D.test.X(:,D.W)*sd + mu;
persVa = D.val.X(:,D.W)*sd + mu;

% 与 step10 的 sigma 对比（说明上一版结论为何会变）
F10 = load(C.fFam);
iG = find(cellfun(@(s) strcmpi(s,'GRU'), F10.names)); if isempty(iG), iG=1; end
sig10 = std(F10.Pall(:,:,iG),0,2);
fprintf('\nsigma 对比：step4 同源 均值 %.3f dB (中位 %.3f) | step10 均值 %.3f dB (中位 %.3f)\n', ...
  mean(sigTe), median(sigTe), mean(sig10), median(sig10));
fprintf('  RMSE 校验：同源集成 %.4f dB | step4 存档 %.4f dB | step10 %.4f dB\n', ...
  sqrt(mean((muTe-trueTe).^2)), sqrt(mean((G4.predDb-trueTe).^2)), ...
  sqrt(mean((mean(F10.Pall(:,:,iG),2)-F10.trueDb).^2)));

% sigma 校准性（同源）
[rP,~] = corr(sigTe, abs(muTe-trueTe), 'Type','Pearson');
[rS,~] = corr(sigTe, abs(muTe-trueTe), 'Type','Spearman');
cov3 = mean(abs(muTe-trueTe) <= 3*sigTe);
fprintf('  sigma 校准：Pearson %.2f  Spearman %.2f  k=3 覆盖率 %.1f%%\n', rP, rS, 100*cov3);

save(fullfile(C.dataDir,'v3_sigma_step4.mat'), 'Pte','Pva','trueTe','lidTe','impTe', ...
  'trueVa','lidVa','muTe','sigTe','muVa','sigVa','persTe','persVa','rP','rS','cov3');

%% ---------- 2) 重训一次拿真实训练曲线 ----------
if ~NOTRAIN
  fprintf('\n重训 L2-H8（5 个种子中的第 1 个，同 seed 设置）...\n');
  opts = trainingOptions('adam','MaxEpochs',C.train.EPOCHS,'MiniBatchSize',C.train.BATCH, ...
    'Shuffle','every-epoch','Verbose',false,'Plots','none', ...
    'ValidationData',{D.val.Xcell, D.val.y}, 'ValidationFrequency',40, ...
    'InitialLearnRate',C.train.LR0,'LearnRateSchedule','piecewise', ...
    'LearnRateDropFactor',C.train.DropFactor,'LearnRateDropPeriod',C.train.DropPeriod);
  layers = [sequenceInputLayer(1,'MinLength',C.train.W)
            gruLayer(C.train.H,'OutputMode','sequence')
            gruLayer(C.train.H,'OutputMode','last')
            fullyConnectedLayer(1)
            regressionLayer];
  tic; [net, info] = trainNetwork(D.train.Xcell, D.train.y, layers, opts); t = toc;
  pRe = predict(net, D.test.Xcell)*sd + mu;
  fprintf('  重训完成 %.1f s，测试 RMSE = %.4f dB（存档 %.4f）\n', ...
    t, sqrt(mean((pRe-trueTe).^2)), sqrt(mean((G4.predDb-trueTe).^2)));
  info_ = info;
  save(fullfile(C.dataDir,'v3_f00_traininfo.mat'),'info_');

  % 训练曲线（真实 loss）
  trLoss = info_.TrainingLoss;  vaLoss = info_.ValidationLoss;  vaLoss(vaLoss==0) = NaN;
  f = figure('Color','w','Position',[80 80 860 460]); ax = axes(f); hold(ax,'on');
  plot(ax, 1:numel(trLoss), trLoss, '-', 'Color', C.P.blue, 'LineWidth',1.3);
  if numel(vaLoss)==numel(trLoss)
    plot(ax, 1:numel(trLoss), vaLoss, '-', 'Color', C.P.red, 'LineWidth',1.5);
  else
    xv = linspace(1,numel(trLoss),numel(vaLoss));
    plot(ax, xv, vaLoss, '-', 'Color', C.P.red, 'LineWidth',1.5);
  end
  xlabel(ax,'Iteration'); ylabel(ax,'MSE loss (dB^2)');
  legend(ax,{'Training','Validation'},'Location','northeast','Box','off','FontSize',9);
  title(ax,sprintf('GRU (L2-H8, %d params) training convergence: test RMSE %.3f dB', ...
    C.train.params, sqrt(mean((pRe-trueTe).^2))));
  v3_style_axes(ax,C); v3_save(f,C,'V3_F00_TrainingCurve'); close(f);
end

%% ---------- 3) 两个族都只在验证集上标定 ----------
G = load(fullfile(C.dataDir,'v3_f02_gmi.mat'));
hach = @(s) min(max(interp1(G.Sf,G.hf, min(max(s,G.Sf(1)),G.Sf(end)),'linear','extrap'),0), C.m);
r = C.rFEC; m = C.m; hMin = C.hMin0; hard = C.snrHard;

% ---- (i) sigma 族：gamma = muV - m0 - k*sigmaV ----
m0L = 0:0.5:2; kL = 0:0.5:6;
valFailS = zeros(numel(m0L),numel(kL)); valNetS = zeros(numel(m0L),numel(kL));
for i0 = 1:numel(m0L)
  for ik = 1:numel(kL)
    g = muVa - m0L(i0) - kL(ik)*sigVa;
    [nt,ho_,po_,uv_,vl_,hp_] = run_closure(g, trueVa, hach, r, m, hMin, hard); %#ok<ASGLU>
    valFailS(i0,ik) = 100*mean(ho_+po_+uv_+vl_);
    valNetS(i0,ik)  = mean(nt);
  end
end

% ---- (ii) 常数裕量族：gamma = muV - delta ----
dL = 0:0.25:7;
valFailC = zeros(1,numel(dL)); valNetC = zeros(1,numel(dL));
for id = 1:numel(dL)
  g = muVa - dL(id);
  [nt,ho_,po_,uv_,vl_,hp_] = run_closure(g, trueVa, hach, r, m, hMin, hard); %#ok<ASGLU>
  valFailC(id) = 100*mean(ho_+po_+uv_+vl_);
  valNetC(id)  = mean(nt);
end

% ---- 两种标定准则（两族同等对待）----
crit = {'minFail','maxNet_under_15pct'};
selS = zeros(2,2); selC = zeros(2,1);
% 准则1：验证集失败率最小
[~, iS] = min(valFailS(:)); [a,b] = ind2sub(size(valFailS), iS);
selS(1,:) = [m0L(a) kL(b)];
[~, jd] = min(valFailC);   selC(1) = dL(jd);
% 准则2：验证集失败率 <= 15% 前提下吞吐最大
candS = valFailS <= 15;
if any(candS(:))
  vn = valNetS; vn(~candS) = -inf;
  [~, iS2] = max(vn(:)); [a2,b2] = ind2sub(size(valNetS), iS2);
else
  [~, iS2] = max(valNetS(:)); [a2,b2] = ind2sub(size(valNetS), iS2);
end
selS(2,:) = [m0L(a2) kL(b2)];
candC = find(valFailC <= 15);
if isempty(candC), [~, jd2] = min(valFailC); else, [~,jj2] = max(valNetC(candC)); jd2 = candC(jj2); end
selC(2) = dL(jd2);


fprintf('\n验证集标定结果（两族同口径，均在 val 上标定）：\n');
for ic = 1:2
  row = find(abs(m0L - selS(ic,1)) < 1e-9, 1);
  fv = interp1(kL, valFailS(row,:), selS(ic,2));
  fprintf('  %-20s sigma族 (m0=%.1f,k=%.1f) val失败 %.2f%% | 常数 delta=%.2f dB val失败 %.2f%%\n', ...
    crit{ic}, selS(ic,1), selS(ic,2), fv, selC(ic), interp1(dL, valFailC, selC(ic)));
end

%% ---------- 4) 测试集一次性评估 ----------
Tres = zeros(2,6);
for ic = 1:2
  gS = muTe - selS(ic,1) - selS(ic,2)*sigTe;
  [ntS,hoS,poS,uvS,vlS,hpS] = run_closure(gS, trueTe, hach, r, m, hMin, hard); %#ok<ASGLU>
  gC = muTe - selC(ic);
  [ntC,hoC,poC,uvC,vlC,hpC] = run_closure(gC, trueTe, hach, r, m, hMin, hard); %#ok<ASGLU>
  Tres(ic,:) = [mean(ntS), 100*mean(hoS+poS+uvS+vlS), mean(ntC), 100*mean(hoC+poC+uvC+vlC), ...
                selS(ic,2), selC(ic)];
end
Tcmp = table(crit', Tres(:,5), Tres(:,1), Tres(:,2), Tres(:,6), Tres(:,3), Tres(:,4), ...
  100*(Tres(:,1)-Tres(:,3))./max(Tres(:,3),1e-9), ...
  'VariableNames',{'criterion','k_sigma','test_net_sigma','test_fail_sigma_pct', ...
  'delta_const','test_net_const','test_fail_const_pct','gain_pct_sigma_vs_const'});
disp(Tcmp);
writetable(Tcmp, fullfile(C.outTab,'V3_F04_valcal_compare.csv'));

% 附：默认 k=3, m0=0.5 的点，便于与旧稿直接对照
gD = muTe - 0.5 - 3*sigTe;
[ntD,hoD,poD,uvD,vlD,~] = run_closure(gD, trueTe, hach, r, m, hMin, hard);
fprintf('\n默认点 (m0=0.5,k=3) 测试集：吞吐 %.4f  bit/sym，失败 %.2f%%（报废 %.2f%%）\n', ...
  mean(ntD), 100*mean(hoD+poD+uvD+vlD), 100*mean(vlD));

%% ---------- 5) 落盘 + 图 ----------
writetable(array2table(valFailS,'VariableNames',compose('k%.1f',kL)), ...
  fullfile(C.outTab,'V3_F04_valgrid_sigma.csv'));
save(fullfile(C.dataDir,'v3_f04_valcal.mat'),'m0L','kL','dL','valFailS','valNetS', ...
  'valFailC','valNetC','selS','selC','Tres','Tcmp');

f = figure('Color','w','Position',[80 80 1100 440]);
ax1 = subplot(1,2,1); hold(ax1,'on');
imagesc(ax1, kL, m0L, valFailS); axis(ax1,'xy'); colorbar(ax1);
xlabel(ax1,'k'); ylabel(ax1,'m_0 (dB)');
title(ax1,'Validation failure rate (%) : \sigma family');
plot(ax1, selS(1,2), selS(1,1), 'p','MarkerSize',14,'MarkerFaceColor',C.P.red,'MarkerEdgeColor','none');
v3_style_axes(ax1,C); ax1.GridAlpha = 0;
ax2 = subplot(1,2,2); hold(ax2,'on');
plot(ax2, dL, valFailC, '-o','Color',C.P.grey,'LineWidth',1.5,'MarkerSize',4);
yline(ax2,15,'--','15%','Color',C.P.blue);
xlabel(ax2,'Constant margin \delta (dB)'); ylabel(ax2,'Validation failure rate (%)');
title(ax2,'Constant-margin family (same val set)');
v3_style_axes(ax2,C);
v3_save(f,C,'V3_F14_ValCalibration'); close(f);

fprintf('\n===== V3_F04 完成 =====\n');
end

%% ================= 子函数 =================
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

function [tp,ho,po,uv,vl,tf] = agg_perlevel(net,hard,fl,un,vi,lid,nL)
if nargin < 7, nL = 4; end
tp = zeros(nL,1); ho=tp; po=tp; uv=tp; vl=tp; tf=tp;
for L = 1:nL
  s = lid == L;
  tp(L) = mean(net(s)); ho(L) = 100*mean(hard(s)); po(L) = 100*mean(fl(s));
  uv(L) = 100*mean(un(s)); vl(L) = 100*mean(vi(s)); tf(L) = ho(L)+po(L)+uv(L)+vl(L);
end
end
