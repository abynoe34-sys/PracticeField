# scripts/

Turn the source spreadsheets in `../source-data/` into the generated JSON in
`../data/`. Re-runnable; nothing here edits the source files.

| Script | What it does |
|--------|--------------|
| `convert.py` | Reads the source workbooks, writes `data/routes.json` and `data/formats.json`. |
| `validate.py` | Checks the generated data; exits non-zero on failure. |
| `preview_routes.py` | Renders `docs/route-previews/{WR,TE,RB}-routes.png`. |

## Run (from the repo root)

```
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe scripts/convert.py
.venv/Scripts/python.exe scripts/validate.py
.venv/Scripts/python.exe scripts/preview_routes.py
```

On macOS/Linux use `.venv/bin/python` instead of `.venv/Scripts/python.exe`.

See the repo-root `CLAUDE.md` for the coordinate system and data-model details,
and `docs/data-review.md` for the open items the coaches need to confirm.
