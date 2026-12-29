#!/usr/bin/env python3
"""Offline model of registration, never execute firmware. Requires the reviewed R6 parser."""
import hashlib
import itertools
import math
import json
from pathlib import Path
import runpy
import sys
from collections import Counter

if not __debug__:
    raise RuntimeError("Run with assertions enabled")
parser, aop_file, config_file = map(Path, sys.argv[1:])


def checked(path, expected):
    assert not path.is_symlink() and path.is_file()
    data = path.read_bytes()
    assert hashlib.sha256(data).hexdigest() == expected
    return data


checked(parser, 'ba9a7cfe73df0a1a344830b7d72efff1cac7a44a6438d14bcfd133385ddb9386')
r6 = runpy.run_path(str(parser))
aop = checked(aop_file, r6['AOP_SHA'])
cfg = checked(config_file, r6['CONFIG_SHA'])
rows = r6['resources'](cfg, r6['property_map'](aop, cfg))
assert len(rows) == 93


def order(k):
    z = rows[k]
    return z['die_index'], z['pmic_index'], ('SMPS', 'LDO', 'BOB').index(z['kind']), z['rail_number']


ordered = sorted(rows, key=order)
parents = [name for name in ordered if rows[name]['children']]
assert len(parents) == 7
groups = {p: [e['resource'] for e in rows[p]['children']] for p in parents}
for p, members in groups.items():
    assert sorted(members, key=order) == [n for n in ordered if rows[n]['parent_resource'] == p]
allowed = [n for n in ordered if n not in parents and rows[n]['rail_fields']['access_allowed_bit0']]
assert not any(rows[n]['rail_fields']['unresolved_bits4_1'] for n in allowed)
n_group = {f'ldon{i}' for i in range(1,8)}
m_group = {f'ldom{i}' for i in range(1,8)}
assert (n_group | m_group) <= set(allowed)
anchors = ('ldok5','ldok6','ldok7')
expected = [54,13,76]  # R18 archived cmd_db excerpt, ID field of the three named VRM rows


def allocate(omit, shrink):
    # R18 reserves the full declared width on the first participating child.
    # Alternative: subtract only the tested omissions from each width.
    ids = {n:i for i,n in enumerate(parents)}
    end = len(ids)
    start, used = {}, Counter()
    for n in allowed:
        if n in omit:
            continue
        p = rows[n]['parent_resource']
        if not p:
            ids[n] = end
            end += 1
        else:
            if p not in start:
                start[p] = end
                end += len(groups[p]) - (len(omit.intersection(groups[p])) if shrink else 0)
            ids[n] = start[p] + used[p]
            used[p] += 1
    assert len(set(ids.values())) == len(ids) and max(ids.values()) < end <= 80
    return ids, end


def ids3(ids):
    return [ids.get(n) for n in anchors]


base, width = allocate(set(), False)
assert ids3(base) == expected and len(base) == 76 and width == 77
assert [base[n] for n in groups['smpg3']] == list(range(7,17))
assert all(ids3(allocate({k}, False)[0]) != expected for k in groups['smpg3'][:6])
assert all(ids3(allocate({k}, False)[0]) == expected for k in groups['smpg3'][7:])
out = {}
for group, subset in [('N',n_group),('M',m_group)]:
    result = {}
    for shrink in (False,True):
        passed, equal, counts = 0, 0, Counter()
        for size in range(8):
            for combo in itertools.combinations(sorted(subset), size):
                omit = set(combo)
                ids, end = allocate(omit, shrink)
                passed += ids3(ids) == expected
                equal += ids == {k:v for k,v in base.items() if k not in omit}
                counts[tuple(ids3(ids))] += 1
        ids, end = allocate(subset, shrink)
        result['reduce_width' if shrink else 'fixed_width'] = dict(
            subsets=sum(counts.values()), anchors_match=passed, all_survivors_match=equal,
            distinct_anchor_triples=len(counts), all_omitted=dict(
                anchors=ids3(ids), assigned=len(ids), end_exclusive=end,
                changed_survivors=sorted(n for n,v in ids.items() if v != base[n])))
    # Independent count: omissions can preserve all remaining IDs only at each
    # group's tail. No available group starts with an M or N rail on this input.
    assert not subset.intersection(parents)
    assert all(rows[k]['parent_resource'] in groups for k in subset)
    tails = {}
    for parent, kids in groups.items():
        enabled = [n for n in kids if n in base]
        assert enabled and enabled[0] not in subset
        tail = 0
        for n in reversed(enabled):
            if n not in subset:
                break
            tail += 1
        if tail:
            tails[parent] = tail
    result['independent_tail_lengths'] = tails
    assert math.prod(t+1 for t in tails.values()) == result['fixed_width']['all_survivors_match']
    assert result['fixed_width']['anchors_match'] == 128
    assert result['reduce_width']['anchors_match'] == 1
    out[group] = result
print(json.dumps(dict(model_only=True, resources=len(rows), baseline_anchors=expected,
                      baseline_assigned=len(base), baseline_end=width, by_group=out), indent=2))
