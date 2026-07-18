# Project Insight Tool

A lightweight command-line tool for quickly understanding a project folder. It scans files, detects the likely tech stack, counts source lines, finds TODO notes, and creates a clean Markdown report.

## Why I Built This

When joining a new coursework or group project, the first task is often understanding what is inside the repository. This tool gives a quick project overview before deeper analysis.

## Features

- Detects common stacks such as Python, JavaScript, React, Flutter, Firebase, SQL, and web projects.
- Counts files, folders, source lines, and top file types.
- Finds dependency/config files such as `package.json`, `pubspec.yaml`, `requirements.txt`, and `firebase.json`.
- Collects TODO/FIXME notes for follow-up.
- Exports a Markdown report.

## Usage

```bash
python project_insight.py path/to/project
```

Save a report:

```bash
python project_insight.py path/to/project --output project_report.md
```

## Example Output

```md
# Project Insight Report

- Files scanned: 128
- Source lines: 9,842
- Detected stack: Flutter, Dart, Firebase
- Top file types: .dart, .yaml, .json
```

## Portfolio Note

This is one of my personal analysis tools for reviewing projects faster and communicating project structure more clearly.
