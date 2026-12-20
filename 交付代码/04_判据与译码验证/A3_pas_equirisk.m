function A3_pas_equirisk(nF, maxIter)
% A3_PAS_EQUIRISK  等风险最终验证：固定 k，全帧配对，逐帧日志
%
%   臂：pcs_k0.6 / pcs_k2.5 / mcs_k2.5 / mcs_capped_k2.5
%   mcs_capped 的截断已修正：在码率集合中取 r*m <= Rcap 的最大档
%
%   输出：V3_PAS_equirisk.csv, V3_PAS_equirisk_log.csv
%   2026-11-27

if nargin < 1 || isempty(nF), nF = 540; end
if nargin < 2 || isempty(maxIter), maxIter = 10; end

C   = v3_config();
TV4 = v4_pas_table(C.rFEC);
S4  = load(fullfile(C.dataDir,'v3_sigma_step4.mat'));
sh  = C.snrShiftDB;
ev = getenv('PAPER_SHIFT'); if ~isempty(ev), sh = str2double(ev); end
mu = S4.muTe + sh; tr = S4.trueTe + sh; sg = S4.sigTe; lid = S4.lidTe;
r = 5/6;  Rcap = 5.167;
rng(20261128);

per = floor(nF/4); idx = [];
for L = 1:4
  ii = find(lid==L);
  idx = [idx; ii(round(linspace(1,numel(ii),per))')]; %#ok<AGROW>
end
n = numel(idx);

ARMS = { 'pcs',0.6; 'pcs',2.5; 'mcs',2.5; 'mcs_capped',2.5 };
OUT = table(); LOGrows = {};

for a = 1:size(ARMS,1)
  arm = ARMS{a,1}; k = ARMS{a,2};
  nOK = 0; sumD = 0;
  for j = 1:n
    i = idx(j);
    g = mu(i) - C.margin - k*sg(i);
    if strcmp(arm,'pcs')
      [M,H,R,okp] = pick_act(g, TV4, r);
      if ~okp, continue; end
      [ok, Rr] = pas_dvbs2(M, H, tr(i), r);
      if isnan(Rr), continue; end
      Rg = Rr;
    else
      [M, mm, Rc] = pick_mcs(g, TV4);
      if M == 0, continue; end
      rs = [1/2 2/3 3/4 4/5 5/6];
      valid = (rs*mm) <= Rc + 1e-9;
      if strcmp(arm,'mcs_capped')
        valid = valid & (rs*mm <= Rcap + 1e-9);   % 修正后的截断
      end
      if ~any(valid), continue; end
      rr = max(rs(valid));
      ok = uniform_frame(M, rr, tr(i), maxIter);
      Rg = rr*mm;
    end
    LOGrows(end+1,:) = {arm, k, i, Rg, ok}; %#ok<AGROW>
    if ok, nOK = nOK + 1; sumD = sumD + Rg; end
  end
  OUT = [OUT; table({arm}, k, n, nOK, 100*nOK/n, sumD/n, ...
        'VariableNames',{'arm','k','nTotal','nOK','succPct','goodput'})]; %#ok<AGROW>
  fprintf('%-11s k=%.1f 成功%5.1f%% 吞吐%.4f\n', arm, k, 100*nOK/n, sumD/n);
end

disp(OUT);
writetable(OUT, fullfile(C.outTabV4,'V3_PAS_equirisk.csv'));
L = cell2table(LOGrows, 'VariableNames', {'arm','k','frame','Rinfo','ok'});
writetable(L, fullfile(C.outTabV4,'V3_PAS_equirisk_log.csv'));
end

% ================= 子函数 =================
function [M,H,R,ok] = pick_act(g, TV4, r)
M=0; H=0; R=0; ok=false;
for step = 0:12
  gg = g - 0.5*step;
  [Mv, Hv, Rv, okv] = v4_pick(gg, TV4);
  if ~okv, continue; end
  mm = log2(Mv);
  if Hv <= r*mm + 1e-6 && Hv >= mm*(r-1) + 2 - 1e-6
    M=Mv; H=Hv; R=Rv; ok=true; return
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

function ok = uniform_frame(M, r, snr, maxIter)
persistent CC
if isempty(CC), CC = containers.Map(); end
key = sprintf('%.4f', r);
if ~isKey(CC,key)
  H = dvbs2ldpc(r);
  S.enc = ldpcEncoderConfig(H); S.cfg = ldpcDecoderConfig(H);
  S.N = size(H,2); S.K = S.N - size(H,1);
  CC(key) = S;
end
S = CC(key); m = log2(M);
info = randi([0 1], S.K, 1);
cw = ldpcEncode(info, S.enc); cw = cw(:);
nsym = S.N/m;
bits = reshape(cw, m, nsym).';
idx = bits * (2.^(m-1:-1:0)).';
qc = qammod(0:2^m-1, 2^m, 'gray', 'UnitAveragePower', true);
x = qc(idx+1); x = x(:);
nv = 10^(-snr/10);
y = x + sqrt(nv/2)*(randn(size(x)) + 1i*randn(size(x)));
llr = qamdemod(y, 2^m, 'gray', 'UnitAveragePower', true, 'OutputType','llr','NoiseVariance',nv);
hat = ldpcDecode(llr, S.cfg, maxIter);
ok = all(hat(1:S.K) == info);
end
