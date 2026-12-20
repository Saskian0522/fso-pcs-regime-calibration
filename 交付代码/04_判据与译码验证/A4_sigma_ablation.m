function A4_sigma_ablation()
% A4（干净版）：固定 GRU 的 mu，只替换 sigma 来源，结果写 CSV
C  = v3_config();
G  = load(fullfile(C.dataDir,'v3_f02_gmi.mat'));
P  = load(fullfile(C.dataDir,'step10_preds.mat'));
S4 = load(fullfile(C.dataDir,'v3_sigma_step4.mat'));
hach = @(x) min(max(interp1(G.Sf,G.hf,min(max(x,G.Sf(1)),G.Sf(end)),'linear','extrap'),0), C.m);

t = P.trueDb(:); lid = P.testLid(:); imp = P.testImp(:);
uid = unique(imp); M = reshape(t, 54, []); K = size(M,2);
lvl = zeros(1,K);
for k = 1:K, lvl(k) = mode(lid(imp == uid(k))); end
cal = (mod(1:K,2) == 1); eva = ~cal;

ab = zeros(4,2); qe = zeros(4,1);
for L = 1:4
  xs = []; ys = [];
  for k = find(cal & (lvl == L))
    s = M(:,k); xs = [xs; s(1:end-1)]; ys = [ys; s(2:end)];
  end
  pp = polyfit(xs, ys, 1); ab(L,:) = pp; qe(L) = var(ys - polyval(pp, xs));
end

Lwin = 5;
uAR = nan(54,K); uKF = nan(54,K);
for k = 1:K
  s = M(:,k); L = lvl(k); a = ab(L,1); b = ab(L,2);
  e = nan(54,1);
  for n = 2:54, e(n) = s(n) - (a*s(n-1) + b); end
  for n = 2:54
    if n > Lwin+1, uAR(n,k) = sqrt(mean(e(n-Lwin:n-1).^2)); end
  end
  Q = qe(L)*0.2; R = qe(L); sh = s(1); Pc = qe(L); in = nan(54,1);
  for n = 2:54
    sp = a*sh + b; Pp = a^2*Pc + Q; in(n) = s(n) - sp;
    Kn = Pp/(Pp+R); sh = sp + Kn*in(n); Pc = (1-Kn)*Pp;
    if n > Lwin+1, uKF(n,k) = sqrt(mean(in(n-Lwin:n-1).^2)); end
  end
end

muG = reshape(S4.muTe(:), 54, []);
uG  = reshape(S4.sigTe(:), 54, []);

[fail0, ~] = evalLoop(hach, muG, uG, C.kDefault, C, M, cal);

names = {'GRU_seed_sigma','AR_residual','KF_innovation'};
UU = {uG, uAR, uKF};
rows = zeros(3,4);
for j = 1:3
  best = inf; cStar = 0;
  for c = 0:0.02:8
    f = evalLoop(hach, muG, UU{j}, c, C, M, cal);
    if abs(f - fail0) < best, best = abs(f - fail0); cStar = c; end
  end
  [fE, gE] = evalLoop(hach, muG, UU{j}, cStar, C, M, eva);
  rows(j,:) = [cStar, gE, fE, 0];
end

% 无退避基线（同一 mu，c=0）
[~, gpPt] = evalLoop(hach, muG, uG, 0, C, M, eva);

fid = fopen(fullfile('tables','A4_sigma_ablation.csv'), 'w');
fprintf(fid, 'sigma_source,c_star,goodput_eval,fail_eval_pct\n');
for j = 1:3
  fprintf(fid, '%s,%.2f,%.4f,%.2f\n', names{j}, rows(j,1), rows(j,2), 100*rows(j,3));
end
fprintf(fid, 'point_prediction,0,%.4f,%.2f\n', gpPt, 100*fail0*0+NaN);
fclose(fid);
save(fullfile('tables','A4_state.mat'),'rows','gpPt','fail0');
disp('A4 done');
end

function [fail, gp] = evalLoop(hach, mu, u, c, C, M, mask)
g = mu - C.margin - c*u;
h = min(C.m, hach(g));
gate = (M >= C.snrHard) & (hach(M) >= C.hMin0) & (hach(g) >= C.hMin0);
ok = gate & (h <= hach(M) + 1e-9);
v = C.rFEC * h .* ok;
okm = ok(:, mask); vm = v(:, mask);

fail = mean(~okm(:), 'omitnan');
gp = mean(vm(:), 'omitnan');
end


