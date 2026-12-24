# Copyright (c) 2026, Oracle and/or its affiliates.
"""Expire integration commands when GitHub records a new PR revision."""
import os

from .github import GitHub
from .policy import Blocked, require, sha


class Actions(GitHub):
    def __init__(self):
        super().__init__({"repository": os.environ["GITHUB_REPOSITORY"]})

    def token(self):
        return os.environ["GH_TOKEN"]

    def runs(self, workflow, query):
        runs = self.pages(f"/actions/workflows/{workflow}.yml/runs?{query}", "workflow_runs")
        require(len(runs) < 1000, "Too many matching workflow runs. Post a fresh /integrate.")
        return runs


def matches_source(run, head):
    return ((run.get("head_repository") or {}).get("id") == head["repo"]["id"]
            and run["head_branch"] == head["ref"])


def check_request(api, github, number, comment):
    # GitHub supplies the revision metadata, independently of the PR author.
    # Do not trust a PR-controlled run title, artifact or commit timestamp.
    head = github.pull(number)["head"]
    current = sha(head["sha"])
    since = comment["created_at"]
    updates = api.runs("pr-revision", f"event=pull_request&created=%3E%3D{since}")
    if any(matches_source(run, head) for run in updates):
        message = ("Integration cancelled because the PR changed after the request. "
                   "Review the latest commit and post a fresh `/integrate` command.")
        github.comment({"number": number}, f"expired-{int(comment['id'])}", message)
        raise Blocked(message)
    revisions = api.runs("pr-revision", f"event=pull_request&head_sha={current}")
    if not any(matches_source(run, head) and run["created_at"] < since
               and run["head_sha"] == current for run in revisions):
        message = ("Integration blocked. No revision record for the current commit predates this request. "
                   "Wait for PR revision or reopen the PR to create a record, "
                   "then post a fresh `/integrate` command.")
        github.comment({"number": number}, f"expired-{int(comment['id'])}", message)
        raise Blocked(message)
    return current
