# code-docs-review

[![CI](https://github.com/MrTarantoga/code-docs-review/actions/workflows/ci.yml/badge.svg)](https://github.com/MrTarantoga/code-docs-review/actions/workflows/ci.yml)

A [Claude Code](https://claude.com/claude-code) plugin that reviews **code,
documentation and comments together**, so they keep telling the same story,
and makes that review **mandatory before every commit**.

Code reviews look for bugs; this one looks for drift: the comment that still
describes last month's logic, the parameter documented with an old default,
the section reference that points to the wrong heading, the build
dependency nothing uses anymore.

## What it checks

- **Code:** overcomplex constructs with a simpler equivalent; dead code,
  parameters, variables, imports, build dependencies and installed packages.
- **Documentation:** missing docs for new files, functions, parameters or
  scripts; wrong section, `file:line` and file references; statements that
  contradict the code or each other; outdated defaults and numbers.
- **Comments:** comments that narrate syntax instead of describing the case,
  over-explaining, leftover fragments and commented-out code, missing
  comments on non-obvious constants, units and conventions.

It reads every file in scope completely, follows each changed name through
the whole repository, and runs mechanical cross-checks (file references,
section numbers, config keys in code vs. config vs. docs) instead of
eyeballing them.

## How it works

1. **Project file:** reads `.claude/code-docs-review.md` for what is
   specific to your project: where the docs are, how to build and test, which
   cross-checks to run, wording rules. Without one, it finds these itself and
   offers to write the file
   ([template](skills/code-docs-review/references/project-file.md)).
2. **Review and fix:** fixes what is clearly wrong (comments, docs,
   references, dead code, simplifications without behavior change).
3. **Open questions, grilling-style:** anything that changes behavior,
   touches production values, cannot be tested, or where code and docs
   disagree and either could be intended, it asks you in rounds: every
   question answerable now, numbered, with the facts and a recommended
   answer; dependent questions wait for the next round.
4. **Verify:** builds, tests and re-runs the cross-checks.
5. **Record:** writes a hash of the reviewed working tree to the repository's
   git dir and reports what changed, what stays open, and what was verified.

The skill runs on Sonnet (`model: sonnet` in its `SKILL.md` frontmatter),
whatever model the session uses; the session's model returns afterwards.

## The commit gate

The plugin installs a `PreToolUse` hook that blocks every `git commit` Claude
runs until the skill has reviewed **exactly the current working tree** of
the repository the commit goes to (it follows `cd <dir> &&` and
`git -C <dir>`):

- The hash covers tracked and untracked files, honors `.gitignore`, and does
  not depend on what is staged.
- Any change after the review, including the review's own fixes, requires
  a new review.
- It gates commits Claude makes. Commits you run yourself in a terminal are
  not affected.

The gate is active in every repository where the plugin is enabled. To skip
it for a project, disable the plugin there (`/plugin` or
`"enabledPlugins": {"code-docs-review@code-docs-review": false}` in the
project's `.claude/settings.local.json`).

## Installation

In Claude Code:

```
/plugin marketplace add MrTarantoga/code-docs-review
/plugin install code-docs-review@code-docs-review
```

Requirements: `git`, `bash` and `python3` (standard library) for the hook.

## Usage

The skill triggers on its own for requests such as:

- "Rework the new code: do the comments still describe it?"
- "Check the docs for wrong references and dead parameters"
- "Clean up before I commit"
- "commit it" (the gate runs the review first)

## Development

CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) runs on every push
and pull request. To run the same checks locally:

```bash
python3 tests/validate_skill.py          # SKILL.md frontmatter, manifests, hook config, file references
python3 -m unittest discover -s tests -v # commit gate tests
ruff check .                             # lint
shellcheck skills/*/scripts/*.sh
```

### Releasing

1. Bump `version` in [`.claude-plugin/plugin.json`](.claude-plugin/plugin.json) and commit.
2. Tag and push: `git tag v1.0.1 && git push origin v1.0.1`.

The [release workflow](.github/workflows/release.yml) checks that the tag
matches `plugin.json`, runs validation and tests, and publishes a GitHub release
with generated notes and a zipped skill folder (`code-docs-review-vX.Y.Z.zip`).

## Licence

[MIT](LICENSE)
