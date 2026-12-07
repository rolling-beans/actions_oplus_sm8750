import copy
import unittest

import dispatch_powerdiag as d


class DispatchTests(unittest.TestCase):
    def setUp(self):
        self.sha = 'a'*40
        self.env = {'GITHUB_REPOSITORY': d.REPOSITORY, 'GITHUB_EVENT_NAME': 'push',
                    'GITHUB_REF': d.REF, 'GITHUB_REF_NAME': d.BRANCH, 'GITHUB_SHA': self.sha}
        self.event = {'repository': {'full_name': d.REPOSITORY}, 'ref': d.REF,
                      'after': self.sha, 'deleted': False,
                      'head_commit': {'id': self.sha, 'message': 'Add diagnostics '+d.MARKER}}
        self.contract = d.read_contract()
        self.calls = []
        self.head = self.sha

    def api(self, method, endpoint, payload=None):
        self.calls.append((method, endpoint, copy.deepcopy(payload)))
        if method == 'GET' and endpoint == d.WORKFLOW_ENDPOINT:
            return {'state': 'active', 'path': d.WORKFLOW_PATH}
        if method == 'GET' and endpoint == d.REF_ENDPOINT:
            return {'ref': d.REF, 'object': {'type': 'commit', 'sha': self.head}}
        if method == 'POST' and endpoint == d.WORKFLOW_ENDPOINT+'/dispatches':
            return None
        self.fail('unexpected API operation')

    def run_dispatch(self):
        return d.dispatch(self.env, self.event, self.contract, self.api)

    def test_explicit_push_dispatches_exact_defaults_once(self):
        result = self.run_dispatch()
        self.assertEqual(result['requested_commit'], self.sha)
        self.assertTrue(result['head_stable_after_dispatch'])
        self.assertEqual([x[0] for x in self.calls], ['GET', 'GET', 'POST', 'GET'])
        payload = self.calls[2][2]
        self.assertEqual(payload, {'ref': d.BRANCH, 'inputs': self.contract['default_inputs']})
        self.assertIs(payload['inputs']['github_release'], False)
        self.assertIs(payload['inputs']['ksumi_lkm'], False)

    def test_missing_marker_makes_no_api_call(self):
        self.event['head_commit']['message'] = 'ordinary edit'
        with self.assertRaisesRegex(ValueError, 'marker absent'):
            self.run_dispatch()
        self.assertEqual(self.calls, [])

    def test_other_repo_ref_event_or_commit_makes_no_api_call(self):
        for key, value in (('GITHUB_REPOSITORY', 'attacker/fork'),
                           ('GITHUB_EVENT_NAME', 'pull_request'),
                           ('GITHUB_REF', 'refs/heads/master'),
                           ('GITHUB_REF_NAME', 'master'),
                           ('GITHUB_SHA', 'not-a-commit')):
            with self.subTest(key=key):
                env = dict(self.env, **{key:value})
                with self.assertRaises(ValueError):
                    d.dispatch(env, self.event, self.contract, self.api)
        self.assertEqual(self.calls, [])

    def test_event_mismatch_or_deleted_branch_makes_no_api_call(self):
        cases = []
        for key, value in (('after', 'b'*40), ('ref', 'refs/heads/master'), ('deleted', True)):
            cases.append({**self.event, key:value})
        cases.append({**self.event, 'head_commit': {'id':'b'*40, 'message':d.MARKER}})
        for event in cases:
            with self.subTest(event=event):
                with self.assertRaises(ValueError):
                    d.dispatch(self.env, event, self.contract, self.api)
        self.assertEqual(self.calls, [])

    def test_advanced_head_prevents_dispatch(self):
        self.head = 'b'*40
        with self.assertRaisesRegex(ValueError, 'branch advanced'):
            self.run_dispatch()
        self.assertTrue(all(call[0] == 'GET' for call in self.calls))

    def test_disabled_workflow_prevents_dispatch(self):
        def disabled(method, endpoint, payload=None):
            self.calls.append((method, endpoint, payload))
            return {'path':d.WORKFLOW_PATH, 'state':'disabled_manually'}
        with self.assertRaisesRegex(ValueError, 'active AOSP workflow'):
            d.dispatch(self.env, self.event, self.contract, disabled)
        self.assertEqual(len(self.calls), 1)

    def test_branch_movement_after_post_is_reported_without_second_post(self):
        def move_after_post(method, endpoint, payload=None):
            result = self.api(method, endpoint, payload)
            if method == 'POST':
                self.head = 'b'*40
            return result
        report = d.dispatch(self.env, self.event, self.contract, move_after_post)
        self.assertFalse(report['head_stable_after_dispatch'])
        self.assertEqual(report['post_dispatch_head'], 'b'*40)
        self.assertEqual(sum(call[0] == 'POST' for call in self.calls), 1)


if __name__ == '__main__':
    unittest.main()
