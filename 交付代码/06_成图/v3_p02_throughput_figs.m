function v3_p02_throughput_figs()
% 为“高级净吞吐图”准备数据：① 逐帧净速率 CDF；② 增量瀑布
C  = v3_config();
S  = load(fullfile(C.dataDir,'v3_f05_final.mat'));
S4 = load(fullfile(C.dataDir,'v3_sigma_step4.mat'));
net = S.net; methods = S.methods; lv = S4.lidTe(:);
lvN = C.levelKeys;

% ① 逐帧净速率 → CSV（供 CDF / 分布图）
T = table(lv, net(:,1), net(:,2), net(:,3), net(:,4), net(:,5), ...
  'VariableNames', {'level','Fixed','Persistence','GRU','GRUBO','Genie'});
writetable(T, fullfile(C.outTab,'V3_P02_perframe_net.csv'));
fprintf('① 逐帧净速率已导出: %d 帧\n', height(T));

% ② 瀑布数据（总体）
g = mean(S.tp(:,5)); f = mean(S.tp(:,1)); gr = mean(S.tp(:,3)); bo = mean(S.tp(:,4));
rows = { 'Fixed',       0,        f;
         'GRU',         f,        gr - f;
         'GRU+back-off', gr,      bo - gr;
         'gap to Genie', bo,      g - bo;
         'Genie',       g,        0 };
T2 = cell2table(rows, 'VariableNames', {'stage','base','delta'});
writetable(T2, fullfile(C.outTab,'V3_P02_waterfall.csv'));
fprintf('\n② 瀑布：Fixed %.3f → GRU %.3f (+%.3f) → BO %.3f (+%.3f) → Genie %.3f (余 %.3f)\n', ...
        f, gr, gr-f, bo, bo-gr, g, g-bo);
end
