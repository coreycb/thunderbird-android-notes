#!/usr/bin/env python3
import requests
import os
import sys
import argparse
import re
from urllib.parse import quote

GITHUB_API = "https://api.github.com"

def get_pull_requests_for_milestone(owner, repo, milestone_number, state="all", token=None):
    """
    Returns a list of pull requests for the given milestone in that repo.
    state = "open", "closed", or "all"
    """
    prs = []
    session = requests.Session()
    headers = {}
    if token:
        headers["Authorization"] = f"token {token}"
    # Use pagination
    page = 1
    per_page = 100
    while True:
        url = (
            f"{GITHUB_API}/repos/{owner}/{repo}/issues"
            + f"?milestone={milestone_number}&state={state}&per_page={per_page}&page={page}"
        )
        resp = session.get(url, headers=headers)
        if resp.status_code != 200:
            print(f"Error fetching issues: {resp.status_code} {resp.text}", file=sys.stderr)
            return prs
        batch = resp.json()
        if not batch:
            break
        # Filter to only include pull requests
        for item in batch:
            if item.get("pull_request"):
                prs.append(item)
        if len(batch) < per_page:
            break
        page += 1
    return prs

def get_issues_from_pr(owner, repo, pr_number, token=None):
    """
    Returns a list of issue numbers that are linked to this PR.
    Checks the PR body and timeline for issue references.
    """
    session = requests.Session()
    headers = {}
    if token:
        headers["Authorization"] = f"token {token}"

    issue_numbers = set()

    # Get PR details to check body for issue references
    pr_url = f"{GITHUB_API}/repos/{owner}/{repo}/pulls/{pr_number}"
    resp = session.get(pr_url, headers=headers)
    if resp.status_code == 200:
        pr_data = resp.json()
        body = pr_data.get("body") or ""

        # Look for common patterns: "fixes #123", "closes #456", "#789"
        issue_refs = re.findall(r'#(\d+)', body)
        for ref in issue_refs:
            issue_num = int(ref)
            # Don't include the PR's own number
            if issue_num != pr_number:
                issue_numbers.add(issue_num)

    # Check timeline for connected issues
    timeline_url = f"{GITHUB_API}/repos/{owner}/{repo}/issues/{pr_number}/timeline"
    timeline_headers = headers.copy()
    timeline_headers["Accept"] = "application/vnd.github.mockingbird-preview+json"

    page = 1
    while True:
        paginated_url = f"{timeline_url}?per_page=100&page={page}"
        resp = session.get(paginated_url, headers=timeline_headers)
        if resp.status_code != 200:
            break

        events = resp.json()
        if not events:
            break

        for event in events:
            event_type = event.get("event")
            # Look for connected issues
            if event_type == "connected":
                subject = event.get("subject", {})
                if subject.get("type") == "Issue":
                    # Extract issue number from URL
                    url = subject.get("url", "")
                    if "/issues/" in url:
                        issue_num_str = url.split("/issues/")[-1]
                        try:
                            issue_numbers.add(int(issue_num_str))
                        except ValueError:
                            pass
            # Also check cross-references to issues
            elif event_type == "cross-referenced":
                source = event.get("source", {})
                issue_data = source.get("issue", {})
                # Make sure it's an issue, not another PR
                if not issue_data.get("pull_request") and issue_data.get("number"):
                    issue_numbers.add(issue_data["number"])

        if len(events) < 100:
            break
        page += 1

    return sorted(issue_numbers)

def main():
    parser = argparse.ArgumentParser(
        description="List GitHub issues in thunderbird/thunderbird-android for a milestone"
    )
    parser.add_argument(
        "milestone",
        type=int,
        help="Milestone number (as shown in the GitHub API/URL)",
    )
    args = parser.parse_args()

    owner = "thunderbird"
    repo = "thunderbird-android"
    milestone_number = args.milestone
    token = os.environ.get("GITHUB_TOKEN")  # Expect user to export this

    prs = get_pull_requests_for_milestone(owner, repo, milestone_number, state="all", token=token)

    # Filter out items with titles starting with any of these prefixes (case-insensitive).
    SKIP_PREFIXES = [
        "chore",
        "fix(ci)",
        "ci",
        "refactor",
        "bump versionname",
        "docs",
        "doc",
        "test",
        "rewrite",
    ]
    skip_pattern = re.compile(
        r"^(?:" + "|".join(re.escape(p) for p in SKIP_PREFIXES) + r")",
        re.IGNORECASE,
    )

    filtered = []
    skipped = 0
    for pr in prs:
        title = (pr.get("title") or "").strip()
        if skip_pattern.match(title):
            skipped += 1
            continue
        filtered.append(pr)

    def yaml_quote(value: str) -> str:
        # Keep it single-line and escape quotes for safe YAML scalar usage.
        if value is None:
            value = ""
        s = str(value).replace("\n", " ").strip()
        s = s.replace('"', '\\"')
        return f'"{s}"'

    # Emit YAML list items for remaining PRs.
    for pr in filtered:
        title = (pr.get("title") or "").strip()
        url = pr.get("html_url") or ""
        pr_number = pr.get("number")

        # Get linked issues for this PR
        issue_numbers = get_issues_from_pr(owner, repo, pr_number, token=token)
        issue_list = ", ".join(str(i) for i in issue_numbers) if issue_numbers else ""

        note = yaml_quote(title)
        print(f"  - note: {note}")
        print(f"    short_note: {note}")
        print(f"    pull_requests: [{pr_number}]")
        print(f"    issues: [{issue_list}]")
        print(f"    tag: fixed")
        print(f"    group: 1")

if __name__ == "__main__":
    main()
