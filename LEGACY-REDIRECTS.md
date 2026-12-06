# Legacy URLs are redirect-only

The user authorized retiring the old running websites on 5 December 2026. The current apps remain under `/Apps/osh/`, `/Apps/mmp/`, `/Apps/homestock/` and `/Apps/italy-trip/`.

## Planned repository retirement

The user intends to remove the four legacy hosting repositories, accepting that old URLs and shortcuts will stop working. This is not complete. Keep the current gateways and operational state intact until each applicable prerequisite is verified:

- Each app agent confirms its development source and publishing process no longer depend on its old repository, and preserves needed source, history, tests and unpublished work in a verified durable location.
- The user verifies the new app installations on their devices. The user does not require existing app records to be retained for this retirement; a new installation may start with empty storage.
- Each app agent confirms that the new installation and any desired sync configuration no longer depend on legacy infrastructure.
- The HomeStock agent verifies actual notification delivery and clicks on the new worker before retiring the old worker. Keep both private household repositories and their workflows.
- The shared maintainer checks all four apps and the Pages workflow, records the verified readiness and intended removals, then removes obsolete redirect configuration only as part of the actual retirement.

Do not place private backups, user data, credentials, recovery keys, or private operational evidence in this public repository. Moving user data requires separate explicit user authorization. Repository deletion follows only after the applicable checks and preservation are complete.

`legacy-sites.json` owns the mapping from the four old GitHub Pages repositories. `npm run build:legacy` generates gateway-only sites in ignored `.legacy-pages/`. `tools/deploy-legacy.py --apply` puts those files on an orphan `apps-redirect` branch and selects that branch as the legacy repository's Pages source. It never updates the default development branch. The original code/history and all private data repositories remain intact.

Run browser integration tests with isolated public source snapshots and dummy user records before applying a redirect change. After each legacy Pages build succeeds, run `python3 tools/deploy-legacy.py --finalize` to verify the deployed gateway and restore any original archived state. The ignored `.legacy-pages-state.json` records prior Pages settings, default-branch commit and archive state for rollback; keep that operational state until verification completes. Do not unarchive an originally active development repository's source unnecessarily, delete its code, or change its default branch.

## Cached apps and shortcuts

The gateway retires the old service worker at the same script URL and scope, without unregistering it, deleting caches, changing IndexedDB/localStorage/sessionStorage, or exporting any user data through a URL. New online visits go to the canonical app; route hashes and non-migration query parameters survive. Italy deep links retain their path.

Installed-app manifests keep the original implicit app identity (`/<old-repo>/`) while advertising the new same-origin start URL/scope. Platform behavior for installed icons varies; browser tests do not replace physical-device checks. Do not tell users to clear site data or remove an existing app before verifying its data at the new address.

Existing cached code must receive at least one online update. An app left permanently offline cannot be remotely disabled. Once the retirement worker is installed, an offline shortcut forwards to the new app if it is cached; otherwise it shows only a retired-app notice. Italy-Trip does not gain offline support. The retirement worker uses standard `Response.redirect` for navigations; a manually constructed 302 is not equivalent for browser service-worker redirect handling.

Existing legacy updaters get a `retired` version probe and compatibility marker. `9000.0.0` is a retirement marker, NEVER an application release version. Open editors use their app's existing safe-update/draft mechanism instead of being forcibly navigated by the worker. A new launch or the next normal update check completes the move.

HomeStock's legacy worker keeps its existing push subscription and forwards notification clicks to the new inventory URL. Do not unsubscribe it or alter household data/notification jobs as part of redirect work. Live delivery still requires a real-device check.

## Old sources must not be republished

Do not point old Pages settings back at `main`, deploy the original business application at an old URL, or use those archived hosting repositories as release targets. App releases go only to the assigned folder in `Apps`. The legacy branch contains gateways and migration metadata only. Default branches remain available as historical/development source until their app agents finish any separately authorized source consolidation.
