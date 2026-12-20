function A3_pas_qcal_multi(pairs)
% A3_PAS_QCAL_MULTI  对任意 (arm,q) 组合跑 540 帧真实 PAS 译码
%   用法：
%     A3_pas_qcal_multi({'pcs',0.75; 'pcs',0.80; 'mcs_capped',0.65; 'mcs_capped',0.70})
%   省略参数时使用内置默认组合。
%
%   输出追加写入 V3_PAS_qcal_multi_sweep.csv / V3_PAS_qcal_multi_log.csv

if nargin < 1 || isempty(pairs)
  pairs = { 'pcs',0.75; 'pcs',0.80; 'mcs_capped',0.65; 'mcs_capped',0.70; 'mcs_capped',0.75 };
end

C   = v3_config();
TV4 = v4_pas_table(C.rFEC);
S4  = load(fullfile(C.dataDir,'v3_sigma_step4.mat'));
r   = 5/6;  Rcap = 5.167;
sh  = 5;

mu = S4.muTe + sh;  tr = S4.trueTe + sh;  lid = S4.lidTe;
muV = S4.muVa + sh; trV = S4.trueVa + sh; lidV = S4.lidVa;
sV = muV(:) - trV(:);  lidV = lidV(:);

nF = 540;  rng(20261128);
per = floor(nF/4); idx = [];
for L = 1:4
  ii = find(lid==L);
  idx = [idx; ii(round(linspace(1,numel(ii),per))')];
end
n = numel(idx);
fprintf('共 %d 帧 | 组合数 %d\n', n, size(pairs,1));

OUT = table(); LOGrows = cell(0,5);

for a = 1:size(pairs,1)
  arm = pairs{a,1}; q = pairs{a,2};
  mLv = zeros(1,4);
  for L=1:4, mLv(L) = quantile(sV(lidV==L), max(q,1e-3)); end

  nOK = 0; sumD = 0;
  for t = 1:n
    i = idx(t);
    g = mu(i) - mLv(lid(i));
    if strcmp(arm,'pcs')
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
    LOGrows(end+1,:) = {arm, q, i, Rg, ok}; %#ok<AGROW>
    if ok, nOK = nOK + 1; sumD = sumD + Rg; end
  end

  OUT = [OUT; table({arm}, q, n, nOK, 100*nOK/n, sumD/n, ...
        'VariableNames',{'arm','q','nTotal','nOK','succPct','goodput'})]; %#ok<AGROW>
  fprintf('%-11s q=%.2f 成功 %5.1f%% 吞吐 %.4f\n', arm, q, 100*nOK/n, sumD/n);
end

disp(OUT);
sumf = fullfile(C.outTabV4,'V3_PAS_qcal_multi_sweep.csv');
logf = fullfile(C.outTabV4,'V3_PAS_qcal_multi_log.csv');
if exist(sumf,'file')
  prev = readtable(sumf); OUT = [prev; OUT];
end
writetable(OUT, sumf);
L = cell2table(LOGrows, 'VariableNames', {'arm','q','frame','Rinfo','ok'});
if exist(logf,'file')
  prevL = readtable(logf);
  L = [prevL; L];
end
writetable(L, logf);
fprintf('已追加写入 %s\n', sumf);
end
