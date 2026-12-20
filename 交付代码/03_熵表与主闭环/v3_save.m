function v3_save(fig, C, name)
% V3_SAVE  统一导出：300 dpi PNG + 矢量 PDF，并打印落盘路径
if ~exist(C.outFig,'dir'), mkdir(C.outFig); end
pngDir = fullfile(C.outFig,'png'); pdfDir = fullfile(C.outFig,'pdf');
if ~exist(pngDir,'dir'), mkdir(pngDir); end
if ~exist(pdfDir,'dir'), mkdir(pdfDir); end
exportgraphics(fig, fullfile(pngDir,[name '.png']), 'Resolution',300);
exportgraphics(fig, fullfile(pdfDir,[name '.pdf']), 'ContentType','vector');
fprintf('   [save] %s.png / .pdf\n', name);
end
