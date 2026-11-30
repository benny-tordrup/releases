# Releases
This repository contains release information for various projects.

<!-- START:markdownviewer -->
## MarkdownViewer

<details>

[![Build and Package](https://github.com/bstordrup/MDViewer/actions/workflows/build.yml/badge.svg?branch=main)](https://github.com/bstordrup/MDViewer/actions/workflows/build.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![.NET 10](https://img.shields.io/badge/.NET-10.0-512BD4)](https://dotnet.microsoft.com/en-us/download/dotnet/10.0)
[![Platform: Windows | Linux | macOS](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey)](#downloads)

A high-performance, extensible, cross-platform Markdown viewer desktop application built on **.NET 10**, **Avalonia UI**, and **Markdig**. It renders Markdown — including LaTeX math (MathJax 4), Mermaid diagrams, code syntax highlighting (Highlight.js), and GitHub-flavoured extensions — via an embedded WebView, featuring a hierarchical `TreeView` for files and folders, live file watching, interactive theme configuration, offline-first asset bundling, and direct PDF export.

### Features

- 📄 **Full GFM support** via [Markdig](https://github.com/xoofx/markdig) with advanced extensions (tables, task lists, alerts, emojis)
- 🧮 **MathJax 4** — inline (`$...$`, `\(...\)`) and block (`$$...$$`, `\[...\]`) LaTeX math rendering via self-contained SVG bundle
- 🔀 **Mermaid.js 12** — dynamic diagram visualization from fenced code blocks (`` ````mermaid ````) with automatic light/dark theme matching
- 💻 **Code syntax highlighting** — automatic language detection and highlighting via embedded **Highlight.js 11** with dynamic GitHub Light/Dark themes
- 📦 **100% offline-first rendering** — MathJax, Mermaid.js, and Highlight.js are embedded directly in `MarkdownEngine.Core.dll`, with an optional `ForceOnlineRendering` setting to load from CDN
- 🌲 **TreeView document & folder navigation** — browse and switch between open Markdown files and recursively loaded folder hierarchies with lazy subfolder expansion, deferred file loading on selection, and automatic sidebar hiding when viewing a single file
- 🔄 **Live hot-reload** — automatic re-rendering when open files are updated on disk via `FileSystemWatcher`
- 🎨 **Live theme engine & settings dialog** — configure fonts, sizes, line height, max width, print margins, and light/dark color palettes with 0-ms live CSS variable injection and JSON persistence (`settings.json`)
- 🖨️ **PDF export** — direct headless PDF generation for the active document via `NativeWebView`
- ⌨️ **Command-line interface** — pass files, wildcards (`*.md`), and recursive flags directly from the shell
- 🔌 **Plugin pipeline** — extensible `IMarkdownEnginePlugin` interface for custom Markdig AST transformation
- 🖥️ **Truly cross-platform** — native packages for Windows (.msix), Linux (.deb), and macOS (.pkg)

</details>

**Latest Version:** `0.4.1` | **Published:** `2026-11-26` | [Release Notes & Assets](https://github.com/benny-tordrup/releases/releases/tag/markdownviewer-v0.4.1)

| Platform      | Package | SHA-256 |
| :------------ | :------ | :------ |
| Linux (x64)   | [markdownviewer_0.4.1_amd64.deb](https://github.com/benny-tordrup/releases/releases/download/markdownviewer-v0.4.1/markdownviewer_0.4.1_amd64.deb) | `551786ee8214a23c3f080bb67f1889452b6d0ac10413cadb3faed8418b5e343c` |
| Windows (x64) | [MarkdownViewer_0.4.1_x64.msix](https://github.com/benny-tordrup/releases/releases/download/markdownviewer-v0.4.1/MarkdownViewer_0.4.1_x64.msix) | `d7a7a29831ab53eddd7b968bf07d75dab753d7d29333931343ae2c1a20cd7844` |
| macOS (x64)   | [MarkdownViewer_0.4.1_x64.pkg](https://github.com/benny-tordrup/releases/releases/download/markdownviewer-v0.4.1/MarkdownViewer_0.4.1_x64.pkg) | `0104362a6484957f1f26e741bab9af77da985b35f300dedddcae3769c0bfd1ee` |
<!-- END:markdownviewer -->
