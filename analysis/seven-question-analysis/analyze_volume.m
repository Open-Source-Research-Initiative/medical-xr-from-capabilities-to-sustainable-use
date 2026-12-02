function annual = analyze_volume(inventoryFile, outputFolder)
% Recompute annual changes from frozen inventory/source count cells.
t = readtable(inventoryFile,TextType="string");
assert(all(t.count>0 & t.count==floor(t.count)));
assert(sum(t.count)==18976);
assert(height(unique(t(:,["year","source"])))==height(t));
assert(all(ismember(t.year,2020:2027)));
inWoS = contains(t.source,"Web of Science");
year = (2020:2027)';
publications = arrayfun(@(v) sum(t.count(t.year==v)),year);
wosMembers = arrayfun(@(v) sum(t.count(t.year==v & inWoS)),year);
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
assert(sum(publications)==sum(t.count));
writetable(annual,fullfile(outputFolder,"publication-volume.csv"));
growth = table(["All captured publications";"Publications indexed in Web of Science"], ...
    [publications(2);wosMembers(2)],[publications(6);wosMembers(6)], ...
    'VariableNames',{'series','count_2021','count_2025'});
growth.total_growth_percent = 100*(growth.count_2025./growth.count_2021-1);
growth.annualized_growth_percent = 100*((growth.count_2025./growth.count_2021).^(1/4)-1);
writetable(growth,fullfile(outputFolder,"publication-growth.csv"));
end
