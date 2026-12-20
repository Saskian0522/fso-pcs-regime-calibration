function A3_qcal_scan_pcs(nPer)
% A3_QCAL_SCAN_PCS  扫描 PCS 臂的 q，定位译码成功率约 52% 的工作点
if nargin < 1 || isempty(nPer), nPer = 30; end

C   = v3_config();
TV4 = v4_pas_table(C.rFEC);
S4  = load(fullfile(C.dataDir,'v3_sigma_step4.mat'));
r   = 5/6;
sh  = 5;

mu = S4.muTe + sh;  tr = S4.trueTe + sh;  lid = S4.lidTe;
muV = S4.muVa + sh; trV = S4.trueVa + sh; lidV = S4.lidVa;
sV = muV(:) - trV(:);  lidV = lidV(:);

idx = []; per = nPer;
for L = 1:4
  ii = find(lid==L);
  idx = [idx; ii(round(linspace(1,numel(ii),per))')];
end
n = numel(idx);
fprintf('扫描 %d 帧（每档 %d）\n', n, per);

qList = [0.40 0.50 0.55 0.60 0.65 0.70 0.75 0.80 0.85 0.90];
for q = qList
  mLv = zeros(1,4);
  for L=1:4, mLv(L) = quantile(sV(lidV==L), max(q,1e-3)); end
  nOK=0; sumD=0;
  for t=1:n
    i=idx(t); g=mu(i)-mLv(lid(i));
    [M,H,~,okp]=pick_act(g,TV4,r);
    if ~okp, continue; end
    [ok,Rr]=pas_dvbs2(M,H,tr(i),r);
    if isnan(Rr), continue; end
    if ok, nOK=nOK+1; sumD=sumD+Rr; end
  end
  fprintf('PCS  q=%.2f  成功 %5.1f%%  吞吐 %.4f  (裕量 %.2f/%.2f/%.2f/%.2f)\n', ...
          q, 100*nOK/n, sumD/n, mLv);
end
end
