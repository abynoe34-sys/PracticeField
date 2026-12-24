# Flag Playbook — Play Builder

**▶ Open it in your browser (live, always the latest from `main`):**
https://raw.githack.com/abynoe34-sys/PracticeField/main/flag-playbook/app/index.html

> First visit shows a one-time "One more step" page — click **Open the page** and
> the app loads.

A single-file flag-football play builder. You can also **open it locally:**
download `app/index.html` from this folder (the *download raw file* icon on its
GitHub page) and open it in any web browser — no install or server needed.

- Pick a team size and field size, choose a formation (Spread left / Spread
  right), assign each player a route, then name and save the play. Saved plays
  live in your browser; the print option exports the diagram + route list to PDF.
- Small tweaks to how the app looks or behaves live in `app/index.html`.
- Route and field data come from the spreadsheets in `source-data/`, turned into
  `data/*.json` and baked into the app by `scripts/build_app.py`.

See `CLAUDE.md` in this folder for the full project guide.
