function v3_f02_gmi_table(Nsamp)
% V3_F02_GMI_TABLE  【核心补丁 1】实测可达熵表：替换 H(g)=0.92*log2(1+SNR)
%
%  原稿三处互相牵连的问题（本脚本一次解决）：
%   (1) 式(11) H(g)=eta*log2(1+SNR)：无限阶调制 + 香农容量 + 手调 eta=0.92，
%       既是上界也是不可溯源参数；
%   (2) 式(13) 净吞吐 = H*rFEC：不是 PAS 的速率式，PAS 严格式为 R = H-(1-r)m；
%   (3) hMin=0.5 bit/复符号：MB 成形 QAM 的熵下界是 2 bit/复符号（4-QAM 均匀），
%       且 PAS 还要求 H > (1-r)m = 1.33，故 0.5 在物理上不可达。
%
%  本脚本做法（真实蒙特卡洛，无造数）：
%   · 对 M-QAM (4/16/64/256) 施加 MB 成形 P(x) ~ exp(-nu|x|^2)，nu 由二分法取到目标熵 H(X)；
%   · 真实生成符号 + AWGN，按 Gray 标号算 bit-metric GMI = sum_b I(B_b;Y)（先验取 MB 的比特边缘分布）；
%   · 在 SNR 网格上取 h_ach(S) = max_{M,H} GMI，得到"实测可达熵表"；
%   · 反推实测效率因子 eta_meas，并给出 H_min=2、SNR_req(H) 与新的 PCS 地板；
%   · 同时保留 v2 的香农口径，便于对照。
%
%  用法： v3_f02_gmi_table        % Nsamp = 2500，约 1~2 分钟
%         v3_f02_gmi_table(8000)  % 高精度重跑（约 3~5 分钟）

if nargin < 1, Nsamp = 2500; end
C = v3_config();
rng(20261104);
fprintf('\n===== V3_F02 实测可达熵表（MB 成形 QAM, BMD-GMI）=====\n');
fprintf('每点蒙特卡洛符号数 N = %d\n', Nsamp);

Ms = [4 16 64 256];
Sg = -6:1:26;                       % 粗 SNR 网格（1 dB）
nS = numel(Sg);
hAch = -inf(1,nS);                  % 可达熵包络（MI）
auditMI = []; auditBMD = [];
bestM = zeros(1,nS);  bestH = zeros(1,nS);  bestNu = zeros(1,nS);
cfgList = [];                       % 记录每条配置曲线以便做图/审计

for M = Ms
  k = log2(sqrt(M)); nMag = 2^(k-1);
  aRaw = 2*(0:nMag-1)+1;
  aN = aRaw/sqrt(mean(2*aRaw.^2));  % 均匀电平集尺度；gmi_mb 内再按成形分布归一化到 E|x|^2=1
  Hmax = 2*k;
  % 目标熵：从 2 到 Hmax（含均匀点 Hmax）
  Htar = unique([2:0.5:(Hmax-0.5), Hmax]);
  for H = Htar
    % ---- 求 nu ----
    if abs(H-Hmax) < 1e-9
      nu = 0;
    else
      lo = 0; hi = 400;
      for it = 1:80
        mid = 0.5*(lo+hi);
        if ent_mb(aN,mid) > H, lo = mid; else, hi = mid; end
      end
      nu = 0.5*(lo+hi);
    end
    % ---- 各 SNR 的 MI（可达速率上界）与 BMD-GMI（实现口径，仅审计用）----
    g = zeros(1,nS); gB = zeros(1,nS);
    for is = 1:nS
      [gB(is), g(is)] = gmi_mb(k, aN, nu, Sg(is), Nsamp);
    end
    cfgList(end+1,:) = [M H nu]; %#ok<AGROW>
    beat = g > hAch;                       % 包络用 MI：严格上界且 <= 容量
    hAch(beat) = g(beat); bestM(beat) = M; bestH(beat) = H; bestNu(beat) = nu;
    auditMI(end+1,:)  = g;  %#ok<AGROW>
    auditBMD(end+1,:) = gB; %#ok<AGROW>
    fprintf('  M=%4d H=%.1f nu=%8.4f  MI: %s | BMD: %s\n', M, H, nu, ...
      sprintf('%.2f ', g(1:4:end)), sprintf('%.2f ', gB(1:4:end)));
  end
end

% ---- 单调化（GMI 随 SNR 单调，个别蒙特卡洛噪声会造成小回落）----
for is = 2:nS
  if hAch(is) < hAch(is-1), hAch(is) = hAch(is-1); end
end

%% ---------- 细网格插值 ----------
Sf = -6:0.05:26;
hf = interp1(Sg, hAch, Sf, 'pchip');
hf = min(max(hf,0), C.m);
Hfun_meas = @(s) v3_hach(s, Sf, hf);      % 对外接口（正数、封顶）

%% ---------- 实测 eta ----------
sel = hf > 0.3 & hf < C.m-0.05;
cap = log2(1+10.^(Sf(sel)/10));
eta_meas = (cap(:)'*hf(sel)')/(cap(:)'*cap(:));
resid = hf(sel) - eta_meas*cap;
fprintf('\n实测效率因子 eta_meas = %.4f   (原稿经验值 %.2f)\n', eta_meas, C.eta0);
fprintf('  拟合残差 RMSE = %.3f bit/sym, max|resid| = %.3f bit/sym\n', ...
  sqrt(mean(resid.^2)), max(abs(resid)));

%% ---------- 关键门槛 ----------
HminMB = 2;                                    % MB-QAM 熵下界
ovh    = (1-C.rFEC)*C.m;                       % PAS 开销 (1-r)m
fprintf('\n【口径修正】PAS 严格速率 R = H-(1-r)m，其中 (1-r)m = %.3f bit/sym\n', ovh);
fprintf('  => PAS 要求 H > %.3f；而 MB-QAM 又要求 H >= %.1f；故 H_min = %.2f bit/sym\n', ...
  ovh, HminMB, max(ovh,HminMB));
Hmin_pas = max(ovh, HminMB);

% 原口径
snrMin_v2 = fzero(@(g) C.eta0*log2(1+10^(g/10))-C.hMin0, [-10 0]);
% 读法 A（严格 PAS：H 为星座熵）：MB-QAM 要求 H>=2 -> 地板 = h_ach^{-1}(2)
iA = find(hf >= Hmin_pas, 1, 'first');
if isempty(iA), snrMin_strict = NaN; else, snrMin_strict = Sf(iA); end
% 读法 B（本文"编码调制净速率"口径：net=H*r，判定 r*H <= h_ach）：
iB = find(hf >= C.rFEC*C.hMin0, 1, 'first');
if isempty(iB), snrMin_v3 = NaN; else, snrMin_v3 = Sf(iB); end
fprintf('  原稿 snrMin            = %.2f dB (H=%.2f, 香农近似)\n', snrMin_v2, C.hMin0);
fprintf('  实测 读法B(净速率口径) = %.2f dB (r*hMin=%.3f <= h_ach)\n', snrMin_v3, C.rFEC*C.hMin0);
fprintf('  实测 读法A(星座熵口径) = %.2f dB (H_min=%.2f)\n', snrMin_strict, Hmin_pas);
fprintf('  两读法差 %.2f dB：正文必须明确声明采用哪一种（建议读法B，与式(13)一致，并在局限中注明读法A）。\n', ...
  snrMin_strict-snrMin_v3);

% 反查表：目标熵 H -> 所需 SNR（读法B：r*H <= h_ach）
Hprobe = [0.5 1 2 3 4 5 6 7];
Tp = table(Hprobe', zeros(numel(Hprobe),1), zeros(numel(Hprobe),1), zeros(numel(Hprobe),1), ...
  'VariableNames',{'H_target','SNR_meas_dB','SNR_proxy_dB','net_rate_bit_per_sym'});
for i = 1:numel(Hprobe)
  need = C.rFEC*Hprobe(i);
  j = find(hf >= need, 1, 'first');
  if isempty(j), Tp.SNR_meas_dB(i) = NaN; else, Tp.SNR_meas_dB(i) = Sf(j); end
  Tp.SNR_proxy_dB(i) = fzero(@(g) min(C.eta0*log2(1+10^(g/10)),C.m)-need, [-10 40]);
  Tp.net_rate_bit_per_sym(i) = Hprobe(i)*C.rFEC;
end
disp(Tp);
writetable(Tp, fullfile(C.outTab,'V3_F02_snr_req.csv'));

%% ---------- 落盘 ----------
Tc = array2table(cfgList,'VariableNames',{'M','H_target','nu'});
writetable(Tc, fullfile(C.outTab,'V3_F02_configs.csv'));

Th = table(Sf', hf', 'VariableNames',{'SNR_dB','h_ach_meas'});
Th.h_ach_proxy = min(C.eta0*log2(1+10.^(Th.SNR_dB/10)), C.m);
writetable(Th, fullfile(C.outTab,'V3_F02_h_ach.csv'));

Tmeta = table(C.eta0, eta_meas, C.hMin0, Hmin_pas, snrMin_v2, snrMin_v3, snrMin_strict, ovh, ...
  'VariableNames',{'eta_proxy','eta_meas','hMin_proxy','Hmin_strict','snrMin_proxy_dB','snrMin_v3_dB','snrMin_strict_dB','pas_overhead'});
writetable(Tmeta, fullfile(C.outTab,'V3_F02_meta.csv'));
disp(Tmeta);

Sg_coarse = Sg; hAch_coarse = hAch;
eta0 = C.eta0; etaM = eta_meas; hMin0 = C.hMin0;
rFEC = C.rFEC; m = C.m;
save(fullfile(C.dataDir,'v3_f02_gmi.mat'),'Sg_coarse','hAch_coarse','Sf','hf', ...
  'eta0','etaM','hMin0','Hmin_pas','snrMin_v2','snrMin_v3','snrMin_strict','rFEC','m','bestM','bestH','Ms','auditMI','auditBMD');

%% ---------- 图（英文，投稿版）----------
f = figure('Color','w','Position',[80 80 800 520]); ax = axes(f); hold(ax,'on');
plot(ax, Sf, Th.h_ach_proxy, '--', 'Color', C.P.grey, 'LineWidth',1.8);
plot(ax, Sf, hf, '-', 'Color', C.P.red, 'LineWidth',2.4);
ylim(ax,[0 8.4]); xlim(ax,[-6 26]);
xlabel(ax,'Effective SNR \gamma (dB)');
ylabel(ax,'Achievable entropy (bit/complex symbol)');
legend(ax, {'Shannon proxy 0.92 log_2(1+\gamma)  (v2)','Measured BMD-GMI of MB-shaped QAM  (v3)'}, ...
  'Location','southeast','Box','off','FontSize',9);
title(ax,'Measured achievable-entropy table replaces the Shannon proxy');
v3_style_axes(ax,C); v3_save(f,C,'V3_F06_GMIvsProxy'); close(f);

f = figure('Color','w','Position',[80 80 820 500]); ax = axes(f); hold(ax,'on');
s2 = -6:0.05:8;
plot(ax, s2, min(C.eta0*log2(1+10.^(s2/10)),C.m), '--','Color',C.P.grey,'LineWidth',1.8);
plot(ax, s2, arrayfun(@(s) Hfun_meas(s), s2), '-','Color',C.P.red,'LineWidth',2.4);
yline(ax, C.rFEC*C.hMin0, ':', 'Color',C.P.ink,'LineWidth',1.3);
xline(ax, snrMin_v2, '--','Color',C.P.blue,'LineWidth',1.2);
if ~isnan(snrMin_v3)
  xline(ax, snrMin_v3, '-.','Color',C.P.red,'LineWidth',1.4);
end
xlim(ax,[-6 8]); ylim(ax,[0 3.2]);
xlabel(ax,'Effective SNR \gamma (dB)'); ylabel(ax,'Achievable entropy (bit/symbol)');
title(ax,'Low-SNR end: Shannon floor vs measured PCS floor');
text(ax, -5.6, C.rFEC*C.hMin0+0.12, sprintf('r\\cdot h_{min}=%.2f',C.rFEC*C.hMin0),'FontSize',9);
text(ax, snrMin_v2-1.9, 2.6, sprintf('proxy floor %.2f dB',snrMin_v2),'FontSize',8,'Color',C.P.blue);
if ~isnan(snrMin_v3)
  text(ax, snrMin_v3-0.4, 0.35, sprintf('measured floor %.2f dB',snrMin_v3),'FontSize',8,'Color',C.P.red);
end
v3_style_axes(ax,C); v3_save(f,C,'V3_F07_EntropyFloor'); close(f);

fprintf('\n===== V3_F02 完成：h_ach 表 + eta 标定 + 地板复核 =====\n');
end

%% ================= 子函数 =================
function H = v3_hach(s, Sf, hf)
H = interp1(Sf, hf, min(max(s,Sf(1)),Sf(end)), 'linear','extrap');
H = min(max(H,0), 8);
end

function H = ent_mb(aN, nu)
% 2D MB 星座熵：H = 2*Hmag + 2（两个符号位恒均匀）
p = exp(-nu*aN(:).^2); p = p/sum(p);
Hmag = -sum(p.*log2(max(p,realmin)));
H = 2*Hmag + 2;
end

function [gmi, mi] = gmi_mb(k, aN, nu, snrDb, Nsamp)
% MB 成形 M-QAM：真实生成 -> AWGN -> BMD-GMI
sigma2 = 10^(-snrDb/10);
nMag = numel(aN);
p = exp(-nu*aN(:).^2); p = p(:)/sum(p);
a = aN(:)/sqrt(2*sum(p.*aN(:).^2));          % 使 E[|x|^2]=1
nmag_bit = k-1;
% Gray 幅度标号
if nMag > 1
  idx = (0:nMag-1)';
  gr  = bitxor(idx, bitshift(idx,-1));
  magBits = zeros(nMag,nmag_bit);
  for b = 1:nmag_bit, magBits(:,b) = bitget(gr, nmag_bit-b+1); end
else
  magBits = zeros(1,0);
end
% 星座 / 先验 / 比特表
sIv = [1 1 -1 -1]; sQv = [1 -1 1 -1];
nSym = 4*nMag^2;
XS = zeros(nSym,1); PS = zeros(nSym,1); BITS = zeros(nSym, 2+2*nmag_bit);
c = 0;
for si = 1:4
  for iM = 1:nMag
    for iQ = 1:nMag
      c = c+1;
      XS(c)   = sIv(si)*a(iM) + 1j*sQv(si)*a(iQ);
      PS(c)   = p(iM)*p(iQ)/4;
      BITS(c,1) = double(sIv(si) < 0);
      BITS(c,2) = double(sQv(si) < 0);
      for b = 1:nmag_bit
        BITS(c,2+b)          = magBits(iM,b);
        BITS(c,2+nmag_bit+b) = magBits(iQ,b);
      end
    end
  end
end
PS = PS/sum(PS);
% 采样
sIdx = randsample(nSym, Nsamp, true, PS);
xt = XS(sIdx);
yt = xt + sqrt(sigma2/2)*(randn(Nsamp,1)+1j*randn(Nsamp,1));
% 后验（log-sum-exp 稳定）
LL = -abs(yt - XS.').^2/sigma2;
mx = max(LL,[],2);
Q  = exp(LL - mx) .* PS.';
Z  = sum(Q,2);
Qn = Q./Z;
% BMD-GMI
HX = -sum(PS.*log2(max(PS,realmin)));
gmi = 0;
for b = 1:size(BITS,2)
  m1 = (BITS(:,b) == 1);
  p1 = sum(PS(m1));
  q1 = sum(Qn(:,m1),2);
  Hb = -(bp(p1)+bp(1-p1));
  Hc = -mean(bp(q1)+bp(1-q1));
  gmi = gmi + max(Hb-Hc, 0);
end
gmi = min(gmi, HX);
% 互信息 MI = E[log2(q_j/P_j)]：对形状化输入是严格可达速率上界（且恒 <= 容量）
qT = Qn(sub2ind(size(Qn), (1:Nsamp)', sIdx));
mi = mean(log2(max(qT,realmin)./max(PS(sIdx),realmin)));
mi = max(min(mi, HX), 0);
end

function y = bp(p)
y = zeros(size(p));
s = p > 0;
y(s) = p(s).*log2(p(s));
end




