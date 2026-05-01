# ---------- Stage 1 — install + Vite production bundle ----------
FROM node:20-bookworm-slim AS build

ENV NPM_CONFIG_UPDATE_NOTIFIER=false

WORKDIR /app

COPY package.json ./

RUN npm install

COPY index.html vite.config.ts tsconfig.json tsconfig.node.json ./

COPY src ./src

RUN npm run build


# ---------- Stage 2 — static delivery + API gateway ----------
FROM nginx:1.27-alpine AS runtime

COPY --from=build /app/dist /usr/share/nginx/html

COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=3s CMD wget -q -O /dev/null http://127.0.0.1/ || exit 1
