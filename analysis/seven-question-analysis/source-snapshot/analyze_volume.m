function annual = analyze_volume(inventoryFile, outputFolder)
% Recompute annual changes from the frozen publication groups.
if isfile(inventoryFile)
    opts = detectImportOptions(inventoryFile, "TextType", "string", "Encoding", "UTF-8");
    opts.SelectedVariableNames = ["publication_id","year","source_memberships_json"];
    t = readtable(inventoryFile,opts);
    inWoS = contains(t.source_memberships_json, '"Web of Science"');
else
    % The portable bundle includes the same frozen IDs, years and membership.
    audit = fullfile(fileparts(mfilename("fullpath")),"research-mix","publication-audit.csv");
    opts = detectImportOptions(audit, "TextType", "string", "Encoding", "UTF-8");
    opts.SelectedVariableNames = ["publication_id","year","sources"];
    t = readtable(audit,opts);
    inWoS = contains(t.sources,"Web of Science");
end
y = str2double(string(t.year));
assert(height(t) == 18976 && numel(unique(t.publication_id)) == height(t));
assert(all(ismember(y,2020:2027)));
year = (2020:2027)';
publications = arrayfun(@(v) nnz(y==v), year);
wosMembers = arrayfun(@(v) nnz(y==v & inWoS), year);
complete = ismember(year,2021:2025);
annual = table(year,complete,publications,wosMembers);
annual.inventory_change = nan(height(annual),1);
annual.inventory_growth_percent = nan(height(annual),1);
annual.wos_growth_percent = nan(height(annual),1);
eligible = find(complete);
annual.inventory_change(eligible(2:end)) = diff(publications(eligible));
annual.inventory_growth_percent(eligible(2:end)) = ...
    100*diff(publications(eligible))./publications(eligible(1:end-1));
annual.wos_growth_percent(eligible(2:end)) = ...
    100*diff(wosMembers(eligible))./wosMembers(eligible(1:end-1));
assert(sum(publications)==height(t));
writetable(annual,fullfile(outputFolder,"publication-volume.csv"));
growth = table(["All captured publications";"Publications indexed in Web of Science"], ...
    [publications(2);wosMembers(2)],[publications(6);wosMembers(6)], ...
    'VariableNames',{'series','count_2021','count_2025'});
growth.total_growth_percent = 100*(growth.count_2025./growth.count_2021-1);
growth.annualized_growth_percent = 100*((growth.count_2025./growth.count_2021).^(1/4)-1);
writetable(growth,fullfile(outputFolder,"publication-growth.csv"));
end
