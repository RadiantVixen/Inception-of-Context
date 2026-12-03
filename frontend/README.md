# Inception of Context — frontend

The local dashboard for browsing indexed code, inspecting ChromaDB documents,
retrieving context, and asking questions grounded in the selected workspace.

## Run locally

Start the API on port `8000`, then run:

```sh
npm install
npm run dev
```

Open the URL printed by Vite. Its `/api` development proxy forwards requests to
`http://localhost:8000`. Set `IOC_API_URL` when the API runs at a different
address, for example `IOC_API_URL=http://localhost:8001 npm run dev`.

For a deployed frontend, set `VITE_API_BASE_URL` to a same-origin API proxy
path. The current backend does not enable cross-origin browser requests. The
app only communicates with the configured API; it does not call a hosted model
service.

## API integration

The dashboard uses `GET /status`, `/workspace`, `/workspace/directories`,
`/stats`, `/files`, and `/chunks`; workspace selection uses
`POST /workspace/select`; retrieval and grounded answers use `POST /context`
and `POST /ask`. Recent persisted P1/P2/P3 events are loaded from
`GET /events/history`, and new events arrive over the `GET /events` SSE stream.
The Patch Loop submits requests to `POST /patch-loop` for the currently selected
workspace.

The Files view displays the logical chunks returned by `/chunks`, because the
current API does not expose a full-file content route. If the event stream
disconnects, the dashboard retries it and polls saved event history as a
fallback.
