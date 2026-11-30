# Alibi Auditor

A satirical personal agent that compares an excuse to eight recent filings and a labeled fictional sample, identifies recurring stories, and writes a deadpan verdict. Each browser has its own docket.

Run with Python 3.10+, uv, and a signed-in Codex CLI. From this directory run `codex login` then `uv run --no-project app.py`. Browse localhost:8080. The application uses the Python standard library. Codex runs in read-only, ephemeral mode. The public demo caps filings at 24 per rolling hour per process and two concurrent reviews.

On a Fly Sprite use a persistent service on port 8080. To archive through Box, grant the Sprite access in the connector dashboard and put the connection ID in a file named box-id alongside app.py. BOX_FOLDER defaults to the Box root. PUBLIC_APP=1 sets HTTPS-only cookies. Each submitted statement goes to ChatGPT and is stored in the operator's local SQLite database and, when configured, Box. Use fictional examples in the public demo. Clearing the browser cookie loses access to that docket.
