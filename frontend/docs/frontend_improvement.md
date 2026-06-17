# Frontend Improvement Notes

This document records the frontend refactor focused on interface consistency, maintainability, interaction states, and future extension.

## Goals

- Keep the existing deep research workflow and backend API contract stable.
- Split the single large page into reusable, typed components.
- Add consistent loading, empty, error, retry, copy, and status feedback.
- Improve responsive behavior for desktop, tablet, and mobile layouts.
- Introduce design tokens for colors, spacing, radii, shadows, focus states, and motion.
- Add focused tests for utilities, API stream parsing, and key components.

## Before And After

Before:

- `frontend/src/App.vue` owned template, workflow state, SSE event handling, parsing helpers, copy logic, and more than a thousand lines of scoped CSS.
- Most colors, shadows, radii, and spacing values were hard-coded.
- Error and empty states were displayed as local text rather than reusable state components.
- There was no frontend test runner.

After:

- `App.vue` is a page composition layer.
- Research workflow state is managed by `useResearchWorkflow`.
- Shared business types live in `types/research.ts`.
- Pure helpers live in `utils/research.ts`.
- Reusable state and research UI components live under `components`.
- Global style tokens live in `style.css`.
- Vitest covers utilities, stream API parsing, and core components.

## Directory Structure

```text
frontend/src/
├── App.vue
├── main.ts
├── style.css
├── components/
│   ├── common/
│   │   ├── CopyButton.vue
│   │   ├── EmptyState.vue
│   │   ├── ErrorState.vue
│   │   ├── LoadingState.vue
│   │   └── StatusTag.vue
│   └── research/
│       ├── AppShell.vue
│       ├── ProgressTimeline.vue
│       ├── ReportBlock.vue
│       ├── ResearchForm.vue
│       ├── ResearchSidebar.vue
│       ├── SourcesBlock.vue
│       ├── SummaryBlock.vue
│       ├── TaskDetail.vue
│       ├── TaskList.vue
│       ├── ToolCallPanel.vue
│       └── WorkspaceStatusBar.vue
├── composables/
│   └── useResearchWorkflow.ts
├── constants/
│   └── research.ts
├── services/
│   └── api.ts
├── types/
│   └── research.ts
├── utils/
│   └── research.ts
└── __tests__/
    ├── api.test.ts
    ├── components.test.ts
    └── research-utils.test.ts
```

## Component Responsibilities

| Component | Responsibility |
| --- | --- |
| `ResearchForm` | Initial topic form, search backend selector, submit/cancel/retry entry |
| `ResearchSidebar` | Topic, backend, progress, back and new research actions |
| `WorkspaceStatusBar` | Overall status, task progress, log collapse, retry |
| `ProgressTimeline` | Streamed workflow log |
| `TaskList` | Task navigation and status display |
| `TaskDetail` | Current task layout and note metadata |
| `SourcesBlock` | Source evidence list and empty state |
| `SummaryBlock` | Streaming summary and loading/empty state |
| `ToolCallPanel` | Tool calls, parameters, result preview, copy path |
| `ReportBlock` | Final Markdown report rendered through `MarkdownRenderer` |
| `EmptyState`, `ErrorState`, `LoadingState`, `StatusTag`, `CopyButton` | Reusable feedback and utility UI |
| `MarkdownRenderer` | Safe Markdown rendering with raw HTML disabled |

## Theme Variables

Global CSS variables are defined in `frontend/src/style.css`:

- Surface and text: `--color-bg`, `--color-surface`, `--color-surface-muted`, `--color-text`, `--color-text-muted`, `--color-text-subtle`.
- Status colors: `--color-primary`, `--color-success`, `--color-warning`, `--color-danger`.
- Structure: `--color-border`, `--color-border-strong`, `--radius-sm`, `--radius-md`, `--radius-lg`.
- Elevation and spacing: `--shadow-sm`, `--shadow-md`, `--shadow-lg`, `--space-*`.

These tokens are the preferred way to add new visual states. Component-level hard-coded colors should be limited to specific semantic emphasis.

## Layout Rules

- Keep the first screen focused on the research form.
- Keep the research workspace split into sidebar and main content on desktop.
- Collapse the workspace into a natural vertical flow below `900px`.
- Avoid fixed-height mobile sections that split long reading content.
- Use `minmax(0, 1fr)` for content grids that include long text or preformatted output.
- Keep repeated content blocks as independent sections with consistent heading and empty states.

## Responsive Breakpoints

- `1100px`: task list and task detail stack vertically.
- `900px`: workspace sidebar and main content stack vertically.
- `680px`: task header metadata wraps to full width.
- `640px` and below: workspace padding tightens and status bar stacks.
- `560px`: initial form card reduces padding.

## Request Layer

`frontend/src/services/api.ts` keeps the existing `POST /research/stream` contract. It now exposes:

- `ApiError` for normalized request, response, and stream parse errors.
- `runResearchStream(payload, onEvent, options)` for SSE-style stream parsing.
- Abort support through `AbortSignal`.
- Optional timeout support through `timeoutMs`.

The backend event names remain unchanged.

## Markdown Rendering

Final reports are rendered with `markdown-it` through `components/common/MarkdownRenderer.vue`.
Raw HTML is disabled, links open in a new tab, and tables/code blocks/lists/headings are styled for long research reports.

## State Management

The project still does not need global state management. `useResearchWorkflow` owns local workflow state:

- form state
- loading/error/retry state
- progress logs
- task list and active task
- report content
- transient highlight flags
- request cancellation

Server data is not stored globally, and URL persistence is not implemented in this round.

## Error Handling

- API errors are normalized as `ApiError`.
- Form-level errors use `ErrorState`.
- Workspace errors show a retry action when there is a previous submitted topic.
- Empty task/source/summary/report areas use `EmptyState`.
- Loading states use button loading and localized `LoadingState` instead of a global mask.

## Permissions

The current product has no frontend authentication or permission model. If permissions are added later:

- Keep route/page-level guards separate from business components.
- Add a `PermissionGuard` only after real permission data exists.
- Treat frontend permission checks as UX only; backend must enforce security.

## Local Commands

```bash
cd frontend
npm install
npm run dev
npm run test
npm run build
```

The dev server defaults to:

```text
http://localhost:5174
```

## Adding A Page

The app currently has no router. If multiple pages become necessary:

1. Add Vue Router.
2. Create `src/pages`.
3. Keep page components thin.
4. Place reusable UI in `components/common` and feature UI in `components/research` or a new feature folder.

## Adding An API

1. Add request and response types in `types`.
2. Add the request function in `services`.
3. Normalize errors through `ApiError` or a shared error helper.
4. Keep parsing and formatting helpers in `utils`.
5. Add tests for error and success behavior.

## Adding A Component

1. Choose `components/common` only for reusable, non-business UI.
2. Choose `components/research` for research-workflow-specific UI.
3. Define props and emits explicitly.
4. Use CSS variables from `style.css`.
5. Add a focused component test for interactive behavior.

## Known Limits

- No persisted frontend session or URL state.
- No router, permission guard, dark mode, or i18n system yet.
- Mobile behavior is improved but not validated through a real browser screenshot tool in this run.
- `axios` remains installed but unused; remove it only after confirming no future request layer depends on it.

## Suggested Next Steps

- Add Playwright or another browser-level E2E check for the main workflow.
- Add URL query persistence for topic/search backend if users need reload recovery.
- Add a persistent run history page after the backend exposes saved reports.
- Decide whether to remove `axios` or use it consistently for non-streaming endpoints.
