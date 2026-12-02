-- New and previously extracted healthcare values by headset. Count reports separately.
SELECT model, count(*) AS values_extracted, count(DISTINCT publication_id) AS reports
FROM medical_measurements GROUP BY model ORDER BY values_extracted DESC;

-- Which papers and endpoints support a given comparison?
SELECT m.publication_id, m.medical_metric, m.medical_value, m.medical_unit, a.arm,
       a.timepoint, a.n_analyzed, a.comparator, a.comparator_value, a.comparator_n,
       m.medical_statistic, m.medical_locator, m.medical_url
FROM medical_measurements m JOIN outcome_arm_details a USING(medical_id)
WHERE m.publication_id IN ('P0002373','P0018119','P0000250')
ORDER BY m.publication_id,m.medical_id;

SELECT comparison_id, model, medical_metric, medical_value, external_metric,
       external_value, interpretation, medical_url, external_url
FROM paired_measurements WHERE comparison_kind='Shared instrument' ORDER BY comparison_id;

SELECT stage, count(*) AS reports, sum(extracted_values) AS medical_values
FROM quest2_outcome_progress GROUP BY stage;

-- Observe the denominator and method used by each bibliographic result.
SELECT series, analysis, entity, indicator, value, unit, denominator, scope, method
FROM bibliographic_results WHERE lower(entity)='anxiety' ORDER BY series,analysis,indicator;

SELECT source_year, publications, citation_observed_n, citation_unavailable_n, observed_cpp
FROM biblio_annual_profile ORDER BY source_year;

-- Recalculate the condition-term counts and citation means from publication-level matches.
SELECT h.term, count(*) AS matched_groups, count(c.export_citations) AS citation_denominator,
       avg(c.export_citations) AS observed_citations_per_publication
FROM biblio_anchor_hits h JOIN biblio_wos_cohort c USING(publication_id)
WHERE c.primary_window=1 AND lower(h.term) IN ('anxiety','pain','stroke','surgical training')
GROUP BY h.term;

-- Recalculate source/journal, author, organization and country productivity on the primary cohort.
SELECT e.kind,e.entity_key,count(*) AS groups,count(c.export_citations) AS citation_denominator,
       avg(c.export_citations) AS observed_citations_per_publication
FROM biblio_entity_members e JOIN biblio_wos_cohort c USING(publication_id)
WHERE c.primary_window=1 GROUP BY e.kind,e.entity_key
ORDER BY e.kind,groups DESC,e.entity_key;
