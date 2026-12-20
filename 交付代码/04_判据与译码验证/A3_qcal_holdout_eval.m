function A3_qcal_holdout_eval(qP, qM)
% A3_QCAL_HOLDOUT_EVAL  在留出半集上评估固定的 (q_pcs, q_mcs)
%   用法：A3_qcal_holdout_eval(0.77, 0.69)

if nargin < 1 || isempty(qP), qP = 0.77; end
if nargin < 2 || isempty(qM), qM = 0.69; end

C   = v3_config();
TV4 = v4_pas_table(C.rFEC);
S4  = load(fullfile(C.dataDir,'v3_sigma_step4.mat'));
r   = 5/6;  Rcap = 5.167;
sh  = 5;

mu = S4.muTe + sh;  tr = S4.trueTe + sh;  lid = S4.lidTe;  imp = S4.impTe;
mu = mu(:); tr = tr(:); lid = lid(:); imp = imp(:);
muV = S4.muVa + sh; trV = S4.trueVa + sh; lidV = S4.lidVa;
sV = muV(:) - trV(:);  lidV = lidV(:);

uImp  = unique(imp);
hoImp = uImp(mod(uImp,2)==0);
idxHO = find(ismember(imp, hoImp));
fprintf('留出半集：%d 个实现，%d 帧\n', numel(hoImp), numel(idxHO));

HO = table(); LOGrows = cell(0,5);
for arm = {'pcs','mcs_capped'}
  a = arm{1};
  if strcmp(a,'pcs'), q = qP; else, q = qM; end
  mLv = zeros(1,4);
  for L=1:4, mLv(L) = quantile(sV(lidV==L), max(q,1e-3)); end
  nOK = 0; sumD = 0;
  for t = idxHO(:)'
    g = mu(t) - mLv(lid(t));
    if strcmp(a,'pcs')
      [M,H,~,okp] = pick_act(g, TV4, r);
      if ~okp, continue; end
      [ok, Rr] = pas_dvbs2(M, H, tr(t), r);
      if isnan(Rr), continue; end
      Rg = Rr;
    else
      [M, mm, Rc] = pick_mcs(g, TV4);
      if M == 0, continue; end
      rs = [1/2 2/3 3/4 4/5 5/6];
      valid = (rs*mm) <= Rc + 1e-9 & (rs*mm) <= Rcap + 1e-9;
      if ~any(valid), continue; end
      rr = max(rs(valid));
      ok = uniform_frame(M, rr, tr(t), 10);
      Rg = rr*mm;
    end
    LOGrows(end+1,:) = {a, q, t, Rg, ok}; %#ok<AGROW>
    if ok, nOK = nOK + 1; sumD = sumD + Rg; end
  end
  HO = [HO; table({a}, q, numel(idxHO), nOK, 100*nOK/numel(idxHO), sumD/numel(idxHO), ...
        'VariableNames',{'arm','q','nTotal','nOK','succPct','goodput'})]; %#ok<AGROW>
  fprintf('[留出] %-11s q=%.2f 成功 %5.1f%% 吞吐 %.4f\n', a, q, 100*nOK/numel(idxHO), sumD/numel(idxHO));
end

disp(HO);
gP = HO.goodput(strcmp(HO.arm,'pcs'));
gM = HO.goodput(strcmp(HO.arm,'mcs_capped'));
fprintf('>>> 留出子集吞吐增益 = %+.2f%%\n', 100*(gP/gM-1));

writetable(HO, fullfile(C.outTabV4,'V3_PAS_qcal_holdout.csv'));
L = cell2table(LOGrows, 'VariableNames', {'arm','q','frame','Rinfo','ok'});
writetable(L, fullfile(C.outTabV4,'V3_PAS_qcal_holdout_log.csv'));
fprintf('已写出 holdout.csv / holdout_log.csv\n');
end
