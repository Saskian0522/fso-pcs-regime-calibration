function step8d_k_sensitivity()
% =========================================================================
% 【Step8d】GRU-BO 退避系数 k 敏感性扫描
% 在 step8b 基础上，固定其他参数，扫 k = 0:0.5:5，观察：
%   - 净吞吐率随 k 的变化
%   - NGMI 违反率随 k 的变化
%   - 总失败率随 k 的变化
% 分 weak/moderate/strong/very_strong 四档输出。
% 产出：step8d_k_sensitivity.csv + step8d_k_sensitivity.png
% =========================================================================
clear; clc;
dsDir='D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\修改V3\11月25日\固定风速\step03_数据集';
s4Dir='D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\修改V3\11月25日\固定风速\step04_训练GRU';
outDir='D:\ZK-GRU-FSO\stage1\matlab\期刊仿真_物理金标准\修改V3\11月25日\固定风速\step08d_k敏感性';
S=load(fullfile(dsDir,'gru_dataset_phys.mat')); D=S.D;
G=load(fullfile(s4Dir,'step4_gru_pred.mat')); nets=G.nets;
mu=D.normMu; sd=D.normSd; W=D.W; levels=D.levels; nL=numel(levels);

%% ---------- PCS 参数（与 step8b 完全一致） ----------
m=8; eta=.92; rFEC=1/1.2; hMin=.5;
margin=.5; snrHard=-10;
Hfun=@(g) eta.*log2(1+10.^(g/10));
snrMin=fzero(@(g) Hfun(g)-hMin,[-10 0]);
fprintf('PCS: snrMin=%.2f dB, snrHard=%d dB\n', snrMin, snrHard);

%% ---------- 测试集集成预测（与 step8b 一致） ----------
n=numel(D.test.y);
[muPred,sigPred]=deal_ens(D.test.Xcell,nets,sd,mu);
trueDb=D.test.y*sd+mu;
lid=D.test.lid;

%% ---------- 扫 k ----------
kList = 0:0.5:5;
nK = numel(kList);
% 存储：档 × k
tp_k  = zeros(nL, nK);  % 净吞吐
ng_k  = zeros(nL, nK);  % NGMI违反率(%)
tf_k  = zeros(nL, nK);   % 总失败率(%)
uv_k  = zeros(nL, nK);   % 主动不发率(%)

for ki = 1:nK
    k = kList(ki);
    gamma = muPred - margin - k*sigPred;   % BO 退避后的决策SNR
    netRate=zeros(n,1); hard=zeros(n,1); pcs=zeros(n,1);
    viol=zeros(n,1); unav=zeros(n,1);
    for i=1:n
        [netRate(i),hard(i),pcs(i),viol(i),unav(i)] = ...
            pcs_decide(gamma(i), trueDb(i), Hfun, hMin, m, rFEC, snrHard);
    end
    for li = 1:nL
        sel = lid==li;
        tp_k(li,ki) = mean(netRate(sel));
        ng_k(li,ki) = 100*mean(viol(sel));
        uv_k(li,ki) = 100*mean(unav(sel));
        tf_k(li,ki) = 100*mean(hard(sel)+pcs(sel)+viol(sel)+unav(sel));
    end
    fprintf('k=%.1f done: tp=[%.3f %.3f %.3f %.3f], ng=[%.1f %.1f %.1f %.1f]\n', ...
        k, tp_k(:,ki), ng_k(:,ki));
end

%% ---------- 输出 CSV ----------
if ~exist(outDir,'dir'); mkdir(outDir); end
rows={};
for li=1:nL
    for ki=1:nK
        rows(end+1,:) = {levels{li}, kList(ki), tp_k(li,ki), ng_k(li,ki), uv_k(li,ki), tf_k(li,ki)}; %#ok<AGROW>
    end
end
T = table(rows(:,1), cell2mat(rows(:,2)), cell2mat(rows(:,3)), ...
          cell2mat(rows(:,4)), cell2mat(rows(:,5)), cell2mat(rows(:,6)), ...
    'VariableNames', {'level','k','netThroughput','ngmiViolPct','unavailPct','totalFailPct'});
writetable(T, fullfile(outDir,'step8d_k_sensitivity.csv'));
disp(T);

%% ---------- 画图 ----------
% Nature 配色
cWeak = [0.34 0.71 0.92];   % 浅蓝
cMod  = [0.00 0.62 0.45];   % 绿
cStr  = [0.83 0.37 0.00];   % 橙
cVery = [0.80 0.10 0.10];   % 红
cols = [cWeak; cMod; cStr; cVery];
mkrs = ['o','s','^','d'];

f = figure('Color','w','Position',[100 100 1400 500]);

% 左图：净吞吐 vs k
subplot(1,2,1); hold on; grid on;
for li=1:nL
    plot(kList, tp_k(li,:), '-', 'Color', cols(li,:), ...
         'Marker', mkrs(li), 'MarkerSize',7, 'LineWidth',1.8, ...
         'DisplayName', levels{li});
end
xlabel('退避系数 k (\gamma = \mu - margin - k\sigma)');
ylabel('净吞吐率 (bits/symbol)');
title('净吞吐 vs 退避系数 k');
legend('Location','best');
set(gca,'FontSize',11);

% 右图：NGMI违反率 vs k
subplot(1,2,2); hold on; grid on;
for li=1:nL
    plot(kList, ng_k(li,:), '-', 'Color', cols(li,:), ...
         'Marker', mkrs(li), 'MarkerSize',7, 'LineWidth',1.8, ...
         'DisplayName', levels{li});
end
xlabel('退避系数 k');
ylabel('NGMI 违反率 (%)');
title('NGMI 违反率 vs 退避系数 k');
legend('Location','best');
set(gca,'FontSize',11);

sgtitle('GRU-BO 退避系数 k 敏感性扫描（step8d）','FontSize',13,'FontWeight','bold');
exportgraphics(f, fullfile(outDir,'step8d_k_sensitivity.png'),'Resolution',200);
fprintf('\n完成。输出目录: %s\n', outDir);
end

% ========== 复用 step8b 的函数 ==========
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
    hardOut=1; return;
end
if Hfun(t)<hMin
    pcsOut=1; return;
end
if Hfun(g)<hMin
    unav=1; return;
end
hPick=min(Hfun(g),m);
if Hfun(t)<hPick
    viol=1;
else
    nr=hPick*rFEC;
end
end

