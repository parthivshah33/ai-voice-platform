# Frontend

The owner dashboard and the visitor voice widget. Both talk to the FastAPI server.

## Run

Start Qdrant, the API, and the worker from the project root, then:

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

## Settings

Set `API_ORIGIN` and `PUBLIC_ORIGIN` in the server environment. The session token stays in an HttpOnly cookie.

## API types

With the API running, generate `src/lib/api-types.ts` with `npm run types`.
