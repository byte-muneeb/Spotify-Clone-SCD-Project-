"""Zero-token local quality gate runner for CSE-301 Spotify Web Clone."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import re
import shutil
import subprocess
import sys


@dataclass(frozen=True)
class GateStepResult:
    """Immutable execution outcome for a single quality gate step."""

    name: str
    status: str
    exit_code: int | None
    command_str: str
    output: str


def find_workspace_root(start_path: Path | None = None) -> Path:
    """Locate the workspace root containing AGENTS.md or fall back to cwd.

    Args:
        start_path (Path | None): Starting path for upward traversal.

    Returns:
        Path: Resolved workspace root directory.
    """
    origin = (start_path or Path(__file__)).resolve()
    for candidate in (origin, *origin.parents):
        if (candidate / "AGENTS.md").is_file():
            return candidate
    return Path.cwd().resolve()


def resolve_python_executable(root: Path) -> str:
    """Select backend/.venv Python if present, else current interpreter.

    Args:
        root (Path): Workspace root directory.

    Returns:
        str: Absolute path string to the Python executable.
    """
    candidates = (
        root / "backend" / ".venv" / "Scripts" / "python.exe",
        root / "backend" / ".venv" / "bin" / "python",
    )
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    return sys.executable


def list_files(directory: Path, patterns: tuple[str, ...]) -> list[Path]:
    """Return sorted matching files under a directory.

    Args:
        directory (Path): Base directory to search recursively.
        patterns (tuple[str, ...]): Glob file patterns such as ('*.py',).

    Returns:
        list[Path]: Sorted matching file paths.
    """
    if not directory.is_dir():
        return []
    matched: list[Path] = []
    for pattern in patterns:
        matched.extend(p for p in directory.rglob(pattern) if p.is_file())
    return sorted(set(matched), key=lambda p: p.as_posix().lower())


def run_subprocess(
    name: str,
    cmd: list[str],
    cwd: Path,
) -> GateStepResult:
    """Execute a subprocess and capture its combined stdout and stderr.

    Args:
        name (str): Logical check name.
        cmd (list[str]): Command and argument vector.
        cwd (Path): Working directory for execution.

    Returns:
        GateStepResult: Recorded outcome including status and raw output.
    """
    cmd_str = " ".join(cmd)
    try:
        completed = subprocess.run(
            cmd,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except OSError as exc:
        return GateStepResult(
            name=name,
            status="FAIL",
            exit_code=1,
            command_str=cmd_str,
            output=f"Failed to execute command: {exc}",
        )

    combined = "\n".join(
        part.rstrip()
        for part in (completed.stdout, completed.stderr)
        if part and part.strip()
    )
    status = "PASS" if completed.returncode == 0 else "FAIL"
    return GateStepResult(
        name=name,
        status=status,
        exit_code=completed.returncode,
        command_str=cmd_str,
        output=combined,
    )


def skipped_step(name: str, reason: str) -> GateStepResult:
    """Create a skipped gate step record with an explanatory reason.

    Args:
        name (str): Logical check name.
        reason (str): Human-readable reason the check was skipped.

    Returns:
        GateStepResult: Skipped result record.
    """
    return GateStepResult(
        name=name,
        status="SKIPPED",
        exit_code=None,
        command_str="(skipped)",
        output=reason,
    )


def run_frontend_checks(root: Path) -> list[GateStepResult]:
    """Run frontend typecheck and lint if node_modules and sources exist.

    Args:
        root (Path): Workspace root directory.

    Returns:
        list[GateStepResult]: Results for typecheck and lint or a skip entry.
    """
    frontend_dir = root / "frontend"
    node_modules = frontend_dir / "node_modules"
    src_files = list_files(frontend_dir / "src", ("*.ts", "*.tsx"))
    if not node_modules.is_dir() or not src_files:
        return [
            skipped_step(
                "frontend",
                "frontend/node_modules or frontend/src TS files not present.",
            )
        ]

    npm_bin = shutil.which("npm")
    if npm_bin is None:
        return [
            GateStepResult(
                name="frontend",
                status="FAIL",
                exit_code=1,
                command_str="npm run typecheck",
                output="npm executable not found on PATH.",
            )
        ]

    return [
        run_subprocess(
            "frontend_typecheck", [npm_bin, "run", "typecheck"], frontend_dir
        ),
        run_subprocess(
            "frontend_lint", [npm_bin, "run", "lint"], frontend_dir
        ),
    ]


def execute_all_checks(root: Path) -> list[GateStepResult]:
    """Execute the full ordered quality gate suite.

    Args:
        root (Path): Workspace root directory.

    Returns:
        list[GateStepResult]: Ordered list of all gate check outcomes.
    """
    py_exe = resolve_python_executable(root)
    check_limits_script = Path(__file__).resolve().with_name("check_limits.py")
    backend_dir = root / "backend"
    py_app_files = list_files(backend_dir / "app", ("*.py",))
    results: list[GateStepResult] = [
        run_subprocess(
            "check_limits",
            [py_exe, str(check_limits_script)],
            root,
        )
    ]

    if py_app_files:
        py_targets = [str(p) for p in py_app_files]
        results.append(
            run_subprocess(
                "flake8",
                [
                    py_exe,
                    "-m",
                    "flake8",
                    "--config",
                    str(backend_dir / ".flake8"),
                    str(backend_dir / "app"),
                ],
                root,
            )
        )
        results.append(
            run_subprocess(
                "pylint",
                [
                    py_exe,
                    "-m",
                    "pylint",
                    "--rcfile",
                    str(backend_dir / "pyproject.toml"),
                    "--fail-under=9.0",
                    *py_targets,
                ],
                root,
            )
        )
        results.append(
            run_subprocess(
                "mypy",
                [
                    py_exe,
                    "-m",
                    "mypy",
                    "--config-file",
                    str(backend_dir / "pyproject.toml"),
                    str(backend_dir / "app"),
                ],
                root,
            )
        )
        results.append(
            run_subprocess(
                "bandit",
                [
                    py_exe,
                    "-m",
                    "bandit",
                    "-c",
                    str(backend_dir / "pyproject.toml"),
                    "-r",
                    str(backend_dir / "app"),
                    "-f",
                    "txt",
                ],
                root,
            )
        )
    else:
        reason = "No Python source files found in backend/app/."
        for tool_name in ("flake8", "pylint", "mypy", "bandit"):
            results.append(skipped_step(tool_name, reason))

    test_files = list_files(backend_dir / "tests", ("test*.py",))
    unittest_res = run_subprocess(
        "unittest",
        [
            py_exe,
            "-m",
            "unittest",
            "discover",
            "-s",
            str(backend_dir / "tests"),
            "-v",
        ],
        root,
    )
    if not test_files and unittest_res.exit_code == 5:
        unittest_res = GateStepResult(
            name=unittest_res.name,
            status="PASS",
            exit_code=unittest_res.exit_code,
            command_str=unittest_res.command_str,
            output=unittest_res.output,
        )
    results.append(unittest_res)
    results.extend(run_frontend_checks(root))
    return results


def sanitize_feature_name(raw_name: str) -> str:
    """Sanitize a feature slug for safe cross-platform report filenames.

    Args:
        raw_name (str): User-supplied feature name.

    Returns:
        str: Safe filename segment containing only [A-Za-z0-9_-].
    """
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "-", raw_name.strip()).strip("-")
    return cleaned or "feature"


def format_report_text(
    feature_name: str | None,
    results: list[GateStepResult],
) -> str:
    """Build unmodified plain-text static analysis and test report.

    Args:
        feature_name (str | None): Optional feature label for header.
        results (list[GateStepResult]): Executed check outcomes.

    Returns:
        str: Full multi-section report text.
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = [
        "CSE-301 QUALITY GATE REPORT",
        f"Timestamp: {timestamp}",
        f"Feature: {feature_name or 'general'}",
        "=" * 72,
    ]
    for step in results:
        code_text = "N/A" if step.exit_code is None else str(step.exit_code)
        lines.extend(
            [
                f"[{step.status}] {step.name} (exit_code={code_text})",
                f"Command: {step.command_str}",
                step.output if step.output else "(no output)",
                "-" * 72,
            ]
        )
    return "\n".join(lines) + "\n"


def save_report(
    root: Path,
    feature_name: str,
    report_text: str,
) -> Path:
    """Write timestamped static analysis report under docs/reports/.

    Args:
        root (Path): Workspace root directory.
        feature_name (str): Feature name used in report filename.
        report_text (str): Unmodified report text content.

    Returns:
        Path: Path to the saved report file.
    """
    reports_dir = root / "docs" / "reports" / "static-analysis"
    reports_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    safe_name = sanitize_feature_name(feature_name)
    out_path = reports_dir / f"{stamp}_{safe_name}.txt"
    out_path.write_text(report_text, encoding="utf-8")
    return out_path


def print_summary(results: list[GateStepResult]) -> None:
    """Print an ASCII summary table and detailed outputs to stdout.

    Args:
        results (list[GateStepResult]): Executed check outcomes.
    """
    name_width = max(len("Check"), *(len(r.name) for r in results))
    header = f"{'Check':<{name_width}} | {'Status':<7} | Exit Code"
    divider = "-" * len(header)
    print(header)
    print(divider)
    for step in results:
        code_text = "-" if step.exit_code is None else str(step.exit_code)
        print(f"{step.name:<{name_width}} | {step.status:<7} | {code_text}")
    print(divider)
    for step in results:
        if step.status == "FAIL" and step.output:
            print(f"\n--- {step.name} output ---")
            print(step.output)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments for run_quality_gate.

    Args:
        argv (list[str] | None): Optional CLI argument list override.

    Returns:
        argparse.Namespace: Parsed options namespace.
    """
    parser = argparse.ArgumentParser(
        description="Run local CSE-301 quality gates and optional report."
    )
    parser.add_argument(
        "--save-report",
        dest="save_report",
        default=None,
        help="Feature name for saving report to docs/reports/static-analysis.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point for the CSE-301 local quality gate runner.

    Args:
        argv (list[str] | None): Optional CLI arguments.

    Returns:
        int: 0 if zero checks failed, 1 if any check failed.
    """
    args = parse_args(argv)
    root = find_workspace_root()
    results = execute_all_checks(root)
    print_summary(results)

    if args.save_report:
        report_text = format_report_text(args.save_report, results)
        saved_path = save_report(root, args.save_report, report_text)
        rel_saved = saved_path.relative_to(root).as_posix()
        print(f"Saved unmodified report to: {rel_saved}")

    has_failure = any(step.status == "FAIL" for step in results)
    return 1 if has_failure else 0


if __name__ == "__main__":
    sys.exit(main())
