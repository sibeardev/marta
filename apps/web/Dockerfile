# syntax=docker/dockerfile:1
# Placeholder — full Next.js UI in stage 5

FROM node:22-alpine

WORKDIR /app

COPY apps/web/package.json ./
RUN npm install

COPY apps/web ./

EXPOSE 3000

CMD ["npm", "run", "dev", "--", "-H", "0.0.0.0", "-p", "3000"]
