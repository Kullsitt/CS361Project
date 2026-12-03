"""Synchronize standardized V1-V7 milestones, labels, and issues to GitHub.

Default mode is --dry-run (read-only preview). Pass --apply with GITHUB_TOKEN
(or GH_TOKEN) set in the environment to create/update issues on GitHub.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API_ROOT = "https://api.github.com"
DEFAULT_SPEC = Path(__file__).with_name("github_issues_v1_v7.json")


class GitHubClient:
    """Minimal GitHub REST API v3 client using stdlib urllib."""

    def __init__(self, repo: str, token: str | None = None):
        self.repo = repo
        self.token = token

    def request(self, method: str, path: str, payload: dict | None = None) -> tuple[int, object]:
        url = path if path.startswith("https://") else f"{API_ROOT}{path}"
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "frws-issue-sync",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        data = None
        if payload is not None:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json; charset=utf-8"

        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                raw = resp.read().decode("utf-8")
                return resp.status, json.loads(raw) if raw else {}
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"GitHub API {method} {url} failed ({exc.code}): {err_body}") from None

    def list_paginated(self, path: str) -> list[dict]:
        results: list[dict] = []
        page = 1
        sep = "&" if "?" in path else "?"
        while True:
            _, items = self.request("GET", f"{path}{sep}per_page=100&page={page}")
            if not isinstance(items, list) or not items:
                break
            results.extend(items)
            if len(items) < 100:
                break
            page += 1
        return results


def ensure_labels(client: GitHubClient, labels: list[dict], apply: bool) -> None:
    existing = {item["name"].lower(): item for item in client.list_paginated(f"/repos/{client.repo}/labels")}
    for spec in labels:
        key = spec["name"].lower()
        if key in existing:
            cur = existing[key]
            needs_update = (
                cur.get("color", "").lower() != spec["color"].lower()
                or (cur.get("description") or "") != spec.get("description", "")
            )
            if not needs_update:
                continue
            print(f"[LABEL UPDATE] {spec['name']}")
            if apply:
                encoded = urllib.parse.quote(spec["name"], safe="")
                client.request("PATCH", f"/repos/{client.repo}/labels/{encoded}", spec)
        else:
            print(f"[LABEL CREATE] {spec['name']}")
            if apply:
                client.request("POST", f"/repos/{client.repo}/labels", spec)


def ensure_milestones(client: GitHubClient, milestones: list[dict], apply: bool, all_open: bool) -> dict[str, int]:
    existing = {
        item["title"]: item
        for item in client.list_paginated(f"/repos/{client.repo}/milestones?state=all")
    }
    number_map: dict[str, int] = {}
    for spec in milestones:
        target_state = "open" if all_open else spec.get("state", "open")
        payload = {
            "title": spec["title"],
            "state": target_state,
            "description": spec.get("description", ""),
        }
        if spec["title"] in existing:
            cur = existing[spec["title"]]
            number_map[spec["title"]] = cur["number"]
            needs_update = (
                cur.get("state") != target_state
                or (cur.get("description") or "") != payload["description"]
            )
            if needs_update:
                print(f"[MILESTONE UPDATE] #{cur['number']} {spec['title']} ({target_state})")
                if apply:
                    client.request(
                        "PATCH",
                        f"/repos/{client.repo}/milestones/{cur['number']}",
                        payload,
                    )
        else:
            print(f"[MILESTONE CREATE] {spec['title']} ({target_state})")
            if apply:
                _, created = client.request("POST", f"/repos/{client.repo}/milestones", payload)
                number_map[spec["title"]] = created["number"]
    return number_map


def sync_issues(
    client: GitHubClient,
    spec: dict,
    milestone_map: dict[str, int],
    apply: bool,
    skip_existing_updates: bool,
    all_open: bool,
) -> None:
    raw_issues = client.list_paginated(f"/repos/{client.repo}/issues?state=all")
    repo_issues = [item for item in raw_issues if "pull_request" not in item]
    by_number = {item["number"]: item for item in repo_issues}
    by_title = {item["title"]: item for item in repo_issues}

    if not skip_existing_updates:
        for item in spec.get("update_existing", []):
            num = item["number"]
            if num not in by_number:
                print(f"[SKIP] Existing issue #{num} not found in {client.repo}")
                continue
            target_state = "open" if all_open else item.get("state", "closed")
            payload = {
                "title": item["title"],
                "body": item["body"],
                "labels": item.get("labels", []),
                "state": target_state,
            }
            m_title = item.get("milestone")
            if m_title in milestone_map:
                payload["milestone"] = milestone_map[m_title]
            print(f"[ISSUE UPDATE] #{num}: {item['title']} -> {target_state}")
            if apply:
                client.request("PATCH", f"/repos/{client.repo}/issues/{num}", payload)

    for item in spec.get("create_issues", []):
        title = item["title"]
        target_state = "open" if all_open else item.get("state", "open")
        payload = {
            "title": title,
            "body": item["body"],
            "labels": item.get("labels", []),
        }
        m_title = item.get("milestone")
        if m_title in milestone_map:
            payload["milestone"] = milestone_map[m_title]

        if title in by_title:
            cur = by_title[title]
            patch_payload = dict(payload, state=target_state)
            print(f"[ISSUE SYNC EXISTING] #{cur['number']}: {title} -> {target_state}")
            if apply:
                client.request("PATCH", f"/repos/{client.repo}/issues/{cur['number']}", patch_payload)
        else:
            print(f"[ISSUE CREATE] {title} ({m_title}, {target_state})")
            if apply:
                _, created = client.request("POST", f"/repos/{client.repo}/issues", payload)
                if target_state == "closed":
                    client.request(
                        "PATCH",
                        f"/repos/{client.repo}/issues/{created['number']}",
                        {"state": "closed"},
                    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sync FRWS V1-V7 issues to GitHub.")
    parser.add_argument("--spec", type=Path, default=DEFAULT_SPEC, help="Path to JSON issue spec")
    parser.add_argument("--apply", action="store_true", help="Apply changes to GitHub (default is dry-run)")
    parser.add_argument("--skip-existing-updates", action="store_true", help="Only create V3-V7 issues")
    parser.add_argument("--all-open", action="store_true", help="Leave all synced milestones/issues open")
    args = parser.parse_args(argv)

    spec = json.loads(args.spec.read_text(encoding="utf-8"))
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if args.apply and not token:
        print("Error: --apply requires GITHUB_TOKEN or GH_TOKEN environment variable.", file=sys.stderr)
        return 1

    mode = "APPLY" if args.apply else "DRY-RUN"
    print(f"=== FRWS GitHub Issue Sync ({mode}) for {spec['repo']} ===")
    client = GitHubClient(spec["repo"], token=token)

    ensure_labels(client, spec.get("labels", []), apply=args.apply)
    milestone_map = ensure_milestones(
        client,
        spec.get("milestones", []),
        apply=args.apply,
        all_open=args.all_open,
    )
    sync_issues(
        client,
        spec=spec,
        milestone_map=milestone_map,
        apply=args.apply,
        skip_existing_updates=args.skip_existing_updates,
        all_open=args.all_open,
    )

    if not args.apply:
        print("\nDry-run complete. Re-run with GITHUB_TOKEN=... and --apply to write to GitHub.")
    else:
        print("\nSync complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
