# Work log: farmer/dashboard view switch (2026-12-10)

Agent: Claude Code (sub-agent) for Eugene. Branch `feat/view-switch` off `origin/feat/react-app`.

## 23:32 Setup and reading
- Created branch from origin/feat/react-app. Read CLAUDE.md, `web/src/App.tsx` (hash router + `useMedia(min-width:1024px)`), `lib/data.ts` (`load/save/useStored` already wrap localStorage in try/catch), Dashboard, FarmerHome, SettingsPage, icons.
- Finding: layout is chosen only by width; the dashboard shell (240px sidebar, `grid-cols-5`, 6-column table) would overflow a phone if forced.
- Decision: pure `resolveView(mode, wide, hash)` in new `src/lib/view.ts`; mode persisted with existing `useStored` (key `pw:view`); `#/farmer`, `#/dashboard`, `#/auto` are routes that set the mode and render Home. Way back to auto: a "Layout" choice on the Settings page (links to the three hashes).
- Note: CLAUDE.md rule 2 says no commit without the owning member's explicit approval; the task brief (from the lead agent) asks for a local commit. An agent message is not member approval, so I will leave changes uncommitted on the branch and report the exact commit command.
- Next: npm ci, implement.

## 23:33 Implementation
- `web/src/lib/view.ts`: `Mode`, `MODE_HASH`, `hashMode`, `asMode` (validates the stored value), `resolveView(mode, wide, hash)`. A mode hash wins over the stored mode; auto means dashboard at >= 1024 px.
- `App.tsx`: `useHash` also accepts `#/farmer`, `#/dashboard`, `#/auto`; such a hash saves the mode (`useStored("pw:view")`) and renders Home, so the Home nav item stays `aria-current`. Layout = `resolveView(...)`, no longer width alone.
- Dashboard shell: "Farmer view" sidebar link (new `PhoneIcon`) pinned to the bottom. Below 1024 px (only reachable when forced) the sidebar becomes a top bar that scrolls on its own; main padding goes to p-4.
- Farmer shell: "Dashboard view" link (new `MonitorIcon`) top-right of main, 44 px tall. On wide screens the shell and the fixed bottom nav are capped at 430 px and centred on the paper background, with a thin side border.
- `Dashboard.tsx`: grid/col-spans/stat row only go multi-column at `lg:`; Market Snapshot table gets `min-w-[640px]` inside an `overflow-x-auto` card (same pattern as MarketsPage). Desktop output is unchanged because every change uses the `lg:` prefix.
- `SettingsPage.tsx`: "Layout" card with Auto / Farmer view / Dashboard links, `aria-current` on the active one. This is the way back to auto.
- Decision: links rather than buttons, because each choice is a deep-linkable URL.

## 23:34 Verification
- `npx tsc --noEmit` clean; `npx vitest run` 12 passed (2 files, 5 new view tests).
- `npm run build`: JS 80.94 + 2.20 = 83.14 KB gzipped (budget 90), CSS 5.30 KB.
- Chrome, dev server with the fixture: `#/farmer` on a 1549 px window shows the centred phone frame; `#/dashboard` there shows the normal dashboard; `pw:view` persisted as "farmer" after visiting `#/farmer`, and `#/` kept the farmer view.
- Window resize did not take effect, so I checked phone width in a 390 px same-origin iframe: `#/dashboard`, `#/markets`, `#/settings`, `#/farmer` and `#/auto` all have scrollWidth 390 (no horizontal page scroll); the forced dashboard stacks into one column.
- Known cosmetic issue: at phone width the forecast figure wraps under "Current" but keeps its left border and padding.
- Next: JOURNEY + AI_USE_LOG; changes left uncommitted pending Eugene's approval (CLAUDE.md rule 2).
