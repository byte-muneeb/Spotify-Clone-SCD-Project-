---
trigger: glob
globs: "**/frontend/**/*.ts, **/frontend/**/*.tsx"
description: "React and TypeScript frontend standards: strict typing, no any, 100-line file limit, clean layer separation, and loading/empty/error UI states."
---

# Frontend React & TypeScript Standards

## Hard Limits & Type Safety
- **File size:** Maximum **100 total lines** per `.ts` / `.tsx` file under `frontend/src/` (including imports, comments, and blank lines). Split large views into small, focused subcomponents, hooks, and service helpers.
- **Strict TypeScript:** `strict: true` is enforced; `@typescript-eslint/no-explicit-any` is an error (`any` is forbidden). Prefer explicit interfaces, union types, and `unknown` with type narrowing.

## Separation of Responsibilities
- `src/types/`: Shared TypeScript interfaces, API DTO types, and domain state types.
- `src/services/`: Pure API clients (backend FastAPI + Supabase client wrappers) and error normalization. No JSX.
- `src/stores/`: Client state containers (e.g., player state, auth session, queue state). No JSX.
- `src/hooks/`: Reusable React hooks wrapping audio playback, subscriptions, and async queries.
- `src/components/`: Small, presentational or single-responsibility UI components.
- `src/pages/`: Route-level containers composing components and hooks.

## UX & Accessibility Requirements (Lab 10)
- Every data-driven view must render explicit **loading** (skeleton/spinner), **empty** (helpful message/action), and **error** (recoverable alert/retry) states.
- All destructive actions (e.g., deleting a playlist, removing saved tracks) must prompt for user confirmation before executing.
- Maintain accessible color contrast, keyboard focus visibility, and semantic ARIA labels on media controls.
- Never hardcode secrets or service-role keys in frontend code; use `import.meta.env.VITE_*` public variables only.
