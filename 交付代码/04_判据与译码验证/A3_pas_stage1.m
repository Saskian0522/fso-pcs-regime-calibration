function A3_pas_stage1(nFrames, maxIter)
% A3_PAS_STAGE1  阶段 1：100 帧闭环诊断（固定 r=5/6 的 PAS + 均匀 BICM 基线）
%
%   PCS 策略：动作来自【裁剪后】的可行表（H <= r*m 且 H >= m(r-1)+2），走 PAS
%   MCS 基线：均匀 BICM，码率自选（不是 PAS 动作）
%   固定速率：沿用同一可行表中的固定动作（不走均匀）
%
%   逐帧记录：策略、帧号、g、M、H、R、可行、译码结果
%   2026-11-26

if nargin < 1 || isempty(nFrames), nFrames = 100; end
if nargin < 2 || isempty(maxIter), maxIter = 10; end

C   = v3_config();
TV4 = v4_pas_table(C.rFEC);
S4  = load(fullfile(C.dataDir,'v3_sigma_step4.mat'));
sh  = C.snrShiftDB;
ev = getenv('PAPER_SHIFT'); if ~isempty(ev), sh = str2double(ev); end

mu = S4.muTe + sh; tr = S4.trueTe + sh; sg = S4.sigTe; lid = S4.lidTe;
pe = S4.persTe + sh;
r  = 5/6;
Kbo = 1.5;

% ---- 裁剪动作表：只保留 PAS 可行配置 ----
m4 = log2(TV4.M);
lo = m4*(r-1) + 2;
hi = r*m4;
okAct = (TV4.H <= hi + 1e-6) & (TV4.H >= lo - 1e-6);
fprintf('动作表：原 %d 个，裁剪后 %d 个\n', numel(okAct), sum(okAct));

% 抽样帧（按档位均匀取）
allIdx = 1:numel(tr);
per = floor(nFrames/4);
idxSel = [];
for L = 1:4
    ii = find(lid==L);
    idxSel = [idxSel; ii(round(linspace(1, numel(ii), per))')]; %#ok<AGROW>
end
n = numel(idxSel);

STRATS = {'fixed','pers','gru','bo','genie','mcs'};
OUT = table();
LOGrows = {};

for si = 1:numel(STRATS)
  strat = STRATS{si};
  okN = 0; use = 0; sumR = 0; sumD = 0; bad = 0;
  for k = 1:n
    i = idxSel(k);
    switch strat
      case 'fixed', g = 13.0;
      case 'pers',  g = pe(i) - C.margin;
      case 'gru',   g = mu(i) - C.margin;
      case 'bo',    g = mu(i) - C.margin - Kbo*sg(i);
      case 'genie', g = tr(i);
      otherwise,    g = mu(i) - C.margin - Kbo*sg(i);
    end

    if strcmp(strat,'mcs')
      [M, mm, Rc] = pick_mcs(g, TV4);
      if M == 0, bad = bad + 1; continue; end
      rt = Rc/mm;
      cand = [1/2 2/3 3/4 4/5 5/6];
      cand = cand(cand <= rt + 1e-9);
      if isempty(cand), bad = bad + 1; continue; end
      rr = max(cand);
      ok = uniform_frame(M, rr, tr(i), maxIter);
      Rp = rr*mm;
      LOGrows(end+1,:) = {strat, i, g, M, mm, rr, Rp, ok, 'bicm'}; %#ok<AGROW>
    else
      [M, H, R, okp] = pick_act(g, TV4, r);
      if ~okp, bad = bad + 1; continue; end
      [ok, Rr, info] = pas_dvbs2(M, H, tr(i), r);
      if isnan(Rr), bad = bad + 1; continue; end
      Rp = Rr;
      LOGrows(end+1,:) = {strat, i, g, M, H, r, Rp, ok, info}; %#ok<AGROW>
    end
    use = use + 1; sumR = sumR + Rp;
    if ok, okN = okN + 1; sumD = sumD + Rp; end
  end
  OUT = [OUT; table({strat}, n, use, bad, 100*okN/max(use,1), ...
        sumR/max(use,1), sumD/max(use,1), ...
        'VariableNames',{'strategy','nSample','nUsable','nSkip','decOK_pct', ...
        'goodputProxy','goodputDecoded'})]; %#ok<AGROW>
  fprintf('%-6s 可用%3d 跳过%3d 译码成功%5.1f%% 代理%.3f 译码%.3f\n', ...
    strat, use, bad, 100*okN/max(use,1), sumR/max(use,1), sumD/max(use,1));
end

disp(OUT);
writetable(OUT, fullfile(C.outTabV4,'V3_PAS_stage1.csv'));
LOG = cell2table(LOGrows, 'VariableNames', {'strategy','frame','g','M','H_or_m','r','Rinfo','ok','note'});
writetable(LOG, fullfile(C.outTabV4,'V3_PAS_stage1_log.csv'));
end

% ================= 子函数 =================
function [M,H,R,ok] = pick_act(g, TV4, r)
% 在裁剪后的可行动作中取最优：若最优动作不可行，逐步回退 0.5 dB 再选
M=0; H=0; R=0; ok=false;
for step = 0:12
  gg = g - 0.5*step;
  [Mv, Hv, Rv, okv] = v4_pick(gg, TV4);
  if ~okv, continue; end
  mm = log2(Mv);
  if Hv <= r*mm + 1e-6 && Hv >= mm*(r-1) + 2 - 1e-6
    M = Mv; H = Hv; R = Rv; ok = true; return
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
