function A3_sym_eq_decomp()
% A3_SYM_EQ_DECOMP  Equal-average-power 2x2 ablation and shaping /
% granularity controls using the symmetrically validation-selected q.
%
% The q values are read from V3_PAS_sym_selected.csv written by
% A3_pas_eq_valselect.  The same fixed random seeds as the original
% ablation are used (20261214 / 20261215 / 20261216).
%
% Outputs:
%   V3_M3_sym_arms.csv
%   V3_M3_sym_log.csv

here = fileparts(mfilename('fullpath'));
addpath(fullfile(here, '..', '03_熵表与主闭环'));
addpath(fullfile(here, '..', '09_口径统一'));
addpath(here);

C = v3_config();
TV4 = v4_pas_table(C.rFEC);
S4 = load(fullfile(C.dataDir, 'v3_sigma_step4.mat'));
r = 5/6; sh = 5; Rcap = 5.167;

SEL = readtable(fullfile(C.outTabV4, 'V3_PAS_sym_selected.csv'));
qP = SEL.qPCS(1); qM = SEL.qMCS(1);
fprintf('Using symmetric selection qPCS=%.2f, qMCS=%.2f\n', qP, qM);

muV = S4.muVa + sh; trV = S4.trueVa + sh; lidV = S4.lidVa;
mu  = S4.muTe + sh; tr  = S4.trueTe + sh; lid  = S4.lidTe;
muV=muV(:); trV=trV(:); lidV=lidV(:);
mu=mu(:); tr=tr(:); lid=lid(:);

% 540-frame test set (same index file as the original ablation).
T = readtable(fullfile(C.outTabV4, 'V3_test_idx540.csv'));
idx = reshape(table2array(T), [], 1);
idx = idx(:);

% Validation-set regime margins selected by the symmetric rule.
sV = muV - trV;
mLvP = zeros(1,4); mLvM = zeros(1,4);
for L = 1:4
    mLvP(L) = quantile(sV(lidV==L), qP);
    mLvM(L) = quantile(sV(lidV==L), qM);
end

arms = {'pcs_bo','pcs_nobo','mcs_bo','mcs_nobo'};
LOG = table(); ARMS = table();
for a = 1:numel(arms)
    arm = arms{a};
    rng(20261214);
    nOK = 0; sumD = 0; n = 0;
    for t = idx(:)'
        g = mu(t);
        if strcmp(arm,'pcs_bo'),    g = mu(t) - mLvP(lid(t)); end
        if strcmp(arm,'mcs_bo'),    g = mu(t) - mLvM(lid(t)); end
        M=0; H=0; Rcfg=0; ok=false;
        if strcmp(arm,'pcs_bo') || strcmp(arm,'pcs_nobo')
            [M,H,Rcfg,okp] = pick_act(g, TV4, r);
            if okp
                [ok, Rr] = pas_dvbs2_eq(M, H, tr(t), r);
                ok = ok && ~isnan(Rr);
            end
        else
            [M,mm,Rc] = pick_mcs(g, TV4);
            if M > 0
                rs = [1/2 2/3 3/4 4/5 5/6];
                v = (rs*mm) <= Rc + 1e-9 & (rs*mm) <= Rcap + 1e-9;
                if any(v)
                    rr = max(rs(v));
                    Rcfg = rr*mm;
                    H = mm;
                    ok = uniform_frame(M, rr, tr(t), 10);
                end
            end
        end
        n = n + 1;
        if ok, nOK = nOK + 1; sumD = sumD + Rcfg; end
        LOG = [LOG; table({arm}, t, M, H, Rcfg, ok, ...
               'VariableNames', {'arm','frame','M','H','R','ok'})]; %#ok<AGROW>
    end
    ARMS = [ARMS; table({arm}, n, nOK, 100*nOK/n, sumD/n, ...
            'VariableNames', {'arm','nTotal','nOK','succPct','goodput'})]; %#ok<AGROW>
    fprintf('[2x2] %-9s succ=%5.1f%% gp=%.4f\n', arm, 100*nOK/n, sumD/n);
end

% ================= B) Same-rate PCS vs uniform =================
SH = table();
for a = {'shape_pcs','shape_mcs'}
    arm = a{1}; rng(20261215);
    nOK = 0; sumD = 0; n = 0;
    for t = idx(:)'
        [Mu,mm,Rc] = pick_mcs(mu(t)-mLvM(lid(t)), TV4);
        if Mu == 0, continue; end
        rs = [1/2 2/3 3/4 4/5 5/6];
        v = (rs*mm) <= Rc + 1e-9 & (rs*mm) <= Rcap + 1e-9;
        if ~any(v), continue; end
        rr = max(rs(v)); Ru = rr*mm;
        j = find(abs(TV4.Rcfg - Ru) < 1e-6);
        if isempty(j), continue; end
        [~,k] = min(abs(TV4.M(j) - Mu));
        j = j(k);
        if strcmp(arm,'shape_pcs')
            M = TV4.M(j); H = TV4.H(j); Rcfg = TV4.Rcfg(j);
            [ok, Rr] = pas_dvbs2_eq(M, H, tr(t), r);
            ok = ok && ~isnan(Rr);
        else
            M = Mu; H = mm; Rcfg = Ru;
            ok = uniform_frame(Mu, rr, tr(t), 10);
        end
        n = n + 1;
        if ok, nOK = nOK + 1; sumD = sumD + Rcfg; end
        SH = [SH; table({arm}, t, M, H, Rcfg, ok, ...
              'VariableNames', {'arm','frame','M','H','R','ok'})]; %#ok<AGROW>
    end
    ARMS = [ARMS; table({arm}, n, nOK, 100*nOK/n, sumD/n, ...
            'VariableNames', {'arm','nTotal','nOK','succPct','goodput'})]; %#ok<AGROW>
    fprintf('[shape] %-10s n=%d succ=%5.1f%% gp=%.4f\n', arm, n, 100*nOK/n, sumD/n);
end

% ================= C) Continuous entropy vs quantized to MCS rate =================
QN = table();
for a = {'cont_pcs','quant_pcs'}
    arm = a{1}; rng(20261216);
    nOK = 0; sumD = 0; n = 0;
    for t = idx(:)'
        g = mu(t) - mLvP(lid(t));
        [Mp,Hp,Rp,okp] = pick_act(g, TV4, r);
        if ~okp, continue; end
        rs = [1/2 2/3 3/4 4/5 5/6];
        targets = rs*log2(Mp);
        [~,k] = min(abs(targets - Rp));
        Rq = targets(k);
        j = find(abs(TV4.M - Mp) < 1e-9 & abs(TV4.Rcfg - Rq) < 1e-6, 1);
        if strcmp(arm,'quant_pcs')
            if isempty(j), continue; end
            M = TV4.M(j); H = TV4.H(j); Rcfg = TV4.Rcfg(j);
        else
            M = Mp; H = Hp; Rcfg = Rp;
        end
        [ok, Rr] = pas_dvbs2_eq(M, H, tr(t), r);
        ok = ok && ~isnan(Rr);
        n = n + 1;
        if ok, nOK = nOK + 1; sumD = sumD + Rcfg; end
        QN = [QN; table({arm}, t, M, H, Rcfg, ok, ...
              'VariableNames', {'arm','frame','M','H','R','ok'})]; %#ok<AGROW>
    end
    ARMS = [ARMS; table({arm}, n, nOK, 100*nOK/n, sumD/n, ...
            'VariableNames', {'arm','nTotal','nOK','succPct','goodput'})]; %#ok<AGROW>
    fprintf('[gran] %-9s n=%d succ=%5.1f%% gp=%.4f\n', arm, n, 100*nOK/n, sumD/n);
end

ALL = [LOG; SH; QN];
writetable(ALL, fullfile(C.outTabV4, 'V3_M3_sym_log.csv'));
writetable(ARMS, fullfile(C.outTabV4, 'V3_M3_sym_arms.csv'));
fprintf('\ndone: %s\n', C.outTabV4);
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

function [M, m, R] = pick_mcs(g, TV4)
M=0; m=0; R=0;
Ms=[4 16 64 256]; Rs=[1/2 2/3 3/4 4/5 5/6];
for a=1:numel(Ms)
    mm=log2(Ms(a));
    iu=find(abs(TV4.M-Ms(a))<1e-9 & abs(TV4.H-mm)<1e-9,1);
    if isempty(iu), continue; end
    mi=interp1(TV4.Sg,TV4.MI(iu,:),min(max(g,TV4.Sg(1)),TV4.Sg(end)),'linear','extrap');
    for b=1:numel(Rs)
        Rc=Rs(b)*mm;
        if mi+1e-9>=Rc && Rc>R, R=Rc; M=Ms(a); m=mm; end
    end
end
end
