# MATLAB evidence-bundle methods pilot

This December 1, 2026 pilot tests whether manually annotated evidence windows can cover all required roles in one comparison within a word budget. It preserves three retrospective cases from the Medical XR project. The optimization minimizes selected words. Missing evidence routes to subsection expansion. A flagged source discrepancy routes to source checking even when a complete bundle fits.

## Run the fixture

Use MATLAB with Optimization Toolbox. Open this directory in MATLAB and run:

```matlab
actual = evidenceBundleDemo;
fixture = jsondecode(fileread('bundle-demo.json'));
expected = fixture.expected_results;
assert(numel(actual) == numel(expected))
for k = 1:numel(actual)
    assert(strcmp(actual(k).publication_id, expected(k).publication_id))
    assert(strcmp(actual(k).route, expected(k).route))
    assert(actual(k).words == expected(k).words)
    assert(isequal(actual(k).selected_lines(:), expected(k).selected_lines(:)))
end
```

| Publication | Expected route | Words | Selected line identifiers |
| --- | --- | ---: | --- |
| P0001297 | BUNDLE_FOR_REVIEW | 62 | 182, 99, 121 |
| P0013971 | BUNDLE_FOR_REVIEW | 52 | 91, 113 |
| P0017624 | SOURCE_CHECK | 81 | 63, 107, 67 |

Every included case has a unique optimum. The exact selected-line checks apply to these cases. For other inputs with tied feasible optima, the solver can return different equally valid selections.

## Provenance and limits

The [MATLAB function](evidenceBundleDemo.m) is a byte-for-byte copy of the original project function, SHA-256 `7aea5e73de6055e8e11d409069626cef217b8b638636c056f6ecfe99e318433a`. The [public fixture](bundle-demo.json) retains the original project annotations and solver inputs used by the function. Expected results come from the recorded SciPy run. Line identifiers are stable labels for the demonstration. The solver uses the annotated word costs and role masks directly.

The December 1 release check ran the original function in MATLAB R2026b Update 1 with Optimization Toolbox. The three cases returned 62, 52 and 81 words respectively, with the expected selected lines and review routes. An earlier session had reported startup error 5202. The pilot illustrates bundle assembly after evidence has been located and annotated. It supplies no estimate of retrieval or screening accuracy and is separate from the seven-question analysis.
