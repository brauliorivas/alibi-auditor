# Alibi Auditor

**A filing desk for suspiciously familiar excuses.** File a fictional excuse in your own words. The clerk compares it with your earlier statements, cites the case it resembles, and delivers a deadpan verdict. Built for Fly.io Hacksgiving’s Weird Uncle prize.

[Watch the narrated walkthrough](https://drive.google.com/file/d/1trUs25hULElGa4G7jPz-BbJ4KMSxztTR/view) · [Hacksgiving](https://fly.io/hacksgiving/)

## Try a case

1. File **“I missed standup because a goose was blocking my front door.”** Your browser gets a docket and a numbered case.
2. Click **File another excuse**. This time, try **“Late to the call. A territorial goose refused to let me leave the house.”**
3. Open the finding. If the clerk recognizes the story, it quotes the original statement and cites its case number. You can check the comparison yourself.

In the recorded run, the clerk retrieved the first filing and wrote:

> The goose has a precedent in the files, and the facts remain pending.

A verdict describes similarities in the filings. Whether the goose was actually there is still an open question.

## Run locally

Install uv and create an OpenRouter API key. Store the key in a local, Git-ignored `.env` file as `OPENROUTER_API_KEY=your-key`. The project pins Python 3.12 for development and uses the standard library at runtime. [Install uv](https://docs.astral.sh/uv/getting-started/installation/) · [OpenRouter keys](https://openrouter.ai/settings/keys)

```sh
git clone https://github.com/brauliorivas/alibi-auditor.git
cd alibi-auditor
uv sync --locked
uv run --locked --env-file .env -m alibi_auditor
```

Open **http://127.0.0.1:8080**. The local server binds to loopback by default. A browser cookie associates each visitor with their docket. Clearing the cookie gives that browser a new docket. The previous records persist in SQLite.

## What happens to a filing

- The server accepts up to 600 characters and reads that browser’s eight newest filings plus one labeled sample.
- The OpenRouter chat completions API receives the new excuse and those statements through its free-model router. It proposes a prior case, an observation, and a verdict. The server validates the fields and checks the cited ID against the supplied records.
- The server saves the result to SQLite. On a configured Sprite, it also uploads a JSON report through the **Box connector**. The receipt on screen tells you whether Box accepted the file. If the upload fails, the local filing still succeeds.

## Run on Fly Sprites

From a checkout, use the Sprites CLI to create a private Sprite in your Fly organization. Substitute your own name below. For an existing deployment, reuse its checkout and service.

```sh
sprite create --skip-console alibi-auditor
sprite exec -s alibi-auditor -- git clone https://github.com/brauliorivas/alibi-auditor.git /home/sprite/alibi-auditor
sprite exec -s alibi-auditor -- uv sync --directory /home/sprite/alibi-auditor --locked --python /usr/bin/python3
sprite exec -s alibi-auditor -- sprite-env services create auditor \
  --cmd /home/sprite/alibi-auditor/.venv/bin/python --args=-m,alibi_auditor \
  --dir /home/sprite/alibi-auditor --env PUBLIC_APP=1 --http-port 8080
sprite info -s alibi-auditor
```

Connect OpenRouter in the Fly dashboard and grant this Sprite access to `/v1/chat/completions`. Save the connection ID in `openrouter-id` in the Sprite checkout, or set `OPENROUTER_CONNECTION_ID` on the service. The gateway provides authentication.

Open the URL reported by `sprite info` and submit a fictional case. The private URL requires Fly organization access. `PUBLIC_APP=1` enables HTTPS cookies and the network binding needed by Fly’s proxy. Fly’s URL authentication setting separately controls who may visit. [Sprites documentation](https://docs.fly.io/sprites/working-with-sprites)

### Archive reports in Box

In your Fly organization’s **Sprites → Connectors** dashboard, connect Box and grant access to your auditor Sprite. Limit allowed endpoints to the exact path `/upload/files/content`. Save the connection ID in a file called `box-id` in the Sprite checkout, or set `BOX_CONNECTION_ID` on the service. Fly attaches the Box credential at the gateway. Open a new case and look for **Archived in Box** on the receipt. [Fly connector guide](https://docs.fly.io/sprites/concepts/connectors)

| Setting | Default | Purpose |
| --- | --- | --- |
| `HOST`, `PORT` | `127.0.0.1`, `8080` | Local listening address and port. With `PUBLIC_APP=1`, the default host is `0.0.0.0`. |
| `ALIBI_DB` | `cases.sqlite3` in the checkout | SQLite path. Use a persistent location with a writable parent directory. |
| `OPENROUTER_CONNECTION_ID` | Reads `openrouter-id` if present | Selects the Fly gateway connection. |
| `OPENROUTER_API_KEY` | Unset | Direct API authentication for local runs without a Fly connection. |
| `BOX_CONNECTION_ID` | Reads `box-id` if present | Selects the Sprite’s Box connection. Omit both for local-only storage. |
| `BOX_FOLDER` | `0` | Destination folder ID. Box uses `0` for its root. |
| `PUBLIC_APP` | Unset | Set to `1` for HTTPS deployment. |

## Account access and operating limits

Every verdict uses `openrouter/free` with prompt and completion prices capped at zero. The provider can vary between requests. If free capacity or the free quota is exhausted, the submission can fail. Fly compute and storage are separate. [OpenRouter free models](https://openrouter.ai/openrouter/free)

On a Sprite, Fly holds the OpenRouter credential. Locally, the server reads the API key from the environment. The browser receives the case result. Use fictional statements because they go to OpenRouter, its selected provider, and the configured Box archive.

The app accepts two concurrent reviews and 24 attempts per rolling hour per process. A restart resets the counter. A visitor can exhaust this shared limit or the provider quota.

## Development

```sh
uv sync --locked
uv run --locked python -m unittest discover -s tests -v
```

| Location | Responsibility |
| --- | --- |
| `alibi_auditor/server.py` | HTTP routes, cookies, submission limits, source ZIP |
| `alibi_auditor/auditor.py` | OpenRouter API requests and verdict validation |
| `alibi_auditor/docket.py` | SQLite case storage and browser-scoped history |
| `alibi_auditor/archive.py` | Multipart upload and Box receipt |
| `alibi_auditor/views.py`, `templates/` | Escaped HTML forms and case reports |
| `app.py` | Compatibility launcher for earlier deployments |

**Troubleshooting.** “The clerk is offline” means OpenRouter could not produce a usable free-model reply. Check the connection ID and Sprite grant, or the local API key. Free-model capacity varies. An HTTP 429 means both clerks are busy or the shared hourly allowance has been reached. If the receipt reports a Box error, check the connector’s Sprite grant, upload path, and destination folder.
