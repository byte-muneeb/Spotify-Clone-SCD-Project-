"""Deterministic 100-line file limit checker for backend and frontend."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import sys


DEFAULT_MAX_LINES: int = 100


@dataclass(frozen=True)
class FileCheckResult:
    """Immutable result for a single scanned application source file."""

    rel_path: str
    line_count: int
    passed: bool


def find_workspace_root(start_path: Path | None = None) -> Path:
    """Locate the workspace root containing AGENTS.md or fall back to cwd.

    Args:
        start_path (Path | None): Starting path for upward traversal.

    Returns:
        Path: Resolved workspace root directory path.
    """
    origin = (start_path or Path(__file__)).resolve()
    for candidate in (origin, *origin.parents):
        if (candidate / "AGENTS.md").is_file():
            return candidate
    return Path.cwd().resolve()


def collect_source_files(root: Path) -> list[Path]:
    """Collect application source files under backend/app and frontend/src.

    Args:
        root (Path): Workspace root directory.

    Returns:
        list[Path]: Sorted list of matching Python and TypeScript files.
    """
    files: list[Path] = []
    backend_app = root / "backend" / "app"
    if backend_app.is_dir():
        files.extend(p for p in backend_app.rglob("*.py") if p.is_file())

    frontend_src = root / "frontend" / "src"
    if frontend_src.is_dir():
        for pattern in ("*.ts", "*.tsx"):
            files.extend(
                p for p in frontend_src.rglob(pattern) if p.is_file()
            )

    return sorted(set(files), key=lambda p: p.as_posix().lower())


def count_total_lines(file_path: Path) -> int:
    """Count total physical lines in a UTF-8 text file.

    Args:
        file_path (Path): Path to the source file.

    Returns:
        int: Total number of lines including imports, comments, and blanks.
    """
    content = file_path.read_text(encoding="utf-8")
    return len(content.splitlines())


def evaluate_files(
    root: Path,
    max_lines: int = DEFAULT_MAX_LINES,
) -> list[FileCheckResult]:
    """Evaluate all application source files against the max line limit.

    Args:
        root (Path): Workspace root directory.
        max_lines (int): Maximum allowed lines per file.

    Returns:
        list[FileCheckResult]: Line-count results for each discovered file.
    """
    results: list[FileCheckResult] = []
    for file_path in collect_source_files(root):
        line_count = count_total_lines(file_path)
        rel_path = file_path.relative_to(root).as_posix()
        results.append(
            FileCheckResult(
                rel_path=rel_path,
                line_count=line_count,
                passed=line_count <= max_lines,
            )
        )
    return results


def print_report(results: list[FileCheckResult], max_lines: int) -> None:
    """Print an ASCII summary table of file line counts to stdout.

    Args:
        results (list[FileCheckResult]): Evaluated file check results.
        max_lines (int): Maximum allowed line count threshold.
    """
    if not results:
        print(
            "check_limits: 0 application source files found under "
            "backend/app/ or frontend/src/ (Phase 0 setup). PASS."
        )
        return

    path_width = max(len("File"), *(len(r.rel_path) for r in results))
    header = (
        f"{'File':<{path_width}} | {'Lines':>5} | {'Limit':>5} | Status"
    )
    divider = "-" * len(header)
    print(header)
    print(divider)
    for item in results:
        status = "PASS" if item.passed else "FAIL"
        print(
            f"{item.rel_path:<{path_width}} | "
            f"{item.line_count:>5} | {max_lines:>5} | {status}"
        )
    failed = sum(1 for item in results if not item.passed)
    passed = len(results) - failed
    print(divider)
    print(
        f"Checked {len(results)} file(s): {passed} passed, {failed} failed."
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments for check_limits.

    Args:
        argv (list[str] | None): Optional argument vector override.

    Returns:
        argparse.Namespace: Parsed CLI options.
    """
    parser = argparse.ArgumentParser(
        description="Verify <= 100-line limit on app source files."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Optional workspace root directory path.",
    )
    parser.add_argument(
        "--max-lines",
        type=int,
        default=DEFAULT_MAX_LINES,
        help="Maximum allowed lines per source file (default: 100).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point for the deterministic line-limit checker.

    Args:
        argv (list[str] | None): Optional CLI argument list.

    Returns:
        int: 0 if all files pass or none exist, 1 if any file exceeds limit.
    """
    args = parse_args(argv)
    root = args.root.resolve() if args.root else find_workspace_root()
    results = evaluate_files(root=root, max_lines=args.max_lines)
    print_report(results=results, max_lines=args.max_lines)
    has_failure = any(not item.passed for item in results)
    return 1 if has_failure else 0


if __name__ == "__main__":
    sys.exit(main())
