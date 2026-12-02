function result = analyze_headsets(folder, outputFolder)
% Vendor shares are among distinct publication/vendor pairs with a use cue.
% Percentile ranges describe the stability of the detected collection.
p = readtable(fullfile(folder,"publications.csv"),TextType="string");
v = readtable(fullfile(folder,"brands.csv"),TextType="string");
assert(height(p)==3431 && numel(unique(p.publication_id))==height(p));
assert(numel(unique(p.map_unit))==height(p));
assert(height(unique(v(:,["publication_id","vendor"])))==height(v));
[matched, report] = ismember(v.publication_id,p.publication_id);
assert(all(matched));
[vendor,~,vendorIndex] = unique(v.vendor);
used = full(sparse(report,vendorIndex,1,height(p),numel(vendor)));
named = any(used,2);
assert(nnz(named)==1538);
year = str2double(string(p.record_year));
eraMask = [ismember(year,[2021 2022]),ismember(year,[2024 2025])];
meta = find(vendor=="Meta");
assert(isscalar(meta));
[source,~,sourceIndex] = unique(p.source_membership);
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
limits = prctile(drawDelta,[2.5 97.5],1);
result = table(metrics,values(:,1),values(:,2),diff(values,1,2),limits(1,:)',limits(2,:)', ...
    VariableNames=["metric","early","late","difference","resample_p025","resample_p975"]);
writetable(result,fullfile(outputFolder,"headset-concentration.csv"));

% Exact models have a different denominator from identifiable vendors.
m = readtable(fullfile(folder,"models.csv"),TextType="string");
isSpecific = ismember(lower(string(m.specific_model)),["1","true","yes"]);
m = m(isSpecific,:);
assert(height(unique(m(:,["publication_id","model"])))==height(m));
[known, reportIx] = ismember(m.publication_id,p.publication_id);
assert(all(known));
[model,~,modelIndex] = unique(m.model);
counts = zeros(numel(model),2);
modelPapers = zeros(2,1);
for e = 1:2
    mask = eraMask(reportIx,e);
    counts(:,e) = accumarray(modelIndex(mask),1,[numel(model) 1]);
    modelPapers(e) = numel(unique(m.publication_id(mask)));
end
assert(all(modelPapers>0));
modelShare = counts./sum(counts,1);
modelTable = table(model,counts(:,1),counts(:,2),100*modelShare(:,1),100*modelShare(:,2), ...
    VariableNames=["model","early_pairs","late_pairs","early_pct","late_pct"]);
writetable(modelTable,fullfile(outputFolder,"headset-specific-model-shares.csv"));
modelConcentration = table(era,eligible',modelPapers,sum(counts,1)',10000*sum(modelShare.^2,1)', ...
    VariableNames=["era","eligible","specific_model_papers","publication_model_pairs","model_hhi"]);
writetable(modelConcentration,fullfile(outputFolder,"headset-specific-model-concentration.csv"));
end
