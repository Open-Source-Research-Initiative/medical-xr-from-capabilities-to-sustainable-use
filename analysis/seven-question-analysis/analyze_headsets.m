function result = analyze_headsets(folder, outputFolder)
% Vendor shares are among distinct publication/vendor pairs with a use cue.
% Percentile ranges describe the stability of the detected collection.
cells = readtable(fullfile(folder,"vendor-pattern-counts.csv"),TextType="string");
assert(all(cells.count>0 & cells.count==floor(cells.count)) && sum(cells.count)==3431);
assert(height(unique(cells(:,["era","source","vendors"])))==height(cells));
namedCells = cells.vendors~="(none)";
assert(sum(cells.count(namedCells))==1538);
vendor = unique(split(join(cells.vendors(namedCells),"|"),"|"));
patterns = false(height(cells),numel(vendor));
for j = 1:numel(vendor)
    patterns(:,j) = contains("|"+cells.vendors+"|","|"+vendor(j)+"|");
end
% Expand exchangeable count cells for the original stratified bootstrap.
% The expansion retains co-occurrence and cell sizes but discards source row order.
cellIndex = repelem((1:height(cells))',cells.count);
used = double(patterns(cellIndex,:));
named = any(used,2);
eraMask = [cells.era(cellIndex)==1,cells.era(cellIndex)==2];
meta = find(vendor=="Meta");
assert(isscalar(meta));
[source,~,sourceIndex] = unique(cells.source(cellIndex));
assert(numel(source)==7);
nVendor = numel(vendor);
vendorCounts = zeros(2,nVendor);
fractionalCounts = zeros(2,nVendor);
stratumPairs = zeros(numel(source),2);
stratumMeta = zeros(numel(source),2);
stratumNamed = zeros(numel(source),2);
for e = 1:2
    rows = used(eraMask(:,e) & named,:);
    vendorCounts(e,:) = sum(rows,1);
    fractionalCounts(e,:) = sum(rows./sum(rows,2),1);
    for s = 1:numel(source)
        bySource = used(eraMask(:,e) & named & sourceIndex==s,:);
        stratumNamed(s,e) = size(bySource,1);
        stratumPairs(s,e) = sum(bySource,"all");
        stratumMeta(s,e) = sum(bySource(:,meta));
    end
end
assert(all(stratumNamed>0,"all"));
writeStrata = table(source,stratumNamed(:,1),stratumNamed(:,2), ...
    stratumPairs(:,1),stratumPairs(:,2),stratumMeta(:,1),stratumMeta(:,2), ...
    VariableNames=["source","named_early","named_late","pairs_early","pairs_late","meta_early","meta_late"]);
writetable(writeStrata,fullfile(outputFolder,"headsets-source-cells.csv"));
pairShare = vendorCounts./sum(vendorCounts,2);
fractionalShare = fractionalCounts./sum(fractionalCounts,2);
shares = table(vendor,vendorCounts(1,:)',vendorCounts(2,:)', ...
    100*pairShare(1,:)',100*pairShare(2,:)', ...
    100*fractionalShare(1,:)',100*fractionalShare(2,:)',VariableNames= ...
    ["vendor","early_pairs","late_pairs","early_pct","late_pct","early_fractional_pct","late_fractional_pct"]);
writetable(shares,fullfile(outputFolder,"headset-vendor-shares.csv"));
weights = sum(stratumPairs,2)/sum(stratumPairs,"all");
adjustedMeta = weights'*(stratumMeta./stratumPairs);
eligible = sum(eraMask,1);
detected = sum(eraMask & named,1);
metaReports = vendorCounts(:,meta)';
era = ["2021-22";"2024-25"];
bounds = table(era,eligible',detected',metaReports',100*(metaReports./eligible)', ...
    100*((metaReports+eligible-detected)./eligible)',VariableNames= ...
    ["era","eligible","named","meta_detected","minimum_percent","maximum_percent"]);
writetable(bounds,fullfile(outputFolder,"headset-missingness-bounds.csv"));
% Percentile analysis resamples entire named publications in each source/era.
% This preserves all brands in a paper and fixes observed cell sizes.
replicates = 5000;
% The historical draw counts preserve the original realization without
% retaining the publication order. Column indices follow the sorted labels above.
drawFile = fullfile(folder,"bootstrap-draw-counts.csv");
saved = readtable(drawFile,Delimiter=",",ReadVariableNames=true);
assert(isequal(saved.era,repelem((1:2)',replicates)));
assert(isequal(saved.replicate,repmat((1:replicates)',2,1)));
drawVendors = saved{:,compose("vendor_%d",1:nVendor)};
drawPairs = saved{:,compose("pairs_%d",1:numel(source))};
drawMeta = saved{:,compose("meta_%d",1:numel(source))};
assert(all(drawVendors>=0 & drawVendors==floor(drawVendors),"all"));
assert(all(drawPairs==floor(drawPairs) & drawMeta>=0 & drawMeta==floor(drawMeta),"all"));
assert(all(sum(drawVendors,2)==sum(drawPairs,2) & drawVendors(:,meta)==sum(drawMeta,2)));
archivedMeta = zeros(replicates,2);
archivedHHI = zeros(replicates,2);
archivedStandardMeta = zeros(replicates,2);
for e = 1:2
    rows = saved.era==e;
    assert(all(drawPairs(rows,:)>=stratumNamed(:,e)' & drawMeta(rows,:)<=stratumNamed(:,e)',"all"));
    share = drawVendors(rows,:)./sum(drawVendors(rows,:),2);
    archivedMeta(:,e) = 100*share(:,meta);
    archivedHHI(:,e) = 10000*sum(share.^2,2);
    for s = 1:numel(source)
        archivedStandardMeta(:,e) = archivedStandardMeta(:,e) + ...
            weights(s)*drawMeta(rows,s)./drawPairs(rows,s);
    end
end

% Independently draw the same bootstrap design from unordered count cells.
randStream = RandStream('mt19937ar','Seed',20261201);
bootMeta = zeros(replicates,2);
bootHHI = zeros(replicates,2);
bootStandardMeta = zeros(replicates,2);
for e = 1:2
    counts = zeros(replicates,nVendor);
    for s = 1:numel(source)
        x = used(eraMask(:,e) & named & sourceIndex==s,:);
        n = size(x,1);
        draw = randi(randStream,n,n,replicates);
        cellCounts = zeros(replicates,nVendor);
        for j = 1:nVendor
            column = x(:,j);
            cellCounts(:,j) = sum(column(draw),1)';
        end
        counts = counts+cellCounts;
        bootStandardMeta(:,e) = bootStandardMeta(:,e) + ...
            weights(s)*cellCounts(:,meta)./sum(cellCounts,2);
    end
    share = counts./sum(counts,2);
    bootMeta(:,e) = 100*share(:,meta);
    bootHHI(:,e) = 10000*sum(share.^2,2);
end
metrics = ["Meta share of report-brand pairs (percent)"; ...
    "Meta share, fixed database mix (percent)";"Vendor HHI (0 to 10000)"];
values = [100*pairShare(:,meta)';100*adjustedMeta;10000*sum(pairShare.^2,2)'];
drawDelta = [diff(bootMeta,1,2),100*diff(bootStandardMeta,1,2),diff(bootHHI,1,2)];
drawArchivedDelta = [diff(archivedMeta,1,2),100*diff(archivedStandardMeta,1,2), ...
    diff(archivedHHI,1,2)];
limits = prctile(drawArchivedDelta,[2.5 97.5],1);
countOnlyLimits = prctile(drawDelta,[2.5 97.5],1);
result = table(metrics,values(:,1),values(:,2),diff(values,1,2),limits(1,:)',limits(2,:)', ...
    VariableNames=["metric","early","late","difference","resample_p025","resample_p975"]);
writetable(result,fullfile(outputFolder,"headset-concentration.csv"));
sensitivity = result;
sensitivity.resample_p025 = countOnlyLimits(1,:)';
sensitivity.resample_p975 = countOnlyLimits(2,:)';
writetable(sensitivity,fullfile(outputFolder,"headset-concentration-count-only.csv"));

% Exact models have a different denominator from identifiable vendors.
models = readtable(fullfile(folder,"specific-model-counts.csv"),TextType="string");
model = models.model;
counts = [models.early,models.late];
denominators = sortrows(readtable(fullfile(folder,"specific-model-denominators.csv")),"era");
assert(isequal(denominators.era,[1;2]));
modelPapers = denominators.papers;
assert(all(modelPapers>0));
modelShare = counts./sum(counts,1);
modelTable = table(model,counts(:,1),counts(:,2),100*modelShare(:,1),100*modelShare(:,2), ...
    VariableNames=["model","early_pairs","late_pairs","early_pct","late_pct"]);
writetable(modelTable,fullfile(outputFolder,"headset-specific-model-shares.csv"));
modelConcentration = table(era,eligible',modelPapers,sum(counts,1)',10000*sum(modelShare.^2,1)', ...
    VariableNames=["era","eligible","specific_model_papers","publication_model_pairs","model_hhi"]);
writetable(modelConcentration,fullfile(outputFolder,"headset-specific-model-concentration.csv"));
end
