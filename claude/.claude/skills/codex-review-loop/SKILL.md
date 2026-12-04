---
name: codex-review-loop
description:
  Take a stack of branches through Codex code review and Claude's own code
  review, run as two parallel loops. Each loop's findings are fixed or answered
  as they arrive, and each loop repeats until it changes nothing. Use when the
  user asks to run Codex review on a stack, get a stack through Codex, or handle
  Codex feedback on their PRs.
---

# Codex review loop

The optional argument is the maximum number of rounds for each loop. The default
is 5.

## The stack

The stack is the current branch, the local branches below it down to `main`, and
the local branches built on top of it, ordered bottom to top. Print the list
before starting.

## Tools

An MCP server on the host provides these tools. Their descriptions give the
usage.

- `gh_sync_stack` pushes the branches, and with `--link` links them as a stack
  of PRs.
- `gh_codex_review` asks Codex to review each PR.
- `gh_codex_feedback` reports each PR's open Codex feedback and status.
- `gh_codex_reply` replies to a Codex item, resolves its thread and hides it.

## Before starting

Commit all work on the stack's branches. The host pulls committed branches from
the sandbox, so uncommitted changes never reach the PRs.

If the user asked for a Crit review at the end, note the top branch's commit.

Then call `gh_codex_feedback` on the stack's branches that have PRs. The first
Codex round starts each PR where it already is:

- `open`: handle its feedback, at step 4.
- `pending`: wait for Codex, at step 3.
- `clear`, or no PR yet: sync and request a review, at step 1.

## The two loops

Two review loops run in parallel, each in a background agent, and each batch of
findings is handled as soon as it arrives.

The Codex loop:

1. Sync the stack with `gh_sync_stack`, pulling from the `sandbox` remote. Pass
   only the branches that changed. Pass the whole stack with `--link` when a
   branch has no PR yet. Open the PRs ready for review only if the user asked
   for it.
2. Request reviews with `gh_codex_review`.
3. Start a background agent that waits up to 10 minutes for Codex. Every minute,
   it runs a background `sleep 60`, then calls `gh_codex_feedback` for the PRs
   still `pending`. It returns each PR's last output unchanged.
4. Handle each PR by its status:
   - `open`: handle every piece of open feedback. Then hide the PR's
     `@codex review` comments with `gh_codex_reply`.
   - `pending`: report the PR as stuck, and end the Codex loop.
   - `clear`: nothing to do.

The review loop:

1. Start a background agent that runs the `code-review` skill once on the whole
   stack, the diff from `main` to the top branch, and returns its findings.
2. Handle the findings.

Handle one batch at a time, since both loops change the same stack. Before
applying a finding, check that the code it refers to hasn't changed since the
review that produced it. When a batch changes code, start that loop's next
round. A loop ends when a round changes nothing or it reaches the round limit.
If the review loop changes code after the Codex loop has ended, run one more
Codex round, even past the round limit. If the Codex loop changes code after the
review loop has ended, run one more review round, within its limit. Once both
loops have ended, sync the stack again if the last change hasn't been synced.

## Crit review

Only if the user asked for it: once both loops have ended, run the `crit` skill
on `--range <noted commit>..<top branch>` to show the loops' changes. Handle the
user's comments like findings until the user approves the review. If the review
changed code, run one more Codex round after the approval, then sync the stack.

## Choosing what to address

Address:

- a bug in the code the PR changes;
- another problem in that code, when the fix is in proportion to it.

Decline:

- a new feature;
- a new abstraction or option;
- defensive handling for inputs the callers don't produce;
- a refactor of code outside the PR's change.

## Handling feedback

- A Codex comment or review that reports no issues: hide it without a reply.
- A finding to address: fix it in the commit that introduced the code and
  rebuild the stack, without fix-up commits. For a Codex finding, reply with
  what changed.
- A finding that is wrong or declined: leave the code as it is. For a Codex
  finding, reply with the reason.

Reply to or hide every open Codex item before the next Codex round. An item left
open makes the next wait return straight away with the old feedback.

Write every reply as `Claude:` followed by the text as a block quote, so readers
can tell it was written by an agent:

```markdown
Claude:

> Fixed: the parser now skips blank lines.
```

Never write `@codex` in a reply, because a mention starts a new Codex task. The
next Codex round's `@codex review` comment is what brings Codex back.

Never merge a PR.

## Report

When the loop stops, report for each PR:

- the number of rounds of each loop;
- the findings fixed;
- the findings declined, with the reason, so the user can pick any of them up;
- anything stuck or still open.
