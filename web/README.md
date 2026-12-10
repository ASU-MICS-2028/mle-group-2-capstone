# PriceWise Ghana — web app

Mobile-first React PWA for the sell-or-hold advice. All data comes from one request, `GET /v1/bootstrap` (built by `api/payload.py`).

- **Dev with the fixture:** `npm install && npm run dev` — `.env.development` sets `VITE_USE_FIXTURE=1`, so `src/fixtures/bootstrap.json` is loaded instead of the API.
- **Build:** `npm run build` (type-checks, then builds to `dist/` with the service worker). `npm run preview` serves it.
- **Test:** `npm test` (vitest, `src/lib/advice.test.ts`).
- **Env vars:** `VITE_API_URL` — API origin, e.g. `https://api.example.org` (default: same origin). `VITE_USE_FIXTURE=1` — use the fixture (dev only; production always fetches).
- **Icons:** `npm run icons` regenerates the PNG icons from `public/icon.svg` (dev-only, uses `sharp`).
- Offline: the app shell is precached and the last payload is kept in localStorage; a banner shows when saved advice is used.
