# Visitor voice widget

A client homepage can load a small script that shows a chat icon. A visitor opens the widget, starts a spoken call, and talks to the existing tenant voice agent. Zerodha is the first local tenant. The snippet stays tenant-shaped for later companies.

This widget is separate from the Phase 6 operator dashboard. The text CLI, Streamlit, and Pipecat `/client/` page stay supported. See [ADR 0023](adr/0023-iframe-embed-pipecat-client.md).

## Run locally

Keep Qdrant, the voice server, and the Next.js app on loopback.

```powershell
docker compose up -d qdrant
.\backend\.venv\Scripts\Activate.ps1
$env:HF_HUB_OFFLINE = "1"
python -m voicerag.voice --tenant zerodha
```

```powershell
cd frontend
copy .env.example .env.local
npm install
npm run dev
```

Open [http://localhost:3000/demo](http://localhost:3000/demo). The voice process still starts with `--tenant`. The snippet tenant must match that server tenant. A client cannot switch companies.

Public browser config is only `NEXT_PUBLIC_VOICE_ORIGIN`, default `http://localhost:7860`. Deepgram and OpenAI keys stay in the repository `.env`.

The voice server allows the Next.js origins `http://localhost:3000` and `http://127.0.0.1:3000` by default. Pass `--allowed-origins` to change that list. Keep `--host localhost` for this demo. Pipecat signalling has no auth.

## Client snippet

```html
<script
  src="http://localhost:3000/embed.js"
  data-tenant="zerodha"
  async
></script>
```

`embed.js` reads `data-tenant`, injects a launcher, and opens an iframe at `/widget?tenant=zerodha&embedded=1`. The iframe uses `allow="microphone; autoplay"`. Microphone permission belongs to the widget origin.

`GET /api/widget-config?tenant=zerodha` returns `tenant_id`, `display_name`, and `site_url` from tenant YAML. It does not return secrets or policy internals.

## Walkthrough

1. Open `/demo` and confirm only the chat icon shows.
2. Open the icon, choose Talk, allow the microphone, then say “Hello”. Expect a greeting with no search.
3. Ask “What is Kite?”. Expect a grounded spoken reply and both turns in the transcript.
4. Ask a follow-up, then “Say that again.”
5. Interrupt while the agent is speaking. Old audio stops. The next reply matches the new request. The interrupted reply stays out of the transcript.
6. Deny microphone permission and confirm the retry message.
7. End the call, start a second call, and ask to repeat the last answer. The previous call must not leak.
8. Confirm the browser network tab has SDP, ICE, and RTVI only, with no API keys.
9. Keep [the Pipecat client](http://localhost:7860/client/) working.
10. Repeat open, start, interrupt, and end with the keyboard.
11. Check a narrow viewport: launcher, sheet layout, and End stay reachable.

Escape minimizes the panel and leaves an active call running. End disconnects. A later Talk starts a new private call. Idle 90s and max call 900s come from `backend/config/guardrails.yaml`.

## Limits of this local demo

- One voice client at a time.
- Voice only. There is no typed composer.
- A real client site needs HTTPS, CORS allowlisting, and likely TURN. Hosting is a later decision.
- Do not bind the voice server off loopback for this first demo.
