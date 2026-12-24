# Copyright (c) 2026, Oracle and/or its affiliates.
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.ce_merge.audit import audit
from scripts.ce_merge.git import PublicGraph
from scripts.ce_merge.policy import Blocked
from scripts.ce_merge.tests.fixtures import POLICY, Repo


class HistoryTests(unittest.TestCase):
    def test_missing_forward_merge_and_null_merge(self):
        with tempfile.TemporaryDirectory() as root, patch.dict(os.environ, GITHUB_STEP_SUMMARY=str(Path(root) / 'report')):
            repo = Repo(Path(root) / 'repo')
            repo.commit('fix', 'new')
            with PublicGraph(POLICY, str(repo.path)) as graph:
                with self.assertRaisesRegex(Blocked, 'trunk lacks 1 commit'):
                    audit(graph, POLICY['branches'])
                repo.git('checkout', 'trunk')
                repo.git('merge', '-s', 'ours', '--no-ff', 'lts', '-m', 'Null merge')
                audit(graph, POLICY['branches'])
                self.assertIn('| 0 |', (Path(root) / 'report').read_text())
                with self.assertRaises(Blocked):
                    audit(graph, ['lts', 'missing', 'trunk'])
