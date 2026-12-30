# Note for Abdullah: AI apps over MCP (F58) on staging and production

**Draft, not sent.** F58 Phase 1 was merged into `umer-dev` on 2026-12-30 (D-1557); Umer sends this when he chooses.
Nothing here is needed until then: the feature is off unless `AGENT_ENABLED=true`, so the merged code is dark on a box
that does not set it.

**In one line, for the promotion note:** F58 Phase 1 is dark code plus one migration, `d1559f58a0c1` (seven new tables
only, no change to any existing table); nothing to configure, nothing to run, until a box sets `AGENT_ENABLED=true`.

**To promote without F58:** take `umer-dev` at api `e57cc04` and app `d995ed5`, the last commits before it. Everything
after them on `umer-dev` is F58 Phase 1: api `665dc9b` and `881a1d2`; app `a194113`, `7e4748e` and `3e9c1f9`.

## What it is

People connect their own AI app (Claude, ChatGPT, Gemini CLI, Copilot, Cursor) to their IntelCost workspace. The app
calls one MCP endpoint inside the api, after an OAuth sign-in that ends on a consent page in the app. Phase 1 is
read and view only. Everything runs in the existing api process and its workers: no new service, no new container.

## 1. The MCP host (D-1553)

| Environment | MCP address | Issuer |
|---|---|---|
| Staging | `https://mcp.ictakeoff.com/mcp` | `https://mcp.ictakeoff.com` |
| Production | `https://mcp.intelcost.io/mcp` | `https://mcp.intelcost.io` |

A DNS record and a TLS certificate for each host, pointing at the same box as the api.

## 2. The nginx server block

Only these paths reach the api; everything else on the MCP host is 404:

- `POST /mcp` (the api answers `GET` and `DELETE /mcp` with 405 itself)
- `GET /.well-known/oauth-protected-resource` and `/.well-known/oauth-protected-resource/mcp`
- `GET /.well-known/oauth-authorization-server`
- `/oauth/authorize`, `/oauth/token`, `/oauth/register`, `/oauth/revoke`

```nginx
server {
    listen 443 ssl;
    server_name mcp.ictakeoff.com;            # mcp.intelcost.io on production
    # ssl_certificate / ssl_certificate_key as for the api host

    client_max_body_size 1m;                  # requests are small JSON
    proxy_read_timeout 120s;                  # a sheet image can take a few seconds to render
    proxy_buffering on;                       # plain JSON answers, no event stream

    location = /mcp                                  { proxy_pass http://api_upstream; include proxy_headers.conf; }
    location ^~ /.well-known/oauth-protected-resource { proxy_pass http://api_upstream; include proxy_headers.conf; }
    location = /.well-known/oauth-authorization-server { proxy_pass http://api_upstream; include proxy_headers.conf; }
    location ^~ /oauth/                              { proxy_pass http://api_upstream; include proxy_headers.conf; }
    location / { return 404; }
}
```

`proxy_headers.conf` is the api host's usual set (`Host`, `X-Forwarded-For`, `X-Forwarded-Proto`): the api runs with
`--proxy-headers`, and the registration limit counts by client IP. Pass every request header through unchanged; the
endpoint reads `Authorization`, `Origin`, `MCP-Protocol-Version`, `Mcp-Method` and `Mcp-Name`. Please keep your own
rate limit on the host as a backstop (the api limits per grant and per IP too).

The consent page is the app's own (`/oauth/consent` on the app host), and its calls go to the api host as today
(`/api/oauth/request/...`, `/api/agent/...`): nothing changes there.

## 3. Environment variables (api and workers)

| Variable | Staging | Production | Note |
|---|---|---|---|
| `AGENT_ENABLED` | `true` when Umer says | `true` when Umer says | off by default |
| `AGENT_PUBLIC_URL` | `https://mcp.ictakeoff.com/mcp` | `https://mcp.intelcost.io/mcp` | must be https, on the issuer's host |
| `AGENT_ISSUER` | `https://mcp.ictakeoff.com` | `https://mcp.intelcost.io` | must be https |
| `AGENT_CONSENT_URL` | unset | unset | unset: `APP_URL` + `/oauth/consent` |
| `AGENT_TOKEN_PREFIX` | unset | unset | unset: by environment, `icm_stg_` / `icm_live_` (production refuses any other) |
| `AGENT_ACCESS_TTL` | `900` | unset (3600) | staging shorter, so a refresh is seen in testing |
| `AGENT_REFRESH_TTL` | unset | unset | 30 days |
| `AGENT_TEST_ONLY` | `false` | `false` | bench only; production refuses it |
| `AGENT_ALLOWED_ORIGINS` | unset | unset | browser origins allowed to call `/mcp`; none needed |
| `AGENT_CIMD_ENABLED`, `AGENT_DCR_ENABLED` | unset | unset | both on by default |
| `AGENT_CONNECT_LINKS` | unset | unset | optional per-app "How to connect" links |

The api refuses to start in production with an http address, a wrong prefix or `AGENT_TEST_ONLY` on.

## 4. Database

One migration, `d1559f58a0c1` (after `d1531b6e2f40`): seven new tables (`oauth_client`, `agent_grant`,
`agent_grant_workspace`, `agent_token`, `agent_workspace_setting`, `agent_call_log`, `agent_job`). No existing table or
column changes. It will be folded into the push's one migration file as usual.

## 5. Workers, please confirm

- **The `ocr` queue is consumed on staging and on production.** A scanned sheet's text for an AI app is read by a new
  task, `app.worker.tasks.agent.ocr_sheet_text`, routed to `ocr` beside the existing scale read. If no worker takes `ocr`
  there, an AI app's request for a scan's text waits forever.
- **Beat** gets one nightly entry, `purge-agent-records` (03:45): the call log after 90 days, dead tokens, unused
  registrations and old jobs.
- **Redis** holds the rate-limit windows (`agent:rate:*` keys, expiring by themselves). A Redis outage lets calls through.

## 6. After it is on

Umer connects one AI app with a test account on staging and drives the checks in the plan (§16) before production. His
own claude.ai and ChatGPT tests run on staging too, not through a bench tunnel (D-1565), so staging is where §3's
variables are first exercised end to end.
