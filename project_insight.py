from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Iterable


SKIP_DIRS = {
    ".git",
    ".idea",
    ".vscode",
    "__pycache__",
    "node_modules",
    "build",
    "dist",
    ".dart_tool",
    ".venv",
    "venv",
}

TEXT_EXTENSIONS = {
    ".py",
    ".ipynb",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".dart",
    ".html",
    ".css",
    ".sql",
    ".json",
    ".yaml",
    ".yml",
    ".md",
    ".txt",
    ".xml",
    ".toml",
    ".ini",
    ".cfg",
    ".env",
}

LANG_BY_EXT = {
    ".py": "Python",
    ".ipynb": "Jupyter Notebook",
    ".js": "JavaScript",
    ".jsx": "React",
    ".ts": "TypeScript",
    ".tsx": "React",
    ".dart": "Dart",
    ".html": "HTML",
    ".css": "CSS",
    ".sql": "SQL",
    ".json": "JSON",
    ".yaml": "YAML",
    ".yml": "YAML",
    ".md": "Markdown",
    ".toml": "TOML",
    ".xml": "XML",
}

DEPENDENCY_FILES = {
    "package.json": "Node.js",
    "vite.config.js": "Vite",
    "next.config.js": "Next.js",
    "requirements.txt": "Python",
    "pyproject.toml": "Python",
    "Pipfile": "Python",
    "pubspec.yaml": "Flutter",
    "firebase.json": "Firebase",
    "supabase_storage_setup.sql": "Supabase",
    "Dockerfile": "Docker",
    "analysis_options.yaml": "Dart analysis",
}

SECRET_PATTERNS = [
    re.compile(r"(api[_-]?key|secret|token|password)\s*[:=]\s*[^ \n\r\t]{8,}", re.IGNORECASE),
    re.compile(r"-----BEGIN [A-Z ]+PRIVATE KEY-----", re.IGNORECASE),
    re.compile(r"gh[pousr]_[A-Za-z0-9_]{20,}", re.IGNORECASE),
]

TODO_PATTERN = re.compile(r"\b(TODO|FIXME|HACK|REVIEW)\b[:\s-]*(.*)", re.IGNORECASE)


@dataclass
class FileRecord:
    path: str
    size: int
    lines: int
    extension: str
    language: str
    text: bool


@dataclass
class ProjectAnalysis:
    root: str
    file_count: int = 0
    folder_count: int = 0
    text_file_count: int = 0
    binary_file_count: int = 0
    source_lines: int = 0
    blank_lines: int = 0
    comment_lines: int = 0
    extensions: Counter[str] = field(default_factory=Counter)
    languages: Counter[str] = field(default_factory=Counter)
    dependency_files: list[str] = field(default_factory=list)
    readme_files: list[str] = field(default_factory=list)
    test_files: list[str] = field(default_factory=list)
    todos: list[str] = field(default_factory=list)
    secrets: list[str] = field(default_factory=list)
    largest_files: list[tuple[int, str]] = field(default_factory=list)
    files: list[FileRecord] = field(default_factory=list)
    stack: list[str] = field(default_factory=list)
    health_flags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        payload = asdict(self)
        payload["extensions"] = dict(self.extensions)
        payload["languages"] = dict(self.languages)
        return payload


def is_text_file(path: Path) -> bool:
    if path.suffix.lower() in TEXT_EXTENSIONS:
        return True
    try:
        chunk = path.read_bytes()[:2048]
    except OSError:
        return False
    return b"\0" not in chunk


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def iter_project_files(root: Path) -> Iterable[Path]:
    for current_root, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            yield Path(current_root) / name


def count_lines(text: str) -> tuple[int, int, int]:
    lines = text.splitlines()
    total = len(lines)
    blanks = sum(1 for line in lines if not line.strip())
    comments = sum(1 for line in lines if line.strip().startswith(("#", "//", "--", "<!--")))
    return total, blanks, comments


def detect_stack(analysis: ProjectAnalysis) -> list[str]:
    stack: set[str] = set()

    for record in analysis.files:
        if record.language:
            stack.add(record.language)

    names = {Path(item).name for item in analysis.dependency_files}
    for dep in names:
        marker = DEPENDENCY_FILES.get(dep)
        if marker:
            stack.add(marker)

    if "pubspec.yaml" in names:
        stack.add("Flutter")
    if "package.json" in names:
        stack.add("Node.js")
    if {"HTML", "CSS", "JavaScript"} & stack:
        stack.add("Web")
    if {"Python", "Jupyter Notebook"} & stack:
        stack.add("Python")
    return sorted(stack)


def scan_project(root: Path) -> ProjectAnalysis:
    analysis = ProjectAnalysis(root=str(root))
    all_files: list[Path] = list(iter_project_files(root))
    analysis.file_count = len(all_files)
    analysis.folder_count = sum(1 for _ in os.walk(root))

    for path in all_files:
        rel = path.relative_to(root).as_posix()
        ext = path.suffix.lower() or "[none]"
        size = path.stat().st_size
        text = is_text_file(path)
        language = LANG_BY_EXT.get(path.suffix.lower(), "")

        if text:
            analysis.text_file_count += 1
            content = read_text(path)
            total, blanks, comments = count_lines(content)
            analysis.source_lines += total
            analysis.blank_lines += blanks
            analysis.comment_lines += comments
            for match in TODO_PATTERN.finditer(content):
                note = match.group(2).strip() or match.group(1).upper()
                analysis.todos.append(f"{rel}: {note[:120]}")
            for pattern in SECRET_PATTERNS:
                if pattern.search(content):
                    analysis.secrets.append(rel)
                    break
        else:
            analysis.binary_file_count += 1
            total = 0

        if path.name.lower().startswith("readme"):
            analysis.readme_files.append(rel)
        if "test" in path.parts or path.name.startswith("test_") or path.name.endswith("_test.py"):
            analysis.test_files.append(rel)
        if path.name in DEPENDENCY_FILES:
            analysis.dependency_files.append(rel)

        analysis.extensions[ext] += 1
        if language:
            analysis.languages[language] += 1
        analysis.largest_files.append((size, rel))
        analysis.files.append(
            FileRecord(
                path=rel,
                size=size,
                lines=total,
                extension=ext,
                language=language,
                text=text,
            )
        )

    analysis.largest_files.sort(reverse=True)
    analysis.stack = detect_stack(analysis)
    analysis.health_flags = build_health_flags(analysis)
    return analysis


def build_health_flags(analysis: ProjectAnalysis) -> list[str]:
    flags: list[str] = []
    if not analysis.readme_files:
        flags.append("No README found")
    if not analysis.test_files:
        flags.append("No tests detected")
    if analysis.secrets:
        flags.append("Potential secrets detected")
    if analysis.todos:
        flags.append(f"{len(analysis.todos)} follow-up notes")
    if analysis.binary_file_count > analysis.text_file_count:
        flags.append("Binary-heavy repository")
    return flags


def render_markdown(analysis: ProjectAnalysis) -> str:
    lines = [
        "# Project Insight Report",
        "",
        f"Root: `{analysis.root}`",
        "",
        "## Summary",
        "",
        f"- Files scanned: {analysis.file_count}",
        f"- Folders scanned: {analysis.folder_count}",
        f"- Text files: {analysis.text_file_count}",
        f"- Binary files: {analysis.binary_file_count}",
        f"- Source/text lines: {analysis.source_lines}",
        f"- Blank lines: {analysis.blank_lines}",
        f"- Comment lines: {analysis.comment_lines}",
        f"- Detected stack: {', '.join(analysis.stack) if analysis.stack else 'Not detected'}",
        "",
        "## Project Health",
        "",
    ]

    if analysis.health_flags:
        lines.extend(f"- {flag}" for flag in analysis.health_flags)
    else:
        lines.append("- No obvious risks detected")

    lines.extend(["", "## Top File Types", ""])
    for ext, count in analysis.extensions.most_common(10):
        lines.append(f"- `{ext}`: {count}")

    lines.extend(["", "## Dependency And Config Files", ""])
    if analysis.dependency_files:
        for dep in sorted(analysis.dependency_files):
            lines.append(f"- `{dep}`")
    else:
        lines.append("- None found")

    lines.extend(["", "## Key Files", ""])
    for size, rel in analysis.largest_files[:8]:
        lines.append(f"- `{rel}`: {size / 1024:.1f} KB")

    lines.extend(["", "## Notes To Review", ""])
    if analysis.todos:
        for todo in analysis.todos[:20]:
            lines.append(f"- `{todo}`")
    else:
        lines.append("- No TODO/FIXME notes found")

    lines.extend(["", "## Possible Secrets", ""])
    if analysis.secrets:
        for rel in sorted(set(analysis.secrets)):
            lines.append(f"- `{rel}`")
    else:
        lines.append("- None found")

    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate a Markdown insight report for a project folder.")
    parser.add_argument("path", nargs="?", default=".", help="Project folder to scan.")
    parser.add_argument("--output", "-o", help="Write Markdown output to a file.")
    parser.add_argument("--json", action="store_true", help="Print JSON instead of Markdown.")
    args = parser.parse_args(argv)

    root = Path(args.path).expanduser().resolve()
    if not root.exists() or not root.is_dir():
        raise SystemExit(f"Project folder not found: {root}")

    analysis = scan_project(root)
    if args.json:
        payload = json.dumps(analysis.to_dict(), indent=2, ensure_ascii=False)
        if args.output:
            Path(args.output).write_text(payload, encoding="utf-8")
            print(f"JSON written to {args.output}")
        else:
            print(payload)
        return 0

    report = render_markdown(analysis)
    if args.output:
        Path(args.output).write_text(report, encoding="utf-8")
        print(f"Report written to {args.output}")
    else:
        print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
