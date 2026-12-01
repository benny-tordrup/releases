"""Unit tests for sync_engine.py."""

from __future__ import annotations

import pathlib
import sys
import unittest
from typing import Any

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import sync_engine  # noqa: E402


SAMPLE_REGISTRY: dict[str, Any] = {
    "schemaVersion": 1,
    "publicOrganization": "benny-tordrup",
    "publicIntakeRepository": "benny-tordrup/releases",
    "publicCommentPrefix": "/public",
    "allowedPublicLabelPrefixes": [
        "status:",
        "type:",
        "priority:",
        "resolution:",
    ],
    "projects": {
        "markdownviewer": {
            "slug": "markdownviewer",
            "displayName": "MarkdownViewer",
            "projectLabel": "project:markdownviewer",
            "privateRepository": "benny-tordrup/MDViewer",
            "defaultPrivateLabels": ["from:public-intake"],
            "syncStateChanges": True,
            "commentSyncMode": "opt-in-prefix",
        }
    },
}


class FakeGitHubApiClient(sync_engine.GitHubApiClient):
    """In-memory mock GitHub REST API client recording all requests."""

    def __init__(self) -> None:
        super().__init__(token="test-token")
        self.calls: list[tuple[str, str, Any]] = []
        self.routes: dict[tuple[str, str], Any] = {}

    def set_response(self, method: str, path: str, response: Any) -> None:
        self.routes[(method.upper(), path)] = response

    def request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | list[Any] | None = None,
    ) -> Any:
        key = (method.upper(), path)
        self.calls.append((method.upper(), path, payload))
        if key not in self.routes:
            return None
        val = self.routes[key]
        if isinstance(val, Exception):
            raise val
        if callable(val):
            return val(payload)
        return val


def make_public_issue(
    number: int = 123,
    title: str = "[Bug]: Crash on open",
    body: str = "### Application / Project\n\nMarkdownViewer\n",
    labels: list[dict[str, str]] | None = None,
    state: str = "open",
    user: str = "octocat",
    state_reason: str | None = None,
) -> dict[str, Any]:
    issue: dict[str, Any] = {
        "number": number,
        "title": title,
        "body": body,
        "labels": labels or [],
        "state": state,
        "html_url": f"https://github.com/benny-tordrup/releases/issues/{number}",
        "user": {"login": user},
    }
    if state_reason is not None:
        issue["state_reason"] = state_reason
    return issue


class ProjectResolutionTests(unittest.TestCase):
    def test_resolves_from_project_label_case_insensitive(self) -> None:
        issue = make_public_issue(
            body="",
            labels=[{"name": "PROJECT:MarkdownViewer"}, {"name": "type:bug"}],
        )
        proj = sync_engine.resolve_project_from_public_issue(issue, SAMPLE_REGISTRY)
        self.assertIsNotNone(proj)
        self.assertEqual(proj["slug"], "markdownviewer")

    def test_resolves_from_issue_form_body_display_name(self) -> None:
        issue = make_public_issue(
            body="### Application / Project\r\n\r\nMarkdownViewer\r\n\r\n### Short Summary\r\n\r\nTest",
            labels=[{"name": "type:bug"}],
        )
        proj = sync_engine.resolve_project_from_public_issue(issue, SAMPLE_REGISTRY)
        self.assertIsNotNone(proj)
        self.assertEqual(proj["privateRepository"], "benny-tordrup/MDViewer")

    def test_resolves_from_issue_form_body_slug(self) -> None:
        issue = make_public_issue(
            body="### Application / Project\nmarkdownviewer\n",
            labels=[],
        )
        proj = sync_engine.resolve_project_from_public_issue(issue, SAMPLE_REGISTRY)
        self.assertIsNotNone(proj)
        self.assertEqual(proj["slug"], "markdownviewer")

    def test_returns_none_for_unknown_project(self) -> None:
        issue = make_public_issue(
            body="### Application / Project\n\nUnknownApp\n",
            labels=[{"name": "type:bug"}],
        )
        proj = sync_engine.resolve_project_from_public_issue(issue, SAMPLE_REGISTRY)
        self.assertIsNone(proj)


class MarkerParsingTests(unittest.TestCase):
    def test_sync_source_regex_parses_with_and_without_fingerprint(self) -> None:
        with_fp = (
            "<!-- SYNC_SOURCE: repo=benny-tordrup/releases;issue=123;project=markdownviewer;fingerprint=a4f91c08b2e1 -->"
        )
        match = sync_engine.SYNC_SOURCE_RE.search(with_fp)
        self.assertIsNotNone(match)
        self.assertEqual(match.group(1), "benny-tordrup/releases")
        self.assertEqual(match.group(2), "123")
        self.assertEqual(match.group(3), "markdownviewer")
        self.assertEqual(match.group(4), "a4f91c08b2e1")

        without_fp = (
            "<!-- SYNC_SOURCE: repo=benny-tordrup/releases;issue=77;project=markdownviewer -->"
        )
        match2 = sync_engine.SYNC_SOURCE_RE.search(without_fp)
        self.assertIsNotNone(match2)
        self.assertEqual(match2.group(2), "77")
        self.assertIsNone(match2.group(4))

    def test_find_sync_target_in_public_comments(self) -> None:
        client = FakeGitHubApiClient()
        client.set_response(
            "GET",
            "/repos/benny-tordrup/releases/issues/123/comments?per_page=100",
            [
                {"id": 1, "body": "Some user comment"},
                {
                    "id": 2,
                    "body": "<!-- SYNC_TARGET: repo=benny-tordrup/MDViewer;issue=45;project=markdownviewer -->\n<!-- SYNCED_COMMENT -->\nAck",
                },
            ],
        )
        target = sync_engine.find_sync_target_in_public_comments(
            client, "benny-tordrup/releases", 123
        )
        self.assertEqual(target, ("benny-tordrup/MDViewer", 45, "markdownviewer"))

    def test_find_sync_target_returns_none_when_absent(self) -> None:
        client = FakeGitHubApiClient()
        client.set_response(
            "GET",
            "/repos/benny-tordrup/releases/issues/123/comments?per_page=100",
            [{"id": 1, "body": "No marker here"}],
        )
        target = sync_engine.find_sync_target_in_public_comments(
            client, "benny-tordrup/releases", 123
        )
        self.assertIsNone(target)


class ForwardSyncTests(unittest.TestCase):
    def test_flow1_new_issue_creates_private_issue_and_posts_ack(self) -> None:
        client = FakeGitHubApiClient()
        client.set_response(
            "GET",
            "/repos/benny-tordrup/releases/issues/123/comments?per_page=100",
            [],
        )
        client.set_response(
            "POST",
            "/repos/benny-tordrup/MDViewer/issues",
            {"number": 45},
        )

        event = {
            "action": "opened",
            "issue": make_public_issue(
                number=123,
                title="[Bug]: Crash on empty file",
                body="### Application / Project\n\nMarkdownViewer\n\n### What Happened?\n\nBoom.",
                labels=[{"name": "type:bug"}],
            ),
        }
        sync_engine.handle_forward_sync(client, SAMPLE_REGISTRY, event)

        self.assertIn(
            (
                "POST",
                "/repos/benny-tordrup/releases/issues/123/labels",
                {"labels": ["project:markdownviewer"]},
            ),
            client.calls,
        )

        create_calls = [
            c for c in client.calls if c[0] == "POST" and c[1] == "/repos/benny-tordrup/MDViewer/issues"
        ]
        self.assertEqual(len(create_calls), 1)
        created_payload = create_calls[0][2]
        self.assertEqual(created_payload["title"], "[Bug]: Crash on empty file")
        self.assertEqual(
            created_payload["labels"],
            ["from:public-intake", "type:bug", "project:markdownviewer"],
        )
        self.assertIn(
            "<!-- SYNC_SOURCE: repo=benny-tordrup/releases;issue=123;project=markdownviewer -->",
            created_payload["body"],
        )

        ack_calls = [
            c
            for c in client.calls
            if c[0] == "POST"
            and c[1] == "/repos/benny-tordrup/releases/issues/123/comments"
        ]
        self.assertEqual(len(ack_calls), 1)
        self.assertIn(
            "<!-- SYNC_TARGET: repo=benny-tordrup/MDViewer;issue=45;project=markdownviewer -->",
            ack_calls[0][2]["body"],
        )
        self.assertIn("<!-- SYNCED_COMMENT -->", ack_calls[0][2]["body"])

    def test_flow1_exception_fingerprint_deduplicates_against_open_issue(self) -> None:
        client = FakeGitHubApiClient()
        client.set_response(
            "GET",
            "/repos/benny-tordrup/releases/issues/124/comments?per_page=100",
            [],
        )
        client.set_response(
            "GET",
            "/repos/benny-tordrup/MDViewer/issues?state=open&labels=type:exception&per_page=100",
            [
                {
                    "number": 30,
                    "pull_request": {"url": "https://api.github.com/repos/x/y/pulls/30"},
                    "body": "<!-- SYNC_SOURCE: repo=benny-tordrup/releases;issue=10;project=markdownviewer;fingerprint=a4f91c08b2e1 -->",
                },
                {
                    "number": 38,
                    "body": "<!-- SYNC_SOURCE: repo=benny-tordrup/releases;issue=99;project=markdownviewer;fingerprint=a4f91c08b2e1 -->",
                },
            ],
        )

        event = {
            "action": "opened",
            "issue": make_public_issue(
                number=124,
                title="[Exception]: NullReferenceException",
                body=(
                    "### Application / Project\n\nMarkdownViewer\n\n"
                    "### Exception Fingerprint\n\nA4F91C08B2E1\n"
                ),
                labels=[{"name": "type:exception"}],
                user="crashuser",
            ),
        }
        sync_engine.handle_forward_sync(client, SAMPLE_REGISTRY, event)

        # Should NOT create a new issue in private repo
        issue_creates = [
            c for c in client.calls if c[0] == "POST" and c[1] == "/repos/benny-tordrup/MDViewer/issues"
        ]
        self.assertEqual(issue_creates, [])

        # Should comment occurrence on existing open private issue #38
        occ_calls = [
            c
            for c in client.calls
            if c[0] == "POST" and c[1] == "/repos/benny-tordrup/MDViewer/issues/38/comments"
        ]
        self.assertEqual(len(occ_calls), 1)
        self.assertIn("a4f91c08b2e1", occ_calls[0][2]["body"])
        self.assertIn("<!-- SYNCED_COMMENT -->", occ_calls[0][2]["body"])

        # Public ack points to existing #38
        ack_calls = [
            c
            for c in client.calls
            if c[0] == "POST" and c[1] == "/repos/benny-tordrup/releases/issues/124/comments"
        ]
        self.assertEqual(len(ack_calls), 1)
        self.assertIn(
            "<!-- SYNC_TARGET: repo=benny-tordrup/MDViewer;issue=38;project=markdownviewer -->",
            ack_calls[0][2]["body"],
        )

    def test_flow2_comment_loop_prevention_ignores_synced_comment(self) -> None:
        client = FakeGitHubApiClient()
        event = {
            "action": "created",
            "issue": make_public_issue(number=123),
            "comment": {
                "id": 9001,
                "body": "<!-- SYNCED_COMMENT: source_comment_id=555 -->\n**Maintainer Response:** Fixed.",
                "user": {"login": "github-actions[bot]"},
                "html_url": "https://github.com/benny-tordrup/releases/issues/123#issuecomment-9001",
            },
        }
        sync_engine.handle_forward_sync(client, SAMPLE_REGISTRY, event)
        self.assertEqual(client.calls, [])

    def test_flow2_public_comment_created_and_edited_sync_to_private(self) -> None:
        client = FakeGitHubApiClient()
        client.set_response(
            "GET",
            "/repos/benny-tordrup/releases/issues/123/comments?per_page=100",
            [
                {
                    "id": 1,
                    "body": "<!-- SYNC_TARGET: repo=benny-tordrup/MDViewer;issue=45;project=markdownviewer -->",
                }
            ],
        )
        client.set_response(
            "GET",
            "/repos/benny-tordrup/MDViewer/issues/45/comments?per_page=100",
            [],
        )

        created_event = {
            "action": "created",
            "issue": make_public_issue(number=123),
            "comment": {
                "id": 11223344,
                "body": "Here is an extra screenshot.",
                "user": {"login": "reporter1"},
                "html_url": "https://github.com/benny-tordrup/releases/issues/123#issuecomment-11223344",
            },
        }
        sync_engine.handle_forward_sync(client, SAMPLE_REGISTRY, created_event)

        post_calls = [
            c for c in client.calls if c[0] == "POST" and c[1] == "/repos/benny-tordrup/MDViewer/issues/45/comments"
        ]
        self.assertEqual(len(post_calls), 1)
        self.assertIn("<!-- SYNCED_COMMENT: source_comment_id=11223344 -->", post_calls[0][2]["body"])
        self.assertIn("Here is an extra screenshot.", post_calls[0][2]["body"])

        # Now edit the same comment
        client.calls.clear()
        client.set_response(
            "GET",
            "/repos/benny-tordrup/MDViewer/issues/45/comments?per_page=100",
            [
                {
                    "id": 777,
                    "body": "<!-- SYNCED_COMMENT: source_comment_id=11223344 -->\nOld text",
                }
            ],
        )
        edited_event = {
            "action": "edited",
            "issue": make_public_issue(number=123),
            "comment": {
                "id": 11223344,
                "body": "Updated screenshot details.",
                "user": {"login": "reporter1"},
                "html_url": "https://github.com/benny-tordrup/releases/issues/123#issuecomment-11223344",
            },
        }
        sync_engine.handle_forward_sync(client, SAMPLE_REGISTRY, edited_event)
        self.assertIn(
            (
                "PATCH",
                "/repos/benny-tordrup/MDViewer/issues/comments/777",
                {
                    "body": (
                        "<!-- SYNCED_COMMENT: source_comment_id=11223344 -->\n"
                        "> **@reporter1** commented on [benny-tordrup/releases#123](https://github.com/benny-tordrup/releases/issues/123#issuecomment-11223344):\n\n"
                        "Updated screenshot details."
                    )
                },
            ),
            client.calls,
        )

    def test_flow5_state_change_noop_when_already_in_desired_state(self) -> None:
        client = FakeGitHubApiClient()
        client.set_response(
            "GET",
            "/repos/benny-tordrup/releases/issues/123/comments?per_page=100",
            [
                {
                    "id": 1,
                    "body": "<!-- SYNC_TARGET: repo=benny-tordrup/MDViewer;issue=45;project=markdownviewer -->",
                }
            ],
        )
        client.set_response(
            "GET",
            "/repos/benny-tordrup/MDViewer/issues/45",
            {"number": 45, "state": "closed"},
        )

        event = {
            "action": "closed",
            "sender": {"login": "octocat"},
            "issue": make_public_issue(number=123, state="closed", state_reason="completed"),
        }
        sync_engine.handle_forward_sync(client, SAMPLE_REGISTRY, event)

        write_calls = [c for c in client.calls if c[0] != "GET"]
        self.assertEqual(write_calls, [])

    def test_flow5_state_change_updates_private_issue_when_open(self) -> None:
        client = FakeGitHubApiClient()
        client.set_response(
            "GET",
            "/repos/benny-tordrup/releases/issues/123/comments?per_page=100",
            [
                {
                    "id": 1,
                    "body": "<!-- SYNC_TARGET: repo=benny-tordrup/MDViewer;issue=45;project=markdownviewer -->",
                }
            ],
        )
        client.set_response(
            "GET",
            "/repos/benny-tordrup/MDViewer/issues/45",
            {"number": 45, "state": "open"},
        )

        event = {
            "action": "closed",
            "sender": {"login": "octocat"},
            "issue": make_public_issue(number=123, state="closed", state_reason="not_planned"),
        }
        sync_engine.handle_forward_sync(client, SAMPLE_REGISTRY, event)

        self.assertIn(
            (
                "PATCH",
                "/repos/benny-tordrup/MDViewer/issues/45",
                {"state": "closed", "state_reason": "not_planned"},
            ),
            client.calls,
        )


class ReverseSyncTests(unittest.TestCase):
    PRIVATE_ISSUE = {
        "number": 45,
        "state": "open",
        "body": (
            "<!-- SYNC_SOURCE: repo=benny-tordrup/releases;issue=123;project=markdownviewer -->\n"
            "> [!NOTE]\n> Synced from public issue"
        ),
    }

    def test_flow3_loop_prevention_ignores_synced_comment(self) -> None:
        client = FakeGitHubApiClient()
        event = {
            "action": "created",
            "issue": self.PRIVATE_ISSUE,
            "comment": {
                "id": 8001,
                "body": "<!-- SYNCED_COMMENT: source_comment_id=11223344 -->\nMirrored from public.",
            },
        }
        sync_engine.handle_reverse_sync(client, SAMPLE_REGISTRY, "markdownviewer", event)
        self.assertEqual(client.calls, [])

    def test_flow3_internal_comment_without_public_prefix_stays_private(self) -> None:
        client = FakeGitHubApiClient()
        client.set_response(
            "GET",
            "/repos/benny-tordrup/releases/issues/123/comments?per_page=100",
            [],
        )
        event = {
            "action": "created",
            "issue": self.PRIVATE_ISSUE,
            "comment": {
                "id": 99887766,
                "body": "Internal note: check StorageFolderWrapper.cs for /publicized edge cases.",
            },
        }
        sync_engine.handle_reverse_sync(client, SAMPLE_REGISTRY, "markdownviewer", event)
        write_calls = [c for c in client.calls if c[0] != "GET"]
        self.assertEqual(write_calls, [])

    def test_flow3_public_prefix_posts_and_strips_prefix(self) -> None:
        client = FakeGitHubApiClient()
        client.set_response(
            "GET",
            "/repos/benny-tordrup/releases/issues/123/comments?per_page=100",
            [],
        )
        event = {
            "action": "created",
            "issue": self.PRIVATE_ISSUE,
            "comment": {
                "id": 99887766,
                "body": "  /public Fixed in v0.2.0, could you verify?",
            },
        }
        sync_engine.handle_reverse_sync(client, SAMPLE_REGISTRY, "markdownviewer", event)

        expected_body = (
            "<!-- SYNCED_COMMENT: source_comment_id=99887766 -->\n"
            "**Maintainer Response (`MarkdownViewer` team):**\n\n"
            "Fixed in v0.2.0, could you verify?"
        )
        self.assertIn(
            (
                "POST",
                "/repos/benny-tordrup/releases/issues/123/comments",
                {"body": expected_body},
            ),
            client.calls,
        )

    def test_flow3_retracting_public_prefix_on_edit_deletes_public_comment(self) -> None:
        client = FakeGitHubApiClient()
        client.set_response(
            "GET",
            "/repos/benny-tordrup/releases/issues/123/comments?per_page=100",
            [
                {
                    "id": 445566,
                    "body": "<!-- SYNCED_COMMENT: source_comment_id=99887766 -->\n**Maintainer Response (`MarkdownViewer` team):**\n\nOops",
                }
            ],
        )
        event = {
            "action": "edited",
            "issue": self.PRIVATE_ISSUE,
            "comment": {
                "id": 99887766,
                "body": "Actually let's keep this internal for now.",
            },
        }
        sync_engine.handle_reverse_sync(client, SAMPLE_REGISTRY, "markdownviewer", event)
        self.assertIn(
            ("DELETE", "/repos/benny-tordrup/releases/issues/comments/445566", None),
            client.calls,
        )

    def test_flow4a_label_prefix_allowlisting(self) -> None:
        client = FakeGitHubApiClient()
        # Allowed status label -> synced
        sync_engine.handle_reverse_sync(
            client,
            SAMPLE_REGISTRY,
            "markdownviewer",
            {
                "action": "labeled",
                "issue": self.PRIVATE_ISSUE,
                "label": {"name": "status:in-progress"},
            },
        )
        self.assertIn(
            (
                "POST",
                "/repos/benny-tordrup/releases/issues/123/labels",
                {"labels": ["status:in-progress"]},
            ),
            client.calls,
        )

        # Allowed label removed -> DELETE URL-encoded
        client.calls.clear()
        sync_engine.handle_reverse_sync(
            client,
            SAMPLE_REGISTRY,
            "markdownviewer",
            {
                "action": "unlabeled",
                "issue": self.PRIVATE_ISSUE,
                "label": {"name": "status:in-progress"},
            },
        )
        self.assertIn(
            (
                "DELETE",
                "/repos/benny-tordrup/releases/issues/123/labels/status%3Ain-progress",
                None,
            ),
            client.calls,
        )

        # Internal non-allowlisted label -> ignored
        client.calls.clear()
        sync_engine.handle_reverse_sync(
            client,
            SAMPLE_REGISTRY,
            "markdownviewer",
            {
                "action": "labeled",
                "issue": self.PRIVATE_ISSUE,
                "label": {"name": "area:webview"},
            },
        )
        self.assertEqual(client.calls, [])

    def test_flow4b_state_change_noop_when_already_closed_or_open(self) -> None:
        client = FakeGitHubApiClient()
        client.set_response(
            "GET",
            "/repos/benny-tordrup/releases/issues/123",
            {"number": 123, "state": "closed"},
        )
        sync_engine.handle_reverse_sync(
            client,
            SAMPLE_REGISTRY,
            "markdownviewer",
            {
                "action": "closed",
                "issue": {**self.PRIVATE_ISSUE, "state": "closed", "state_reason": "completed"},
            },
        )
        self.assertEqual([c for c in client.calls if c[0] != "GET"], [])

        client.calls.clear()
        client.set_response(
            "GET",
            "/repos/benny-tordrup/releases/issues/123",
            {"number": 123, "state": "open"},
        )
        sync_engine.handle_reverse_sync(
            client,
            SAMPLE_REGISTRY,
            "markdownviewer",
            {
                "action": "reopened",
                "issue": {**self.PRIVATE_ISSUE, "state": "open"},
            },
        )
        self.assertEqual([c for c in client.calls if c[0] != "GET"], [])

    def test_flow4b_state_change_closes_open_public_issue(self) -> None:
        client = FakeGitHubApiClient()
        client.set_response(
            "GET",
            "/repos/benny-tordrup/releases/issues/123",
            {"number": 123, "state": "open"},
        )
        sync_engine.handle_reverse_sync(
            client,
            SAMPLE_REGISTRY,
            "markdownviewer",
            {
                "action": "closed",
                "issue": {**self.PRIVATE_ISSUE, "state": "closed", "state_reason": "completed"},
            },
        )
        self.assertIn(
            (
                "POST",
                "/repos/benny-tordrup/releases/issues/123/comments",
                {
                    "body": "<!-- SYNCED_COMMENT -->\nThis issue has been resolved and closed (`completed`) by the **MarkdownViewer** team."
                },
            ),
            client.calls,
        )
        self.assertIn(
            (
                "PATCH",
                "/repos/benny-tordrup/releases/issues/123",
                {"state": "closed", "state_reason": "completed"},
            ),
            client.calls,
        )

    def test_zero_edit_reverse_sync_resolves_project_from_sync_source(self) -> None:
        client = FakeGitHubApiClient()
        client.set_response(
            "GET",
            "/repos/benny-tordrup/releases/issues/123/comments?per_page=100",
            [],
        )
        event = {
            "action": "created",
            "issue": self.PRIVATE_ISSUE,
            "comment": {
                "id": 776655,
                "body": "/public Auto-resolved without project_slug!",
            },
        }
        sync_engine.handle_reverse_sync(client, SAMPLE_REGISTRY, "", event)

        expected_body = (
            "<!-- SYNCED_COMMENT: source_comment_id=776655 -->\n"
            "**Maintainer Response (`MarkdownViewer` team):**\n\n"
            "Auto-resolved without project_slug!"
        )
        self.assertIn(
            (
                "POST",
                "/repos/benny-tordrup/releases/issues/123/comments",
                {"body": expected_body},
            ),
            client.calls,
        )

    def test_zero_edit_reverse_sync_falls_back_to_repository_full_name(self) -> None:
        client = FakeGitHubApiClient()
        client.set_response(
            "GET",
            "/repos/benny-tordrup/releases/issues/123",
            {"number": 123, "state": "open"},
        )
        issue_with_unlisted_slug = {
            "number": 45,
            "state": "closed",
            "state_reason": "completed",
            "body": "<!-- SYNC_SOURCE: repo=benny-tordrup/releases;issue=123;project=legacy-slug -->\nBody",
        }
        event = {
            "action": "closed",
            "repository": {"full_name": "benny-tordrup/mdviewer"},
            "issue": issue_with_unlisted_slug,
        }
        sync_engine.handle_reverse_sync(client, SAMPLE_REGISTRY, "", event)

        self.assertIn(
            (
                "POST",
                "/repos/benny-tordrup/releases/issues/123/comments",
                {
                    "body": "<!-- SYNCED_COMMENT -->\nThis issue has been resolved and closed (`completed`) by the **MarkdownViewer** team."
                },
            ),
            client.calls,
        )


if __name__ == "__main__":
    unittest.main()
