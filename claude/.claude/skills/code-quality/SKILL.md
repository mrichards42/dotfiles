---
name: code-quality
description:
  Hold a change to a high bar of code quality: have its defenses challenged,
  then have an independent agent audit it against a set of quality questions
  and apply what holds up, then check the applied changes once. Quality only;
  run code review separately for correctness. Use when the user asks to defend
  a change, check it against the surrounding style, or simplify it
  aggressively.
argument-hint: [branch, commit or stack] [attended]
user-invocable: true
---

# Code quality

Arguments: `$ARGUMENTS`

The target is the named branch, commit or stack, by default the current branch's
diff from the default branch. Each fix goes in the earliest commit where it
holds. Settled decisions are what the user has decided, in this conversation or
earlier.

Until the report, post in chat only what the user needs to decide, each with
enough context to decide it. Record everything else for the report.

## Stage

Unattended unless the arguments include `attended` or the user says they're
reading the code.

- **Unattended:** polish as far as possible without the user. Apply everything
  that holds up, including restructuring and removing concepts. Where this skill
  says to ask the user, take the conservative option instead (keep the code or
  the existing model, or reject the edge case), record it, and continue. A
  question settled this way counts as answered.
- **Attended:** the main agent notes each branch's commit first. It takes on its
  own the fix the user would expect from the finding, within one file plus its
  tests. It proposes, with options and a recommendation, anything that adds or
  removes a concept, changes behavior other code relies on, or renames or moves
  code across files or commits, and asks once per round.

When a finding has several possible fixes, size each by the code it leaves
behind, including the changes it forces elsewhere. Attended: take the smallest,
unless the user approved a larger one. Unattended: take the one the main agent
judges best.

End the report with the handoff. Unattended: the decisions made without the
user. Attended: a `git range-diff` command from the noted commits, for the user
to run.

## 1. Defend

The main agent writes a one-line defense for each new function, branch, check,
option and doc paragraph, for the challenger's brief only. "It seemed safer" or
"it might be needed" isn't a defense. Defenses cover only code in the target's
commit range.

New concepts and abstractions come first: a kind of field, flag, option or
vocabulary, a layer or a mechanism. They need the most defense, since every
reader has to learn them. Each one's defense says why the existing model can't
already express it. The main agent asks the user about each before polishing its
code.

## 2. Challenge

Run steps 2 and 3 in parallel.

A read-only background subagent, "the challenger", starts with the target's
commit range, the instructions in step 1, the settled decisions and the main
agent's defenses, and returns a verdict on each defense to the main agent.

1. The challenger reads the diff on its own, then the defenses, and accepts or
   challenges each with the strongest counter-argument.
2. The main agent answers each challenge once. It concedes and adds the change
   to the fixer's list in step 4, or rebuts with evidence.
3. Each rebuttal goes back to the challenger once, and it accepts or holds.
4. The user decides each challenge the challenger still holds. The main agent
   gives both sides and a recommendation.

Record every outcome for the report.

## 3. Audit

A read-only background subagent, "the auditor", starts with the target's commit
range, the questions and return format below word for word, the settled
decisions, and the paths of other repos that consume the changed surface, if
any, but not the defenses, and returns its findings to the main agent.

The auditor answers the questions below over the whole diff, fixtures and
snapshots included, reading the pre-change version of each file the diff changes
substantially. It returns its findings per question, with `file:line`
references, and a ranked list of changes, biggest first, each with a before and
after sketch, why behavior is unchanged, and lines saved. Before calling
something dead, it searches the tests and every caller.

1. **Does it match the rest of the file?** Compare layout, naming, docstrings,
   definition order, validation, control and data flow, and idioms with the code
   already there, the language's conventions, and any coding standards the repo
   documents for those directories.
2. **Can it be simpler?** Look for:
   - wrappers that only forward, and aliases that only rename
   - code an existing helper covers
   - paths that differ only in a parameter, and families of near-duplicate
     helpers
   - a function that branches on the same condition more than once
   - parallel paths that do the same steps in a different order without saying
     why
   - a single-use helper that is one check and whose name adds nothing
   - duplicated data or definitions, including across repos
   - type workarounds a plainer form doesn't need
   - docs that restate the code or other docs, including an example whose output
     the docstring or types already make clear
   - a restructuring that moves code without making it shorter or clearer
3. **Is it too defensive?** Parse or validate input once, at the boundary where
   it enters, and let internal functions trust data that has already passed it.
   Where the language has types, internal functions take the parsed or validated
   type, so they can't receive raw input. A new type for this is a new concept,
   so it goes to the user. Look for:
   - checks scattered through internal code
   - checks for inputs callers can't produce
   - fallbacks for impossible states
   - a relaxed check or widened default that lets a refused input through
     silently
   - an error message that names the helper that checks the rule, not the rule
     broken
4. **Does the text still describe the code?** Search docs, design records,
   docstrings, comments, test titles, fixtures, and commit and PR messages for
   the names, rules and behavior the change removed or renamed. Check claims
   about other systems, libraries or standards against their documentation. Look
   for text describing behavior the change doesn't build, and an interim state
   written as if it were the design.
5. **Does each name say what it holds?** All of it, in the domain terms the
   surrounding code uses, with renames carried to every caller, fixture and doc.
   Avoid a term with several meanings in the domain or the codebase. Names of
   the same kind take the same form, and parallel functions get parallel names.
6. **Is each piece in the right place?** Each concern has one home: the
   narrowest scope that serves all its callers, as close as possible to where
   its data originates. Look for:
   - domain detail in shared code, including an option only one or two callers
     use
   - a special case layered on shared code, a rule a consumer computes that the
     data's owner should serve, or state added downstream to work around a
     problem, with the deeper fix named
   - a function that does two jobs, where the second belongs to its caller
   - a new module for a concept an existing module already holds
   - a helper away from its siblings
   - a function public only because its tests call it
   - a change in the wrong commit

   Trim code and keys nothing uses, unless there's evidence it's planned: the
   user said so, or a doc, ticket, TODO or commit message names the need. Keep
   planned code. When code looks built for a later need but has no evidence
   either way, ask the user.

7. **What do consumers of the changed surface send and expect?** For each
   changed API, schema, argument or output, including in other repos, check that
   its consumers still work with what it now accepts and returns.
8. **Does each test earn its place?**
   - It would fail if the behavior broke; a fix's test failed before the fix.
     When unsure, the auditor says so, and the main agent breaks the code and
     runs the test.
   - It tests behavior callers rely on, through the public entry point.
   - Its setup is one the contract allows and the code still reaches.
   - It doesn't repeat another test's input class and code path.
   - It checks that the result contains the expected shape, not incidental
     structure, counts or order.
   - It's the smallest case that shows the behavior; for a regression, the case
     that exposed the bug.
   - Its title states the behavior.

The main agent then triages the auditor's list:

- It takes each change it would defend. When attended, it takes only those
  within the Attended limit in Stage, and turns the rest into proposals.
- It declines a style change unless the change brings the code closer to the
  file's or the repo's conventions.
- It asks the user before a change to behavior or a settled design decision.
- It holds back changes to code under a question the user hasn't answered.

## 4. Fix

A background subagent, "the fixer", starts with the target and the changes that
pass triage, plus those conceded in step 2, each with its `file:line` and the
intended change. The fixer returns the new commits, the observable behavior
changes, the changes that didn't hold up, and any conflict that needs a judgment
call. One fixer runs at a time, and nothing else uses the target's worktree
while it runs, including test runs. The fixer's brief includes these
instructions word for word:

- Check each change against the code first, including that behavior is
  unchanged, and skip one that doesn't hold up.
- Apply the changes on top of the tip, and run the focused tests, type checkers
  and linters there. This is the tested tree.
- Fold each change into the earliest commit where it holds, rebuild the stack,
  and on each rewritten commit run only checks that finish in a few seconds,
  such as linters on the files it touches. Don't push.
- When a rebuild conflict needs a judgment call, such as which commit owns a
  line, stop and return it to the main agent rather than guess.
- After the rebuild, the new tip's tree must equal the tested tree. Read the
  diff of every regenerated artifact; only the intended changes may appear.
- Moving a change between commits moves its tests with it.
- Note every observable behavior change.
- When a change makes the message of the commit it lands in inaccurate, update
  that message.

## 5. Check the applied changes

Skip this step if step 4 changed no code. Otherwise, run steps 3 and 4 once more
on just those changes, with a new auditor and fixer.

Brief the auditor with the suggestions declined in step 3. It first checks
whether the fixes changed behavior or broke anything, then answers the questions
for the fixes only.

Then stop.

## 6. Finish

The main agent runs the full relevant test suites once, on the tip, in the
background. A failure the changes caused goes to a new fixer, to fix in the
commit it belongs to. The main agent then reports to the user in chat: a summary
of the audit findings, lines removed from code and from tests, observable
behavior changes, suggestions declined and why, the challenges' outcomes,
anything still open, which checks ran (tests, type checkers, linters), and the
handoff.
