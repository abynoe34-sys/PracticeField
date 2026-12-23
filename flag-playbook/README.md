# Flag Playbook — Play Builder

A single-file flag-football play builder. **To use it:** open `app/index.html`
in any web browser (double-click the file, or drag it into a browser tab) — no
install or server needed.

- Pick a team size and field size, choose a formation (Spread left / Spread
  right), assign each player a route, then name and save the play. Saved plays
  live in your browser; the print option exports the diagram + route list to PDF.
- Small tweaks to how the app looks or behaves live in `app/index.html`.
- Route and field data come from the spreadsheets in `source-data/`, turned into
  `data/*.json` and baked into the app by `scripts/build_app.py`.

See `CLAUDE.md` in this folder for the full project guide.
