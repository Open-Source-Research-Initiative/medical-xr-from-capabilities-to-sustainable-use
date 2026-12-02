function result = analyze_mix(folder, outputFolder, useAssignedConflicts)
% Estimate marker prevalence at publication level within a common source/route mix.
if nargin < 3, useAssignedConflicts = false; end
cells = readtable(fullfile(folder,"research-mix","stratum-counts.csv"),TextType="string");
markers = sortrows(readtable(fullfile(folder,"research-mix","markers.csv"),TextType="string"),"marker_index");
assert(all(cells.denominator>=cells.hits & cells.hits>=0));
cells = cells(cells.include_assigned_conflicts==double(useAssignedConflicts),:);
values = nan(height(markers),11);
for j = 1:height(markers)
    selected = cells(cells.marker_index==markers.marker_index(j),:);
    group = findgroups(selected.stratum);
    allN = accumarray([group,selected.era],selected.denominator,[max(group),2]);
    allHits = accumarray([group,selected.era],selected.hits,[max(group),2]);
    counts = sum(allN,1);
    hits = sum(allHits,1);
    common = all(allN>0,2);
    weights = sum(allN(common,:),2)/sum(allN(common,:),"all");
    crude = 100*hits./counts;
    adjusted = 100*weights'*(allHits(common,:)./allN(common,:));
    values(j,:) = [hits(1),counts(1),hits(2),counts(2),crude,diff(crude),adjusted, ...
        diff(adjusted),100*sum(allN(common,:),"all")/sum(counts)];
end
result = [markers(:,["characteristic","marker","population"]), ...
    array2table(values,VariableNames=["early_count","early_denominator","late_count","late_denominator", ...
    "early_pct","late_pct","raw_difference_pp","adjusted_early_pct","adjusted_late_pct", ...
    "adjusted_difference_pp","common_support_pct"])];
filename = "research-mix-contrasts.csv";
if useAssignedConflicts, filename = "research-mix-including-assigned-year-conflicts.csv"; end
writetable(result,fullfile(outputFolder,filename));
end
