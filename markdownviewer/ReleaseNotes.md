# Release Notes — MDViewer

<!-- START:release-history -->
<!-- START:version:0.5.1 -->
## v0.5.1 (2026-12-17)

_Changes Since `v0.5.0`_

### Bug Fixes

- fix: resolve cross-platform test failures and SDK roll-forward baseline (#15) (`7e26b3f`)

### Other Changes

- Feat/close file or folder (#16) (`8063534`)
<!-- END:version:0.5.1 -->

***

<!-- START:version:0.5.1.1 -->
## v0.5.1.1 (2026-12-15)

_Changes Since `v0.5.0`_

### Bug Fixes

- fix: resolve cross-platform test failures and SDK roll-forward baseline (#15) (`7e26b3f`)
<!-- END:version:0.5.1.1 -->
<!-- END:release-history -->

***

<!-- START:overview -->
## Highlights

- **Offline-first Markdown rendering** powered by Markdig, MathJax 4 (SVG), Mermaid.js 12, and Highlight.js 11 bundled directly in the application.
- **Hierarchical `TreeView` workspace** for browsing folders and Markdown files with lazy subfolder expansion, deferred loading, and automatic sidebar hiding for single-file sessions.
- **Live theme and typography engine** with 0-ms CSS variable injection, light/dark presets, and persistent user preferences (`settings.json`).
- **DanishSeasons Avalonia UI theme** inherited from `Besto.UI.Avalonia.Themes` for WCAG AA-accessible Light (`DanishSpring`) and Dark (`DanishAutumn`) desktop styling.
- **Behind-the-scenes feedback and crash reporting** inherited from `Besto.Feedback` with encrypted HTTPS relay transport, persistent offline outbox, and user-controlled opt-out.
- **Direct PDF export** and native installers for **Windows (`.msix`)**, **Linux (`.deb`)**, and **macOS (`.pkg`)**.

***

## Markdown Rendering Engine

- **Full GitHub-Flavored Markdown (GFM) and Markdig extensions:** Tables, task lists, GitHub alerts, footnotes, emojis, auto-links, and generic attributes via `MarkdownEngine.Core`.
- **LaTeX math (MathJax 4):** Inline (`$...$`, `\(...\)`) and display block (`$$...$$`, `\[...\]`) math rendered via a self-contained offline SVG bundle.
- **Diagrams (Mermaid.js 12):** Automatic rendering of fenced `mermaid` code blocks with live light/dark theme synchronization.
- **Code syntax highlighting (Highlight.js 11):** Automatic language detection and syntax highlighting with dynamic GitHub Light and GitHub Dark styles.
- **Offline-first with optional CDN mode:** All rendering assets are embedded directly in `MarkdownEngine.Core.dll` so documents render with no internet connection; an optional `ForceOnlineRendering` setting allows loading assets from CDN when desired.
- **Extensible plugin architecture:** Custom AST transformations can be plugged into the Markdig pipeline via `IMarkdownEnginePlugin`.

***

## Desktop Application Features

- **Folder and document `TreeView` navigation:** Open individual files or entire directory trees with lazy subfolder loading, deferred file rendering on selection, and automatic sidebar collapse when viewing a single file.
- **Live hot-reload:** Open Markdown documents automatically re-render when modified on disk via `FileSystemWatcher`.
- **Interactive Settings dialog:** Customize font families, font size, line height, content max width, print page size and margins, color palettes, and rendering mode with instant live preview and JSON persistence.
- **PDF export:** Export the active Markdown document directly to PDF from the **File → Save as Pdf** menu via the embedded `NativeWebView`.
- **Command-line support:** Launch MDViewer directly from a terminal with file paths, wildcards (such as `docs/*.md`), and recursive folder flags.
- **Daily rolling application logs:** Diagnostics are written to daily rolling log files in the application's `Logs/` directory via Serilog.

***

## Features Inherited from BestoFramework

MDViewer builds on the `Besto.*` package suite (version `2026.12.13`) to provide desktop hosting, theming, navigation helpers, CLI parsing, DI factories, and secure user feedback:

| Package | Capability in MDViewer |
| :-- | :-- |
| `Besto.UI.Avalonia.Themes` | Applies the `DanishSeasons` theme (`FontScale="AutoPlatform"`) extending Fluent with WCAG AA-accessible Light (`DanishSpring`) and Dark (`DanishAutumn`) variants, OS-native platform typography, and dynamic semantic brushes (`DanishSurface*`, `DanishBorder*`, `DanishStatus*`) across the main window, status bar, sidebar, and error banner. |
| `Besto.Feedback`, `Besto.Feedback.Abstractions`, `Besto.Feedback.Avalonia` | Provides **Help → Suggest a Feature...** and **Help → Report a Bug...** dialogs with diagnostic preview, automatic unhandled-exception reporting with session fingerprint deduplication, user opt-out in **Settings → Feedback & Crash Reporting**, behind-the-scenes HTTPS relay delivery (no GitHub credentials in the client), OS-aware TLS 1.3 transport, optional post-quantum hybrid payload encryption (`PQC1`: ML-KEM-768 + X25519 + AES-256-GCM via `Besto.Security.Pqc`), automatic `<USER_HOME>` path scrubbing for privacy, and a persistent local offline outbox with exponential backoff and foreground-resume flushing. |
| `Besto.Extensions.Hosting.Avalonia` | Hosts the Avalonia desktop application on the .NET Generic Host (`IHost`) with DI-resolved `MainWindow` and `MainWindowViewModel`, host-linked UI lifetime management, and Avalonia-to-Serilog logging integration. |
| `Besto.Extensions.Configuration.CommandLine` | Powers extended CLI argument parsing with bare `--flag` switches, prefixed configuration keys, and positional file/wildcard parameters. |
| `Besto.Extensions.DependencyInjection` | Provides on-demand DI factories (`IFactory`) and per-path cached singleton factories (`IFactorySingleton`) for instantiating and reusing `MarkdownFile` instances with full dependency injection. |
| `Besto.UI.Avalonia` | Provides two-way MVVM `ScrollViewer.Offset` binding (`ScrollViewerHelper.VectorOffset`) to preserve scroll position reliably across document switches and re-renders. |

***

## Platforms and Packaging

| Platform | Architecture | Package Format | Notes |
| :------- | :----------- | :------------- | :-- |
| Windows  | `win-x64`    | `.msix`        | Signed MSIX installer, self-contained .NET 10 |
| Linux    | `linux-x64`  | `.deb`         | Debian package; requires `libwebkit2gtk-4.1-0` (or `4.0`) and `libgtk-3-0` |
| macOS    | `osx-x64`    | `.pkg`         | Native macOS installer package, self-contained .NET 10 |

***

## Known Limitations

- **In-document Table of Contents (TOC):** Folder and file navigation via the `TreeView` sidebar is included; AST-based heading extraction for an in-document TOC is planned for a future release.
- **Batch PDF export and interactive OS print dialog:** Single-file PDF export is supported; batch PDF export and native print dialog integration are planned for a future release.
- **Feedback relay configuration:** Feedback submission is cleanly disabled by default when `Feedback:RelayEndpointUri` is not configured. Supply relay settings via `appsettings.Development.json` or `Feedback__*` environment variables to enable delivery.
<!-- END:overview -->
