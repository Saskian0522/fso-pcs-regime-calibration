function v3_style_axes(ax, C)
% V3_STYLE_AXES  统一的期刊坐标轴风格
if nargin < 2, C = v3_config(); end
set(ax,'FontName','Arial','FontSize',10,'LineWidth',0.9,'Box','on','TickDir','out');
grid(ax,'on'); ax.GridAlpha = 0.15; ax.MinorGridAlpha = 0.08;
set(ax,'Toolbar',[]);
end
