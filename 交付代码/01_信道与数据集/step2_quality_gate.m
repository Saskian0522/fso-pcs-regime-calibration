function step2_quality_gate()
% =========================================================================
% 【期刊仿真 物理金标准 · Step2】数据质量门
% 逐实现读 Step1 的 <档>_impNN.mat 的 snrCoarse，
% 报 mean/std/min/中断率/fadeDur/τ；时间指标按实现分别算再平均，避免拼接边界。
% 判据：弱档中断<2%、中档<8%，中断率与 fadeDur 随 r0 严格单调。
% =========================================================================
clear; clc;close all;
base = 'D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\results\step01_物理信道';
outDir = 'D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\results\step02_质量门';
levels = {'weak','moderate','strong','very_strong'};
dtC = 16.67e-3; thr = 3;
nL = numel(levels);
lv=strings(nL,1); nimp=zeros(nL,1); nfrm=zeros(nL,1);
mn=zeros(nL,1); sd=zeros(nL,1); mnv=zeros(nL,1);
outage=zeros(nL,1); fade=zeros(nL,1); tau=zeros(nL,1);
for li = 1:nL
  dd = dir(fullfile(base,sprintf('%s_imp*.mat',levels{li})));
  allC=[]; tauK=[]; fadeK=[];
  for k = 1:numel(dd)
    S = load(fullfile(dd(k).folder,dd(k).name),'snrCoarse');
    c = S.snrCoarse(:);
    allC = [allC; c];                 %#ok<AGROW>
    tauK(end+1,1)  = tauest(c,dtC);       %#ok<AGROW>
    fadeK(end+1,1) = mean_run(c<thr,dtC); %#ok<AGROW>
  end
  lv(li)=levels{li}; nimp(li)=numel(dd); nfrm(li)=numel(allC);
  mn(li)=mean(allC); sd(li)=std(allC); mnv(li)=min(allC);
  outage(li)=100*mean(allC<thr);
  fade(li)=1000*mean(fadeK);
  tau(li)=1000*mean(tauK);
end
T = table(lv,nimp,nfrm,mn,sd,mnv,outage,fade,tau, ...
  'VariableNames',{'level','nImpl','frames','meanSNR','std_dB','minSNR','outagePct','fadeDur_ms','tau_ms'});
disp(T);
if ~exist(outDir,'dir'); mkdir(outDir); end
writetable(T,fullfile(outDir,'物理数据质量门.csv'));

%% 判据
c1 = outage(1)<2 && outage(2)<8;                  % 弱档基本不中断、中档可有少量浅深衰
c2 = outage(3)>outage(2) && outage(4)>outage(3); % 中断严格单调
c3 = fade(3)>=fade(2) && fade(4)>=fade(3);       % fadeDur 单调
fprintf('弱/中档阈值:%d | 中断单调:%d | fadeDur单调:%d\n',c1,c2,c3);
if c1&&c2&&c3; disp('Step2 物理质量门 PASS，进入 Step3。');
else; disp('Step2 物理质量门 FAIL，需检查 r0/风速/耦合。'); end
end

function m = mean_run(mask,dt)
mask = mask(:);
d = diff([0;mask;0]);
st = find(d==1); en = find(d==-1);
if isempty(st); m = 0; else m = mean(en-st)*dt; end
end

function t = tauest(x,dt)
x = x(:)-mean(x);
ac = xcorr(x,'normalized'); ac = ac(length(x):end);
ix = find(ac<exp(-1),1);
if isempty(ix); t = dt*length(x); else t = dt*ix; end
end
