# Project Insight Tool

A Python CLI for reviewing a project folder before deeper work. It scans files, detects tech-stack signals, checks basic project health, finds TODO notes, flags possible secrets, and exports a Markdown or JSON report.

## Highlights

- Detects Python, JavaScript, React, Flutter, Firebase, Supabase, SQL, web, and config signals.
- Counts files, folders, source lines, blank lines, comment lines, text files, and binary files.
- Finds README files, tests, dependency files, TODO/FIXME/HACK notes, and large files.
- Flags simple project risks such as missing tests, missing README, possible secrets, and binary-heavy repos.
- Exports Markdown for reports or JSON for automation.
- Uses only the Python standard library.

## Quick Start

```bash
python project_insight.py examples/sample_project
```

Write a Markdown report:

```bash
python project_insight.py path/to/project --output project_report.md
```

Write JSON:

```bash
python project_insight.py path/to/project --json --output project_report.json
```

## Install As A CLI

```bash
python -m pip install -e .
project-insight examples/sample_project
```

## Example Report Sections

- Summary
- Project Health
- Top File Types
- Dependency And Config Files
- Key Files
- Notes To Review
- Possible Secrets

## Tests

```bash
python -m unittest discover -s tests -v
```

## Portfolio Note

I built this tool to make project review faster when joining coursework, group projects, or codebases that need quick documentation.
