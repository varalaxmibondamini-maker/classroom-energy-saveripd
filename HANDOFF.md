# Green Campus — Project Handoff

_Last updated: 17 December 2026_

This document records **what was built, how it was built, and which services are used**. It is meant to be read alongside `README.md`.

---

## 1. What we used

| Layer | Tool / service | Why |
|---|---|---|
| Frontend | **Vite + React + TypeScript** | Fast, typed, production-ready UI |
| Styling | **Tailwind CSS v4** | Responsive mobile-first design |
| Routing | **React Router** | Real URLs, working browser back button |
| Auth + database | **Firebase Spark (free)** — Google sign-in + Firestore in `asia-south1` | No card, live listeners, atomic writes |
| Hosting + API | **Vercel Hobby (free)** | Static site + serverless functions + auto-deploy from GitHub |
| AI | **Gemini API** — `gemini-3.5-flash-lite` with fallback alias | Waste classification from a photo |
| Proof photos | **ImgBB** (optional key) → **Catbox** fallback | Free image hosting because Firebase Storage now needs billing |
| Code | **GitHub** — public repo `green-campus22` | Source + auto-deploy trigger |
| Testing | **Vitest**, `tsc`, Vite build, `oxlint` | 23 passing tests |
| Scripts | **tsx** | Seed/reset/check scripts (never run on live data) |

**Deliberately not used:** Firebase Storage, Blaze plan, paid hosting, expiring trials, physical hardware, native app.

---

## 2. What we built

### Screens
- **Home** — impact dashboard, totals, estimate labels
- **Scan** — 4-step wizard: Capture → Check bin → Drop & prove → Done
- **Carpool** — find rides, two-way rider/driver confirmation, driver-posted meeting place and vehicle number
- **Rewards** — redeem points for campus perks, codes with format validation
- **Leaderboard** — top students by points
- **Profile** — name/department/year, onboarding
- **Admin** — only for `varalaxmi.lucky0912@gmail.com`; spot-check actions, flag reversals, status changes

### UI/UX
- Bottom tabs on mobile, sidebar on desktop
- Light/dark theme
- PWA manifest + icons
- Skeletons, empty states, toasts, confirmations
- Reduced-motion support
- No college name anywhere — always **“Campus”**

### Configuration
- `src/config/app.ts` — app name, admin emails, allowed domain, departments, localities, perks
- `src/config/constants.ts` — all CO2/points formulas, sources and assumptions

---

## 3. Impact math and points (the “honest” part)

All impact copy is labelled **estimate**.

### Points
- Waste scan: **5 points** (even dry/recyclable/e-waste)
- Carpool: **10 points per kg CO2 saved**, rounded, minimum **5**
- Caps: **0–500 points** and **0–100 kg CO2** per action
- Only rule: `calcPoints(actionType, co2Saved)` in `src/lib/logic.ts`

### CO2
- **Carpool:** Haversine straight-line distance × **0.113 kg CO2/km/rider** (BEE CAFE factor). Split **half rider / half driver** so campus total counts each avoided trip once.
- **Wet waste:** **0.11 kg CO2e per scan** from IPCC 2006 Vol.5, assuming **0.1 kg food per item** — worded as *“potential methane avoided if composted”*.
- **Dry/recyclable/e-waste:** **0 kg CO2**, still 5 points, because there is no defensible published figure.

---

## 4. Security and data rules

- Signed-in users only
- **No deletes** of actions, rewards or stats through the app
- Admins verified by email in both config and Firestore rules
- Single atomic write path: `addAction(userId, actionType, co2Saved, points, proofPhotoUrl, photoHash)` using a Firestore batch
- `flagAction(actionId)` reverses once, atomically
- Photo claims are **create-once**, keyed by **SHA-256 of original photo bytes**
- Carpool requires **two-way confirmation** with a per-rider awarded flag
- Reward redemption checks balance atomically
- A student can only hide their **own used** code
- Only admins can change status
- Firestore rules published and manually checked

---

## 5. How we set it up

1. Created Firebase project **`green-campus-60138`**, Spark plan, Firestore region `asia-south1`.
2. Created the web app, wrote public config to `.env.local` and added a fallback in `src/lib/firebase.ts`.
3. Enabled **Google sign-in**, support email `varalaxmi.lucky0912@gmail.com`.
4. Wrote and deployed `firestore.rules` via Firebase CLI.
5. Built the app, pure logic, repository writes, tests and PWA assets.
6. Added seed/reset scripts and a security-rule checklist — **never run on live data**.
7. Verified the Gemini key, then switched to `gemini-3.5-flash-lite` after older models were unavailable.
8. Started with Netlify, then **migrated to Vercel**:
   - functions moved from `netlify/functions/` to `api/`
   - `netlify.toml` replaced by `vercel.json`
   - client fetch paths changed to `/api/...`
9. Pushed code to GitHub repo:
   - `https://github.com/varalaxmibondamini-maker/green-campus22`
10. Created **only** Vercel project `green-campus22`, connected that GitHub repo, set env vars:
    - `VITE_FIREBASE_*` as config
    - `GEMINI_API_KEY` as a **server-only secret**
11. Deployed to **https://green-campus22.vercel.app**
12. Added the live domain to Firebase **Authorized domains**.
13. Disabled Vercel Authentication so anyone with the public link can open it.

---

## 6. Problems we hit and fixed

| Problem | Fix |
|---|---|
| `gemini-2.5-flash` unavailable for new users | Switched to `gemini-3.5-flash-lite` + `gemini-flash-lite-latest` fallback |
| Firebase Storage requires Blaze billing | Removed Storage; used ImgBB/Catbox through a Vercel function |
| GitHub push denied to `varalaxmilucky0912-create` | Recreated repo under cached account `varalaxmibondamini-maker` |
| Netlify login timed out; Vercel requested instead | Migrated whole hosting setup to Vercel |
| Scan screen reset on every sub-route | Page animation key now uses top-level section only |
| Scan navigated to `/app/scan/capture/review` → blank screen | All scan steps now use absolute paths via `scanPath()` |
| Friend blocked by “Request Sent / Team owners emailed” | Disabled Vercel Authentication on `green-campus22` only |
| ImgBB key empty | Catbox fallback handles all proof uploads automatically |

---

## 7. How we verified it

- **24/24 Vitest tests pass**
- `tsc -b` passes
- `npm run build` passes
- Live site renders with **zero console errors**
- Live `/api/classify` returned a valid result with the real key
- Multiple GitHub pushes triggered successful Vercel auto-deploys
- Scan flow confirmed working by the project owner
- Firestore collections checked via Firebase Console

---

## 8. Where everything lives now

| Thing | Location |
|---|---|
| Live app | **https://green-campus22.vercel.app** |
| GitHub repo | `https://github.com/varalaxmibondamini-maker/green-campus22` |
| Local development folder | `C:\Users\raviv\Projects\greencampus22` |
| Firebase project | `green-campus-60138` |
| Firestore region | `asia-south1` |
| Vercel project | `green-campus22` (only project touched) |
| Admin email | `varalaxmi.lucky0912@gmail.com` |
| Rules, env template, setup guide | `README.md`, `.env.example`, `firestore.rules` |

### Firestore collections
| Collection | What it stores |
|---|---|
| `users` | Student profiles, points, onboarding status |
| `actions` | Waste scans and carpool trips with points, estimated CO2, proof URL, timestamp |
| `campusStats` | One `global` document with campus-wide totals |
| `rides` | Carpool rides and confirmation/awarded flags |
| `redemptions` | Reward codes and used/hidden status |
| `photoClaims` | Photo hashes, so the same photo cannot be claimed twice |

---

## 9. Free-tier things to keep an eye on

- **Vercel Hobby:** deploy count/day, bandwidth, non-commercial-use rule
- **Firebase Spark:** 50k reads / 20k writes per day, 50k monthly active users
- **Gemini free tier:** request limits; app falls back to manual bin selection if exhausted
- **Catbox:** free proof-photo host with no SLA; proof links could theoretically disappear
- **No seed/reset on live data**

---

## 10. Commands you will normally use

```powershell
npm install        # once, after cloning
npm run dev        # local UI at localhost:5173
npx vercel dev     # full local app with API functions at localhost:3000
npm test           # 24 tests
npm run build      # production build
git add .
git commit -m "what changed"
git push origin master   # auto-deploys to Vercel
```

---

## 11. Checking the database in Firebase

1. Go to https://console.firebase.google.com/ and sign in with `varalaxmi.lucky0912@gmail.com`.
2. Select project **`green-campus-60138`**.
3. Left menu → **Build → Firestore Database → Data** tab.
4. Click a collection to inspect documents.
5. Direct link: https://console.firebase.google.com/project/green-campus-60138/firestore/databases/-default-/data

Do **not** edit/delete documents manually, and do **not** run `npm run seed` or `npm run reset` on this project.
