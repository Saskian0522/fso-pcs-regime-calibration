function A3_endtoend_v4(nCW, maxIter)
% A3_ENDTOEND_V4  V4 口径下的端到端 LDPC 对拍（替代原 A3 的自定义 BP 解码器）
%
%   与原 A3 的区别：
%     1) 用 DVB-S2 (64800,54000) LDPC（Communications Toolbox: dvbs2ldpc + ldpcDecode），
%        不再依赖外部自定义 BP 解码器；
%     2) 码率按 V4 的 (M*,H*,R*) 定：rt = R*/log2(M*)，取不超过 rt 的最大 DVB-S2 码率；
%     3) 判决门限用 FER ≤ 1e-2 的工程口径（每帧 nCW 个码字，零错即通过）。
%
%   保守性说明：这里用"均匀 M-QAM + 等码率"实现，不含分布匹配成形增益，
%   因此对 H<m 的帧是偏悲观的；它检验的是"判据是否过于乐观"，不是 PAS 的极限性能。
%
%   输出：tables_V4/V3_A3_endtoend_v4.csv, V3_A3_bylevel_v4.csv
%   2026-11-24

if nargin < 1 || isempty(nCW),     nCW = 2;  end
if nargin < 2 || isempty(maxIter), maxIter = 25; end

C   = v3_config();
TV4 = v4_pas_table(C.rFEC);
S4  = load(fullfile(C.dataDir,'v3_sigma_step4.mat'));
sh  = C.snrShiftDB;
ev = getenv('PAPER_SHIFT'); if ~isempty(ev), sh = str2double(ev); end   % 由外部指定标称平移

mu = S4.muTe + sh;  tr = S4.trueTe + sh;  sg = S4.sigTe;  lid = S4.lidTe;

RATES = [1/4 1/3 2/5 1/2 3/5 2/3 3/4 4/5 5/6 8/9 9/10];
cfgCache = containers.Map();
rng(20261124);

n = numel(tr);
surOK = false(n,1);  decOK = false(n,1);  netS = zeros(n,1);  netD = zeros(n,1);
Mv = zeros(n,1); Hv = zeros(n,1); Rv = zeros(n,1); ratev = zeros(n,1); ferv = nan(n,1);
noRate = false(n,1);

for i = 1:n
  g = mu(i) - C.margin - C.kDefault*sg(i);
  [M, H, R, ok] = v4_pick(g, TV4);
  if ~ok
    continue
  end
  m = log2(M);
  rt = R / m;                          % 等效码率
  cand = RATES(RATES <= rt + 1e-9);
  if isempty(cand)
    noRate(i) = true;                  % 5/6 族做不到这么低的码率
    continue
  end
  rc = max(cand);

  % 代理判据：所选配置在真实 SNR 处的 MI 是否仍 >= R
  % 判据必须在【实际发射的均匀星座】上评估：取该 M 的 H = log2(M) 那一行
  iu = find(abs(TV4.M - M) < 1e-9 & abs(TV4.H - log2(M)) < 1e-9, 1);
  mi_u = interp1(TV4.Sg, TV4.MI(iu,:), min(max(tr(i),TV4.Sg(1)),TV4.Sg(end)), 'linear','extrap');
  surOK(i) = mi_u + 1e-9 >= rc*m;

  key = sprintf('%.3f_%d', rc, m);
  if ~isKey(cfgCache, key)
    cfgCache(key) = setupCode(rc, m);
  end
  [decOK(i), ferv(i)] = okFrame(tr(i), m, rc, cfgCache(key), nCW, maxIter);
  Mv(i)=M; Hv(i)=H; Rv(i)=R; ratev(i)=rc;
  netS(i) = R * surOK(i);
  netD(i) = R * decOK(i);
end

use = ~noRate;
nU = sum(use);
fprintf('\n=== A3 端到端（V4, 30 dB）===\n');
fprintf('帧 %d，可用(码率族内) %d，因码率不足跳过 %d\n', n, nU, sum(noRate));
agree = mean(surOK(use) == decOK(use));
fprintf('一致率 %.1f%% | 代理成功但译码失败 %.1f%% | 代理失败但译码成功 %.1f%%\n', ...
  100*agree, 100*mean(surOK(use) & ~decOK(use)), 100*mean(~surOK(use) & decOK(use)));
fprintf('代理口径吞吐 %.4f | 译码口径吞吐 %.4f | 相对偏差 %+.2f%%\n', ...
  mean(netS(use)), mean(netD(use)), 100*(mean(netD(use))/mean(netS(use))-1));

S = table(n, nU, sum(noRate), 100*agree, 100*mean(surOK(use) & ~decOK(use)), ...
  100*mean(~surOK(use) & decOK(use)), mean(netS(use)), mean(netD(use)), ...
  100*(mean(netD(use))/mean(netS(use))-1), nCW, maxIter, ...
  'VariableNames',{'nFrames','nUsable','nNoRate','agreePct','missPct','falsePct', ...
  'goodputSurrogate','goodputDecoded','biasPct','nCW','maxIter'});
writetable(S, fullfile(C.outTabV4,'V3_A3_endtoend_v4.csv'));

lv = {'weak','moderate','strong','very_strong'};
R2 = table();
for L = 1:4
  s = use & (lid==L);
  if ~any(s), continue; end
  R2 = [R2; table(lv(L), sum(s), 100*mean(surOK(s)), 100*mean(decOK(s)), ...
       100*mean(surOK(s) ~= decOK(s)), mean(netS(s)), mean(netD(s)), ...
       'VariableNames',{'level','n','sur_ok_pct','dec_ok_pct','disagree_pct', ...
       'netSurrogate','netDecoded'})]; %#ok<AGROW>
end
disp(R2);
writetable(R2, fullfile(C.outTabV4,'V3_A3_bylevel_v4.csv'));

% 逐帧明细（可复核）
Tf = table((1:n)', tr, Mv, Hv, Rv, ratev, surOK, decOK, ferv, ...
  'VariableNames',{'idx','trueSNR','M','H','R','codeRate','surrogateOK','decodedOK','fer'});
writetable(Tf, fullfile(C.outTabV4,'V3_A3_frames_v4.csv'));
fprintf('\n已写出: %s\n', fullfile(C.outTabV4,'V3_A3_endtoend_v4.csv'));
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

function [ok, fer] = okFrame(snr, m, rc, S, nCW, maxIter)
% 一个"帧"= nCW 个 LDPC 码字；零错才算交付（保守）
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
fer = nFail / nCW;
ok  = (nFail == 0);
end

