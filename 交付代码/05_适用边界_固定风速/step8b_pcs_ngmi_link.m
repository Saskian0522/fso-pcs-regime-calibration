function step8b_pcs_ngmi_link()
% =========================================================================
% 【期刊仿真 物理金标准 · Step8b】连续 PCS 自适应链路（熵 / NGMI 驱动）
% 与 Step8（离散 MCS 版）相互独立：本脚本体现概率星座整形的“连续速率”。
%
% 复用 Step4 GRU 集成预测 SNR；决策层换成 AWGN 理论“SNR -> 可达熵”连续曲线：
%   H(g) = eta * log2(1 + 10^(g/10))，封顶到 m（固定高阶 QAM，PCS 只调熵）
% 理论依据：AWGN 香农/GMI + Maxwell-Boltzmann 成形实现效率 eta；
%           hMin 对应 FEC 的 NGMI 工作门限（低于此熵 FEC 无法纠正/不发）。
% 【重要口径声明】Hfun 为 AWGN 理论近似，不含湍流+削峰失真；硬件阶段用
%   离线实测的 (目标熵 h, 所需 SNR / NGMI) 表直接替换 Hfun。
%
% 方法：
%   Persistence：gamma = 上一帧SNR - margin
%   Fixed      ：固定 SNR=8（固定熵）
%   GRU        ：gamma = muPred - margin
%   GRU-BO     ：gamma = muPred - margin - kBO*sigPred（kBO 在【验证集】标定）
%   Genie      ：gamma = 真实SNR（上界）
%
% 【v2 口径修正】与 Step8 完全对齐，失败按门限拆成四层：
%   hardOutage：t < snrHard（接收机失锁绝对门限，同 Step8 的 -10dB），
%               纯物理地板，各方法【相同】
%   pcsOutage ：snrHard <= t < snrMin（≈-3.4dB），信号在、但连 PCS 最低熵
%               都维持不了 —— 只依赖真实信道，各方法【相同】
%   unavail   ：PCS 物理可维持(H(t)>=hMin)，但 H(g)<hMin，预测过低主动不发
%   ngmiViol  ：可维持，预测冒进、真实 NGMI 越限
%   成功 netRate = hPick*rFEC。
% PCS 相对离散 MCS 的增益 = 把“可服务门限”从 +3dB(Step8) 拉到 snrMin(≈-3.4)。
% 产出：step8b_pcs.csv、step8b_pcs.png、step8b_pcs.mat
% =========================================================================
clear; clc;
dsDir='D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\修改V3\11月25日\固定风速\step03_数据集';
s4Dir='D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\修改V3\11月25日\固定风速\step04_训练GRU';
outDir='D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\修改V3\11月25日\固定风速\step08b_PCS连续自适应';
S=load(fullfile(dsDir,'gru_dataset_phys.mat')); D=S.D;
G=load(fullfile(s4Dir,'step4_gru_pred.mat')); nets=G.nets;
mu=D.normMu; sd=D.normSd; W=D.W; levels=D.levels; nL=numel(levels);

%% ---------- PCS 参数 ----------
m=8;                 % 固定 256-QAM，每复符号比特上限
eta=.92;             % MB 成形相对香农的实现效率（硬件以实测 NGMI 标定）
rFEC=1/1.2;          % FEC 码率（20% 开销）
hMin=.5;             % FEC/NGMI 最低工作熵（bits/symbol）
margin=.5; fixedSnr=8;
snrHard=-10;         % 接收机失锁绝对门限（与 Step8 一致，硬件实测标定）
Hfun=@(g) eta.*log2(1+10.^(g/10));     % 可达 GMI/熵（连续，AWGN近似）
snrMin=fzero(@(g) Hfun(g)-hMin,[-10 0]);
fprintf('PCS: m=%d eta=%.2f FEC码率=%.3f hMin=%.2f -> PCS最低工作SNR=%.2f dB；硬中断门限=%d dB\n',...
  m,eta,rFEC,hMin,snrMin,snrHard);

%% ---------- 在【验证集】标定 kBO（只看失配；不碰 test） ----------
[muV,sigV]=deal_ens(D.val.Xcell,nets,sd,mu);
trueV=D.val.y*sd+mu;
kBOlist=[0 .5 1 1.5 2 2.5 3];
failV=zeros(size(kBOlist));
for j=1:numel(kBOlist)
  gV=muV-margin-kBOlist(j)*sigV;
  f=0;
  for i=1:numel(trueV)
    [~,~,~,v,u]=pcs_decide(gV(i),trueV(i),Hfun,hMin,m,rFEC,snrHard);
    f=f+v+u;                  % hard/pcs 与 kBO 无关，只对失配寻优
  end
  failV(j)=f/numel(trueV);
end
[~,jOpt]=min(failV); kBO=kBOlist(jOpt);
fprintf('val 标定 kBO=%.1f（val 预测失配=%.3f%%）\n',kBO,100*min(failV));

%% ---------- 测试集集成预测 ----------
n=numel(D.test.y);
[muPred,sigPred]=deal_ens(D.test.Xcell,nets,sd,mu);
trueDb=D.test.y*sd+mu;
persDb=D.test.X(:,W)*sd+mu;

methods={'Persistence','Fixed','GRU','GRU-BO','Genie'}; nM=numel(methods);
gamma=zeros(n,nM);
gamma(:,1)=persDb-margin;   % Persistence 同样扣裕量（与 GRU 公平）
gamma(:,2)=fixedSnr;
gamma(:,3)=muPred-margin;
gamma(:,4)=muPred-margin-kBO*sigPred;
gamma(:,5)=trueDb;          % Genie 用真实值（上界）

netRate=zeros(n,nM); hard=zeros(n,nM); pcs=zeros(n,nM);
viol=zeros(n,nM); unav=zeros(n,nM);
for mm=1:nM
  for i=1:n
    [netRate(i,mm),hard(i,mm),pcs(i,mm),viol(i,mm),unav(i,mm)]= ...
      pcs_decide(gamma(i,mm),trueDb(i),Hfun,hMin,m,rFEC,snrHard);
  end
end

%% ---------- 分档汇总 ----------
tp=zeros(nL,nM); ho=zeros(nL,nM); po=zeros(nL,nM);
vl=zeros(nL,nM); uv=zeros(nL,nM); tf=zeros(nL,nM);
for li=1:nL
  sel=D.test.lid==li;
  tp(li,:)=mean(netRate(sel,:),1);
  ho(li,:)=100*mean(hard(sel,:),1);
  po(li,:)=100*mean(pcs(sel,:),1);
  vl(li,:)=100*mean(viol(sel,:),1);
  uv(li,:)=100*mean(unav(sel,:),1);
  tf(li,:)=ho(li,:)+po(li,:)+vl(li,:)+uv(li,:);
end
rows={};
for li=1:nL
  for mm=1:nM
    rows(end+1,:)={levels{li},methods{mm},tp(li,mm),ho(li,mm),po(li,mm),vl(li,mm),uv(li,mm),tf(li,mm)}; %#ok<AGROW>
  end
end
T=table(rows(:,1),rows(:,2),cell2mat(rows(:,3)),cell2mat(rows(:,4)),cell2mat(rows(:,5)), ...
  cell2mat(rows(:,6)),cell2mat(rows(:,7)),cell2mat(rows(:,8)),'VariableNames',{'level','method', ...
  'netThroughput','hardOutagePct','pcsOutagePct','ngmiViolPct','unavailPct','totalFailPct'});
disp(T);
if ~exist(outDir,'dir'); mkdir(outDir); end
writetable(T,fullfile(outDir,'step8b_pcs.csv'));
save(fullfile(outDir,'step8b_pcs.mat'),'tp','ho','po','vl','uv','tf','methods', ...
  'levels','snrMin','snrHard','Hfun','kBO');

%% ---------- 图（3 栏：净吞吐 / NGMI越限 / 理论曲线） ----------
% NPG: Persistence浅蓝 Fixed卡其 GRU浅橙 GRU-BO红(主角) Genie深蓝(上界)
cols=[0.302 0.733 0.835;0.690 0.612 0.522;0.953 0.608 0.498;0.902 0.294 0.208;0.235 0.329 0.533];
f=figure('Color','w','Position',[100 100 1500 430]);

ax1=subplot(1,3,1);
b1=bar(ax1,categorical(levels,levels),tp,0.9);
for mm=1:nM; b1(mm).FaceColor=cols(mm,:); end
grid(ax1,'on'); ax1.GridAlpha=.15; set(ax1,'Toolbar',[]);
ylabel(ax1,'净吞吐 (bits/复符号)'); title(ax1,'连续净吞吐量');

ax2=subplot(1,3,2);
b2=bar(ax2,categorical(levels,levels),vl,0.9);
for mm=1:nM; b2(mm).FaceColor=cols(mm,:); end
grid(ax2,'on'); ax2.GridAlpha=.15; set(ax2,'Toolbar',[]);
ylabel(ax2,'NGMI 越限率 (%)'); title(ax2,'NGMI 越限（Genie=0）');
legend(ax2,methods,'Location','northwest');

ax3=subplot(1,3,3);
gg=linspace(-12,30,500);
plot(ax3,gg,min(Hfun(gg),m),'Color',cols(5,:),'LineWidth',1.8); hold(ax3,'on');
xline(ax3,snrMin,'--',sprintf('PCS门限 %.1f dB',snrMin),'Color',[.4 .4 .4]);
xline(ax3,snrHard,':',sprintf('硬中断 %d dB',snrHard),'Color',[.6 .2 .2]);
yline(ax3,m,':','Color',[.5 .5 .5]);
grid(ax3,'on'); ax3.GridAlpha=.15; set(ax3,'Toolbar',[]);
xlabel(ax3,'SNR (dB)'); ylabel(ax3,'可达熵 (bits/符号)');
title(ax3,'PCS 理论 SNR→可达熵（AWGN近似）');

exportgraphics(f,fullfile(outDir,'step8b_pcs.png'),'Resolution',150);
fprintf('\n硬中断地板(各方法相同): strong %.1f%% very %.1f%%。\n',ho(3,1),ho(4,1));
fprintf('连续PCS不可服务(%.1fdB门限): strong %.1f%% very %.1f%%；对照离散MCS(+3dB)见Step8。\n',...
  snrMin,po(3,1),po(4,1));
fprintf('连续PCS strong 净吞吐: Pers %.2f -> GRU %.2f -> GRU-BO %.2f (Genie %.2f) bits/sym。\n',...
  tp(3,1),tp(3,3),tp(3,4),tp(3,5));
fprintf('连续PCS very   净吞吐: Pers %.2f -> GRU %.2f -> GRU-BO %.2f (Genie %.2f) bits/sym。\n',...
  tp(4,1),tp(4,3),tp(4,4),tp(4,5));
disp('Step8b 完成。');
end

function [muP,sigP]=deal_ens(Xc,nets,sd,mu)
pp=zeros(numel(Xc),numel(nets));
for s=1:numel(nets)
  pp(:,s)=predict(nets{s},Xc)*sd+mu;
end
muP=mean(pp,2); sigP=std(pp,0,2);
end

function [nr,hardOut,pcsOut,viol,unav]=pcs_decide(g,t,Hfun,hMin,m,rFEC,snrHard)
nr=0; hardOut=0; pcsOut=0; viol=0; unav=0;
if t<snrHard
  hardOut=1; return;            % 物理硬中断（接收机失锁），地板
end
if Hfun(t)<hMin
  pcsOut=1; return;            % snrHard<=t<snrMin，PCS 最低熵也维持不了
end
if Hfun(g)<hMin
  unav=1; return;              % 物理可维持，预测过低主动不发
end
hPick=min(Hfun(g),m);          % 连续目标熵
if Hfun(t)<hPick
  viol=1;                      % 预测冒进，NGMI 越限
else
  nr=hPick*rFEC;               % 成功，连续净速率
end
end

