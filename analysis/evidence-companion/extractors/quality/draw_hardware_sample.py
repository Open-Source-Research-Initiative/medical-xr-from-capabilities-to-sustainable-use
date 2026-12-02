"""Make a stratified diagnostic draw across periods, matcher status and local-copy availability."""
import hashlib
import re
from collections import defaultdict

from reconcile import OUT, ROOT, RUN, by_id, read_csv, require, write_csv, sha

PUBLICATIONS = OUT.parent / 'headsets/publications.csv'
SEED = '20261201-medical-xr-hardware-spot-audit-v1'
FRAME_SHA = 'eb29a673b485e9f28ef8f6c27843bb6c598b2a464b15631378cd343b70986207'
MODELS_SHA = '1e4e8e3618fb40a1d8014fc9cb61b9e6775ddb4562de3d71ed303a8d86e130bc'


def draw():
    frame_sha = sha(PUBLICATIONS)
    require(frame_sha == FRAME_SHA, 'Headset publication frame differs from the audited snapshot')
    candidates = defaultdict(list)
    for path in RUN.rglob('*'):
        if path.suffix.lower() not in {'.txt', '.xml', '.pdf', '.html'}:
            continue
        match = re.match(r'(P\d{7})(?!\d)', path.name)
        if match and path.stat().st_size >= 5000:
            candidates[match[1]].append(path)
    groups = defaultdict(list)
    for row in read_csv(PUBLICATIONS):
        year = row['record_year']
        period = {'2021': '2021–22', '2022': '2021–22', '2024': '2024–25', '2025': '2024–25'}.get(year)
        if period:
            pid = row['publication_id']
            local = bool(candidates[pid])
            groups[period, row['named_hmd'], local].append(row)
    sample = []
    for (period, matched, local), frame in sorted(groups.items()):
        ranked = sorted(frame, key=lambda row: hashlib.sha256(f'{SEED}|{row["publication_id"]}'.encode()).hexdigest())
        n = min(len(frame), 3 if local else 1)
        for row in ranked[:n]:
            pid = row['publication_id']
            sample.append(dict(publication_id=pid, year=row['record_year'], doi=row['doi'],
                candidate_paths=' | '.join(sorted(path.relative_to(ROOT).as_posix() for path in candidates[pid])),
                period=period, candidate_local=int(local), matched=matched, stratum_n=len(frame), draw_n=n,
                inclusion_probability=n / len(frame), frame_sha256=frame_sha, seed=SEED))
    ordered = sorted(sample, key=lambda row: row['publication_id'])
    write_csv('hardware-audit-draw.csv', ordered)
    judgments_path = OUT / 'hardware-source-judgments.csv'
    if judgments_path.exists():
        judgments = by_id(read_csv(judgments_path))
        require(judgments.keys() == {row['publication_id'] for row in ordered}, 'Sample or audit frame changed')
        models = defaultdict(list)
        models_path = PUBLICATIONS.with_name('models.csv')
        models_hash = sha(models_path)
        require(models_hash == MODELS_SHA, 'Matcher model table differs from the audited snapshot')
        for row in read_csv(models_path):
            models[row['publication_id']].append(row['model'])
        audit = []
        for row in ordered:
            pid = row['publication_id']
            judgment = judgments[pid].copy()
            if judgment['source'] == 'local':
                evidence = next(path for path in sorted(candidates[pid]) if path.suffix == '.txt' and
                                row['doi'] in path.read_text(encoding='utf-8', errors='replace').lower())
                judgment['source'] = evidence.relative_to(ROOT).as_posix()
                judgment['source_sha256'] = sha(evidence)
            else:
                judgment['source_sha256'] = ''
            audit.append(dict(row, **judgment, matcher_models=' | '.join(sorted(models[pid])),
                              models_sha256=models_hash))
        write_csv('hardware-audit.csv', audit)
    else:
        for row in ordered:
            print(row['publication_id'], row['year'], row['doi'], row['candidate_paths'])


if __name__ == '__main__':
    draw()
