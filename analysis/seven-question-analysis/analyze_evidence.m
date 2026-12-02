function analyze_evidence(folder, out)
% Baseline term frequencies, publication lags, clinical comparability and funding.
t = readtable(fullfile(folder,"volume","yeung_term_comparison.csv"),TextType="string");
t = t(t.subset=="2021_2025_WoS",:);
assert(all(t.denominator==10277) && all(t.yeung_denominator==8399));
t.followup_percent = 100*t.publications./t.denominator;
t.yeung_percent = 100*t.yeung_publications./t.yeung_denominator;
t.difference_pp = t.followup_percent-t.yeung_percent;
writetable(t,fullfile(out,"yeung-term-comparison.csv"));

f = fullfile(folder,"release-lags","events.csv");
opts = detectImportOptions(f,TextType="string");
opts = setvartype(opts,"event_date","string");
events = readtable(f,opts);
events = events(events.date_precision=="day" & ~ismissing(events.event_date),:);
events.date = datetime(events.event_date,InputFormat="yyyy-MM-dd",Format="yyyy-MM-dd");
release = events(events.event_type=="retail_release" & events.selection_status=="selected",:);
assert(numel(unique(release.device))==height(release));
[ok,ix] = ismember(events.device,release.device);
assert(all(ok | events.selection_status~="selected"));
events.release_date = NaT(height(events),1,Format="yyyy-MM-dd");
events.release_date(ok) = release.date(ix(ok));
events.days_from_release = days(events.date-events.release_date);
writetable(events(:,["device","event_type","selection_status","release_date","date", ...
    "days_from_release","doi","source_url"]),fullfile(out,"headset-event-lags.csv"));

clinical = readtable(fullfile(folder,"clinical","comparability-counts.csv"), ...
    Delimiter=",",ReadVariableNames=true,TextType="string",Encoding="UTF-8");
assert(all(diff(clinical.n)<=0));
writetable(clinical,fullfile(out,"clinical-comparability.csv"));

landmarkFile = fullfile(folder,"clinical","landmark-dates.csv");
opts = detectImportOptions(landmarkFile,TextType="string");
opts = setvartype(opts,["date_earliest","date_latest"],"string");
landmarks = readtable(landmarkFile,opts);
startDate = datetime(landmarks.date_earliest,InputFormat="yyyy-MM-dd");
endDate = datetime(landmarks.date_latest,InputFormat="yyyy-MM-dd");
from = ["FDA-K190929";"FDA-K190929";"JH-FIRST"];
to = ["JH-FIRST";"WU-FIRST";"JH-LATER"];
[ok1,ix1]=ismember(from,landmarks.event_id);
[ok2,ix2]=ismember(to,landmarks.event_id);
assert(all(ok1 & ok2));
min_days = days(startDate(ix2)-endDate(ix1));
max_days = days(endDate(ix2)-startDate(ix1));
writetable(table(from,to,min_days,max_days),fullfile(out,"clinical-dated-intervals.csv"));

company = sortrows(readtable(fullfile(folder,"funding","company_year_series.csv"),TextType="string"),"fiscal_year");
assert(isequal(company.fiscal_year,(2020:2025)') && all(company.operating_income_loss_usd_m<0));
company.revenue_usd_b = company.revenue_usd_m/1000;
company.operating_loss_magnitude_usd_b = -company.operating_income_loss_usd_m/1000;
writetable(company,fullfile(out,"reality-labs-segment.csv"));
fundingCounts = readtable(fullfile(folder,"funding","link-counts.csv"), ...
    Delimiter=",",ReadVariableNames=true,Encoding="UTF-8");
assert(fundingCounts.reports>=fundingCounts.projects && ...
    fundingCounts.reports>=fundingCounts.full_text_advance_reports);
writetable(fundingCounts,fullfile(out,"funding-link-coverage.csv"));
end
