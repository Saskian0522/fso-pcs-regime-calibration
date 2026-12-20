function A3_strategies(nCW, maxIter, Kbo)
% A3_STRATEGIES  多策略端到端 LDPC 对拍（回应审稿意见 C1）
%
%   对同一批帧，分别在六种策略下选出 (M,H,R)，按“均匀 M-QAM + 等效 DVB-S2 码率”
%   实际编码->调制->AWGN->译码，统计各策略的代理吞吐与译码吞吐，检验排序是否保持。
%
%   策略：fixed / pers / gru / bo / genie / mcs
%   输出：tables_V4/V3_A3_strategies_v4.csv
%   2026-11-25

if nargin < 1 || isempty(nCW),     nCW = 1;  end
if nargin < 2 || isempty(maxIter), maxIter = 25; end
if nargin < 3 || isempty(Kbo),     Kbo = 1.5; end

C   = v3_config();
TV4 = v4_pas_table(C.rFEC);
S4  = load(fullfile(C.dataDir,'v3_sigma_step4.mat'));
sh  = C.snrShiftDB;
ev = getenv('PAPER_SHIFT'); if ~isempty(ev), sh = str2double(ev); end

mu = S4.muTe + sh;  tr = S4.trueTe + sh;  sg = S4.sigTe;  lid = S4.lidTe;
if isfield(S4,'persTe'), pe = S4.persTe + sh; else, pe = S4.persVa; end

RATES = [1/4 1/3 2/5 1/2 3/5 2/3 3/4 4/5 5/6 8/9 9/10];
Ms = [4 16 64 256]; Rs = [1/2 2/3 3/4 5/6];
cfgCache = containers.Map();
rng(20261124);
n = numel(tr);

STRATS = {'fixed','pers','gru','bo','genie','mcs'};
OUT = table();

for si = 1:numel(STRATS)
  strat = STRATS{si};
  surOK = false(n,1); decOK = false(n,1); netS = zeros(n,1); netD = zeros(n,1);
  noRate = false(n,1);

  for i = 1:n
    % ---- 策略对应的“发送端认为的信道” g ----
    switch strat
      case 'fixed',  g = 13.0;                              % 固定速率：按 13 dB 选一次配置
      case 'pers',   g = pe(i) - C.margin;
      case 'gru',    g = mu(i) - C.margin;
      case 'bo',     g = mu(i) - C.margin - Kbo*sg(i);
      case 'genie',  g = tr(i);
      otherwise,     g = mu(i) - C.margin - Kbo*sg(i);       % mcs 用同一 g
    end

    if ~strcmp(strat,'mcs')
      [M, H, R, ok] = v4_pick(g, TV4);
      if ~ok, continue; end
      m = log2(M);
    else
      % 离散 MCS：在 16 个 (M,r) 中选满足 MI>=R 的最大 R
      bestR = -1; M = 0; R = 0; m = 0;
      for a = 1:numel(Ms)
        mm = log2(Ms(a));
        iu = find(abs(TV4.M - Ms(a)) < 1e-9 & abs(TV4.H - mm) < 1e-9, 1);
        if isempty(iu), continue; end
        mi = interp1(TV4.Sg, TV4.MI(iu,:), min(max(g,TV4.Sg(1)),TV4.Sg(end)), 'linear','extrap');
        for b = 1:numel(Rs)
          Rc = Rs(b)*mm;
          if mi + 1e-9 >= Rc && Rc > bestR
            bestR = Rc; M = Ms(a); m = mm; R = Rc;
          end
        end
      end
      if M == 0, continue; end
      H = m;
    end

    rt = R / m;
    cand = RATES(RATES <= rt + 1e-9);
    if isempty(cand), noRate(i) = true; continue; end
    rc = max(cand);

    % 代理判据：均匀星座在真实 SNR 处的 MI >= rc*m
    iu = find(abs(TV4.M - M) < 1e-9 & abs(TV4.H - log2(M)) < 1e-9, 1);
    mi_u = interp1(TV4.Sg, TV4.MI(iu,:), min(max(tr(i),TV4.Sg(1)),TV4.Sg(end)), 'linear','extrap');
    surOK(i) = mi_u + 1e-9 >= rc*m;

    key = sprintf('%.3f_%d', rc, m);
    if ~isKey(cfgCache, key), cfgCache(key) = setupCode(rc, m); end
    decOK(i) = okFrame(tr(i), m, rc, cfgCache(key), nCW, maxIter);
    netS(i) = R * surOK(i);
    netD(i) = R * decOK(i);
  end

  use = ~noRate;
  OUT = [OUT; table({strat}, n, sum(use), sum(noRate), ...
      100*mean(surOK(use)), 100*mean(decOK(use)), ...
      mean(netS(use)), mean(netD(use)), 100*(mean(netD(use))/mean(netS(use))-1), ...
      'VariableNames', {'strategy','nFrames','nUsable','nNoRate', ...
      'surOK_pct','decOK_pct','goodputSurrogate','goodputDecoded','biasPct'})]; %#ok<AGROW>
  fprintf('%-6s 代理 %.4f | 译码 %.4f | 偏差 %+.1f%% | 可用 %d\n', ...
    strat, mean(netS(use)), mean(netD(use)), 100*(mean(netD(use))/mean(netS(use))-1), sum(use));
end

disp(OUT);
fname = sprintf('V3_A3_strategies_v4_k%.1f.csv', Kbo);
writetable(OUT, fullfile(C.outTabV4,fname));
fprintf('\n已写出 %s\n', fullfile(C.outTabV4,fname));
end

% ================= 子函数 =================
function S = setupCode(rc, m)
H = dvbs2ldpc(rc);
S.H = H;
S.cfg = ldpcDecoderConfig(H);
S.enc = ldpcEncoderConfig(H);
S.N = size(H,2);
S.K = S.N - size(H,1);
S.m = m;
qc = qammod(0:2^m-1, 2^m, 'gray', 'UnitAveragePower', true);
S.const = qc(:);
end

function ok = okFrame(snr, m, rc, S, nCW, maxIter)
nv = 10^(-snr/10);
nFail = 0;
for c = 1:nCW
  info = randi([0 1], S.K, 1);
  cw   = ldpcEncode(info, S.enc);
  nsym = S.N / m;
  bits = reshape(cw, m, nsym).';
  idx  = bits * (2.^(m-1:-1:0)).';
  x    = S.const(idx+1);
  y    = x + sqrt(nv/2)*(randn(size(x)) + 1i*randn(size(x)));
  llr  = qamdemod(y, 2^m, 'gray', 'UnitAveragePower', true, ...
                  'OutputType', 'llr', 'NoiseVariance', nv);
  hat  = ldpcDecode(llr, S.cfg, maxIter);
  if any(hat(1:S.K) ~= info), nFail = nFail + 1; end
end
ok = (nFail == 0);
end
