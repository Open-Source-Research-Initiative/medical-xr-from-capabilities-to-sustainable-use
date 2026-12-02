function results = evidenceBundleDemo(inputFile)
% Reproduce the word-budgeted evidence bundle examples with intlinprog.
% Each candidate has a source locator, word cost, comparison ID and role mask.
% A bundle covers every role in one comparison. The output is a review route.
if nargin < 1
    inputFile = fullfile(fileparts(mfilename('fullpath')), 'bundle-demo.json');
end
input = jsondecode(fileread(inputFile));
options = optimoptions('intlinprog', 'Display', 'off');
emptyResult = struct('publication_id', '', 'route', '', 'words', NaN, ...
    'selected_lines', []);
results = repmat(emptyResult, numel(input.cases), 1);
for k = 1:numel(input.cases)
    item = input.cases(k);
    candidates = item.candidates;
    roleCount = numel(item.roles);
    words = [candidates.words].';
    cover = reshape([candidates.covers], roleCount, []).';
    comparisons = string({candidates.comparison});
    bestCost = Inf;
    picked = [];
    for comparison = unique(comparisons)
        group = find(comparisons == comparison);
        cost = words(group);
        upper = [-ones(roleCount, 1); item.budget_words];
        constraints = [-cover(group,:).'; cost.'];
        n = numel(group);
        [selected, objective, exitflag] = intlinprog(cost, 1:n, constraints, upper, ...
            [], [], zeros(n,1), ones(n,1), options);
        if exitflag == -2
            continue
        end
        if exitflag ~= 1
            error('EvidenceBundle:SolverFailure', 'Solver did not prove the optimum for %s.', item.publication_id);
        end
        if objective < bestCost
            bestCost = objective;
            picked = group(selected > 0.5);
        end
    end
    results(k).publication_id = item.publication_id;
    if isfinite(bestCost)
        results(k).words = bestCost;
        results(k).selected_lines = [candidates(picked).line];
    end
    if ~isempty(item.source_check)
        results(k).route = 'SOURCE_CHECK';
    elseif isempty(picked)
        results(k).route = 'EXPAND_SUBSECTION';
    else
        results(k).route = 'BUNDLE_FOR_REVIEW';
    end
end
end
