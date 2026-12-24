# Copyright (c) 2026, Oracle and/or its affiliates.
"""Read-only audit of the configured public release chain."""
import os
from pathlib import Path

from .git import PublicGraph
from .policy import Blocked, load, require, sha


def audit(graph, branches):
    # Fetch just commits in a single advertisement. Never check out branch code.
    refs = {branch: f'refs/ce-audit/{branch}' for branch in branches}
    graph.run('fetch', '--atomic', '--no-tags', '--filter=tree:0', graph.remote,
              *(f'+refs/heads/{branch}:{ref}' for branch, ref in refs.items()))
    tips = {branch: sha(graph.run('rev-parse', ref)) for branch, ref in refs.items()}
    rows = ['| Earlier tip | Later tip | Missing commits |', '| --- | --- | ---: |']
    failures = []
    for lower, higher in zip(branches, branches[1:]):
        old, new = tips[lower], tips[higher]
        missing = int(graph.run('rev-list', '--count', old, '--not', new))
        rows.append(f'| {lower} `{old[:12]}` | {higher} `{new[:12]}` | {missing} |')
        if missing:
            failures.append(f'{higher} lacks {missing} commits from {lower} ({old[:12]})')
    print('\n'.join(rows))
    if summary := os.environ.get('GITHUB_STEP_SUMMARY'):
        with Path(summary).open('a') as output:
            print('\n'.join(rows), file=output)
    require(not failures, '. '.join(failures))


def main():
    policy = load('.github/ce-merge-policy.json')
    require(os.environ['GITHUB_REPOSITORY'] == policy['repository'], 'Wrong audit repository')
    with PublicGraph(policy) as graph:
        audit(graph, policy['branches'])


if __name__ == '__main__':
    try:
        main()
    except Blocked as error:
        raise SystemExit(str(error)) from None
