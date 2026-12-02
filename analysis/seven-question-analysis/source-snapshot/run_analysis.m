function run_analysis
% Rebuild the seven-question MATLAB tables and figure from this frozen project.
folder = fileparts(mfilename("fullpath"));
out = fullfile(folder,"matlab-results");
if ~isfolder(out), mkdir(out); end
inventory = fullfile(fileparts(folder),"Medical-XR-Calibration-and-Full-Screening", ...
    "shared","snapshot","provisional_publications.csv");
annual = analyze_volume(inventory,out);
concentration = analyze_headsets(fullfile(folder,"headsets"),out);
mix = analyze_mix(folder,out);
analyze_mix(folder,out,true);
analyze_evidence(folder,out);
% Independently reconcile the inventory and review series across all seven questions.
counts = readtable(fullfile(folder,"volume","annual_counts.csv"),TextType="string");
subset = sortrows(counts(counts.stratum=="inventory" & ismember(counts.year,annual.year),:),"year");
assert(isequal(subset.publications,annual.publications));
coverage = readtable(fullfile(folder,"quality","coverage-by-year-and-source.csv"),TextType="string");
% This table includes annual totals and individual year/source intersections.
ordinaryYears = ismember(string(coverage.inventory_year),string(annual.year));
cells = coverage(ordinaryYears & coverage.exact_source_membership~="ALL",:);
assert(sum(cells.inventory)==18976 && sum(cells.queued)==7873 && sum(cells.FULL_TEXT)==5177);
assert(sum(cells.ADVANCE)==3460 && sum(cells.advance_strict_unheld)==3431);
source = groupsummary(cells,"exact_source_membership","sum",["inventory","queued","FULL_TEXT","ADVANCE"]);
source.percent_queued_read = 100*source.sum_FULL_TEXT./source.sum_queued;
writetable(source,fullfile(out,"full-text-access-by-source.csv"));
assert(abs(concentration.difference(1)-14.299)<0.01);
assert(mix.late_count(mix.marker=="implemented in workflow")==14);
plot_findings(folder);
fprintf("MATLAB %s. Verified %d inventory groups, %d queued and %d substantive full texts.\n", ...
    version("-release"),sum(cells.inventory),sum(cells.queued),sum(cells.FULL_TEXT));
end
