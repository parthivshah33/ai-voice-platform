# Frontend

This app is the visitor voice widget. The Phase 6 operator dashboard is still later.

## Run the local widget

From the repository root, start Qdrant and the voice server, then this app:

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

Open [http://localhost:3000/demo](http://localhost:3000/demo). Full walkthrough: [docs/widget.md](../docs/widget.md). The Pipecat client at [http://localhost:7860/client/](http://localhost:7860/client/) stays available.

Public browser config is `NEXT_PUBLIC_VOICE_ORIGIN` only. Deepgram and OpenAI keys stay in the repository `.env` and never enter this app.
