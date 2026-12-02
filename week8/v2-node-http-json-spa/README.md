# DevPulse v2 — Node.js ESM HTTP API + Atomic JSON Persistence + SPA

Zero-dependency JavaScript full-stack version using Node.js native `node:http`, atomic JSON file storage (`writeFile` + `rename`), and a browser SPA frontend.

## Prerequisites
- Node.js 20+ (verified on Node v26.7.0).

## Environment Variables
- `PORT` (optional): HTTP port (default: `8002`).
- `DEVPULSE_V2_DATA` (optional): JSON store path (default: `week8/v2-node-http-json-spa/data/tasks.json`).

## Run Locally
```bash
cd week8/v2-node-http-json-spa
npm start
```
Open http://127.0.0.1:8002/.

## Run Tests
```bash
cd week8/v2-node-http-json-spa
npm test
```

## Notes & Manual Fixes
- Replaced naive `writeFile` with atomic temp-file + `rename` writes to prevent partial JSON corruption.
- Built with zero third-party npm packages so installation is instant and immune to dependency drift.
