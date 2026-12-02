"""Read-only replay of the sealed full-text run and receipt-defined milestone."""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
RUN = ROOT / 'work/full-text-review-20261130'
INV = ROOT / 'outputs/Medical-XR-Calibration-and-Full-Screening/shared/snapshot/provisional_publications.csv'
HOLDS = ROOT / 'work/director-review-20261125/pi-rework/extraction-holds.csv'
QUEUE_HOLDS = HOLDS.parent / 'followups/proposed-extraction-holds-with-conditions.csv'
ACCESS = {'UNAVAILABLE': 0, 'ABSTRACT_ONLY': 1, 'PARTIAL': 2, 'FULL_TEXT': 3}
CHECKPOINT = '54fdeb20647e3837b54a4b7adbed86812cfa3431ded08afa33175456b149e9d1'


def require(condition, diagnostic):
    if not condition:
        raise ValueError(diagnostic)


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as file:
        return list(csv.DictReader(file))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_bytes())


def write_csv(name, rows):
    with (OUT / name).open('w', encoding='utf-8', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def by_id(rows):
    result = {row['publication_id']: row for row in rows}
    require(len(result) == len(rows), 'Duplicate publication ID in input')
    return result


def load():
    files = {}

    def verify(path, expected=None):
        digest = sha(path)
        require(expected is None or expected == digest, f'Hash mismatch: {path}')
        files[path.relative_to(ROOT).as_posix()] = digest

    progress_path = RUN / 'reading-progress.json'
    verify(progress_path, CHECKPOINT)
    progress = read_json(progress_path)
    assignment_path = RUN / 'assignment-manifest.json'
    assignment_sha = sha(assignment_path)
    verify(assignment_path)
    assignment = read_json(assignment_path)
    verify(INV, assignment['frozen_inventory_sha256'])
    verify(QUEUE_HOLDS, assignment['hold_input_sha256'])
    verify(HOLDS, 'c77b2e21bf40629bb85ec957291965b5f60052691f9f29a8cf71f2592dd91870')
    verify(RUN / 'access-followups.csv', progress['access_followups_sha256'])
    for name in assignment['files_sha256']:
        verify(RUN / name, assignment['files_sha256'][name])
    inventory = by_id(read_csv(INV))
    holds = by_id(read_csv(HOLDS))
    queue_holds = by_id(read_csv(QUEUE_HOLDS))
    queue = {}
    for lane, model in [('sol', 'gpt-6.2-sol'), ('terra', 'gpt-6.1-terra')]:
        subset = by_id(read_csv(RUN / f'{lane}-queue.csv'))
        require(len(subset) == assignment['queue_counts'][lane], f'Unexpected {lane} count')
        require(not queue.keys() & subset.keys(), 'Lane assignments overlap')
        queue.update({pid: dict(row, lane=lane, model=model) for pid, row in subset.items()})
    require(queue.keys() <= inventory.keys() and holds.keys() <= inventory.keys(), 'IDs outside inventory')
    require(all(row['hold_scope'] == queue_holds.get(pid, {}).get('scope', '') for pid, row in queue.items()),
            'Queue hold scope differs from original hold input')
    require(len({v['map_unit'] for v in queue.values()}) == assignment['unique_map_units'], 'Different map-unit count')
    expected = progress['wave_and_recovery_receipts_sha256']
    names = sorted(expected, key=lambda name: (name.startswith('recovery'), name))
    require(set(names) == {p.relative_to(RUN).as_posix() for glob in ('wave-*', 'recovery-*')
                           for p in RUN.glob(f'{glob}/review-receipt.json')}, 'Receipt list differs')
    receipts = {}
    for name in names:
        path = RUN / name
        verify(path, expected[name])
        receipt = read_json(path)
        if name.startswith('wave-'):
            require(receipt['assignment_manifest_sha256'] == assignment_sha, f'Different assignment in {name}')
        else:
            verify(RUN / receipt['base_receipt'], receipt['base_receipt_sha256'])
        if 'dispatch_sha256' in receipt:
            verify(path.parent / 'dispatch.json', receipt['dispatch_sha256'])
        for filename, digest in receipt['result_files_sha256'].items():
            verify(path.parent / filename, digest)
        receipts[name] = by_id(receipt['results'])
    return inventory, holds, queue, receipts, progress, files


def replay(queue, receipts, wave, recovery):
    rows = {}
    for name, review in receipts.items():
        is_recovery = name.startswith('recovery')
        sequence = int(name.split('/')[0].split('-')[-1])
        if sequence > (recovery if is_recovery else wave):
            continue
        for pid, row in review.items():
            require(pid in queue and queue[pid]['model'] == row['configured_model'], f'Misassigned {pid}')
            previous = rows.get(pid)
            if is_recovery and previous is None:
                continue  # earlier receipt slice may omit the original wave
            if not is_recovery:
                require(previous is None, f'Duplicated first assessment of {pid}')
            if previous is None or (previous['source_access'] != 'FULL_TEXT' and
                                    ACCESS[row['source_access']] >= ACCESS[previous['source_access']]):
                rows[pid] = dict(row, receipt=name)
    return rows


def hold_flags(pid, review, queue, holds):
    return {'hold_ledger': int(pid in holds), 'queue_hold': int(bool(queue[pid]['hold_scope'])),
            'review_hold': int(bool(review['hold_scope']))}


def count(pids, queue, reviews, holds):
    counts = Counter(dict.fromkeys(['inventory', 'queued', 'assessed', 'not_assessed', *ACCESS, 'ADVANCE',
                                   'EXCLUDE', 'UNRESOLVED', 'full_text_unresolved', 'advance_strict_unheld'], 0))
    for pid in pids:
        counts['inventory'] += 1
        if pid not in queue:
            continue
        counts['queued'] += 1
        if pid not in reviews:
            counts['not_assessed'] += 1
            continue
        row = reviews[pid]
        counts['assessed'] += 1
        counts[row['source_access']] += 1
        counts[row['decision']] += 1
        if row['source_access'] == 'FULL_TEXT':
            counts['full_text_unresolved'] += row['decision'] == 'UNRESOLVED'
            if row['decision'] == 'ADVANCE':
                counts['advance_strict_unheld'] += not any(hold_flags(pid, row, queue, holds).values())
        else:
            require(row['decision'] == 'UNRESOLVED', f'Non-full-text decision: {pid}')
    rate = counts['FULL_TEXT'] / counts['queued'] if counts['queued'] else None
    return dict(counts, full_text_fraction_of_queued='' if rate is None else round(rate, 6))


def main():
    inventory, holds, queue, receipts, progress, files = load()
    early = replay(queue, receipts, 76, 50)
    late = replay(queue, receipts, 81, 52)
    check = count(inventory, queue, late, holds)
    expected = {'queued': progress['total_queued'], 'assessed': progress['assessed'],
                'not_assessed': progress['awaiting_first_assessment'], 'FULL_TEXT': progress['full_text_read'],
                'full_text_unresolved': progress['full_text_read_but_decision_unresolved'], **progress['decision_counts']}
    require(all(check[key] == value for key, value in expected.items()), 'Cumulative counts do not reconcile')
    require({pid for pid, row in late.items() if row['source_access'] != 'FULL_TEXT'} ==
            by_id(read_csv(RUN / 'access-followups.csv')).keys(), 'Access follow-up membership differs')
    milestones = {'waves_01_76_recoveries_01_50': early, 'waves_01_81_recoveries_01_50': replay(queue, receipts, 81, 50),
                  'waves_01_81_recoveries_01_52': late}
    write_csv('milestone-reconciliation.csv', [dict(checkpoint=name, **count(inventory, queue, rows, holds))
                                                for name, rows in milestones.items()])
    groups = defaultdict(list)
    for pid, row in inventory.items():
        source = ' | '.join(sorted(set(json.loads(row['source_memberships_json']))))
        year = row['year'] or 'UNKNOWN'
        for key in [(year, source), (year, 'ALL'), ('ALL', source), ('ALL', 'ALL')]:
            groups[key].append(pid)
    write_csv('coverage-by-year-and-source.csv', [dict(inventory_year=year, exact_source_membership=source,
              **count(pids, queue, late, holds)) for (year, source), pids in sorted(groups.items())])
    differences = []
    for pid, row in late.items():
        if row['source_access'] == 'FULL_TEXT' and row['decision'] == 'ADVANCE':
            flags = hold_flags(pid, row, queue, holds)
            if any(flags.values()):
                hold = holds.get(pid, {})
                differences.append(dict(publication_id=pid, year=inventory[pid]['year'], **flags,
                    queue_hold_scope=queue[pid]['hold_scope'], review_hold_scope=row['hold_scope'],
                    ledger_synthesis_disposition=hold.get('current_synthesis_disposition', ''),
                    hold_trigger_fields_json=hold.get('hold_trigger_fields_json', ''), last_receipt=row['receipt']))
    write_csv('eligible-holds.csv', sorted(differences, key=lambda row: row['publication_id']))
    (OUT / 'freeze-manifest.json').write_text(json.dumps({'algorithm': 'SHA-256', 'relative_to': 'workspace root',
                    'input_files': dict(sorted(files.items()))}, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
