# Thunderbird Android Notes Generator

Generate a starting point for Thunderbird Android b1 release nots.

## Installation

Install using pipx:

```bash
pipx install .
```

Or install from the repository:

```bash
pipx install git+https://github.com/coreycb/thunderbird-android-notes.git
```

## Usage

Set your GitHub token:

```bash
export GITHUB_TOKEN=your_github_token_here
```

Generate notes for a milestone:

```bash
generate-android-b1-notes MILESTONE_NUMBER
```

For example:

```bash
generate-android-b1-notes 42
```

## Development

Install in editable mode with dev dependencies:

```bash
pip install -e ".[dev]"
```
