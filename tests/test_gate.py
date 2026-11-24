"""Tests of the commit gate: require_review.sh, mark_reviewed.sh, tree_hash.sh."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "skills" / "code-docs-review" / "scripts"


def git(repo, *args):
    """Runs git in `repo` and returns its stdout."""
    return subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True).stdout


def make_repo(path):
    """Creates a git repository with one tracked and one ignored file."""
    path.mkdir(parents=True, exist_ok=True)
    git(path, "init", "-q")
    (path / "a.txt").write_text("a\n")
    (path / ".gitignore").write_text("build/\n")
    git(path, "add", "-A")
    return path


def hook(command, cwd):
    """Runs the hook as Claude Code does (JSON on stdin) and returns its exit code."""
    payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(cwd)})
    return subprocess.run(["bash", str(SCRIPTS / "require_review.sh")], input=payload,
                          capture_output=True, text=True).returncode


def mark(repo):
    """Records a review of `repo` (mark_reviewed.sh)."""
    subprocess.run(["bash", str(SCRIPTS / "mark_reviewed.sh")], cwd=repo, check=True,
                   capture_output=True)


class GateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.repo = make_repo(self.root / "repo")

    def tearDown(self):
        self.tmp.cleanup()

    def test_other_commands_pass(self):
        for cmd in ("ls", "git status", "git log --grep commit", 'echo "git commit"'):
            self.assertEqual(hook(cmd, self.repo), 0, cmd)

    def test_commit_blocked_without_review(self):
        self.assertEqual(hook("git commit -m x", self.repo), 2)

    def test_commit_allowed_after_review(self):
        mark(self.repo)
        self.assertEqual(hook("git commit -m x", self.repo), 0)

    def test_change_after_review_blocks(self):
        mark(self.repo)
        (self.repo / "a.txt").write_text("changed\n")
        self.assertEqual(hook("git commit -m x", self.repo), 2)

    def test_new_untracked_file_blocks(self):
        mark(self.repo)
        (self.repo / "b.txt").write_text("new\n")
        self.assertEqual(hook("git commit -m x", self.repo), 2)

    def test_staging_and_ignored_files_do_not_matter(self):
        (self.repo / "b.txt").write_text("new\n")
        mark(self.repo)
        git(self.repo, "add", "b.txt")
        (self.repo / "build").mkdir()
        (self.repo / "build" / "out.o").write_text("ignored\n")
        self.assertEqual(hook("git commit -m x", self.repo), 0)

    def test_target_repo_from_cd_and_dash_c(self):
        other = make_repo(self.root / "other")
        mark(self.repo)
        # The hook's cwd is the reviewed repo, but the commit goes elsewhere.
        self.assertEqual(hook(f"cd {other} && git commit -m x", self.repo), 2)
        self.assertEqual(hook(f"git -C {other} commit -m x", self.repo), 2)
        mark(other)
        self.assertEqual(hook(f"cd {other} && git add -A && git commit -m x", self.repo), 0)

    def test_outside_a_repository_passes(self):
        plain = self.root / "plain"
        plain.mkdir()
        self.assertEqual(hook("git commit -m x", plain), 0)


if __name__ == "__main__":
    unittest.main()
