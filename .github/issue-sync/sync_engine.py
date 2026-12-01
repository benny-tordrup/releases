#!/usr/bin/env python3
"""
Bidirectional GitHub Issue Synchronization Engine for benny-tordrup/releases.
Uses only the Python 3 standard library (urllib.request, json, re, argparse)
so GitHub Actions runners require zero pip installs.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

SYNC_SOURCE_RE = re.compile(
    r"<!--\s*SYNC_SOURCE:\s*repo=([^;\s]+);issue=(\d+);project=([^;\s>]+)(?:;fingerprint=([^;\s>]*))?\s*-->"
)
SYNC_TARGET_RE = re.compile(
    r"<!--\s*SYNC_TARGET:\s*repo=([^;\s]+);issue=(\d+);project=([^;\s>]+)\s*-->"
)
SYNCED_COMMENT_MARKER = "<!-- SYNCED_COMMENT"
FORM_PROJECT_RE = re.compile(
    r"###\s+Application\s*/\s*Project[ \t]*\r?\n\s*([^\r\n]+)", re.IGNORECASE
)
FORM_FINGERPRINT_RE = re.compile(
    r"###\s+Exception\s+Fingerprint[ \t]*\r?\n\s*([a-f0-9]{8,64})", re.IGNORECASE
)


class GitHubApiClient:
    def __init__(self, token: str, api_base: str = "https://api.github.com") -> None:
        self._token = token
        self._api_base = api_base.rstrip("/")

    def request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | list[Any] | None = None,
    ) -> Any:
        url = f"{self._api_base}/{path.lstrip('/')}"
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {self._token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "benny-tordrup-issue-sync-engine/1.0",
        }
        if data is not None:
            headers["Content-Type"] = "application/json; charset=utf-8"

        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else None
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(
                f"GitHub API {method} {path} failed with HTTP {exc.code}: {err_body}"
            ) from exc


def resolve_project_from_public_issue(
    issue: dict[str, Any], registry: dict[str, Any]
) -> dict[str, Any] | None:
    projects: dict[str, dict[str, Any]] = registry.get("projects", {})
    existing_labels = {lbl["name"].lower() for lbl in issue.get("labels", [])}

    for proj in projects.values():
        if proj["projectLabel"].lower() in existing_labels:
            return proj

    body = issue.get("body") or ""
    match = FORM_PROJECT_RE.search(body)
    if match:
        selected_name = match.group(1).strip().lower()
        for proj in projects.values():
            if (
                proj["displayName"].lower() == selected_name
                or proj["slug"].lower() == selected_name
            ):
                return proj

    return None


def find_sync_target_in_public_comments(
    client: GitHubApiClient, public_repo: str, public_issue_num: int
) -> tuple[str, int, str] | None:
    comments = client.request(
        "GET", f"/repos/{public_repo}/issues/{public_issue_num}/comments?per_page=100"
    )
    for comment in comments or []:
        body = comment.get("body") or ""
        match = SYNC_TARGET_RE.search(body)
        if match:
            return match.group(1), int(match.group(2)), match.group(3)
    return None


def find_existing_open_issue_by_fingerprint(
    client: GitHubApiClient, private_repo: str, fingerprint: str
) -> int | None:
    issues = client.request(
        "GET",
        f"/repos/{private_repo}/issues?state=open&labels=type:exception&per_page=100",
    )
    marker = f"fingerprint={fingerprint}"
    for item in issues or []:
        if "pull_request" in item:
            continue
        body = item.get("body") or ""
        if marker in body or fingerprint in body:
            return int(item["number"])
    return None


def find_mirrored_comment_id(
    client: GitHubApiClient, repo: str, issue_num: int, source_comment_id: int
) -> int | None:
    marker = f"<!-- SYNCED_COMMENT: source_comment_id={source_comment_id} -->"
    comments = client.request(
        "GET", f"/repos/{repo}/issues/{issue_num}/comments?per_page=100"
    )
    for comment in comments or []:
        if marker in (comment.get("body") or ""):
            return int(comment["id"])
    return None


def build_private_issue_body(
    public_repo: str,
    public_issue: dict[str, Any],
    project_slug: str,
    fingerprint: str = "",
) -> str:
    public_num = public_issue["number"]
    public_url = public_issue["html_url"]
    reporter = public_issue["user"]["login"]
    raw_body = public_issue.get("body") or ""
    fp_suffix = f";fingerprint={fingerprint}" if fingerprint else ""

    return "\n".join(
        [
            f"<!-- SYNC_SOURCE: repo={public_repo};issue={public_num};project={project_slug}{fp_suffix} -->",
            "> [!NOTE]",
            f"> Synced from public issue [{public_repo}#{public_num}]({public_url}) reported by **@{reporter}**.",
            "> Prefix any comment on this issue with `/public ` to post your reply back to the public issue.",
            "",
            raw_body,
        ]
    )


def handle_forward_sync(
    client: GitHubApiClient, registry: dict[str, Any], event: dict[str, Any]
) -> None:
    public_repo = registry["publicIntakeRepository"]
    action = event.get("action", "")
    issue = event["issue"]
    public_num = int(issue["number"])

    # Flow 2: Public comment created or edited
    if "comment" in event:
        comment = event["comment"]
        comment_body = comment.get("body") or ""
        if SYNCED_COMMENT_MARKER in comment_body:
            return

        target = find_sync_target_in_public_comments(client, public_repo, public_num)
        if not target:
            return

        private_repo, private_num, _ = target
        source_id = int(comment["id"])
        author = comment["user"]["login"]
        comment_url = comment["html_url"]
        mirrored_body = "\n".join(
            [
                f"<!-- SYNCED_COMMENT: source_comment_id={source_id} -->",
                f"> **@{author}** commented on [{public_repo}#{public_num}]({comment_url}):",
                "",
                comment_body,
            ]
        )

        existing_id = find_mirrored_comment_id(
            client, private_repo, private_num, source_id
        )
        if existing_id is not None:
            client.request(
                "PATCH",
                f"/repos/{private_repo}/issues/comments/{existing_id}",
                {"body": mirrored_body},
            )
        else:
            client.request(
                "POST",
                f"/repos/{private_repo}/issues/{private_num}/comments",
                {"body": mirrored_body},
            )
        return

    # Flow 1: New public issue opened (or labeled)
    target = find_sync_target_in_public_comments(client, public_repo, public_num)
    if target is None and action in ("opened", "labeled", "reopened"):
        proj = resolve_project_from_public_issue(issue, registry)
        if proj is None:
            print(f"No matching project found in registry for issue #{public_num}.")
            return

        project_slug = proj["slug"]
        project_label = proj["projectLabel"]
        private_repo = proj["privateRepository"]

        # Ensure project:<slug> label is present on the public issue
        client.request(
            "POST",
            f"/repos/{public_repo}/issues/{public_num}/labels",
            {"labels": [project_label]},
        )

        body = issue.get("body") or ""
        fp_match = FORM_FINGERPRINT_RE.search(body)
        fingerprint = fp_match.group(1).lower() if fp_match else ""

        existing_private_num = (
            find_existing_open_issue_by_fingerprint(client, private_repo, fingerprint)
            if fingerprint
            else None
        )

        if existing_private_num is not None:
            private_num = existing_private_num
            client.request(
                "POST",
                f"/repos/{private_repo}/issues/{private_num}/comments",
                {
                    "body": "\n".join(
                        [
                            "<!-- SYNCED_COMMENT -->",
                            f"Additional occurrence of exception fingerprint `{fingerprint}` reported in [{public_repo}#{public_num}]({issue['html_url']}) by **@{issue['user']['login']}**.",
                        ]
                    )
                },
            )
        else:
            private_labels = list(proj.get("defaultPrivateLabels", []))
            for lbl in issue.get("labels", []):
                name = lbl["name"]
                if name not in private_labels:
                    private_labels.append(name)
            if project_label not in private_labels:
                private_labels.append(project_label)

            created = client.request(
                "POST",
                f"/repos/{private_repo}/issues",
                {
                    "title": issue["title"],
                    "body": build_private_issue_body(
                        public_repo, issue, project_slug, fingerprint
                    ),
                    "labels": private_labels,
                },
            )
            private_num = int(created["number"])

        ack_body = "\n".join(
            [
                f"<!-- SYNC_TARGET: repo={private_repo};issue={private_num};project={project_slug} -->",
                "<!-- SYNCED_COMMENT -->",
                f"Thank you for your report! This issue has been logged in the internal **{proj['displayName']}** issue tracker as reference `#{private_num}`. Status updates and public replies from the maintainers will appear here automatically.",
            ]
        )
        client.request(
            "POST",
            f"/repos/{public_repo}/issues/{public_num}/comments",
            {"body": ack_body},
        )
        return

    if target is None:
        return

    private_repo, private_num, project_slug = target

    # Flow 5A: Public reporter edited issue title or body
    if action == "edited":
        private_issue = client.request(
            "GET", f"/repos/{private_repo}/issues/{private_num}"
        )
        src_match = SYNC_SOURCE_RE.search(private_issue.get("body") or "")
        fp = src_match.group(4) if (src_match and src_match.group(4)) else ""
        client.request(
            "PATCH",
            f"/repos/{private_repo}/issues/{private_num}",
            {
                "title": issue["title"],
                "body": build_private_issue_body(
                    public_repo, issue, project_slug, fp
                ),
            },
        )
        return

    # Flow 5B: Public reporter closed or reopened the public issue
    if action in ("closed", "reopened"):
        desired_state = "closed" if action == "closed" else "open"
        private_issue = client.request(
            "GET", f"/repos/{private_repo}/issues/{private_num}"
        )
        if private_issue.get("state") == desired_state:
            return

        actor = event.get("sender", {}).get("login", "reporter")
        client.request(
            "POST",
            f"/repos/{private_repo}/issues/{private_num}/comments",
            {
                "body": f"<!-- SYNCED_COMMENT -->\nPublic issue [{public_repo}#{public_num}]({issue['html_url']}) was **{action}** by **@{actor}**."
            },
        )
        patch_payload: dict[str, Any] = {"state": desired_state}
        if desired_state == "closed" and issue.get("state_reason"):
            patch_payload["state_reason"] = issue["state_reason"]
        client.request(
            "PATCH", f"/repos/{private_repo}/issues/{private_num}", patch_payload
        )


def resolve_project_for_reverse_sync(
    registry: dict[str, Any],
    project_slug: str,
    src_project_slug: str,
    repo_full_name: str = "",
) -> tuple[str, dict[str, Any]]:
    projects: dict[str, dict[str, Any]] = registry.get("projects", {})

    for candidate in (project_slug.strip(), src_project_slug.strip()):
        if not candidate:
            continue
        if candidate in projects:
            return candidate, projects[candidate]
        candidate_lower = candidate.lower()
        for key, proj in projects.items():
            if (
                key.lower() == candidate_lower
                or str(proj.get("slug", "")).lower() == candidate_lower
            ):
                return str(proj.get("slug", key)), proj

    repo_lower = repo_full_name.strip().lower()
    if repo_lower:
        for key, proj in projects.items():
            if str(proj.get("privateRepository", "")).strip().lower() == repo_lower:
                return str(proj.get("slug", key)), proj

    fallback_slug = project_slug.strip() or src_project_slug.strip()
    return fallback_slug, {}


def handle_reverse_sync(
    client: GitHubApiClient,
    registry: dict[str, Any],
    project_slug: str,
    event: dict[str, Any],
) -> None:
    issue = event["issue"]
    private_body = issue.get("body") or ""
    src_match = SYNC_SOURCE_RE.search(private_body)
    if not src_match:
        return

    public_repo = src_match.group(1)
    public_num = int(src_match.group(2))
    src_project_slug = src_match.group(3)
    repo_full_name = (event.get("repository") or {}).get("full_name") or os.environ.get(
        "GITHUB_REPOSITORY", ""
    )
    resolved_slug, proj = resolve_project_for_reverse_sync(
        registry, project_slug, src_project_slug, repo_full_name
    )
    display_name = proj.get("displayName", resolved_slug)
    prefix = registry.get("publicCommentPrefix", "/public").strip()
    allowed_prefixes = tuple(
        p.lower() for p in registry.get("allowedPublicLabelPrefixes", [])
    )
    action = event.get("action", "")

    # Flow 3: Developer commented or edited a comment in the private repository
    if "comment" in event:
        comment = event["comment"]
        raw_body = comment.get("body") or ""
        if SYNCED_COMMENT_MARKER in raw_body:
            return

        source_id = int(comment["id"])
        existing_public_comment_id = find_mirrored_comment_id(
            client, public_repo, public_num, source_id
        )
        stripped = raw_body.lstrip()
        has_public_prefix = stripped.lower().startswith(prefix.lower()) and (
            len(stripped) == len(prefix) or stripped[len(prefix)].isspace()
        )

        if not has_public_prefix:
            # If the comment previously had /public and the developer removed it on edit, delete the public comment
            if action == "edited" and existing_public_comment_id is not None:
                client.request(
                    "DELETE",
                    f"/repos/{public_repo}/issues/comments/{existing_public_comment_id}",
                )
            return

        public_reply_text = stripped[len(prefix) :].lstrip()
        formatted_public_comment = "\n".join(
            [
                f"<!-- SYNCED_COMMENT: source_comment_id={source_id} -->",
                f"**Maintainer Response (`{display_name}` team):**",
                "",
                public_reply_text,
            ]
        )

        if existing_public_comment_id is not None:
            client.request(
                "PATCH",
                f"/repos/{public_repo}/issues/comments/{existing_public_comment_id}",
                {"body": formatted_public_comment},
            )
        else:
            client.request(
                "POST",
                f"/repos/{public_repo}/issues/{public_num}/comments",
                {"body": formatted_public_comment},
            )
        return

    # Flow 4A: Developer added or removed a label on the private issue
    if action in ("labeled", "unlabeled") and "label" in event:
        label_name = event["label"]["name"]
        if not label_name.lower().startswith(allowed_prefixes):
            return

        if action == "labeled":
            client.request(
                "POST",
                f"/repos/{public_repo}/issues/{public_num}/labels",
                {"labels": [label_name]},
            )
        else:
            encoded_name = urllib.parse.quote(label_name, safe="")
            try:
                client.request(
                    "DELETE",
                    f"/repos/{public_repo}/issues/{public_num}/labels/{encoded_name}",
                )
            except RuntimeError:
                pass
        return

    # Flow 4B: Developer fixed/closed or reopened the private issue
    if action in ("closed", "reopened") and proj.get("syncStateChanges", True):
        desired_state = "closed" if action == "closed" else "open"
        public_issue = client.request(
            "GET", f"/repos/{public_repo}/issues/{public_num}"
        )
        if public_issue.get("state") == desired_state:
            return

        state_reason = issue.get("state_reason") or "completed"
        if desired_state == "closed":
            status_msg = (
                f"This issue has been resolved and closed (`{state_reason}`) by the **{display_name}** team."
            )
        else:
            status_msg = f"This issue has been reopened by the **{display_name}** team for further investigation."

        client.request(
            "POST",
            f"/repos/{public_repo}/issues/{public_num}/comments",
            {"body": f"<!-- SYNCED_COMMENT -->\n{status_msg}"},
        )
        patch_payload = {"state": desired_state}
        if desired_state == "closed":
            patch_payload["state_reason"] = state_reason
        client.request(
            "PATCH", f"/repos/{public_repo}/issues/{public_num}", patch_payload
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Bidirectional GitHub Issue Sync Engine")
    subparsers = parser.add_subparsers(dest="mode", required=True)

    fwd = subparsers.add_parser("forward")
    fwd.add_argument("--registry", required=True)
    fwd.add_argument("--event-path", required=True)

    rev = subparsers.add_parser("reverse")
    rev.add_argument("--registry", required=True)
    rev.add_argument("--project-slug", required=False, default="")
    rev.add_argument("--event-path", required=True)

    args = parser.parse_args()
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        print("Error: GH_TOKEN environment variable is required.", file=sys.stderr)
        return 1

    registry = json.loads(pathlib.Path(args.registry).read_text(encoding="utf-8"))
    event = json.loads(pathlib.Path(args.event_path).read_text(encoding="utf-8"))
    client = GitHubApiClient(token=token)

    if args.mode == "forward":
        handle_forward_sync(client, registry, event)
    else:
        handle_reverse_sync(client, registry, args.project_slug, event)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
