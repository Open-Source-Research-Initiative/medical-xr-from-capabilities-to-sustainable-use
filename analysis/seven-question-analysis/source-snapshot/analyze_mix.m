function result = analyze_mix(folder, outputFolder, useAssignedConflicts)
% Estimate marker prevalence at publication level within a common source/route mix.
audit = readtable(fullfile(folder,"research-mix","publication-audit.csv"),TextType="string");
if nargin < 3, useAssignedConflicts = false; end
devices = readtable(fullfile(folder,"headsets","publications.csv"),TextType="string");
audit = audit(audit.advance_extractable==1,:);
assert(height(audit)==3429 && numel(unique(audit.publication_id))==height(audit));
[ok,ix] = ismember(audit.publication_id,devices.publication_id);
assert(all(ok));
year = str2double(string(audit.year));
period = double(ismember(year,[2021 2022]))+2*double(ismember(year,[2024 2025]));
if ~useAssignedConflicts
    period(audit.year_conflict==1) = 0;
end
sourceRoute = audit.sources+" / "+devices.historical_route(ix);
group = findgroups(sourceRoute);
labels = ["randomized design","pilot feasibility usability","single case or case series", ...
    "technical or phantom","qualitative or mixed methods","nonrandomized or observational", ...
    "clinical and procedural training","procedural guidance and navigation","planning and rehearsal", ...
    "rehabilitation and motor therapy","mental and behavioral support", ...
    "patient education and communication","anatomy and spatial learning"];
categories = [repmat("design_markers",1,6),repmat("application_markers",1,7)];
denom = repmat("eligible screened reports",size(labels));
labels = [labels,"AI marker","implemented in workflow","structured design field present","randomized design", ...
    "academic affiliation marker","hospital or clinical affiliation marker","company legal-form affiliation marker"];
categories = [categories,"AI_receipt_marker","AI_role_from_receipt","design_field_available","structured_design_markers", ...
    repmat("affiliation_markers",1,3)];
denom = [denom,"eligible screened reports","eligible screened reports","eligible screened reports","design field available", ...
    repmat("affiliation tags available",1,3)];
values = nan(numel(labels),11);
for j = 1:numel(labels)
    mask = period>0;
    if denom(j)=="design field available"
        mask = mask & audit.design_field_available==1;
    elseif denom(j)=="affiliation tags available"
        mask = mask & audit.affiliation_tags_available==1;
    end
    x = audit.(categories(j));
    if isstring(x)
        x = contains(" | "+fillmissing(x,"constant","")+" | "," | "+labels(j)+" | ");
    end
    allN = zeros(max(group),2);
    allHits = allN;
    for e = 1:2
        rows = mask & period==e;
        allN(:,e) = accumarray(group(rows),1,[max(group),1]);
        allHits(:,e) = accumarray(group(rows),double(x(rows)),[max(group),1]);
    end
    counts = sum(allN,1);
    hits = sum(allHits,1);
    common = all(allN>0,2);
    weights = sum(allN(common,:),2)/sum(allN(common,:),"all");
    crude = 100*hits./counts;
    adjusted = 100*weights'*(allHits(common,:)./allN(common,:));
    values(j,:) = [hits(1),counts(1),hits(2),counts(2),crude,diff(crude),adjusted, ...
        diff(adjusted),100*sum(allN(common,:),"all")/sum(counts)];
end
result = [table(categories',labels',denom',VariableNames=["characteristic","marker","population"]), ...
    array2table(values,VariableNames=["early_count","early_denominator","late_count","late_denominator", ...
    "early_pct","late_pct","raw_difference_pp","adjusted_early_pct","adjusted_late_pct", ...
    "adjusted_difference_pp","common_support_pct"])];
filename = "research-mix-contrasts.csv";
if useAssignedConflicts, filename = "research-mix-including-assigned-year-conflicts.csv"; end
writetable(result,fullfile(outputFolder,filename));
end
