# JobOS — Phase 1 MVP

A terminal-aesthetic career operating system. Phase 1 = frontend-only with mock data.

## Run

```bash
pnpm install
pnpm dev
```

Open <http://localhost:3000>.

## What's here

| Page         | URL          | Notes                                                  |
| ------------ | ------------ | ------------------------------------------------------ |
| Home         | `/`          | OS-style dashboard: hero, stat cards, pipeline, activity, inbox preview |
| Inbox        | `/inbox`     | 25 seeded jobs. `A` apply, `S` save, `R` reject, `J`/`K` navigate |
| Tracker      | `/tracker`   | 7-stage kanban with dnd-kit drag-and-drop              |

## Cmd palette

`⌘ K` / `Ctrl K` anywhere. Navigation, system actions, fuzzy job search.

## Hotkeys

| Key          | Effect                                  |
| ------------ | --------------------------------------- |
| `⌘ K`        | open command palette                    |
| `G` then `I` | goto inbox                              |
| `G` then `T` | goto tracker                            |
| `G` then `H` | goto home                               |
| `J` / `K`    | next / prev card on inbox               |
| `A`          | apply to focused inbox card             |
| `S`          | save focused inbox card → Interested    |
| `R`          | hide focused inbox card                 |

## State

Everything persists in `localStorage` under the key `jobos:state:v1`. Reset via the command palette (`⌘ K` → `reset demo data`).

## What's *not* here (deferred to later phases)

Phase 2: real backend (FastAPI), Postgres, analytics dashboard, resume parsing, match scoring engine.

Phase 3: ML feature store, interview prediction, AI insights.

Phase 4: autonomous job agent, auto-fill, personalized recommendations.

## Stack

Next.js 16 · TypeScript · Tailwind v4 · shadcn/ui (Radix) · cmdk · dnd-kit · framer-motion · lucide-react · sonner.
