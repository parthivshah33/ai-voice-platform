# 0023. Embed the visitor widget in an iframe and drive Pipecat from the browser

- Status: Accepted
- Date: 2026-12-31
- Plan refs: visitor widget, A8, A10

## Context

The Phase 4 voice path already speaks WebRTC and RTVI through the Pipecat runner on localhost. A client needs a homepage snippet, not the prebuilt `/client/` page. Phase 5 API keys, tenant auth, and `POST /v1/voice/offer` are still unstarted. Secrets must stay in the Python process.

## Decision

Ship a Next.js widget origin with a one-line `embed.js` snippet. The script injects a launcher and an iframe that loads `/widget?tenant=<slug>`. The iframe keeps the client homepage CSS isolated and scopes microphone permission to the widget origin. The browser uses the Pipecat React client and Small WebRTC transport against the existing runner. Public branding comes from `GET /api/widget-config`. The voice process still binds one tenant at startup and ignores client tenant selection.

## Consequences

- The CLI, Streamlit, and `/client/` remain available.
- Local demo stays on loopback. A public share needs HTTPS, CORS allowlisting, and likely TURN.
- The snippet can later point at a Phase 5 offer endpoint without changing the iframe contract.
- One server-selected tenant per voice process. A snippet mismatch is an operational error.

## Alternatives considered

- Reuse Pipecat’s prebuilt `/client/` page. Rejected because it is not a client homepage snippet.
- Put the widget in the host page DOM. Rejected because host CSS and microphone prompts would leak across origins.
- Build the Phase 5 FastAPI voice offer first. Deferred until that phase is approved.
