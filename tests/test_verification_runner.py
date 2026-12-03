"""The verification command must never report incomplete checks as passed."""
import importlib.util
from pathlib import Path
import unittest

SPEC = importlib.util.spec_from_file_location('verification_runner', Path(__file__).resolve().parents[1] / 'tools/verify_responsive.py')
RUNNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RUNNER)


class VerificationRunnerTests(unittest.TestCase):
    def test_only_complete_automated_run_passes(self):
        self.assertEqual(RUNNER.result_status([{'status': 'passed'}], 'passed'), 'automated_passed')

    def test_browser_block_does_not_hide_source_failure(self):
        self.assertEqual(RUNNER.result_status([{'status': 'failed'}], 'blocked'), 'failed')

    def test_browser_pass_does_not_hide_blocked_source(self):
        self.assertEqual(RUNNER.result_status([{'status': 'blocked'}], 'passed'), 'blocked')

    def test_omitted_or_partial_browser_is_incomplete(self):
        for state in ['not_run', 'partial', 'blocked']:
            with self.subTest(state=state):
                self.assertEqual(RUNNER.result_status([{'status': 'passed'}], state), 'blocked')

    def test_browser_failure_is_a_failure(self):
        self.assertEqual(RUNNER.result_status([{'status': 'passed'}], 'failed'), 'failed')


if __name__ == '__main__':
    unittest.main()
