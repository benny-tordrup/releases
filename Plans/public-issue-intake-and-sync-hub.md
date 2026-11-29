# Public Multi-Project Issue Intake Hub and Bidirectional Synchronization Engine (`benny-tordrup/releases`)

Slug: public-issue-intake-and-sync-hub
Status: Complete
Current version: 1
Planning model: Gemini 4 Argon (Medium)
Executing model: Gemini 4 Neon
Target repository: `D:\Git\Personal\Own\releases` (`benny-tordrup/releases`)
Parent master plan: `D:\Git\Personal\Own\MDViewer\Plans\generic-public-issue-intake-and-feedback-framework.md` (Phase 1)
Author: Antigravity
Approver: benny.tordrup
Approved at: 2026-11-29 16:30 UTC
Completed at: 2026-11-29 16:34 UTC

***

## Table of Contents

- [Changes](#changes)
- [Executive Summary](#executive-summary)
- [Current State & Background](#current-state)
- [Goal](#goal)
- [Scope & Non-Goals](#scope)
- [Affected Files / Components](#affected-files)
- [Interface, API & Data Shapes](#interfaces-and-data-shapes)
- [End-to-End Synchronization Flows & Sequence Diagrams](#sync-flows-and-sequence-diagrams)
- [Code Sketches & Reference Implementations](#code-sketches)
- [Prerequisites & Fine-Grained PAT Configuration](#prerequisites)
- [Risks & Rollback](#risks)
- [Testing Strategy](#testing-strategy)
- [Phases](#phases)
- [Commit Milestones](#commit-milestones)
- [Execution Checklist](#execution-checklist)
- [Audit & Verification Commands](#audit-commands)
- [Troubleshooting / FAQ](#troubleshooting)
- [Approval](#approval)

***

## <a id="changes"></a>Changes

| Version | Timestamp            | Description |
| ------: | :------------------- | :-- |
|       1 | 2026-11-27 13:20 UTC | First version of repository-scoped sub-plan for Phase 1 (`benny-tordrup/releases` public issue intake forms, routing registry, sync engine, and reusable sync workflows). |

***

## <a id="executive-summary"></a>Executive Summary

This sub-plan covers **Phase 1** of the generic multi-project feedback and issue-synchronization architecture, scoped strictly to the public repository `D:\Git\Personal\Own\releases` (`benny-tordrup/releases`).

Because application source code repositories in the `benny-tordrup` organization are private, external users cannot access their issue trackers directly. This plan turns `benny-tordrup/releases` into a central, multi-project public issue intake and synchronization hub supporting three core reporting flows:

1. **Suggesting a new feature** (`.github/ISSUE_TEMPLATE/feature_request.yml`).
2. **Reporting a user-detected bug/problem** (`.github/ISSUE_TEMPLATE/bug_report.yml`).
3. **Auto-reporting unhandled exceptions** (`.github/ISSUE_TEMPLATE/exception_report.yml`) with deterministic fingerprint deduplication.

A declarative routing table (`.github/issue-sync/projects-registry.json`) and a zero-dependency Python 3 sync engine (`.github/issue-sync/sync_engine.py`) route public issues and comments to each project's private repository via `.github/workflows/issue-sync-forward.yml`, while a reusable workflow (`.github/workflows/reusable-issue-sync-reverse.yml`) allows any private repository in the organization to sync issue closures, reopenings, public-safe status labels (`status:*`, `resolution:*`), and opt-in `/public` developer comments back to `benny-tordrup/releases`.

***

## <a id="current-state"></a>Current State & Background

Currently, `D:\Git\Personal\Own\releases` (`benny-tordrup/releases`) contains only `README.md` and hosts versioned binary release assets published by private repositories. It does not yet contain `.github/ISSUE_TEMPLATE/` forms, `.github/issue-sync/` routing logic, or GitHub Actions workflows for forwarding and reverse-syncing issues.

***

## <a id="goal"></a>Goal

Implement the complete public issue intake and bidirectional synchronization hub inside `D:\Git\Personal\Own\releases` (`benny-tordrup/releases`) so that:

1. Users (or desktop/CLI applications built with `Besto.Feedback`) can submit structured feature requests, bug reports, and auto-reported exceptions with pre-filled query parameters.
2. Newly opened public issues are automatically labeled with `project:<slug>`, deduplicated by exception fingerprint (for auto-reported exceptions), mirrored into the configured private repository, and acknowledged on the public issue.
3. Public user comments, edits, and closures sync forward to the linked private issue.
4. Any private repository in `benny-tordrup` can call `benny-tordrup/releases/.github/workflows/reusable-issue-sync-reverse.yml@main` to sync status changes (`closed`/`reopened`), public-safe status labels (`status:*`), and `/public` maintainer replies back to the public issue.

***

## <a id="scope"></a>Scope & Non-Goals

**In scope (inside `D:\Git\Personal\Own\releases`):**

- Creating `.github/ISSUE_TEMPLATE/config.yml`, `feature_request.yml`, `bug_report.yml`, and `exception_report.yml`.
- Creating `.github/issue-sync/projects-registry.json` mapping project slugs and display names to private repositories.
- Implementing `.github/issue-sync/sync_engine.py` and its unit test suite `.github/issue-sync/test_sync_engine.py`.
- Creating `.github/workflows/issue-sync-forward.yml` and `.github/workflows/reusable-issue-sync-reverse.yml`.
- Documenting the required `PAT_ISSUE_SYNC` secret (`Issues: Read and write`) and standard repository labels.

**Non-goals (covered in Phase 2 and Phase 3 sub-plans):**

- Implementing the .NET / Avalonia client libraries (covered in `D:\Git\Personal\Own\BestoFramework\Plans\besto-feedback-framework.md`).
- Modifying consuming private application repositories (covered in `D:\Git\Personal\Own\MDViewer\Plans\integrate-besto-feedback-and-issue-sync.md`).

***

## <a id="affected-files"></a>Affected Files / Components

All file paths below are relative to `D:\Git\Personal\Own\releases`:

- `.github/ISSUE_TEMPLATE/config.yml` — Disables blank issues (`blank_issues_enabled: false`) and links to the public releases catalog.
- `.github/ISSUE_TEMPLATE/feature_request.yml` — Standardized multi-project Feature Request YAML Issue Form (1: Suggesting a new feature).
- `.github/ISSUE_TEMPLATE/bug_report.yml` — Standardized multi-project Bug Report YAML Issue Form (2: Reporting a user-detected bug/problem).
- `.github/ISSUE_TEMPLATE/exception_report.yml` — Standardized multi-project Unhandled Exception Auto-Report YAML Issue Form (3: Auto-reporting exceptions).
- `.github/issue-sync/projects-registry.json` — Declarative routing table mapping `ProjectDisplayName` and `project:<slug>` labels to private repositories and sync policies.
- `.github/issue-sync/sync_engine.py` — Zero-dependency Python 3 script handling forward sync, reverse sync, exception fingerprint deduplication, marker parsing, loop prevention, and `/public` comment filtering.
- `.github/issue-sync/test_sync_engine.py` — Python `unittest` test suite for `sync_engine.py`.
- `.github/workflows/issue-sync-forward.yml` — Workflow triggered on `issues` and `issue_comment` in `benny-tordrup/releases` to sync public reports to the target private repository.
- `.github/workflows/reusable-issue-sync-reverse.yml` — Reusable `workflow_call` workflow invoked by any private repository to sync status changes, labels, and `/public` replies back to `benny-tordrup/releases`.
- `Plans/public-issue-intake-and-sync-hub.md` — This sub-plan document.

***

## <a id="interfaces-and-data-shapes"></a>Interface, API & Data Shapes

### 1. Standardized GitHub Issue Form Query Parameter Contract

| Query Parameter  | Issue Form Input `id` | Example Value | Purpose |
| :--------------- | :-------------------- | :-- | :-- |
| `template`       | *(GitHub built-in)*   | `bug_report.yml` | Selects the YAML Issue Form in `benny-tordrup/releases`. |
| `labels`         | *(GitHub built-in)*   | `project:markdownviewer,type:bug` | Pre-attaches the project routing label and issue category label. |
| `title`          | *(GitHub built-in)*   | `[MarkdownViewer] Crash when opening empty file` | Pre-fills the issue title prefixed with `[<ProjectDisplayName>]`. |
| `project`        | `project`             | `MarkdownViewer` | Pre-selects the matching project in the Issue Form's `dropdown` field. |
| `version`        | `version`             | `0.1.0` | Pre-fills the application version text input. |
| `os`             | `os`                  | `Windows (x64)` | Pre-selects the user's operating system in the `os` dropdown (`Windows (x64)`, `Linux (x64)`, `macOS (x64)`, `Other`). |
| `summary`        | `summary`             | `Crash when opening empty file` | Short summary field inside the form body. |
| `description`    | `description`         | `Detailed explanation...` | Main description / feedback text area. |
| `steps`          | `steps`               | `1. Click File -> Open...` | Steps to reproduce (used by `bug_report.yml`). |
| `expected`       | `expected`            | `Empty document view should render cleanly.` | Expected behavior (used by `bug_report.yml` and `feature_request.yml`). |
| `exception_type` | `exception_type`      | `System.NullReferenceException` | Fully qualified exception type name (used by `exception_report.yml`). |
| `fingerprint`    | `fingerprint`         | `a4f91c08b2e1` | 12-char SHA-256 fingerprint of exception type + top stack frame for deduplication (used by `exception_report.yml`). |
| `stacktrace`     | `stacktrace`          | `at MyApp.MainViewModel.OpenAsync() in ...` | Sanitized exception stack trace with `<USER_HOME>` path scrubbing (used by `exception_report.yml`). |
| `diagnostics`    | `diagnostics`         | `OS: Microsoft Windows 10.0.26100; Runtime: ...` | Auto-collected environment and application diagnostics block. |

### 2. Multi-Project Routing Registry (`.github/issue-sync/projects-registry.json`)

```json
{
  "schemaVersion": 1,
  "publicOrganization": "benny-tordrup",
  "publicIntakeRepository": "benny-tordrup/releases",
  "publicCommentPrefix": "/public",
  "allowedPublicLabelPrefixes": [
    "status:",
    "type:",
    "priority:",
    "resolution:"
  ],
  "projects": {
    "markdownviewer": {
      "slug": "markdownviewer",
      "displayName": "MarkdownViewer",
      "projectLabel": "project:markdownviewer",
      "privateRepository": "benny-tordrup/MDViewer",
      "defaultPrivateLabels": [
        "from:public-intake"
      ],
      "syncStateChanges": true,
      "commentSyncMode": "opt-in-prefix"
    }
  }
}
```

### 3. Cross-Repository Issue Link Metadata Contract

1. **In the Private Issue Body (top header):**
   ```markdown
   <!-- SYNC_SOURCE: repo=benny-tordrup/releases;issue=123;project=markdownviewer;fingerprint=a4f91c08b2e1 -->
   > [!NOTE]
   > Synced from public issue [benny-tordrup/releases#123](https://github.com/benny-tordrup/releases/issues/123) reported by **@octocat**.
   > Prefix any comment on this issue with `/public ` to post your reply back to the public issue.
   ```
2. **In the Public Issue Automated Ack Comment (posted when synced):**
   ```markdown
   <!-- SYNC_TARGET: repo=benny-tordrup/MDViewer;issue=45;project=markdownviewer -->
   <!-- SYNCED_COMMENT -->
   Thank you for your report! This issue has been logged in the internal **MarkdownViewer** issue tracker as reference `#45`. Status updates and public replies from the maintainers will appear here automatically.
   ```
3. **In Every Synced Comment (both directions):**
   ```markdown
   <!-- SYNCED_COMMENT: source_comment_id=987654321 -->
   ```

***

## <a id="sync-flows-and-sequence-diagrams"></a>End-to-End Synchronization Flows & Sequence Diagrams

### Flow 1: Creating an Issue in `benny-tordrup/releases` (Feature Request, Bug Report, or Auto-Reported Exception)

The sequence diagram below illustrates Flow 1 from issue creation in `benny-tordrup/releases` through routing, exception fingerprint deduplication, private issue creation, and public acknowledgment:

```mermaid
sequenceDiagram
    autonumber
    actor User as End User or App
    participant PublicRepo as Public Repo (benny-tordrup/releases)
    participant ForwardWF as Forward Sync Workflow (sync_engine.py forward)
    participant PrivateRepo as Private Project Repo (benny-tordrup/MDViewer)

    User->>PublicRepo: Open pre-filled Issue Form URL and submit Issue 123
    PublicRepo->>ForwardWF: Trigger on issues.opened for Issue 123
    ForwardWF->>ForwardWF: Parse Application or Project field and resolve in projects-registry.json
    ForwardWF->>PublicRepo: POST /issues/123/labels (apply project label for markdownviewer)
    alt Issue is an Auto-Reported Exception with existing open Fingerprint in PrivateRepo
        ForwardWF->>PrivateRepo: Search open issues matching exception fingerprint
        PrivateRepo-->>ForwardWF: Found existing open Private Issue 38
        ForwardWF->>PrivateRepo: POST /issues/38/comments (Additional occurrence from releases Issue 123)
        ForwardWF->>PublicRepo: POST /issues/123/comments (with SYNC_TARGET issue=38 and SYNCED_COMMENT markers)
    else New Feature Request, Bug Report, or New Exception Fingerprint
        ForwardWF->>PrivateRepo: POST /issues (with SYNC_SOURCE issue=123 header in body)
        PrivateRepo-->>ForwardWF: Created Private Issue 45
        ForwardWF->>PublicRepo: POST /issues/123/comments (with SYNC_TARGET issue=45 and SYNCED_COMMENT markers)
    end
```

### Flow 2: Adding or Editing Comments in `benny-tordrup/releases` (Public → Private Sync)

The sequence diagram below illustrates Flow 2 when a public user posts or edits a comment on `benny-tordrup/releases` and how loop prevention stops reverse bounce-back:

```mermaid
sequenceDiagram
    autonumber
    actor User as Public Reporter
    participant PublicRepo as Public Repo (benny-tordrup/releases)
    participant ForwardWF as Forward Sync Workflow (sync_engine.py forward)
    participant PrivateRepo as Private Project Repo (benny-tordrup/MDViewer)
    participant ReverseWF as Reverse Sync Workflow (reusable-issue-sync-reverse.yml)

    User->>PublicRepo: Post or edit comment (comment_id=11223344) on Issue 123
    PublicRepo->>ForwardWF: Trigger on issue_comment.created or edited
    ForwardWF->>ForwardWF: Verify comment body does NOT contain SYNCED_COMMENT marker
    ForwardWF->>PublicRepo: Read Issue 123 comments and extract SYNC_TARGET issue=45
    alt Event action is created
        ForwardWF->>PrivateRepo: POST /issues/45/comments (with SYNCED_COMMENT source_comment_id=11223344)
    else Event action is edited
        ForwardWF->>PrivateRepo: Find comment with source_comment_id=11223344 and PATCH comment by id
    end
    PrivateRepo->>ReverseWF: Event issue_comment fires on Issue 45
    ReverseWF->>ReverseWF: Job condition sees SYNCED_COMMENT marker and skips (no bounce-back)
```

### Flow 3: Adding or Editing Comments in a Private Repository (Private → Public Sync with `/public` Filter)

The sequence diagram below illustrates Flow 3 across internal comments, `/public` maintainer replies, and comment edits/retractions:

```mermaid
sequenceDiagram
    autonumber
    actor Dev as Developer (Private Repo)
    participant PrivateRepo as Private Project Repo (benny-tordrup/MDViewer)
    participant ReverseWF as Reverse Sync Workflow (sync_engine.py reverse)
    participant PublicRepo as Public Repo (benny-tordrup/releases)
    participant ForwardWF as Forward Sync Workflow (issue-sync-forward.yml)

    alt Internal Engineering Comment (No /public prefix)
        Dev->>PrivateRepo: Comment on Issue 45 (Check null ref in StorageFolderWrapper.cs)
        PrivateRepo->>ReverseWF: Trigger on issue_comment.created
        ReverseWF->>ReverseWF: Does not start with /public so ignore (stays 100% private)
    else Public Reply to Reporter (Starts with /public)
        Dev->>PrivateRepo: Comment on Issue 45 (/public Fixed in v0.2.0, could you verify? id=99887766)
        PrivateRepo->>ReverseWF: Trigger on issue_comment.created
        ReverseWF->>ReverseWF: Parse SYNC_SOURCE issue=123 and strip /public prefix
        ReverseWF->>PublicRepo: POST /issues/123/comments (with SYNCED_COMMENT source_comment_id=99887766)
        PublicRepo->>ForwardWF: Event issue_comment fires on Issue 123
        ForwardWF->>ForwardWF: Job condition sees SYNCED_COMMENT marker and skips (no bounce-back)
    else Developer Retracts /public Prefix on Edit
        Dev->>PrivateRepo: Edit comment 99887766 removing /public prefix
        PrivateRepo->>ReverseWF: Trigger on issue_comment.edited
        ReverseWF->>PublicRepo: Find comment with source_comment_id=99887766 and DELETE comment by id
    end
```

### Flow 4: Fixing, Closing, Reopening, and Status Labeling in a Private Repository (Private → Public Lifecycle Sync)

The sequence diagram below illustrates Flow 4 when a developer triages an issue, merges a PR fixing the private issue, and automatically closes the public issue in `benny-tordrup/releases`:

```mermaid
sequenceDiagram
    autonumber
    actor Dev as Developer (Private Repo)
    participant PrivateRepo as Private Project Repo (benny-tordrup/MDViewer)
    participant ReverseWF as Reverse Sync Workflow (sync_engine.py reverse)
    participant PublicRepo as Public Repo (benny-tordrup/releases)
    participant ForwardWF as Forward Sync Workflow (sync_engine.py forward)

    Dev->>PrivateRepo: Apply status label (in-progress) and internal label (area-webview) on Issue 45
    PrivateRepo->>ReverseWF: Trigger on issues.labeled for Issue 45
    ReverseWF->>ReverseWF: Filter against allowedPublicLabelPrefixes (status labels allowed, internal labels ignored)
    ReverseWF->>PublicRepo: POST /issues/123/labels (apply status in-progress label)

    Dev->>PrivateRepo: Merge PR fixing Issue 45 (closes Issue 45 with state_reason=completed)
    PrivateRepo->>ReverseWF: Trigger on issues.closed for Issue 45
    ReverseWF->>PublicRepo: GET /issues/123 (verify state is currently open)
    ReverseWF->>PublicRepo: POST /issues/123/comments (Issue resolved and closed as completed with SYNCED_COMMENT)
    ReverseWF->>PublicRepo: PATCH /issues/123 (state=closed, state_reason=completed)
    PublicRepo->>ForwardWF: Trigger on issues.closed for Issue 123
    ForwardWF->>PrivateRepo: GET /issues/45 sees state is already closed (no-op, loop terminated)
```

### Flow 5: Public Reporter Edits, Closes, or Reopens Their Issue in `benny-tordrup/releases` (Public → Private Lifecycle Sync)

The sequence diagram below illustrates Flow 5 when a public reporter edits or closes their own issue in `benny-tordrup/releases`:

```mermaid
sequenceDiagram
    autonumber
    actor User as Public Reporter
    participant PublicRepo as Public Repo (benny-tordrup/releases)
    participant ForwardWF as Forward Sync Workflow (sync_engine.py forward)
    participant PrivateRepo as Private Project Repo (benny-tordrup/MDViewer)
    participant ReverseWF as Reverse Sync Workflow (sync_engine.py reverse)

    User->>PublicRepo: Edit body of Issue 123 to add reproduction details
    PublicRepo->>ForwardWF: Trigger on issues.edited for Issue 123
    ForwardWF->>PublicRepo: Read SYNC_TARGET issue=45 from comments
    ForwardWF->>PrivateRepo: PATCH /issues/45 (preserve SYNC_SOURCE header plus updated body and title)

    User->>PublicRepo: Close Issue 123 (Solved it myself)
    PublicRepo->>ForwardWF: Trigger on issues.closed for Issue 123
    ForwardWF->>PrivateRepo: GET /issues/45 sees state is open
    ForwardWF->>PrivateRepo: POST /issues/45/comments (Closed by reporter on releases Issue 123 with SYNCED_COMMENT)
    ForwardWF->>PrivateRepo: PATCH /issues/45 (state=closed, state_reason=not_planned)
    PrivateRepo->>ReverseWF: Trigger on issues.closed for Issue 45
    ReverseWF->>PublicRepo: GET /issues/123 sees state is already closed (no-op, loop terminated)
```

***

## <a id="code-sketches"></a>Code Sketches & Reference Implementations

### 1. Standardized GitHub YAML Issue Forms (`.github/ISSUE_TEMPLATE/`)

#### `.github/ISSUE_TEMPLATE/config.yml`

```yaml
blank_issues_enabled: false
contact_links:
  - name: Public Releases & Installers Catalog
    url: https://github.com/benny-tordrup/releases#readme
    about: Download the latest Linux, Windows, and macOS packages before reporting an issue.
```

#### `.github/ISSUE_TEMPLATE/feature_request.yml` (1: Suggesting a New Feature)

```yaml
name: Feature Request
description: Suggest a new feature or enhancement for any application published by benny-tordrup
title: "[Feature]: "
labels: ["type:enhancement"]
body:
  - type: dropdown
    id: project
    attributes:
      label: Application / Project
      description: Select the application this feature suggestion is for.
      options:
        - MarkdownViewer
    validations:
      required: true

  - type: input
    id: version
    attributes:
      label: Application Version
      description: The version number of the application you are currently using (e.g., 0.1.0).
      placeholder: "0.1.0"
    validations:
      required: false

  - type: dropdown
    id: os
    attributes:
      label: Operating System
      options:
        - Windows (x64)
        - Linux (x64)
        - macOS (x64)
        - Other
    validations:
      required: false

  - type: input
    id: summary
    attributes:
      label: Feature Summary
      description: One-sentence summary of the proposed feature.
    validations:
      required: true

  - type: textarea
    id: description
    attributes:
      label: Problem or Use Case & Proposed Solution
      description: Describe what you want to achieve and how the feature should work.
    validations:
      required: true

  - type: textarea
    id: expected
    attributes:
      label: Expected Benefit / Acceptance Criteria
      description: How would this improve your workflow?
    validations:
      required: false

  - type: textarea
    id: diagnostics
    attributes:
      label: Environment & Diagnostic Information
      description: Optional environment context populated when opened from inside the application.
      render: text
    validations:
      required: false
```

#### `.github/ISSUE_TEMPLATE/bug_report.yml` (2: Reporting a User-Detected Bug/Problem)

```yaml
name: Bug Report
description: Report a user-detected bug or problem in any application published by benny-tordrup
title: "[Bug]: "
labels: ["type:bug"]
body:
  - type: dropdown
    id: project
    attributes:
      label: Application / Project
      description: Select the application where you encountered the bug.
      options:
        - MarkdownViewer
    validations:
      required: true

  - type: input
    id: version
    attributes:
      label: Application Version
      description: The version number of the application (e.g., 0.1.0).
      placeholder: "0.1.0"
    validations:
      required: true

  - type: dropdown
    id: os
    attributes:
      label: Operating System
      options:
        - Windows (x64)
        - Linux (x64)
        - macOS (x64)
        - Other
    validations:
      required: true

  - type: input
    id: summary
    attributes:
      label: Short Summary
      description: One-sentence summary of the issue.
    validations:
      required: true

  - type: textarea
    id: description
    attributes:
      label: What Happened?
      description: Detailed description of the problem.
    validations:
      required: true

  - type: textarea
    id: steps
    attributes:
      label: Steps to Reproduce
      description: Exact steps to trigger the bug.
      placeholder: |
        1. Open the application
        2. Click on ...
        3. Observe error ...
    validations:
      required: false

  - type: textarea
    id: expected
    attributes:
      label: Expected Behavior
      description: What did you expect to happen instead?
    validations:
      required: false

  - type: textarea
    id: diagnostics
    attributes:
      label: Environment & Diagnostic Information
      description: Automatically populated when opened from inside the application.
      render: text
    validations:
      required: false
```

#### `.github/ISSUE_TEMPLATE/exception_report.yml` (3: Auto-Reporting Unhandled Exceptions)

```yaml
name: Unhandled Exception Report
description: Auto-populated unhandled exception report generated by the application crash reporter
title: "[Exception]: "
labels: ["type:exception"]
body:
  - type: dropdown
    id: project
    attributes:
      label: Application / Project
      description: Application that raised the unhandled exception.
      options:
        - MarkdownViewer
    validations:
      required: true

  - type: input
    id: version
    attributes:
      label: Application Version
      placeholder: "0.1.0"
    validations:
      required: true

  - type: dropdown
    id: os
    attributes:
      label: Operating System
      options:
        - Windows (x64)
        - Linux (x64)
        - macOS (x64)
        - Other
    validations:
      required: true

  - type: input
    id: exception_type
    attributes:
      label: Exception Type
      description: Fully qualified .NET exception type name.
      placeholder: "System.NullReferenceException"
    validations:
      required: true

  - type: input
    id: fingerprint
    attributes:
      label: Exception Fingerprint
      description: Deterministic 12-character hash used to deduplicate recurring exceptions.
    validations:
      required: true

  - type: input
    id: summary
    attributes:
      label: Exception Message Summary
    validations:
      required: true

  - type: textarea
    id: description
    attributes:
      label: Additional User Context (Optional)
      description: If you remember what you were doing right before this exception occurred, please describe it here.
    validations:
      required: false

  - type: textarea
    id: stacktrace
    attributes:
      label: Sanitized Stack Trace
      description: Local user profile paths are automatically scrubbed to <USER_HOME>.
      render: text
    validations:
      required: true

  - type: textarea
    id: diagnostics
    attributes:
      label: Environment & Diagnostic Information
      render: text
    validations:
      required: false
```

### 2. Forward & Reusable Reverse Workflows (`.github/workflows/`)

#### `.github/workflows/issue-sync-forward.yml`

```yaml
name: Forward Sync Public Issues to Private Project Repositories

on:
  issues:
    types: [opened, edited, closed, reopened, labeled]
  issue_comment:
    types: [created, edited]

concurrency:
  group: issue-sync-forward-${{ github.event.issue.number }}
  cancel-in-progress: false

jobs:
  forward-sync:
    name: Sync Public Issue #${{ github.event.issue.number }} to Private Repo
    runs-on: ubuntu-latest
    if: >
      !(github.event_name == 'issue_comment' &&
        contains(github.event.comment.body, '<!-- SYNCED_COMMENT'))
    env:
      GH_TOKEN: ${{ secrets.PAT_ISSUE_SYNC }}
      EVENT_NAME: ${{ github.event_name }}
      EVENT_ACTION: ${{ github.event.action }}
    steps:
      - name: Checkout Public Releases Repository
        uses: actions/checkout@v4

      - name: Run Forward Issue Sync Engine
        run: |
          python3 .github/issue-sync/sync_engine.py forward \
            --registry .github/issue-sync/projects-registry.json \
            --event-path "$GITHUB_EVENT_PATH"
```

#### `.github/workflows/reusable-issue-sync-reverse.yml`

```yaml
name: Reusable Reverse Issue Sync (Private Repo -> Public Releases)

on:
  workflow_call:
    inputs:
      project_slug:
        description: "Project slug matching a key in projects-registry.json (e.g., markdownviewer)"
        required: true
        type: string
    secrets:
      PAT_ISSUE_SYNC:
        description: "Fine-Grained PAT with Issues: Read and write on benny-tordrup/releases and the private repository"
        required: true

jobs:
  reverse-sync:
    name: Sync Private Issue #${{ github.event.issue.number }} to Public Releases
    runs-on: ubuntu-latest
    if: >
      contains(github.event.issue.body, '<!-- SYNC_SOURCE:') &&
      !(github.event_name == 'issue_comment' &&
        contains(github.event.comment.body, '<!-- SYNCED_COMMENT'))
    concurrency:
      group: issue-sync-reverse-${{ inputs.project_slug }}-${{ github.event.issue.number }}
      cancel-in-progress: false
    env:
      GH_TOKEN: ${{ secrets.PAT_ISSUE_SYNC }}
      PROJECT_SLUG: ${{ inputs.project_slug }}
    steps:
      - name: Checkout Public Releases Sync Engine
        uses: actions/checkout@v4
        with:
          repository: benny-tordrup/releases
          path: ./public-releases-sync

      - name: Run Reverse Issue Sync Engine
        run: |
          python3 ./public-releases-sync/.github/issue-sync/sync_engine.py reverse \
            --registry ./public-releases-sync/.github/issue-sync/projects-registry.json \
            --project-slug "$PROJECT_SLUG" \
            --event-path "$GITHUB_EVENT_PATH"
```

### 3. Complete Python Sync Engine (`.github/issue-sync/sync_engine.py`)

See the full standard-library Python implementation in `D:\Git\Personal\Own\MDViewer\Plans\generic-public-issue-intake-and-feedback-framework.md` (Section 7 of Code Sketches), which will be written directly to `D:\Git\Personal\Own\releases\.github\issue-sync\sync_engine.py` along with `D:\Git\Personal\Own\releases\.github\issue-sync\test_sync_engine.py`.

***

## <a id="prerequisites"></a>Prerequisites & Fine-Grained PAT Configuration

1. Create a dedicated Fine-Grained PAT named **`PAT_ISSUE_SYNC`** under personal account **`bstordrup`** with **Resource owner** set to **`benny-tordrup`**.
2. **Repository access:** `benny-tordrup/releases` plus participating private repositories (or **All repositories**).
3. **Repository permissions:** Only **`Issues: Read and write`** (plus automatic `Metadata: Read-only`).
4. **Secret placement:** Add `PAT_ISSUE_SYNC` as a Repository Secret on `benny-tordrup/releases` (and as an Organization Secret / per-repo secret on participating private repositories).

***

## <a id="risks"></a>Risks & Rollback

- **Risk 1: Comment or State Bounce-Back Loop:** Mitigated by `<!-- SYNCED_COMMENT -->` job-level `if:` guards, `sync_engine.py` marker checks, state-equality checks before `PATCH`, and `/public ` opt-in prefix stripping.
- **Risk 2: Duplicate Exception Issues Flooding Private Repo:** Mitigated by `find_existing_open_issue_by_fingerprint` in `sync_engine.py forward`, which attaches new occurrences as comments to an already-open private issue with the same 12-char fingerprint.
- **Rollback:** Revert the commit adding `.github/workflows/issue-sync-forward.yml` and `.github/ISSUE_TEMPLATE/` in `D:\Git\Personal\Own\releases`.

***

## <a id="testing-strategy"></a>Testing Strategy

- **Unit Tests (`test_sync_engine.py`):** Test project resolution from labels and `### Application / Project` body text, `SYNC_SOURCE`/`SYNC_TARGET` parsing, exception fingerprint deduplication, `/public ` prefix filtering and retraction deletion, label prefix allowlisting, and loop-guard skipping using mock `GitHubApiClient` responses.
- **YAML Schema Validation:** Verify all 4 files under `.github/ISSUE_TEMPLATE/` and both files under `.github/workflows/` parse cleanly with Python `yaml.safe_load`.

***

## <a id="phases"></a>Phases

### Phase 1 — Add Issue Templates, Registry, Sync Engine, Unit Tests, and Workflows to `D:\Git\Personal\Own\releases`

- **Entry state:** `D:\Git\Personal\Own\releases` has only `README.md`.
- **Work:** Create `.github/ISSUE_TEMPLATE/*`, `.github/issue-sync/projects-registry.json`, `.github/issue-sync/sync_engine.py`, `.github/issue-sync/test_sync_engine.py`, `.github/workflows/issue-sync-forward.yml`, and `.github/workflows/reusable-issue-sync-reverse.yml`; run unit tests and YAML validation.
- **Exit state:** All unit tests in `test_sync_engine.py` pass, all YAML files validate cleanly, and `D:\Git\Personal\Own\releases` is ready to commit and push.

***

## <a id="commit-milestones"></a>Commit Milestones

- `feat(issue-sync): add multi-project issue forms, registry, and forward/reverse sync workflows` — Adds `.github/ISSUE_TEMPLATE/*`, `.github/issue-sync/*`, and `.github/workflows/*` in `D:\Git\Personal\Own\releases`. ~650 LOC across 9 files.

***

## <a id="execution-checklist"></a>Execution Checklist

- [x] Verify plan status is `Approved` in `D:\Git\Personal\Own\releases\Plans\public-issue-intake-and-sync-hub.md`.
- [x] Create `.github/ISSUE_TEMPLATE/config.yml` in `D:\Git\Personal\Own\releases`.
- [x] Create `.github/ISSUE_TEMPLATE/feature_request.yml` in `D:\Git\Personal\Own\releases`.
- [x] Create `.github/ISSUE_TEMPLATE/bug_report.yml` in `D:\Git\Personal\Own\releases`.
- [x] Create `.github/ISSUE_TEMPLATE/exception_report.yml` in `D:\Git\Personal\Own\releases`.
- [x] Create `.github/issue-sync/projects-registry.json` in `D:\Git\Personal\Own\releases`.
- [x] Create `.github/issue-sync/sync_engine.py` in `D:\Git\Personal\Own\releases`.
- [x] Create and run `.github/issue-sync/test_sync_engine.py` in `D:\Git\Personal\Own\releases`.
- [x] Create `.github/workflows/issue-sync-forward.yml` in `D:\Git\Personal\Own\releases`.
- [x] Create `.github/workflows/reusable-issue-sync-reverse.yml` in `D:\Git\Personal\Own\releases`.
- [x] Validate all `.yml` files with `yaml.safe_load` and update plan status to `Complete`.

***

## <a id="audit-commands"></a>Audit & Verification Commands

```powershell
# 1. Run Python unit tests for sync_engine.py in D:\Git\Personal\Own\releases
rtk python -m unittest discover -s D:\Git\Personal\Own\releases\.github\issue-sync -p "test_*.py" -v

# 2. Validate all YAML files in D:\Git\Personal\Own\releases\.github
rtk python -c "import yaml, pathlib; [yaml.safe_load(p.read_text(encoding='utf-8')) for p in pathlib.Path(r'D:\Git\Personal\Own\releases\.github').rglob('*.yml')]; print('ALL RELEASES YAML OK')"

# 3. Validate this plan file with mdcheck.py
rtk python C:\Users\benny.tordrup\.gemini\antigravity-cli\skills\markdig-markdown\scripts\mdcheck.py --target portable D:\Git\Personal\Own\releases\Plans\public-issue-intake-and-sync-hub.md
```

***

## <a id="troubleshooting"></a>Troubleshooting / FAQ

1. **Q: How do I register a new application project in `benny-tordrup/releases`?**
   **A:** Add a project entry under `"projects"` in `.github/issue-sync/projects-registry.json`, add the project's `displayName` to the `project` dropdown in `feature_request.yml`, `bug_report.yml`, and `exception_report.yml`, and create the `project:<slug>` label in `benny-tordrup/releases`.
2. **Q: Why does `PAT_ISSUE_SYNC` only need `Issues: Read and write`?**
   **A:** Because `benny-tordrup/releases` is public, `actions/checkout@v4` can check out `sync_engine.py` and `projects-registry.json` without a token, and all issue operations use the GitHub Issues REST API.
3. **Q: How does exception deduplication work when multiple users hit the same crash?**
   **A:** `sync_engine.py forward` extracts `### Exception Fingerprint` from `exception_report.yml` and searches open `type:exception` issues in the target private repo for `fingerprint=<hash>`. If found, it appends an occurrence comment to the existing private issue and links the public issue to it.
4. **Q: What happens if a public user submits an issue from the browser without URL query parameters?**
   **A:** `config.yml` enforces choosing one of the three YAML forms where `Application / Project` is required. `sync_engine.py` parses `### Application / Project` from the markdown body and applies `project:<slug>` automatically.
5. **Q: How are infinite comment loops prevented?**
   **A:** Every bot comment carries `<!-- SYNCED_COMMENT -->`. Both workflows exclude comments containing `<!-- SYNCED_COMMENT` in their job `if:` condition and inside `sync_engine.py`.
6. **Q: How are private engineering discussions kept out of `benny-tordrup/releases`?**
   **A:** Reverse comment sync requires comments on the private issue to start with `/public `. Comments without `/public ` are ignored.
7. **Q: What happens if a developer removes `/public ` when editing a private comment?**
   **A:** `sync_engine.py reverse` finds the previously synced comment on the public issue by `source_comment_id` and deletes it via `DELETE /repos/benny-tordrup/releases/issues/comments/{id}`.
8. **Q: Which labels sync from the private issue back to the public issue?**
   **A:** Only labels whose names start with a prefix in `allowedPublicLabelPrefixes` (`status:`, `type:`, `priority:`, `resolution:`).
9. **Q: How are state-change loops prevented when closing an issue?**
   **A:** Before sending `PATCH /issues/{num}` with `state=closed` or `state=open`, `sync_engine.py` fetches the target issue and exits as a no-op if its `state` already matches.
10. **Q: Does `sync_engine.py` require any `pip install` step in GitHub Actions?**
    **A:** No. It uses only the Python 3 standard library (`urllib.request`, `json`, `re`, `argparse`), so it runs instantaneously on `ubuntu-latest`.

***

## <a id="approval"></a>Approval

- Status: Complete
- Executing model: Gemini 4 Neon
- Approver: benny.tordrup
- Approved at: 2026-11-29 16:30 UTC
- Completed at: 2026-11-29 16:34 UTC
- Notes: Phase 1 sub-plan approved by user and handed off to Neon for execution.

### Execution Notes

- All 9 files under `.github/ISSUE_TEMPLATE/`, `.github/issue-sync/`, and `.github/workflows/` were created in `D:\Git\Personal\Own\releases`.
- Deviation / improvement in `.github/issue-sync/sync_engine.py`: tightened `FORM_PROJECT_RE` and `FORM_FINGERPRINT_RE` from `\s+\r?\n\s*` to `[ \t]*\r?\n\s*` so that both double-newline GitHub Issue Form output and single-newline manually edited headings parse reliably.
- Verification: all 20 unit tests in `.github/issue-sync/test_sync_engine.py` passed (`unittest`), and all 6 `.yml` files plus `projects-registry.json` parsed cleanly.
- Standard labels (`type:enhancement`, `type:bug`, `type:exception`, `status:triaged`, `status:in-progress`, `status:fixed-in-next-release`, `resolution:completed`, `resolution:not-planned`, `resolution:duplicate`, `project:markdownviewer`) were created/verified on `benny-tordrup/releases` via `gh label create --force`.
- Follow-up: add the `PAT_ISSUE_SYNC` Fine-Grained PAT secret on `benny-tordrup/releases` and push the local commit when ready to activate workflows on GitHub.
