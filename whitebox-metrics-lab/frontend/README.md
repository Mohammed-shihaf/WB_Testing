# Whitebox Lab — console (stage 1)

React + TypeScript + Vite. In **development**, `vite.config.ts` proxies API paths to `http://127.0.0.1:8080`. With **Compose**, traffic hits Nginx `:80`, which proxies the same routes to `api:8080`.

```bash
npm install
npm run dev
npm run build
```

See repo [`BUILD.md`](../BUILD.md) for Dockerfile / CI semantics.
