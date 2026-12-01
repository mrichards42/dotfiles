#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp>=2,<3"]
# ///
"""Expose shell scripts as MCP tools."""

import re
import subprocess
from pathlib import Path
from typing import Annotated

from mcp.server import MCPServer
from pydantic import Field

# == Helpers =================================================================

mcp = MCPServer("scripts")

CODE = Path("~/code").expanduser()

Repo = Annotated[str, Field(description="GitHub repository, as owner/name.")]


def repo_dir(repo: str) -> Path:
    path = CODE / repo.split("/")[-1]
    if not (path / ".git").exists():
        raise ValueError(f"no checkout of {repo} at {path}")
    return path


def sh(script: str, *args: str, cwd: Path | None = None) -> str:
    proc = subprocess.run(
        [Path(script).expanduser(), *args],
        capture_output=True,
        check=False,
        cwd=cwd,
        text=True,
    )
    if proc.returncode:
        raise RuntimeError(
            f"exit code {proc.returncode}\n{proc.stdout}\n[stderr]\n{proc.stderr}"
        )
    return proc.stdout


def doc(script: str, comment: str = "#") -> str | None:
    block = []
    with Path(script).expanduser().open() as f:
        for i, line in enumerate(f):
            line = line.rstrip("\n")
            if (i == 0 and line.startswith("#!")) or (not block and not line.strip()):
                continue
            if not line.startswith(comment):
                break
            block.append(line.removeprefix(comment).removeprefix(" "))
    return "\n".join(block) or None


def add_script_tool(run, path: str, comment: str, **kwargs) -> None:
    name = re.sub(r"[^A-Za-z0-9]+", "_", Path(path).stem).strip("_").lower()
    mcp.add_tool(run, **{"name": name, "description": doc(path, comment), **kwargs})


def register_script(path: str, comment: str = "#", **kwargs) -> None:
    """Register a script as a tool that takes a list of arguments."""

    def run(args: list[str] = []) -> str:  # noqa: B006
        return sh(path, *args)

    add_script_tool(run, path, comment, **kwargs)


def register_git_script(path: str, comment: str = "#", **kwargs) -> None:
    """Register a script as a tool that runs in a repo's checkout with a list of arguments."""

    def run(repo: Repo, args: list[str] = []) -> str:  # noqa: B006
        return sh(path, *args, cwd=repo_dir(repo))

    add_script_tool(run, path, comment, **kwargs)


# == Scripts =================================================================


register_git_script("~/.local/bin/,gh-sync-stack", annotations={"idempotentHint": True})
register_git_script("~/.local/bin/,gh-codex-review", annotations={"destructiveHint": False})
register_git_script("~/.local/bin/,gh-codex-feedback", annotations={"readOnlyHint": True})
register_git_script("~/.local/bin/,gh-codex-reply", annotations={"destructiveHint": False})
register_git_script("~/.local/bin/,git-sandbox-sync", annotations={"idempotentHint": True, "openWorldHint": False})

register_script("~/.local/bin/,beep", annotations={"readOnlyHint": True, "openWorldHint": False})



# # Typed arguments instead of a free-form list, in place of the script's
# # register_git_script line. The script's own header is still the description.
# @mcp.tool(
#     description=doc("~/.local/bin/,gh-sync-stack"),
#     annotations={"idempotentHint": True},
# )
# def gh_sync_stack(
#     repo: Repo, branches: list[str], pull: str | None = None, open: bool = False
# ) -> str:
#     return sh(
#         "~/.local/bin/,gh-sync-stack",
#         *([f"--pull={pull}"] if pull else []),
#         *(["--open"] if open else []),
#         *branches,
#         cwd=repo_dir(repo),
#     )


mcp.run()
