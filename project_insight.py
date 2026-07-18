from __future__ import annotations

import argparse
import os
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path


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
}


@dataclass
class ProjectInsight:
    root: Path
    file_count: int = 0
    folder_count: int = 0
    source_lines: int = 0
    extensions: Counter[str] = field(default_factory=Counter)
    languages: Counter[str] = field(default_factory=Counter)
    dependency_files: list[str] = field(default_factory=list)
    todos: list[str] = field(default_factory=list)
    largest_files: list[tuple[int, str]] = field(default_factory=list)


def is_text_file(path: Path) -> bool:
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


def walk_files(root: Path):
    for current_root, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        yield Path(current_root), files


def scan_project(root: Path) -> ProjectInsight:
    insight = ProjectInsight(root=root)
    todo_pattern = re.compile(r"\b(TODO|FIXME|HACK)\b[:\s-]*(.*)", re.IGNORECASE)

    for folder, files in walk_files(root):
        insight.folder_count += 1
        for file_name in files:
            path = folder / file_name
            rel = path.relative_to(root).as_posix()
            insight.file_count += 1
            insight.extensions[path.suffix.lower() or "[none]"] += 1

            if path.name in DEPENDENCY_FILES:
                insight.dependency_files.append(rel)

            size = path.stat().st_size if path.exists() else 0
            insight.largest_files.append((size, rel))

            lang = LANG_BY_EXT.get(path.suffix.lower())
            if lang:
                insight.languages[lang] += 1

            if is_text_file(path):
                text = read_text(path)
                lines = text.splitlines()
                insight.source_lines += len(lines)
                for idx, line in enumerate(lines, start=1):
                    match = todo_pattern.search(line)
                    if match:
                        note = match.group(2).strip() or match.group(1)
                        insight.todos.append(f"{rel}:{idx} - {note[:100]}")

    insight.largest_files.sort(reverse=True)
    return insight


def detect_stack(insight: ProjectInsight) -> list[str]:
    stack = set()
    for dep in insight.dependency_files:
        stack.add(DEPENDENCY_FILES.get(Path(dep).name, ""))
    for language, count in insight.languages.items():
        if count:
            stack.add(language)

    if "pubspec.yaml" in {Path(dep).name for dep in insight.dependency_files}:
        stack.add("Flutter")
    if {"HTML", "CSS", "JavaScript"} & set(insight.languages):
        stack.add("Web")
    if "React" in insight.languages:
        stack.add("React")
    return sorted(item for item in stack if item)


def make_report(insight: ProjectInsight) -> str:
    stack = detect_stack(insight)
    lines = [
        "# Project Insight Report",
        "",
        f"Root: `{insight.root}`",
        "",
        "## Summary",
        "",
        f"- Files scanned: {insight.file_count}",
        f"- Folders scanned: {insight.folder_count}",
        f"- Source/text lines: {insight.source_lines}",
        f"- Detected stack: {', '.join(stack) if stack else 'Not detected'}",
        "",
        "## Top File Types",
        "",
    ]

    for ext, count in insight.extensions.most_common(10):
        lines.append(f"- `{ext}`: {count}")

    lines.extend(["", "## Language Signals", ""])
    for lang, count in insight.languages.most_common():
        lines.append(f"- {lang}: {count} files")

    lines.extend(["", "## Dependency And Config Files", ""])
    if insight.dependency_files:
        for dep in sorted(insight.dependency_files):
            lines.append(f"- `{dep}`")
    else:
        lines.append("- None found")

    lines.extend(["", "## Largest Files", ""])
    for size, rel in insight.largest_files[:10]:
        lines.append(f"- `{rel}`: {size / 1024:.1f} KB")

    lines.extend(["", "## TODO Notes", ""])
    if insight.todos:
        for todo in insight.todos[:20]:
            lines.append(f"- `{todo}`")
    else:
        lines.append("- No TODO/FIXME/HACK notes found")

    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a quick Markdown insight report for a project folder.")
    parser.add_argument("path", nargs="?", default=".", help="Project folder to scan.")
    parser.add_argument("--output", "-o", help="Write the report to a Markdown file.")
    args = parser.parse_args()

    root = Path(args.path).expanduser().resolve()
    if not root.exists() or not root.is_dir():
        raise SystemExit(f"Project folder not found: {root}")

    report = make_report(scan_project(root))
    if args.output:
        Path(args.output).write_text(report, encoding="utf-8")
        print(f"Report written to {args.output}")
    else:
        print(report)


if __name__ == "__main__":
    main()
