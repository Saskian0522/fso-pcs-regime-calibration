function A3_pas_strategies(maxIter)
% A3_PAS_STRATEGIES  六策略 × 真 PAS（DVB-S2 LDPC + 成形星座）闭环对照
%
%   连续策略走 PAS（CCDM 理想分布匹配 + 成形映射）；MCS 走均匀 BICM。
%   两者用同一 DVB-S2 码族、同一帧长、同一 AWGN，比较“译码口径”的有效吞吐。
%
%   输出：tables_V4/V3_A3_PAS_strategies.csv
%   2026-11-26

if nargin < 1 || isempty(maxIter), maxIter = 15; end

C   = v3_config();
TV4 = v4_pas_table(C.rFEC);
S4  = load(fullfile(C.dataDir,'v3_sigma_step4.mat'));
sh  = C.snrShiftDB;
ev = getenv('PAPER_SHIFT'); if ~isempty(ev), sh = str2double(ev); end

mu = S4.muTe + sh;  tr = S4.trueTe + sh;  sg = S4.sigTe;  lid = S4.lidTe;
pe = S4.persTe + sh;
n  = numel(tr);
Kbo = 1.5;
RATES = [3/4 4/5 5/6 8/9 9/10];
rng(20261126);

STRATS = {'fixed','pers','gru','bo','genie','mcs'};
OUT = table();

for si = 1:numel(STRATS)
  strat = STRATS{si};
  okN = 0; use = 0; sumR = 0; sumD = 0; noRate = 0;
  t0 = tic;
  for i = 1:n
    switch strat
      case 'fixed', g = 13.0;
      case 'pers',  g = pe(i) - C.margin;
      case 'gru',   g = mu(i) - C.margin;
      case 'bo',    g = mu(i) - C.margin - Kbo*sg(i);
      case 'genie', g = tr(i);
      otherwise,    g = mu(i) - C.margin - Kbo*sg(i);
    end

    if strcmp(strat,'mcs')
      % 离散 MCS：均匀星座 + 码率取不超过 R/m 的最大值
      [M, m, Rc] = pick_mcs(g, TV4);
      if M == 0, continue; end
      rt = Rc/m;
      cand = [1/2 2/3 3/4 4/5 5/6];
      cand = cand(cand <= rt + 1e-9);
      if isempty(cand), noRate = noRate + 1; continue; end
      r = max(cand);
      ok = uniform_frame(M, r, tr(i), maxIter);
      Rp = r*m;
    else
      [M, H, R, okp] = v4_pick(g, TV4);
      if ~okp, continue; end
      [ok, r, HA, info] = pas_dvbs2_frame(M, min(H, log2(M)-1e-6), tr(i), RATES);
      if ~ok && any(strcmp(info, {'no_rate','sign_over','HA_range'}))
        noRate = noRate + 1; continue
      end
      Rp = H - (1-r)*log2(M);
    end

    use  = use + 1;
    sumR = sumR + Rp;
    if ok, okN = okN + 1; sumD = sumD + Rp; end
  end

  OUT = [OUT; table({strat}, n, use, noRate, 100*okN/max(use,1), ...
        sumR/max(use,1), sumD/max(use,1), 100*(sumD/max(sumR,eps)-1), toc(t0), ...
        'VariableNames',{'strategy','nFrames','nUsable','nNoRate','decOK_pct', ...
        'goodputProxy','goodputDecoded','biasPct','sec'})]; %#ok<AGROW>
  fprintf('%-6s 可用%4d 译码成功%5.1f%% 代理%.4f 译码%.4f (%.0fs)\n', ...
    strat, use, 100*okN/max(use,1), sumR/max(use,1), sumD/max(use,1), toc(t0));
end

disp(OUT);
writetable(OUT, fullfile(C.outTabV4,'V3_A3_PAS_strategies.csv'));
fprintf('\n已写出 %s\n', fullfile(C.outTabV4,'V3_A3_PAS_strategies.csv'));
end

% ================= 子函数 =================
function [M, m, R] = pick_mcs(g, TV4)
M = 0; m = 0; R = 0;
Ms = [4 16 64 256]; Rs = [1/2 2/3 3/4 4/5 5/6];
for a = 1:numel(Ms)
  mm = log2(Ms(a));
  iu = find(abs(TV4.M - Ms(a)) < 1e-9 & abs(TV4.H - mm) < 1e-9, 1);
  if isempty(iu), continue; end
  mi = interp1(TV4.Sg, TV4.MI(iu,:), min(max(g,TV4.Sg(1)),TV4.Sg(end)), 'linear','extrap');
  for b = 1:numel(Rs)
    Rc = Rs(b)*mm;
    if mi + 1e-9 >= Rc && Rc > R
      R = Rc; M = Ms(a); m = mm;
    end
  end
end
end

function ok = uniform_frame(M, r, snr, maxIter)
persistent CC
if isempty(CC), CC = containers.Map(); end
key = sprintf('%.4f', r);
if ~isKey(CC, key)
  H = dvbs2ldpc(r);
  S.enc = ldpcEncoderConfig(H);
  S.cfg = ldpcDecoderConfig(H);
  S.N = size(H,2); S.K = S.N - size(H,1);
  CC(key) = S;
end
S = CC(key);
m = log2(M);
info = randi([0 1], S.K, 1);
cw = ldpcEncode(info, S.enc);
nsym = S.N/m;
bits = reshape(cw, m, nsym).';
idx = bits * (2.^(m-1:-1:0)).';
qc = qammod(0:2^m-1, 2^m, 'gray', 'UnitAveragePower', true);
x = qc(idx+1); x = x(:);
nv = 10^(-snr/10);
y = x + sqrt(nv/2)*(randn(size(x)) + 1i*randn(size(x)));
llr = qamdemod(y, 2^m, 'gray', 'UnitAveragePower', true, ...
               'OutputType','llr','NoiseVariance',nv);
hat = ldpcDecode(llr, S.cfg, maxIter);
ok = all(hat(1:S.K) == info);
end
