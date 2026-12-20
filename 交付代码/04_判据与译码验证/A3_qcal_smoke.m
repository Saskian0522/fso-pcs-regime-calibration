function A3_qcal_smoke(nTest)
% A3_QCAL_SMOKE  快速自检：只跑少量帧，验证 shift / 裕量 / 两臂成功率量级
%   用法：A3_qcal_smoke(20)

if nargin < 1 || isempty(nTest), nTest = 20; end

C   = v3_config();
TV4 = v4_pas_table(C.rFEC);
S4  = load(fullfile(C.dataDir,'v3_sigma_step4.mat'));
r   = 5/6;  Rcap = 5.167;

sh = 5;
mu = S4.muTe + sh;  tr = S4.trueTe + sh;  lid = S4.lidTe;
muV = S4.muVa + sh; trV = S4.trueVa + sh;  lidV = S4.lidVa;
sV = muV(:) - trV(:);  lidV = lidV(:);

fprintf('[smoke] shift=%+g dB | 测试帧均值 %.2f dB（应为 ~19.4/14.3/7.1/1.2）\n', sh, mean(tr));
for L=1:4, fprintf('  L%d mean=%.2f\n', L, mean(tr(lid==L))); end

q = 0.60;
mLv = zeros(1,4);
for L=1:4, mLv(L) = quantile(sV(lidV==L), q); end
fprintf('[smoke] q=%.2f 分档裕量 = %.3f / %.3f / %.3f / %.3f dB\n', q, mLv);

% 抽 nTest 帧（每档均分）
per = floor(nTest/4); idx = [];
for L=1:4
  ii = find(lid==L);
  idx = [idx; ii(round(linspace(1,numel(ii),per))')];
end
n = numel(idx);
fprintf('[smoke] 共 %d 帧\n', n);

for arm = {'pcs','mcs_capped'}
  a = arm{1}; nOK = 0; sumD = 0;
  for t = 1:n
    i = idx(t);
    g = mu(i) - mLv(lid(i));
    if strcmp(a,'pcs')
      [M,H,~,okp] = pick_act(g, TV4, r);
      if ~okp, continue; end
      [ok, Rr] = pas_dvbs2(M, H, tr(i), r);
      if isnan(Rr), continue; end
      Rg = Rr;
    else
      [M, mm, Rc] = pick_mcs(g, TV4);
      if M == 0, continue; end
      rs = [1/2 2/3 3/4 4/5 5/6];
      valid = (rs*mm) <= Rc + 1e-9 & (rs*mm) <= Rcap + 1e-9;
      if ~any(valid), continue; end
      rr = max(rs(valid));
      ok = uniform_frame(M, rr, tr(i), 10);
      Rg = rr*mm;
    end
    if ok, nOK = nOK + 1; sumD = sumD + Rg; end
  end
  fprintf('[smoke] %-11s 成功 %d/%d = %.1f%%  吞吐 %.4f\n', a, nOK, n, 100*nOK/n, sumD/n);
end
end
