function A3_major3_quant2_sym()
% Equal-average-power version of the quantized-entropy control used in
% Fig. 8.  qPCS is read from the symmetrically selected validation pair.

here = fileparts(mfilename('fullpath'));
addpath(fullfile(here, '..', '03_熵表与主闭环'));
addpath(fullfile(here, '..', '09_口径统一'));
addpath(here);

C = v3_config();
TV4 = v4_pas_table(C.rFEC);
S4 = load(fullfile(C.dataDir, 'v3_sigma_step4.mat'));
r = 5/6; sh = 5;

SEL = readtable(fullfile(C.outTabV4, 'V3_PAS_sym_selected.csv'));
qP = SEL.qPCS(1);
fprintf('quant2 control uses qPCS=%.2f\n', qP);

muV = S4.muVa + sh; trV = S4.trueVa + sh; lidV = S4.lidVa;
mu  = S4.muTe + sh; tr  = S4.trueTe + sh; lid  = S4.lidTe;
muV=muV(:); trV=trV(:); lidV=lidV(:);
mu=mu(:); tr=tr(:); lid=lid(:);

T = readtable(fullfile(C.outTabV4, 'V3_test_idx540.csv'));
idx = reshape(table2array(T), [], 1); idx = idx(:);

sV = muV - trV;
mLvP = zeros(1,4);
for L = 1:4, mLvP(L) = quantile(sV(lidV==L), qP); end

rs = [1/2 2/3 3/4 4/5 5/6];
Ms = [4 16 64 256];
mcsRates = unique(rs(:) * log2(Ms));
mcsRates = mcsRates(mcsRates <= 5.167 + 1e-9);

rng(20261217);
LOG = table();
for t = idx(:)'
    g = mu(t) - mLvP(lid(t));
    [Mp,Hp,Rp,okp] = pick_act(g, TV4, r);
    if ~okp, continue; end
    [~,k] = min(abs(mcsRates - Rp));
    Rt = mcsRates(k);
    j = find(abs(TV4.Rcfg - Rt) <= 0.12 & TV4.H < log2(TV4.M) - 1e-9);
    if isempty(j), continue; end
    [~,k2] = min(abs(TV4.M(j) - Mp));
    j = j(k2);
    M = TV4.M(j); H = TV4.H(j); Rcfg = TV4.Rcfg(j);
    [ok, Rr] = pas_dvbs2_eq(M, H, tr(t), r);
    ok = ok && ~isnan(Rr);
    LOG = [LOG; table({'quant2_pcs'}, t, M, H, Rcfg, Rt, ok, ...
           'VariableNames', {'arm','frame','M','H','R','Rtarget','ok'})]; %#ok<AGROW>
end
writetable(LOG, fullfile(C.outTabV4, 'V3_M3_quant2_sym.csv'));
fprintf('quant2 n=%d ok=%d gp=%.4f\n', height(LOG), sum(LOG.ok), mean(LOG.R .* LOG.ok));
end

function [M,H,R,ok] = pick_act(g, TV4, r)
M=0; H=0; R=0; ok=false;
for step = 0:12
    gg = g - 0.5*step;
    [Mv, Hv, Rv, okv] = v4_pick(gg, TV4);
    if ~okv, continue; end
    mm = log2(Mv);
    if Hv <= r*mm + 1e-6 && Hv >= mm*(r-1) + 2 - 1e-6
        M=Mv; H=Hv; R=Rv; ok=true; return;
    end
end
end
