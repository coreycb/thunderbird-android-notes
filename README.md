# Thunderbird Android Notes Generator

Generate a starting point for Thunderbird Android b1 release nots.

## Installation

Install using [uv](https://docs.astral.sh/uv/):

```bash
uv tool install .
```

Or install from the repository:

```bash
uv tool install git+https://github.com/coreycb/thunderbird-android-notes.git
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
