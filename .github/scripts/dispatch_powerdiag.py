#!/usr/bin/env python3
"""Dispatch the existing diagnostic build only after an explicitly marked push.

Uses the repository's ordinary GITHUB_TOKEN (actions:write). GitHub explicitly
allows workflow_dispatch events from that token to start another workflow:
https://docs.github.com/en/actions/concepts/security/github_token

There is no REST compare-and-swap for workflow_dispatch. Check the branch SHA
immediately before dispatch and record a second read afterwards; never claim an
immutable ref guarantee from these checks.
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess

from production_refresh import POWERDIAG, read_contract, select_inputs

REPOSITORY = 'rolling-beans/actions_oplus_sm8750'
BRANCH = 'research/power-loss-diag-r1'
REF = 'refs/heads/' + BRANCH
MARKER = '[build-powerdiag]'
WORKFLOW = 'Build%20Kernel%20AOSP.yml'
WORKFLOW_PATH = '.github/workflows/Build Kernel AOSP.yml'
REF_ENDPOINT = f'repos/{REPOSITORY}/git/ref/heads/{BRANCH}'
WORKFLOW_ENDPOINT = f'repos/{REPOSITORY}/actions/workflows/{WORKFLOW}'


def checked_request(environ, event, contract):
    expected = {'GITHUB_REPOSITORY': REPOSITORY, 'GITHUB_EVENT_NAME': 'push',
                'GITHUB_REF': REF, 'GITHUB_REF_NAME': BRANCH}
    for key, value in expected.items():
        if environ.get(key) != value:
            raise ValueError('dispatch refused: unexpected ' + key)
    sha = environ.get('GITHUB_SHA', '')
    if not re.fullmatch('[0-9a-f]{40}', sha):
        raise ValueError('dispatch refused: invalid commit SHA')
    if event.get('repository', {}).get('full_name') != REPOSITORY or event.get('ref') != REF:
        raise ValueError('dispatch refused: event repository/ref mismatch')
    head = event.get('head_commit') or {}
    if event.get('deleted') or event.get('after') != sha or head.get('id') != sha:
        raise ValueError('dispatch refused: push does not identify this commit')
    if MARKER not in head.get('message', ''):
        raise ValueError('dispatch refused: explicit build marker absent')
    inputs = dict(contract['default_inputs'])
    inputs['github_release'] = False
    inputs['ksumi_lkm'] = False
    selection = select_inputs(contract, inputs, POWERDIAG)
    if not selection['reviewed_default']:
        raise ValueError('dispatch refused: kernel defaults are not reviewed')
    return {'ref': BRANCH, 'inputs': inputs}, sha


def api(method, endpoint, payload=None):
    command = ['gh', 'api', '--method', method, endpoint,
               '-H', 'Accept: application/vnd.github+json',
               '-H', 'X-GitHub-Api-Version: 2022-11-28']
    if payload is not None:
        command += ['--input', '-']
    result = subprocess.run(command, input=None if payload is None else json.dumps(payload),
                            text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            check=True, timeout=60)
    return json.loads(result.stdout) if result.stdout.strip() else None


def current_sha(result):
    if result.get('ref') != REF or result.get('object', {}).get('type') != 'commit':
        raise ValueError('dispatch refused: unexpected branch reference response')
    sha = result['object'].get('sha', '')
    if not re.fullmatch('[0-9a-f]{40}', sha):
        raise ValueError('dispatch refused: invalid remote commit SHA')
    return sha


def dispatch(environ, event, contract, call=api):
    payload, sha = checked_request(environ, event, contract)
    workflow = call('GET', WORKFLOW_ENDPOINT)
    if workflow.get('path') != WORKFLOW_PATH or workflow.get('state') != 'active':
        raise ValueError('dispatch refused: expected active AOSP workflow not found')
    # Keep this read adjacent to the mutation. Do not retry a stale branch by
    # substituting its new commit: that commit needs its own successful checks.
    remote = current_sha(call('GET', REF_ENDPOINT))
    if remote != sha:
        raise ValueError('dispatch refused: branch advanced after module tests')
    call('POST', WORKFLOW_ENDPOINT + '/dispatches', payload)
    after = current_sha(call('GET', REF_ENDPOINT))
    return {'schema': 1, 'status': 'DISPATCHED', 'repository': REPOSITORY,
            'branch': BRANCH, 'requested_commit': sha, 'post_dispatch_head': after,
            'head_stable_after_dispatch': after == sha, 'workflow': WORKFLOW_PATH,
            'inputs': payload['inputs'], 'deployment': False,
            'limitation': 'workflow_dispatch accepts a branch, not an atomic SHA lease; inspect the kernel run head_sha'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', required=True, type=Path)
    args = parser.parse_args()
    event = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
    result = dispatch(os.environ, event, read_contract())
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=2, sort_keys=True)+'\n')
    print(json.dumps({key:result[key] for key in ('status', 'branch', 'requested_commit', 'head_stable_after_dispatch')}))
    if not result['head_stable_after_dispatch']:
        print('::warning::Branch moved around dispatch. Check the kernel run head_sha before accepting artifacts.')
    with Path(os.environ['GITHUB_STEP_SUMMARY']).open('a') as summary:
        summary.write('\n### Requested diagnostic kernel build\n\n'
                      f'- Branch: `{BRANCH}`\n- Checked source commit: `{result["requested_commit"]}`\n'
                      '- The existing AOSP workflow uses the exact reviewed default inputs.\n'
                      '- No release, Telegram message, module installation or kernel flashing is requested.\n'
                      '- Confirm the resulting kernel run head SHA when reviewing its artifacts.\n')
