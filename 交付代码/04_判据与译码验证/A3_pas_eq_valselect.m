function A3_pas_eq_valselect()
% A3_PAS_EQ_VALSELECT  Equal-average-power PAS/MCS validation-selected
% comparison with a symmetric q-selection rule.
%
% Calibration (864 validation frames) is rerun with the equal-power PAS
% decoder.  For each arm we maximize its own validation goodput on its
% predeclared q grid.  The pair is accepted if the validation
% success-rate difference is <= 1.5 percentage points; otherwise the
% constrained pair with the largest sum of validation goodputs is used.
% The selected pair is then evaluated once on the 540-frame test set.
%
% Outputs:
%   V3_PAS_sym_cal.csv       validation q scan
%   V3_PAS_sym_selected.csv  selected q pair and rule
%   V3_PAS_sym_test.csv      final test results
%   V3_PAS_sym_log.csv       test per-frame records

here = fileparts(mfilename('fullpath'));
addpath(fullfile(here, '..', '03_熵表与主闭环'));
addpath(fullfile(here, '..', '09_口径统一'));
addpath(here);

C   = v3_config();
TV4 = v4_pas_table(C.rFEC);
S4  = load(fullfile(C.dataDir, 'v3_sigma_step4.mat'));
r   = 5/6;
Rcap = 5.167;
sh   = 5;

muV = S4.muVa + sh;  trV = S4.trueVa + sh;  lidV = S4.lidVa;
mu  = S4.muTe + sh;  tr  = S4.trueTe + sh;  lid  = S4.lidTe;
muV = muV(:); trV = trV(:); lidV = lidV(:);
mu  = mu(:);  tr  = tr(:);  lid  = lid(:);

sV = muV - trV;

% Predeclared validation q grids.
qP = [0.75 0.77 0.80 0.85 0.90];
qM = [0.65 0.69 0.72 0.75 0.80 0.82];

rng(20261208);

% ================= 1) Validation scan =================
CAL = table();
for a = {'pcs','mcs_capped'}
    arm = a{1};
    qs = qP; if strcmp(arm,'mcs_capped'), qs = qM; end
    for q = qs
        mLv = zeros(1,4);
        for L = 1:4, mLv(L) = quantile(sV(lidV==L), q); end
        n = numel(muV); nOK = 0; sumD = 0;
        for t = 1:n
            g = muV(t) - mLv(lidV(t));
            if strcmp(arm,'pcs')
                [M,H,~,okp] = pick_act(g, TV4, r);
                if ~okp, continue; end
                [ok, Rr] = pas_dvbs2_eq(M, H, trV(t), r);
                if isnan(Rr), continue; end
                Rg = Rr;
            else
                [M,mm,Rc] = pick_mcs(g, TV4);
                if M == 0, continue; end
                rs = [1/2 2/3 3/4 4/5 5/6];
                valid = (rs*mm) <= Rc + 1e-9 & (rs*mm) <= Rcap + 1e-9;
                if ~any(valid), continue; end
                rr = max(rs(valid));
                ok = uniform_frame(M, rr, trV(t), 10);
                Rg = rr*mm;
            end
            if ok, nOK = nOK + 1; sumD = sumD + Rg; end
        end
        CAL = [CAL; table({arm}, q, n, nOK, 100*nOK/n, sumD/n, ...
              'VariableNames', {'arm','q','nTotal','nOK','succPct','goodput'})]; %#ok<AGROW>
        fprintf('[validation] %-11s q=%.2f succ=%5.1f%% goodput=%.4f\n', ...
                arm, q, 100*nOK/n, sumD/n);
    end
end
writetable(CAL, fullfile(C.outTabV4, 'V3_PAS_sym_cal.csv'));

% ================= 2) Symmetric q selection =================
pcs = CAL(strcmp(CAL.arm,'pcs'),:);
mcs = CAL(strcmp(CAL.arm,'mcs_capped'),:);

[~, iP] = max(pcs.goodput);
[~, iM] = max(mcs.goodput);
qpBest = pcs.q(iP);
qmBest = mcs.q(iM);
succDiff = abs(pcs.succPct(iP) - mcs.succPct(iM));
rule = 'independent validation-goodput maxima; success difference within 1.5 pp';

if succDiff > 1.5 + 1e-9
    bestScore = -inf;
    qpBest = NaN; qmBest = NaN; succDiff = NaN;
    for i = 1:height(pcs)
        for j = 1:height(mcs)
            d = abs(pcs.succPct(i) - mcs.succPct(j));
            if d <= 1.5 + 1e-9
                score = pcs.goodput(i) + mcs.goodput(j);
                if score > bestScore
                    bestScore = score;
                    qpBest = pcs.q(i); qmBest = mcs.q(j);
                    succDiff = d;
                end
            end
        end
    end
    rule = 'constrained pair maximizing sum of validation goodputs; success difference <= 1.5 pp';
end

SEL = table(qpBest, qmBest, succDiff, ...
      pcs.goodput(pcs.q==qpBest), mcs.goodput(mcs.q==qmBest), {rule}, ...
      'VariableNames', {'qPCS','qMCS','validationSuccessDiff_pp', ...
                        'PCS_validationGoodput','MCS_validationGoodput','selectionRule'});
writetable(SEL, fullfile(C.outTabV4, 'V3_PAS_sym_selected.csv'));
fprintf('\n>>> symmetric selection: qPCS=%.2f, qMCS=%.2f, succ diff=%.2f pp\n', ...
        qpBest, qmBest, succDiff);

% ================= 3) One-shot test evaluation =================
nF = 540; rng(20261128);
per = floor(nF/4); idx = [];
for L = 1:4
    ii = find(lid==L);
    idx = [idx; ii(round(linspace(1,numel(ii),per))')]; %#ok<AGROW>
end
n = numel(idx);

HO = table(); LOGrows = cell(0,5);
for a = {'pcs','mcs_capped'}
    arm = a{1};
    if strcmp(arm,'pcs'), q = qpBest; else, q = qmBest; end
    mLv = zeros(1,4);
    for L = 1:4, mLv(L) = quantile(sV(lidV==L), q); end
    nOK = 0; sumD = 0;
    for t = idx(:)'
        g = mu(t) - mLv(lid(t));
        if strcmp(arm,'pcs')
            [M,H,~,okp] = pick_act(g, TV4, r);
            if ~okp, continue; end
            [ok, Rr] = pas_dvbs2_eq(M, H, tr(t), r);
            if isnan(Rr), continue; end
            Rg = Rr;
        else
            [M,mm,Rc] = pick_mcs(g, TV4);
            if M == 0, continue; end
            rs = [1/2 2/3 3/4 4/5 5/6];
            valid = (rs*mm) <= Rc + 1e-9 & (rs*mm) <= Rcap + 1e-9;
            if ~any(valid), continue; end
            rr = max(rs(valid));
            ok = uniform_frame(M, rr, tr(t), 10);
            Rg = rr*mm;
        end
        LOGrows(end+1,:) = {arm, q, t, Rg, ok}; %#ok<AGROW>
        if ok, nOK = nOK + 1; sumD = sumD + Rg; end
    end
    HO = [HO; table({arm}, q, n, nOK, 100*nOK/n, sumD/n, ...
          'VariableNames', {'arm','q','nTotal','nOK','succPct','goodput'})]; %#ok<AGROW>
    fprintf('[test] %-11s q=%.2f succ=%5.1f%% goodput=%.4f\n', ...
            arm, q, 100*nOK/n, sumD/n);
end
writetable(HO, fullfile(C.outTabV4, 'V3_PAS_sym_test.csv'));
L = cell2table(LOGrows, 'VariableNames', {'arm','q','frame','Rinfo','ok'});
writetable(L, fullfile(C.outTabV4, 'V3_PAS_sym_log.csv'));

fprintf('\nDone. Outputs written to %s\n', C.outTabV4);
end

% ================= helpers (same as A3_pas_qcal_valselect) =================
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
