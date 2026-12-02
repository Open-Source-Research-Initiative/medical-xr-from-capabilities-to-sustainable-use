function plot_findings(folder)
% Two different denominators are labelled directly on their respective panels.
out = fullfile(folder,"matlab-results");
volume = readtable(fullfile(out,"publication-volume.csv"));
fullText = readtable(fullfile(folder,"volume","annual_counts.csv"),TextType="string");
volume = volume(ismember(volume.year,2021:2025),:);
readCounts = sortrows(fullText(fullText.stratum=="full_text_read" & ismember(fullText.year,2021:2025),:),"year");
wos = sortrows(fullText(fullText.stratum=="Web of Science_source_year" & ismember(fullText.year,2021:2025),:),"year");
assert(height(readCounts)==5 && height(wos)==5);
shares = readtable(fullfile(out,"headset-vendor-shares.csv"),TextType="string");
[found,ix] = ismember(["Meta";"HTC";"Microsoft"],shares.vendor);
assert(all(found));
top = [shares.early_pct(ix),shares.late_pct(ix)];
barValues = [top;100-sum(top,1)];
fig = figure(Visible="off",Color="white",Position=[80 80 1150 485]);
cleanup = onCleanup(@() close(fig));
tiles = tiledlayout(fig,1,2,TileSpacing="compact",Padding="loose");
ax = nexttile(tiles);
plot(ax,volume.year,volume.publications,"-o",Color=[0.05 .32 .42],LineWidth=2.3,MarkerFaceColor=[0.05 .32 .42]);
hold(ax,"on");
plot(ax,wos.year,wos.publications,"-s",Color=[.65 .32 .10],LineWidth=2.1,MarkerFaceColor=[.65 .32 .10]);
plot(ax,readCounts.year,readCounts.publications,"--^",Color=[.35 .39 .44],LineWidth=1.8,MarkerFaceColor=[.35 .39 .44]);
xlim(ax,[2020.8 2025.2]); xticks(ax,2021:2025); ylim(ax,[0 4500]);
ylabel(ax,"Publications"); xlabel(ax,"Publication year");
title(ax,"Research volume",FontWeight="bold");
legend(ax,["Collected inventory","Web of Science, source year","Substantive full-text reads"], ...
    Location="northwest",Box="off",FontSize=10);
grid(ax,"on"); ax.XGrid="off"; ax.FontSize=11; ax.FontName="Arial"; box(ax,"off");
ax2 = nexttile(tiles);
b = barh(ax2,barValues,"grouped");
b(1).FaceColor=[.58 .66 .69]; b(2).FaceColor=[.04 .38 .47];
b(1).EdgeColor="none"; b(2).EdgeColor="none";
yticks(ax2,1:4); yticklabels(ax2,["Meta","HTC","Microsoft","All other brands"]); ax2.YDir="reverse";
xlim(ax2,[0 61]); xticks(ax2,0:10:60); xlabel(ax2,"Share of publication–brand pairs (%)");
title(ax2,"Identifiable headset use",FontWeight="bold");
legend(ax2,["2021–22 (325 pairs)","2024–25 (656 pairs)"],Location="southeast",Box="off",FontSize=10);
grid(ax2,"on"); ax2.YGrid="off"; ax2.FontSize=11; ax2.FontName="Arial"; box(ax2,"off");
exportgraphics(fig,fullfile(out,"research-volume-and-headsets.png"),Resolution=160,BackgroundColor="white");
end
