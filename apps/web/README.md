# Marta Web (SvelteKit)

UI for Marta RAG: auth, documents, search, chat.

## Stack

SvelteKit · Svelte 5 · TypeScript · Tailwind CSS · shadcn-svelte · Playwright

## Setup

From the monorepo root (requires [pnpm](https://pnpm.io/installation)):

```sh
pnpm install
cp apps/web/.env.example apps/web/.env
pnpm --filter marta-web dev
```

App: http://localhost:5173 (`/` → `/chat`)

Routes: `/login` (JWT), `/chat`, `/documents`, `/search`.
Token: `localStorage` key `marta_access_token`. Set `PUBLIC_API_URL` to the API.

## Scripts

| Command                            | Description                       |
| ---------------------------------- | --------------------------------- |
| `pnpm --filter marta-web dev`      | Vite dev server                   |
| `pnpm --filter marta-web build`    | Production build (`adapter-node`) |
| `pnpm --filter marta-web preview`  | Preview production build          |
| `pnpm --filter marta-web check`    | `svelte-check`                    |
| `pnpm --filter marta-web test:e2e` | Playwright e2e                    |

Or from root: `pnpm dev:web` / `pnpm build:web` / `pnpm check:web`.

## Docker

```sh
make ui-up    # compose profile `ui` → http://localhost:3000
make ui-down
```

`PUBLIC_API_URL` is baked at image build time for the browser (default `http://localhost:8000`).
`WEB_ORIGIN` sets container `ORIGIN` (default `http://localhost:3000`).

## E2E

API is mocked via Playwright `page.route` — no live backend required.

```sh
pnpm --filter marta-web exec playwright install chromium
pnpm --filter marta-web test:e2e
# or from repo root: make test-web
```
