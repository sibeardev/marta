# syntax=docker/dockerfile:1

FROM node:22-bookworm-slim AS build

WORKDIR /src

RUN corepack enable && corepack prepare pnpm@10.28.0 --activate

COPY package.json pnpm-workspace.yaml pnpm-lock.yaml ./
COPY apps/web/package.json ./apps/web/

RUN pnpm install --filter marta-web... --frozen-lockfile

COPY apps/web ./apps/web

ARG PUBLIC_API_URL=http://localhost:8000
ENV PUBLIC_API_URL=${PUBLIC_API_URL}

RUN pnpm --filter marta-web build

FROM node:22-bookworm-slim AS runner

WORKDIR /app

ENV NODE_ENV=production \
    HOST=0.0.0.0 \
    PORT=3000

COPY --from=build /src/apps/web/build ./build
COPY --from=build /src/apps/web/package.json ./

EXPOSE 3000

CMD ["node", "build"]
