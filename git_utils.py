import subprocess
import shutil
from typing import Optional, Tuple

class GitError(Exception):
    """Custom exception raised when a git command fails or git is not installed."""
    pass

def verify_git_installed() -> None:
    """Verifies that the git command line tool is installed on the user's system."""
    if not shutil.which("git"):
        raise GitError(
            "Git command line tool is not installed or not found in system PATH. "
            "Please install Git to use this tool."
        )

def run_git_command(args: list[str]) -> Tuple[str, str, int]:
    """
    Runs a git command safely and returns its stdout, stderr, and return code.
    """
    verify_git_installed()
    try:
        result = subprocess.run(
            ["git"] + args,
            capture_output=True,
            text=True,
            check=False  # Do not auto-raise so we can inspect stderr and return codes
        )
        return result.stdout.strip(), result.stderr.strip(), result.returncode
    except Exception as e:
        raise GitError(f"System error while running git command: {str(e)}")

def is_git_repository() -> bool:
    """Checks if the current directory is inside a Git repository."""
    _, _, code = run_git_command(["rev-parse", "--is-inside-work-tree"])
    return code == 0

def get_staged_diff() -> str:
    """
    Retrieves the raw diff of all STAGED (cached) changes.
    Staged changes are what will be committed.
    """
    stdout, stderr, code = run_git_command(["diff", "--cached"])
    if code != 0:
        raise GitError(f"Failed to fetch staged diff: {stderr}")
    return stdout

def get_unstaged_diff() -> str:
    """Retrieves the raw diff of all UNSTAGED changes."""
    stdout, stderr, code = run_git_command(["diff"])
    if code != 0:
        raise GitError(f"Failed to fetch unstaged diff: {stderr}")
    return stdout

def has_staged_changes() -> bool:
    """Returns True if there are staged changes ready for commit, otherwise False."""
    diff = get_staged_diff()
    return len(diff.strip()) > 0

def has_unstaged_changes() -> bool:
    """Returns True if there are unstaged changes in the directory, otherwise False."""
    diff = get_unstaged_diff()
    return len(diff.strip()) > 0

def has_untracked_files() -> bool:
    """Returns True if there are untracked files in the repository, otherwise False."""
    stdout, stderr, code = run_git_command(["ls-files", "--others", "--exclude-standard"])
    if code != 0:
        raise GitError(f"Failed to check untracked files: {stderr}")
    return len(stdout.strip()) > 0

def stage_all_changes() -> bool:
    """Stages all modified and untracked files in the current workspace (git add -A)."""
    _, stderr, code = run_git_command(["add", "-A"])
    if code != 0:
        raise GitError(f"Failed to stage changes: {stderr}")
    return True

def commit_changes(message: str) -> str:
    """
    Performs a git commit with the given commit message.
    Returns the stdout of the git commit command on success.
    """
    stdout, stderr, code = run_git_command(["commit", "-m", message])
    if code != 0:
        raise GitError(f"Commit failed: {stderr}")
    return stdout
