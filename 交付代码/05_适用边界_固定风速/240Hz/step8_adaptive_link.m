function step8_adaptive_link()
% =========================================================================
% 【期刊仿真 物理金标准 · Step8】不确定度驱动自适应链路（离散 MCS 版）
% 载入 Step4 五网络集成 -> 每帧 muPred(集成均值)、sigPred(集成间标准差,dB)。
% 方法：
%   Persistence ：gamma = 上一帧 SNR
%   Fixed       ：固定 MCS(门限8, rate1.5)
%   GRU         ：gamma = muPred
%   GRU-BO      ：gamma = muPred - margin0 - kBO*sigPred（kBO 在【验证集】标定）
%   Genie       ：gamma = 真实当前帧 SNR（性能上界）
%
% 【v2 口径修正】失败按“门限”严格拆成三层，命名与 Step8b 完全对齐：
%   hardOutage ：真实 SNR < snrHard（接收机失锁/同步丢失的绝对门限），
%                任何调制、任何方法都无能为力 —— 纯物理地板，各方法【相同】
%   mcsOutage  ：snrHard <= SNR < 最低 MCS 门限(+3dB)，信号还在但离散 MCS
%                无档可用 —— 只依赖真实信道，各方法【相同】
%   predMismatch：SNR >= +3dB（物理可发）却失败 = 预测过高冒进(mismatchOut)
%                或预测过低主动放弃(mismatchUnav) —— 源于预测偏差，
%                预测越准越低；Genie 此项 = 0
% 有效吞吐 throughput：成功帧计所选速率，失败/不发帧计 0。
% totalfail = hardOutage + mcsOutage + predMismatch。
% 注：snrHard 为仿真占位（取 -10dB），硬件阶段用实测接收机失锁门限标定。
% 产出：step8_adaptive.csv、step8_adaptive.png、step8_adaptive.mat
% =========================================================================
clear; clc;
dsDir='D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\修改V3\11月25日\固定风速\240Hz\step03_数据集';
s4Dir='D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\修改V3\11月25日\固定风速\240Hz\step04_训练GRU';
outDir='D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\修改V3\11月25日\固定风速\240Hz\step08_自适应闭环';
S=load(fullfile(dsDir,'gru_dataset_phys.mat')); D=S.D;
G=load(fullfile(s4Dir,'step4_gru_pred.mat'));
if isfield(G,'nets'), nets=G.nets; else
  nets=cell(1,G.nSeed);
  for s=1:G.nSeed, T=load(fullfile(s4Dir,sprintf('seed%d.mat',s))); nets{s}=T.net; end
end
mu=D.normMu; sd=D.normSd; W=D.W; levels=D.levels; nL=numel(levels);

%% ---------- MCS 表（AWGN近似，投稿前用NGMI标定） ----------
mcsThr=[3 6 8 10 13 16 19 24];
mcsRate=[.5 1 1.5 2 3 4 4.5 6];
margin0=.5; fixedThr=8;
snrHard=-10;                 % 接收机失锁绝对门限（仿真占位，硬件实测标定）

%% ---------- 集成预测函数（val/test 通用） ----------
ens=@(Xc) deal_ens(Xc,nets,sd,mu);

%% ---------- 在【验证集】标定 kBO（只看预测失配；不碰 test） ----------
[muV,sigV]=ens(D.val.Xcell);
trueV=D.val.y*sd+mu;
kBOlist=[0 .5 1 1.5 2 2.5 3];
failV=zeros(size(kBOlist));
for j=1:numel(kBOlist)
  gV=muV-margin0-kBOlist(j)*sigV;
  f=0;
  for i=1:numel(trueV)
    [~,~,~,aO,aU]=decide(gV(i),trueV(i),mcsThr,mcsRate,snrHard);
    f=f+aO+aU;                 % hard/mcs 与 kBO 无关，只对失配寻优
  end
  failV(j)=f/numel(trueV);
end
[~,jOpt]=min(failV); kBO=kBOlist(jOpt);
fprintf('val 标定 kBO=%.1f（val 预测失配=%.3f%%）\n',kBO,100*min(failV));

%% ---------- 测试集集成预测 ----------
n=numel(D.test.y);
[muPred,sigPred]=ens(D.test.Xcell);
trueDb=D.test.y*sd+mu;
persDb=D.test.X(:,W)*sd+mu;

methods={'Persistence','Fixed','GRU','GRU-BO','Genie'}; nM=numel(methods);
gamma=zeros(n,nM);
gamma(:,1)=persDb;
gamma(:,2)=fixedThr;
gamma(:,3)=muPred;
gamma(:,4)=muPred-margin0-kBO*sigPred;
gamma(:,5)=trueDb;

rate=zeros(n,nM); hard=zeros(n,nM); mcs=zeros(n,nM);
aOut=zeros(n,nM); aUnav=zeros(n,nM);
for m=1:nM
  for i=1:n
    [rate(i,m),hard(i,m),mcs(i,m),aOut(i,m),aUnav(i,m)]= ...
      decide(gamma(i,m),trueDb(i),mcsThr,mcsRate,snrHard);
  end
end

%% ---------- 分档汇总 ----------
tp=zeros(nL,nM); ho=zeros(nL,nM); mo=zeros(nL,nM);
mmv=zeros(nL,nM); tf=zeros(nL,nM);
for li=1:nL
  sel=D.test.lid==li;
  tp(li,:)=mean(rate(sel,:),1);
  ho(li,:)=100*mean(hard(sel,:),1);
  mo(li,:)=100*mean(mcs(sel,:),1);
  mmv(li,:)=100*mean(aOut(sel,:)+aUnav(sel,:),1);
  tf(li,:)=ho(li,:)+mo(li,:)+mmv(li,:);
end
rows={};
for li=1:nL
  for m=1:nM
    rows(end+1,:)={levels{li},methods{m},tp(li,m),ho(li,m),mo(li,m),mmv(li,m),tf(li,m)}; %#ok<AGROW>
  end
end
T=table(rows(:,1),rows(:,2),cell2mat(rows(:,3)),cell2mat(rows(:,4)),cell2mat(rows(:,5)), ...
  cell2mat(rows(:,6)),cell2mat(rows(:,7)),'VariableNames',{'level','method','throughput', ...
  'hardOutagePct','mcsOutagePct','predMismatchPct','totalfailPct'});
disp(T);
if ~exist(outDir,'dir'); mkdir(outDir); end
writetable(T,fullfile(outDir,'step8_adaptive.csv'));
save(fullfile(outDir,'step8_adaptive.mat'),'tp','ho','mo','mmv','tf','methods','levels','kBO','snrHard');

%% ---------- 图 ----------
% NPG: Persistence浅蓝 Fixed卡其 GRU浅橙 GRU-BO红(主角) Genie深蓝(上界)
cols=[0.302 0.733 0.835;0.690 0.612 0.522;0.953 0.608 0.498;0.902 0.294 0.208;0.235 0.329 0.533];
f=figure('Color','w','Position',[100 100 1250 480]);
ax1=subplot(1,2,1);
b1=bar(ax1,categorical(levels,levels),mmv,0.9);
for m=1:nM; b1(m).FaceColor=cols(m,:); end
grid(ax1,'on'); ax1.GridAlpha=.15; set(ax1,'Toolbar',[]);
ylabel(ax1,'预测失配率 (%)'); title(ax1,'预测失配（预测偏差导致；Genie=0）');
legend(ax1,methods,'Location','northwest');

ax2=subplot(1,2,2);
b2=bar(ax2,categorical(levels,levels),tp,0.9);
for m=1:nM; b2(m).FaceColor=cols(m,:); end
grid(ax2,'on'); ax2.GridAlpha=.15; set(ax2,'Toolbar',[]);
ylabel(ax2,'有效吞吐 (相对速率)'); title(ax2,'有效吞吐量（失败计0）');
exportgraphics(f,fullfile(outDir,'step8_adaptive.png'),'Resolution',150);

fprintf('\n硬中断地板 snrHard=%d dB（各方法相同）: weak %.1f%% mod %.1f%% strong %.1f%% very %.1f%%。\n', ...
  snrHard,ho(1,1),ho(2,1),ho(3,1),ho(4,1));
fprintf('离散MCS不可服务(+3dB门限,各方法相同): strong %.1f%% very %.1f%%。\n',mo(3,1),mo(4,1));
fprintf('预测失配 strong: Persistence %.1f%% -> GRU %.1f%% (Genie 0)。\n',mmv(3,1),mmv(3,3));
fprintf('预测失配 very  : Persistence %.1f%% -> GRU %.1f%% (Genie 0)。\n',mmv(4,1),mmv(4,3));
disp('Step8 完成，进入 Step9。');
end

function [muP,sigP]=deal_ens(Xc,nets,sd,mu)
pp=zeros(numel(Xc),numel(nets));
for s=1:numel(nets)
  pp(:,s)=predict(nets{s},Xc)*sd+mu;
end
muP=mean(pp,2); sigP=std(pp,0,2);
end

function [rate,hardOut,mcsOut,mismatchOut,mismatchUnav]=decide(gamma,trueDb,thr,rates,snrHard)
hardOut=0; mcsOut=0; mismatchOut=0; mismatchUnav=0; rate=0;
if trueDb<snrHard
  hardOut=1; return;            % 物理硬中断（接收机失锁），任何方法无能为力
end
if trueDb<thr(1)
  mcsOut=1; return;             % 信号在、但低于最低离散 MCS 档(+3)，无档可用
end
k=find(thr<=gamma,1,'last');
if isempty(k)
  mismatchUnav=1;               % 物理可发，但预测过低主动放弃
elseif trueDb<thr(k)
  mismatchOut=1;                % 预测过高，冒进选错
else
  rate=rates(k);                % 成功
end
end



