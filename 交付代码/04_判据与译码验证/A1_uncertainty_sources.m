function A1_uncertainty_sources()
% A1：不确定性来源对照
%   GRU 种子离散度  vs  AR(1) 残差标准差  vs  KF 新息标准差
% 公平性要点：
%   1) AR(1) 的系数 (a,b) 与噪声方差只在【奇数编号实现】上拟合；
%   2) 各方法的不确定度系数 c 也在奇数实现上校准到与 GRU(k=3) 同失败率；
%   3) 只在【偶数编号实现】上报告吞吐 —— 无测试集泄漏。
C  = v3_config();
G  = load(fullfile(C.dataDir,'v3_f02_gmi.mat'));
P  = load(fullfile(C.dataDir,'step10_preds.mat'));
S4 = load(fullfile(C.dataDir,'v3_sigma_step4.mat'));
hach = @(x) min(max(interp1(G.Sf, G.hf, min(max(x,G.Sf(1)),G.Sf(end)),'linear','extrap'),0), C.m);

t   = P.trueDb(:); lid = P.testLid(:); imp = P.testImp(:);
uid = unique(imp);
M   = reshape(t, 54, []);
K   = size(M,2);
lvl = zeros(1,K);
for k = 1:K, lvl(k) = mode(lid(imp == uid(k))); end

cal = (mod(1:K,2) == 1); eva = ~cal;

% ---------- 在奇数实现上拟合每档 AR(1) ----------
ab = zeros(4,2); qe = zeros(4,1);
for L = 1:4
  xs = []; ys = [];
  for k = find(cal & (lvl == L))
    s = M(:,k); xs = [xs; s(1:end-1)]; ys = [ys; s(2:end)];
  end
  pp = polyfit(xs, ys, 1);
  ab(L,:) = pp;  qe(L) = var(ys - polyval(pp, xs));
end
fprintf('AR(1) 拟合（自洽检查）:\n');
for L = 1:4, fprintf('  L=%d  a=%.3f  b=%.2f  resid_sd=%.2f dB\n', L, ab(L,1), ab(L,2), sqrt(qe(L))); end

% ---------- 生成 μ 与 u ----------
Lwin = 5;
muAR = nan(54,K); uAR = nan(54,K);
muKF = nan(54,K); uKF = nan(54,K);
for k = 1:K
  s = M(:,k); L = lvl(k); a = ab(L,1); b = ab(L,2);
  e = nan(54,1);
  for n = 2:54
    e(n) = s(n) - (a*s(n-1) + b);
  end
  muAR(:,k) = a*s([1 1:53]) + b;
  for n = 2:54
    if n > Lwin+1, uAR(n,k) = sqrt(mean(e(n-Lwin:n-1).^2)); end
  end
  % KF：以同一 AR(1) 为状态模型
  Q = qe(L)*0.2; R = qe(L);
  sh = s(1); Pc = qe(L); in = nan(54,1);
  for n = 2:54
    sp = a*sh + b; Pp = a^2*Pc + Q;
    muKF(n,k) = sp;
    in(n) = s(n) - sp;
    Kn = Pp/(Pp+R); sh = sp + Kn*in(n); Pc = (1-Kn)*Pp;
    if n > Lwin+1, uKF(n,k) = sqrt(mean(in(n-Lwin:n-1).^2)); end
  end
end

muG = reshape(S4.muTe(:), 54, []); uG = reshape(S4.sigTe(:), 54, []);

% ---------- 等失败率比较 ----------
[failG, gpG] = loopEval(hach, muG, uG, C.kDefault, C, M, cal);
fprintf('\n基准 GRU k=%.1f（校准集）: 失败 %.2f%% | 吞吐 %.4f\n', C.kDefault, 100*failG, gpG);

names = {'GRU seed \sigma','AR residual std','KF innovation std'};
MU = {muG, muAR, muKF}; UU = {uG, uAR, uKF};
rows = {};
for j = 1:3
  mu = MU{j}; uu = UU{j};
  cs = 0:0.05:30; f = zeros(size(cs));
  for i = 1:numel(cs), f(i) = loopEval(hach, mu, uu, cs(i), C, M, cal); end
  [~, bi] = min(abs(f - failG));
  cstar = cs(bi);
  [fc, gc, wc] = loopEval(hach, mu, uu, cstar, C, M, cal);
  [fe, ge, we] = loopEval(hach, mu, uu, cstar, C, M, eva);
  rmse = sqrt(mean((mu(:) - M(:)).^2, 'omitnan'));
  rows(end+1,:) = {names{j}, cstar, rmse, 100*fc, 100*fe, ge, 100*we};
  fprintf('%-18s c*=%5.2f | RMSE %.3f | 校准失败 %5.2f%% | 评估失败 %5.2f%% | 评估吞吐 %.4f | 报废 %4.1f%%\n', ...
     names{j}, cstar, rmse, 100*fc, 100*fe, ge, 100*we);
end

[failP, gpP] = loopEval(hach, muG, uG, 0, C, M, eva);
fprintf('\n参照 GRU 点预测(c=0) 评估集: 失败 %.2f%% | 吞吐 %.4f\n', 100*failP, gpP);

T = cell2table(rows, 'VariableNames', {'method','c_star','rmse_dB','failCal_pct','failEval_pct','goodputEval','wasteEval_pct'});
T.gru_k = repmat(C.kDefault, height(T), 1);
T.gru_failCal_pct = repmat(100*failG, height(T), 1);
T.point_goodputEval = repmat(gpP, height(T), 1);
T.point_failEval_pct = repmat(100*failP, height(T), 1);
writetable(T, fullfile(C.outTab,'A1_uncertainty_sources.csv'));
disp(T);
end

function [fail, gp, waste] = loopEval(hach, mu, uu, c, C, M, mask)
gth = mu - C.margin - c*uu;
h   = min(C.m, hach(gth));
gate = (M >= C.snrHard) & (hach(M) >= C.hMin0) & (hach(gth) >= C.hMin0);
ok   = gate & (h <= hach(M) + 1e-9);
v    = C.rFEC * h .* ok;
kk = find(mask);
gp    = mean(v(:,kk), 'all', 'omitnan');
fail  = mean(~ok(:,kk), 'all', 'omitnan');
waste = mean(gate(:,kk) & ~ok(:,kk), 'all');
end

