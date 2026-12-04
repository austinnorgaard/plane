<!-- SPDX-License-Identifier: AGPL-3.0-only -->

# Upstream files patched by the fork

One line per touched upstream file: ticket id and the reason.

- `apps/live/src/controllers/index.ts`: PLN-4, register the new EventsController; PLN-9, register `PagesController` (one import and one list entry for each).
- `apps/api/plane/api/urls/__init__.py`: PLN-8, include the project pages routes.
- `apps/api/plane/api/views/__init__.py`: PLN-8, export the project pages endpoints.
- `apps/api/plane/api/serializers/__init__.py`: PLN-8, export the project pages serializers.
- `apps/live/vitest.config.ts`, `docker-compose-test.yml`: no longer patched; the fork's tests were removed on 2026-11-08 and these test hooks went with them.
- `apps/api/plane/utils/order_queryset.py`: no longer patched. PLN-8 added `PAGE_ORDER_BY_ALLOWLIST`; upstream v1.4.3 ships the same allowlist (same four fields), so the fork pages API imports upstream's.
- `apps/api/plane/bgtasks/page_version_task.py`: PLN-8, read `page.description_json` instead of the non-existent `page.description` (unconditional fix, two lines).
- `apps/web/app/(all)/[workspaceSlug]/(projects)/projects/(detail)/[projectId]/layout.tsx` (PLN-5): mounts the `useLiveWorkItems` hook for the project.
- `apps/web/core/store/issue/helpers/base-issues.store.ts` (PLN-5): adds `updateIssueList` to the `IBaseIssuesStore` interface (implementation already existed). PLN-110 fix: `liveRefetch()` (a live full refresh keeps the board on screen and drops a response that is older than the user's own edits); `clear()` and `onfetchIssues()` carry that in marked fork blocks; `issueUpdate` and `updateIssueList` report the user's edits to `fork/live/local-edits.ts`.
- `apps/web/core/store/issue/helpers/base-issues.store.ts`, PLN-110 fix (2): `issueUpdate` sends its PATCH through `fork/live/issue-sync-queue.ts` (one request per work item at a time, later edits merged, rollback to the last confirmed server state via `rollbackIssue`); `addCycleToIssue` and `changeModulesInIssue` mark the work item in flight while their requests run.
- `apps/live/src/events/hub.ts` (fork-owned, PLN-110 fix): over the project rate the window keeps merging per work item; only 10x the rate (or a `"*"` event, or the item cap) is a full refresh; `fullRefreshes` stats by cause.
- `apps/web/core/lib/live-events/apply.ts` (fork-owned, PLN-110 fix): full refreshes go through `liveRefetch` and are retried while the user's edits are in flight; per-item and peek reads that lost to a newer local edit are retried later; the applier's own applies do not count as local edits.
- `apps/live/src/extensions/index.ts`: PLN-98, register `PageWriteLockExtension` (`apps/live/src/fork-pages/write-lock.ts`) first in the list (one import, one entry); its priority 1000 runs its `onLoadDocument` before the Database fetch.
- `apps/api/plane/bgtasks/issue_activities_task.py`: PLN-3, publish an ids-only live event from a finally block after each activity.
- `apps/api/plane/app/views/cycle/base.py`, `.../cycle/archive.py`, `.../module/base.py`, `.../module/archive.py`, `apps/api/plane/api/views/cycle.py`, `apps/api/plane/api/views/module.py` (REST v1): PLN-36, `publish_metadata_event(..., "cycle_definition"|"module_definition", created|updated|deleted|archived|unarchived)` after each successful create, update, delete, archive and unarchive (one line each; deletes settle).
- `apps/api/plane/utils/live_events.py`, `apps/live/src/events/hub.ts`, `apps/web/core/lib/live-events/{client,apply,use-live-work-items,use-live-workspace-view,metadata}.ts` (fork-owned): PLN-36, the `cycle_definition` and `module_definition` metadata kinds (enforced by `publish_metadata_event`, accepted by the hub); a full refresh also refreshes the project's cycles and modules quietly (`metadata.ts`: no loader, deleted or archived ones dropped).
- `apps/api/plane/api/views/issue.py` (REST v1 labels), `apps/api/plane/api/views/state.py` (REST v1 states): PLN-111, `publish_metadata_event(..., "label"|"state", created|updated|deleted)` after each successful create, update and delete (deletes settle), as the app views do since PLN-35.
- `apps/web/core/lib/live-events/{apply,use-live-work-items,use-live-workspace-view}.ts` (fork-owned): PLN-111, a live per-item read, list refresh or peek fetch that brings a label or state id the stores do not know refreshes the project's metadata once (debounced, never twice for the same id).
- `apps/api/plane/api/views/module.py` (REST v1): PLN-44, the module bulk add (`ModuleIssueListCreateAPIEndpoint.post`) works on a list of UUIDs (the str-vs-UUID comparison never matched), adds only work items not yet in the module (never moving them out of another module; that branch could not run before), and records one `module.activity.created` per added work item with `{"module_id"}` instead of `str(QuerySet)` with no work item. Fork only (Austin, 2026-11-09).
- `apps/api/plane/app/views/issue/base.py`: PLN-3, publish after bulk delete (ids captured first) and after bulk date update. PLN-93: the bulk delete also publishes the distinct parents of the deleted sub-issues (captured in one query before the delete) as `issue`/`updated`.
- `apps/api/plane/app/views/issue/archive.py`: PLN-3, publish after bulk archive.
- `apps/api/plane/app/views/issue/sub_issue.py`: PLN-28, capture each sub-issue's old parent before the assign update and pass it as `current_instance.parent` (upstream passed the sub-issue id), so the live event covers the old parent; the found-sub-issues iteration PLN-29 added is now upstream's own `scoped_sub_issue_ids` (v1.4.3), and the fork keeps upstream's loop.
- `apps/api/plane/app/views/issue/base.py` (destroy): PLN-29, capture the issue's `parent_id` before the delete and pass it as `current_instance.parent` (`{}` when there is no parent), so the live event covers the parent's sub-issue count.
- `apps/api/plane/db/models/__init__.py`: PLN-106, export `ForkUserSettings` (one import at the end).
- `apps/api/plane/app/urls/user.py`: PLN-106, route `users/me/fork-settings/` (one import, one path).
- `apps/live/src/events/config.ts`, `apps/live/src/events/hub.ts`: PLN-106, user-scoped events on `plane:live-events:user:<user_id>`, sent as `{type: "user_event", kind, verb, version}` to every authenticated socket of that user (fork-owned files, listed here because they changed contract).
- `apps/web/app/(all)/[workspaceSlug]/(projects)/browse/[workItem]/page.tsx`: PLN-78, mounts `useLiveWorkItems` with the page's work item as `pageIssueId` (the route is outside the project layout), so its details, comments and activity refresh live like the peek.
- `apps/web/core/lib/live-events/apply.ts`, `use-live-work-items.ts` (fork-owned): PLN-77, the archived work items route (`archives/issues`, detected from the pathname) gets the archived store as a live target, refreshed as a whole in place (the per-item read leaves archived work items out).
- `apps/web/core/lib/live-events/apply.ts`, `use-live-work-items.ts` (fork-owned): PLN-76, the intake route (`projects/<id>/intake`) applies live events to the intake list: known intake items are read with the intake retrieve endpoint and merged (`createOrUpdateInboxIssue`); new intake items and full refreshes refetch the first page in place (`mutation-loading`).
- `apps/web/core/lib/live-events/apply.ts`, `use-live-work-items.ts` (fork-owned): PLN-123, the intake detail pane: the open item (`inboxIssueId`, `TLiveRoute.intakeIssueId`) gets its comments and activity refetched after its intake read, and is refreshed on a resync or full refresh.
- `apps/web/core/lib/live-events/apply.ts`, `filter-match.ts` (new), `use-live-work-items.ts` (fork-owned): PLN-38, filtered project, cycle and module lists and saved views evaluate their rich filter on each fetched work item (mirrors `IssueFilterSet`) and add or remove it, instead of a full refetch; filters with mention_id, subscriber_id, created_at or updated_at keep the full refetch.
- `apps/web/app/(all)/[workspaceSlug]/(projects)/workspace-views/[globalViewId]/page.tsx`: PLN-37, mounts `useLiveWorkspaceView` (the route is outside the project layout).
- `apps/web/core/lib/live-events/use-live-workspace-view.ts` (new), `apply.ts`, `client.ts` (fork-owned): PLN-37, workspace views apply live events: one applier per joined project (at most 50) feeds the workspace issues store with the view's filter evaluated per work item (built-in assigned/created conditions included; subscribed refetches as a whole), the appliers share one list refetch, and `subscribeMany()` subscribes to all of them in one frame.
- `apps/web/core/lib/live-events/client.ts`: PLN-106, parse `user_event` frames, `subscribeUser()` listeners, resync also emitted to user listeners.
- `apps/web/core/lib/live-events/client.ts` (fork-owned, PLN-47): connection state (`idle`, `connecting`, `connected`, `reconnecting`, `offline` with a reason) through `getConnectionStatus()` and `subscribeConnectionStatus()`, derived from the client's fields at each transition.
- `apps/web/core/components/issues/header.tsx`: PLN-47, the live connection indicator (`LiveConnectionStatus`, one import, one element) at the start of the right side of the project work items header.
- `packages/i18n/src/locales/en/common.json`: PLN-47, `live_updates.status.*` keys for the indicator; PLN-119, `live_updates.work_item_unavailable.{title,message}` (the live applier's toast).
- `packages/i18n/src/locales/{cs,de,es,fr,id,it,ja,ko,pl,pt-BR,ro,ru,sk,tr-TR,ua,vi-VN,zh-CN,zh-TW}/common.json`: PLN-116, the same `live_updates.status.*` keys, added at the end (machine translated). PLN-119: `live_updates.work_item_unavailable.*` in every locale (machine translated, per the translate skill).
- `apps/web/core/store/issue/project/filter.store.ts`: PLN-106, `forkBoard` (ForkGlobalBoard): fetchFilters resolves the board through it; display filter, display property and rich filter writes go to the global template instead of the project row while it is on.
- `apps/web/core/components/issues/filters.tsx`: PLN-106, global board indicator at the top of the project board's display menu.
- `apps/web/core/components/settings/profile/content/pages/preferences/root.tsx`: PLN-106, "Boards" section with the fork board preferences.
- `apps/web/app/(all)/[workspaceSlug]/(projects)/projects/(detail)/[projectId]/layout.tsx` (PLN-106): also mounts `useLiveUserSettings`.
- `packages/i18n/src/locales/en/settings.json`: PLN-106, new `account_settings.preferences.*` board keys (PLN-107 adds the auto-collapse pair; the other locales since PLN-125).
- `packages/i18n/src/locales/{cs,de,es,fr,id,it,ja,ko,pl,pt-BR,ro,ru,sk,tr-TR,ua,vi-VN,zh-CN,zh-TW}/settings.json`: PLN-125, the seven PLN-106/107 `account_settings.preferences.*` board keys, after `description` (machine translated).
- `apps/web/core/components/issues/issue-layouts/kanban/base-kanban-root.tsx`, `.../list/base-list-root.tsx`: PLN-107, the collapse state comes from `useAutoCollapseGroups` (stored state passed through when the setting is off). Also renames the shadowing `projectId` parameter of `canEditProperties` and adds `issues` to the `fetchMoreIssues` deps, upstream lint warnings that the pre-commit `--deny-warnings` hook rejects (no behaviour change).
- `apps/web/core/components/issues/issue-layouts/kanban/default.tsx`: PLN-107, collapsed column header wrapped in a drop target; PLN-108, the drop opens the column through `handleExpandGroup` (new optional prop); PLN-110, a collapsed column renders as `CollapsedColumnDropZone` (header plus the full-height lane, with the hover preview), and the header is built by a local `renderHeader(previewing)`.
- `apps/web/core/components/issues/issue-layouts/kanban/swimlanes.tsx`: PLN-108, `handleExpandGroup` threaded through, and a drop target on the collapsed row header; PLN-110, a collapsed row renders as `CollapsedRowDropZone` (the full-width row, with the hover preview), plus a `columnList` prop for the preview's column grid.
- `apps/web/core/components/issues/issue-layouts/list/default.tsx`, `.../list/list-group.tsx`: PLN-108, `handleExpandGroup` threaded through, and the group drop opens the group with it instead of the toggle; PLN-110, `list-group.tsx` shows a ghost row under the header while a work item is dragged over a group that shows only its header (`useDropPreview`).
- `apps/web/core/components/issues/issue-layouts/filters/header/display-filters/display-filters-selection.tsx`: PLN-107, the auto-collapse option under the extra options of grouped layouts.
- `.github/workflows/build-branch.yml` (job `branch_build_setup`; every other job needs it), `.github/workflows/codeql.yml` (job `analyze`), `.github/workflows/react-doctor.yml` (job `react-doctor`): PLN-109, `if: github.repository == 'makeplane/plane'` in a marked fork block. The first two run on pushes to `preview`/`canary`/`master`, which the fork syncs from upstream (build-branch would fail without upstream's registry secrets). react-doctor runs on every pull request to any branch, so it ran on the fork's PRs. The other upstream workflows trigger only on PRs to `preview`/`master` or by hand, and are unchanged.
- `apps/api/plane/app/views/issue/label.py`, `apps/api/plane/app/views/state/base.py`: PLN-35, `publish_metadata_event(project_id, "label"|"state", ...)` after label and state create, update and delete (added by PLN-88; the lines were missing).
- `apps/api/plane/settings/openapi.py`: PLN-8, the "Pages" tag and the page enum names in the OpenAPI settings (carried by the v1.4.3 port, #47; added by PLN-88).
- `apps/api/plane/utils/openapi/decorators.py`: PLN-8, the `page_docs` decorator for the pages endpoints (#47; added by PLN-88).
- `apps/live/src/controllers/health.controller.ts`: PLN-34, `GET /health/stats` (live event counters) behind the live shared secret (#47; added by PLN-88).
- `apps/live/src/server.ts`: PLN-97, stop the pages rebase workers on shutdown (#47; added by PLN-88).
- `apps/live/tsdown.config.ts`: PLN-97, build `src/fork-pages/rebase.worker.ts` as a second entry, `exports: false` (#47; added by PLN-88).
- `apps/api/plane/app/views/intake/base.py` (`IntakeIssueViewSet.destroy`), `apps/api/plane/api/views/intake.py` (REST v1 `IntakeIssueDetailAPIEndpoint.delete`): PLN-121, publish `intake`/`deleted` for the work item after an intake delete, and `issue`/`deleted` when the not-yet-accepted work item is deleted with it (neither path published before, so the live intake list never saw deletes).
- `apps/api/plane/app/views/estimate/base.py`, `apps/api/plane/api/views/estimate.py` (REST v1): PLN-120, `publish_metadata_event(project_id, "estimate", created|updated|deleted)` after each successful estimate and estimate point create, update and delete (deletes settle).
- `apps/api/plane/bgtasks/issue_activities_task.py`: PLN-129, `issue_activity(..., live_event=True)`: a caller that publishes one live event for a whole batch passes `False` (the bulk update service).
- `apps/api/plane/db/models/__init__.py`, `apps/api/plane/db/models/user.py`: PLN-129, export the cycle automation models; `BotTypeEnum.CYCLE_AUTOMATION` (the workspace bot user that is the actor of rule moves).
- `apps/api/plane/celery.py`, `apps/api/plane/settings/common.py`: PLN-129, the 5 minute beat entry `run_cycle_automation` and its `CELERY_IMPORTS` line.
- `apps/api/plane/app/views/cycle/base.py` (create, partial_update), `apps/api/plane/api/views/cycle.py` (REST v1 post, patch): PLN-129, `queue_cycle_automation` after a create or a date edit (runs the cycle's rules on commit).
- `apps/api/plane/app/urls/cycle.py`, `apps/api/plane/app/urls/issue.py`, `apps/api/plane/api/urls/work_item.py`: PLN-129, routes `cycle-automation-rules/`, `cycles/<id>/bulk-move-state/`, `bulk-operation-issues/` and REST v1 `work-items/bulk-update/`; PLN-131, REST v1 `work-items/bulk-create/`.
- `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/automations/page.tsx`: PLN-129, the "Cycle automation" section under the stock automations.
- `apps/web/core/components/cycles/quick-actions.tsx`: PLN-129, "Move work items" menu entry and modal; two `return;` in upstream `then()` callbacks for the pre-commit lint (no behaviour change).
- `apps/web/core/hooks/use-bulk-operation-status.ts`, `apps/web/core/components/issues/bulk-operations/root.tsx`: PLN-129 (fork-only, not for upstream: the bar is a paid-edition feature there), selection on for project, cycle, module and project view lists, and the fork bulk update bar instead of the upgrade banner.
- `packages/i18n/src/locales/en/cycle.json`: PLN-129, `cycle_automation.*` keys (en only; other locales fall back).

## New files (not upstream)

One bullet per file or fork-owned directory, so parallel PRs add lines instead of editing one shared line (PLN-115). Add
yours in its group; keep the path first.

api:

- `apps/api/plane/api/urls/page.py`, `apps/api/plane/api/views/page.py`, `apps/api/plane/api/serializers/page.py`: PLN-8 pages API (later PLN-81, 82, 98, 99, 104).
- `apps/api/plane/utils/live_pages.py`: PLN-8, client of the live pages endpoints (PLN-98 write lock, PLN-99 key rule).
- `apps/api/plane/utils/page_cursor.py`: PLN-104, keyset cursor of the pages list.
- `apps/api/plane/utils/openapi/pages.py`: OpenAPI parameters, responses and examples of the pages API.
- `apps/api/plane/utils/live_events.py`: the ids-only live event publisher (called from the PLN-3 activity hook).
- `apps/api/plane/db/models/fork_user_settings.py`: PLN-106.
- `apps/api/plane/db/migrations/0123_fork_user_settings.py`: PLN-106.
- `apps/api/plane/app/views/user/fork_settings.py`: PLN-106.
- `apps/api/plane/db/models/cycle_automation.py`, `apps/api/plane/db/migrations/0124_cycle_automation.py`: PLN-129, cycle automation rules and runs.
- `apps/api/plane/utils/work_item_bulk_update.py`: PLN-129, the bulk update service (REST v1, app and rules).
- `apps/api/plane/utils/cycle_automation.py`, `apps/api/plane/bgtasks/cycle_automation_task.py`: PLN-129, rule firing, baseline, bot user, tasks.
- `apps/api/plane/app/views/cycle/automation.py`, `apps/api/plane/app/views/issue/bulk_operation.py`, `apps/api/plane/api/views/work_item_bulk.py`: PLN-129 endpoints (PLN-131 adds the REST v1 bulk create to `work_item_bulk.py`).

live:

- `apps/live/src/controllers/events.controller.ts`: PLN-4, events socket controller.
- `apps/live/src/events/config.ts`, `origin.ts`, `auth.ts`, `hub.ts`: PLN-4 live events hub (later PLN-96, 106, 110).
- `apps/live/src/events/address.ts`: client address and trusted proxies (PLN-96).
- `apps/live/src/events/stats.ts`: live events counters endpoint.
- `apps/live/src/fork-pages/*`: PLN-9 pages support (presence, rebase, PLN-98 write lock, PLN-99 guard).

web:

- `apps/web/core/lib/live-events/client.ts`: the shared events socket (PLN-47 connection state, PLN-106 user events).
- `apps/web/core/lib/live-events/apply.ts`: the event applier (PLN-110 fix).
- `apps/web/core/lib/live-events/use-live-work-items.ts`: the project hook (mounted by the PLN-5 layout patch).
- `apps/web/core/lib/live-events/filter-match.ts`: PLN-38.
- `apps/web/core/lib/live-events/metadata.ts`: PLN-36.
- `apps/web/core/lib/live-events/use-live-workspace-view.ts`: PLN-37; PLN-122, beyond 50 joined projects the projects present in the view are subscribed first (a set change settles 3 s).
- `apps/web/core/lib/live-events/applier-deps.ts`: PLN-119, the applier wiring shared by the two live hooks, and the translated "work item unavailable" toast. PLN-120: estimate refresh and the unknown estimate point check.
- `apps/web/core/fork/board-settings/*`: PLN-106 (PLN-107 adds `auto-collapse.ts` and its components; PLN-110 adds `components/drop-preview.tsx`).
- `apps/web/core/fork/live/local-edits.ts`: PLN-110 fix.
- `apps/web/core/services/cycle-automation.service.ts`, `apps/web/core/components/automation/cycle-automation/*`, `apps/web/core/components/cycles/move-work-items-modal.tsx`: PLN-129.
- `apps/web/core/components/issues/bulk-operations/bulk-update-bar.tsx`: PLN-129 (fork-only).
- `apps/web/core/fork/live/issue-sync-queue.ts`: PLN-110 fix.
- `apps/web/core/fork/live/connection-status.tsx`: PLN-47.

ci, build and ops:

- `.github/workflows/fork-images.yml`: PLN-109, CI images.
- `.github/workflows/fork-checks.yml`: PLN-118, `fork/tools/fork_checks.py` on pull requests and pushes.
- `fork/build/*`: archive build scripts (`build.sh`, `build.ps1`, `measure.sh`, `verify-load.sh`); PLN-109 adds `service-paths.sh`.
- `fork/docker/Dockerfile.fork-api`: the api image overlay.
- `fork/deploy/*`: deploy files (`update.sh` PLN-109, `prune-images.sh` PLN-64, `rollback.sh`, `inspect.sh`, `gate.sh`, `fetch-images.sh`, `postdeploy-logs.sh`, `docker-compose.override.yaml`, `RUNBOOK.md`, `README.fork`).
- `fork/tools/*`: `callsites.py` and its snapshot, `rebase-check.sh` (PLN-46), `upstream-watch.sh` (PLN-73).

docs:

- `fork/PAGES.md`, `fork/PATCHES.md`, `fork/README.md`, `fork/SPIKE.md`: fork documentation.
- `fork/docs/security/pln-66-pages-review.md`: PLN-66 security review.
- `fork/docs/bulk-update-and-cycle-automation.md`: PLN-129, REST v1 bulk update and cycle automation, for agents and admins; PLN-131, REST v1 bulk create.

## Drift points (new files that mirror private upstream code)

- `apps/live/src/fork-pages/rebase.ts` - PLN-9: `DOC_EXTENSIONS` and its schema are rebuilt from `CoreEditorExtensionsWithoutProps` + `DocumentEditorExtensionsWithoutProps` (`@plane/editor/lib`) because the stock ones are module-private in `packages/editor/src/core/helpers/yjs-utils.ts`. If upstream changes the extension list there, update this file to match.
