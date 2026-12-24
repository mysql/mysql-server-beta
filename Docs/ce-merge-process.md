# Merge pipeline

A collaborator with Write access or higher comments `/integrate` on an
approved PR. The collaborator who applied `OCA Verified` must also have
Write access or higher. If verification is missing or the label was applied
by someone without sufficient access, the bot asks an authorized maintainer
to verify the contribution and apply the label. Each resolution PR needs its
own verification, even when the same person opened both PRs. After correcting
the label, retry the command on the original PR.

Only in `mysql/mysql-server-beta`, setting the Actions repository variable
`CE_BETA_OPTIONAL_REVIEW` to exactly `true` temporarily permits ordinary
`/integrate` requests without a +1. Delete the variable to require approval
again for new runs. Cancel any outstanding runs before changing the setting.
Resolution chains, null merges and automation changes still require review.
OCA checks, maintainer access, unresolved threads and outstanding change
requests still block publication when their requirements are unmet.

Changes to workflows, local actions, CI, integration or security sync scripts,
merge policy files and CODEOWNERS require approval of the current PR head
by one of @RidhaOracle, @seemasundara or @gopshank. The reviewer must have
Write access or higher and cannot be the author. This approval also counts
as the ordinary review. The bot checks the actual candidate diffs, including
renames, deletions and changes made during conflict resolution. It repeats
the OCA and review checks before publication. Keep the trusted rules in
`scripts/ce_merge/policy.py` and `.github/CODEOWNERS` in sync.

The PR must target `8.0`, `8.4`, `9.7`, or `trunk`. Target the oldest applicable version;
the pipeline always continues through trunk.

The PR revision run for the current head must predate the command. A later
push invalidates the request, even if a contributor pushes the original
commit back. Wait for the revision record, then post a new command.
The bot checks these records before preparation and publication.

Once the bot authorizes the request, it reacts to the `/integrate` comment
with 🚀 and posts a new PR comment linking to the GitHub Actions run.

One GitHub Actions run does three things:

1. **Prepare:** validate the maintainer and source review, then prepare local
   candidates for the source version and every later version. A conflict fails
   this job before any version branch changes.
2. **Test:** run every affected version in parallel using the ordinary shared
   `scripts/ci` commands: GCC/Clang debug builds, four MTR shards, unit tests,
   and formatting. All jobs must succeed. There are no demo shortcuts or CI
   reuse rules.
3. **Publish:** fast-forward the original target to the reviewed PR head when
   that head contains the current target tip. If the histories diverged,
   create a two-parent merge on the original target. Every forward merge
   between versions uses an explicit two-parent commit, even when a
   fast-forward would be possible. Push the exact tested commits in one
   atomic Git transaction. Each update requires the branch tip used for
   testing. The source PR receives links to the published
   commits. GitHub can mark the PR merged once its head is reachable from the
   target branch.

| PR target | Versions tested in parallel and published atomically |
| --- | --- |
| `8.0` | `8.0` → `8.4` → `9.7` → `trunk` |
| `8.4` | `8.4` → `9.7` → `trunk` |
| `9.7` | `9.7` → `trunk` |
| `trunk` | `trunk` |

PR checks read the MTR profile from the target branch's trusted merge policy.
Integration uses the default branch's policy for each candidate. Keep both
copies aligned. The 8.0 and 8.4 profiles exclude the newer
`component_connection_control`, `jdv` and `router` suites.
The source PR links to the workflow run, where Actions shows progress and failures.

## Enabling 8.0 on a fork

Create the protected `8.0` branch from the reviewed 8.0 baseline and install
the trusted PR workflows, merge policy and executable `scripts/ci` helpers
on that branch. The version jobs read those helpers from the target base.
Merge the baseline forward through 8.4, 9.7 and trunk, resolving differences
without replacing newer version-specific code. Verify each adjacent pair
with `git merge-base --is-ancestor <older> <newer>` before integrating an
8.0 PR. A PR targeting a newer version only checks its own forward chain.

## No persistent coordinator

Different PRs can prepare and test in parallel. Requests on the same PR
queue behind the active run. Only one run publishes at a time across the
repository. If another merge advances a target branch after preparation,
the stale run stops before pushing. Comment `/integrate` again with any
required resolution PRs to test against the new branch tips.

Each run reads the original PR and any resolution PRs named in the maintainer
comment. The temporary candidate
bundle and test plan are artifacts of that run, retained for one day. They are
not committed or pushed to the repository. Each test runner imports the candidates
without receiving the merge credential.

Before pushing, the publication job checks the tree of every candidate.
For a source fast-forward it verifies ancestry and the exact reviewed head.
For a merge it verifies both parents in order.
The workflow rechecks the PR and maintainer authorization. Each branch update
is a fast-forward and uses the original tested tip as an explicit lease.

## Prepare a forward resolution before integration

A contributor can prepare a separate reviewed PR without a bundle whenever
the exact incoming commit is already available. For example, if PR #123
targets `8.4` and contains the current `8.4` tip, its head will be the
incoming commit for `9.7`. With `upstream` pointing to the integration
repository and `origin` to your fork, start from a clean checkout.

```sh
git fetch upstream refs/pull/123/head:refs/remotes/upstream/pr-123 \
  refs/heads/8.4:refs/remotes/upstream/8.4 \
  refs/heads/9.7:refs/remotes/upstream/9.7
source_head=$(git rev-parse upstream/pr-123)
git merge-base --is-ancestor upstream/8.4 "$source_head" &&
  git switch -c resolve-123-97 upstream/9.7 &&
  git merge --no-ff --no-commit "$source_head"
```

If the ancestry check fails, stop. The PR head alone is no longer the
incoming commit. Update the source PR against its target and get fresh
approval before preparing a proactive resolution.
After the merge starts, resolve any conflicts, stage the intended changes
and check the diff before committing.

```sh
git diff --cached
git commit -m "Resolve forward merge of #123 into 9.7"
git push origin HEAD:refs/heads/resolve-123-97
```

Open a PR against `9.7` and get its head approved. Keep it open. Once
both PRs are approved, a maintainer can comment `/integrate #456` on #123,
where #456 is the resolution PR. This works even for a clean forward merge
that needs a version-specific change. Do not squash or rebase the resolution.

No PR description or special title is required. When a maintainer runs
`/integrate` on a later branch, the bot checks the incoming side of new
merges for the head of an open PR targeting an earlier branch. A match
blocks standalone integration. If there is one match, the bot comments
with the command to run on the original PR. If several match, it stops
without choosing one. The bot repeats the check before publication.

The bot also records a link when it validates a supplied resolution.
While the bot comment remains, the resolution stays blocked on its own
even if the original PR changes or closes. The link grants no approval.
Keep the original PR open and preserve merge history. If the source head
changes or disappears before the first check, the bot may miss the link.

If you expect a conflict and cannot prepare the resolution in advance,
run `/integrate` when the PR is ready to publish. A conflict stops publication
and produces a recovery bundle. A clean run publishes all tested versions.

## Resolve a merge conflict

If the conflict is on the original PR's target, resolve it on the original PR
and get the new head approved. For a conflict on a later branch, the bot
comments on the original PR with the exact merge inputs, an artifact link,
and the retry command. Use the branch and ref from that comment.

Run the commands in the comment from your local clone. Push the temporary
resolution branch to your fork and open a PR against the named destination in
the integration repository. Get the resolution PR's head approved.
Keep it open for `/integrate` to use. On the **original** PR, comment
`/integrate #456`, where `456` is the resolution PR number. If a later
merge also conflicts, create another resolution PR and pass both numbers,
for example `/integrate #456 #457`.

The resolution commit must have exactly two parents in order. The first
must be the destination tip and the second must be the proposed incoming
commit. If either input changes, use the new inputs from the failed run to
refresh the resolution and obtain a fresh review. The pipeline rechecks
the resolution reviews before publishing all tested commits together.

## Carry a change forward in history only

On an `8.4` PR, `/integrate --null-merge=9.7,trunk` applies the change to
`8.4` and records it in the history of `9.7` and `trunk`. Each named branch
gets a two-parent merge commit with the same file tree as its current tip.
Use a comma-separated list of later branches. A branch can use either a null
merge or a reviewed forward PR. For example, `/integrate #456 --null-merge=trunk`
can use a reviewed `9.7` forward PR and keep `trunk`'s files unchanged.
All affected branches still run the required tests and publish atomically.

## Failure handling

A test failure or preparation conflict leaves all release branches unchanged.
The formatting job identifies its target branch. If a target moves during
testing, the bot reports the old and new tips and notes any resolution PRs
that may need refreshing. A rejected ref update rejects the entire atomic
push. Retry the original command with any updated resolution PRs. If a push
response is lost, compare every remote tip with the tested plan before
restarting. GitHub records the publication comment separately from the push.

## Daily release history audit

The **Release history audit** workflow runs daily at 04:23 UTC and can also
be started manually from Actions. It reads the ordered branches in the
default branch's merge policy and fetches their commit histories together.
It needs only read access and never requests an App token.

The run summary lists the two tips and the count of earlier commits missing
from each later branch. A missing branch, failed fetch or nonzero count
fails the job. Inspect the first broken pair with
`git log --oneline origin/9.7..origin/8.4` for an 8.4 to 9.7 gap, substituting
the affected versions. Check for an integration in progress and rerun the
audit before planning a reviewed repair. The audit never changes a branch.

An intentional null merge preserves ancestry and passes. This audit does
not certify content equivalence, reviewer identity or the absence of direct
pushes. Use the publication logs and repository rules for those checks.

## Configuration and cutover

`.github/ce-merge-policy.json` supplies the repository, ordered branch chain,
OCA label, GitHub Actions reporting bot ID, private-content restrictions,
and optional per-version MTR suite lists. The fixed job structure lives in
`.github/workflows/ce-merge.yml` and `merge-version-tests.yml`.

Use an organization-owned private GitHub App with workload federation.
Install it only on the target repository with Contents read and write. Set
the Actions variable `APP_CLIENT_ID` to its public client ID. Create the
`ce-merge-production` environment and limit deployments to the protected
default branch. Configure a single federation policy matching the repository,
`.github/workflows/ce-merge.yml`, `trunk`, the `issue_comment` event and
the environment's exact `environment_node_id`. Recreating that environment
requires updating the policy. Do not create a private key. A personal fork
cannot host this configuration. Use a separate organization for trials.

Only the publication job has OIDC permission. It requests an installation
token for the Git push after all affected versions pass. The built-in
Actions token handles API reads, PR comments and commit statuses. The
`bot_user_id` identifies github-actions[bot] for reporting only. Test jobs
receive no publication credentials.

Restrict updates to each release branch and grant this App and designated administrators an always
bypass for update and PR requirements. Keep deletion and non-fast-forward
restrictions in a separate ruleset without bypass. Protect changes to the
trusted workflow, scripts and policy. The App can bypass required reviews,
so authorization checks in the trusted code are essential. Never configure a long-lived merge credential.

Every supported version must contain the trusted shared `scripts/ci` commands.
Confirm that a stale tip prevents every update in an atomic push. Check
that an original PR targeting a release branch shows as merged afterwards.

### Beta rollout

Validate the owner list and contributor permissions in `mysql/mysql-server-beta`.
The PR revision event supplies the source revision for Auto Label and Reset
PR Head State. Test both with a fork PR and another push, then verify Assign
Code Owners after OCA verification. Verify the merge App and branch rules
before enabling publication. Leave unrelated credential-dependent integrations
off until their owners configure them.

Run the local regression tests with the following commands.

```sh
python3 -W error::ResourceWarning -m unittest discover -s scripts/ce_merge/tests -v
node --test scripts/ce_merge/tests/*.test.cjs
```

## Compiler caches

Trusted trunk pushes warm GCC and Clang. Every day at 00:17 UTC the warmer
checks trunk and the 8.0, 8.4 and 9.7 release tips. It builds only missing
compiler and commit pairs, including any evicted entries. Run Trusted Build
Cache manually on trunk to seed the same set. Releases warm GCC for builds
and MTR. Clang falls back to trunk. Only trusted jobs save compiler caches.

Integration and same-repository PR builds prefer an exact base SHA, then
the latest cache for that branch and compiler, then trunk. All producers
and consumers use Ubuntu 24.04 and the same checkout path. Check the
restored key and the per-build ccache statistics in the run log. A cache
download alone does not establish compiler hits. Daily MTR shares its build
across shards as a one-day artifact to leave cache space for compiler objects.
