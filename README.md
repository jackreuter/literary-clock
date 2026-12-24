# Literary Clock

Tells the time with a line from a book, every minute of the day. Static site in `public/`, served by a Cloudflare Worker at https://literary-clock.reuter.casa.

- Quotes: [JohannesNE/literature-clock](https://github.com/JohannesNE/literature-clock) (CC BY-NC-SA 2.5), originally collected by Guardian readers. Raw CSV in `data/`.
- Rebuild `public/quotes.json` after changing the CSV: `python3 scripts/build_quotes.py`
- Run locally: `npx wrangler dev --port 3204`, then open http://localhost:3204
- Deploy: `npx wrangler deploy`

URL options: `?time=HH:MM` pins a minute, `?theme=dark|light`, `?mature=1` includes quotes marked mature. Tap the page for another quote for the same minute.

## Kindle version

Turns a jailbroken Kindle 4 (non-touch, firmware 4.1.3) into the clock, using pre-drawn pages. In `kindle/`:

- `extension/literaryclock/`: the KUAL menu and scripts. Picks a random quote each minute, sets the time over Wi-Fi at start and about weekly, and has a manual Set time menu. Settings, including the time zone, are in `clock.conf`.
- `mount.sh`: remounts a Kindle as writable on recent macOS (run with sudo).
- `prepare.sh`: first-time setup, jailbreak files included. Set the zone with `CLOCK_TZ=EST5EDT,M3.2.0,M11.1.0`. Expects KUAL and [K4-Jailbreak](https://github.com/KindleModding/K4-Jailbreak) in `kindle/build/`, which is not in the repo.
- `update-all.sh`: updates scripts and pages on a Kindle that already has the clock. `update-scripts.sh` does just the scripts.

The Kindles use a larger collection than the website. To rebuild it and the pages (needs Pillow):

    python3 scripts/merge_quotes.py
    python3 kindle/render.py --data data/quotes_merged.json --mature

`merge_quotes.py` reads the collections in `data/sources/` and leaves out anything in `data/blocked.txt`. The sources are the ones gathered by [benderL101/litclock](https://github.com/benderL101/litclock): JohsEnevoldsen/literature-clock, cdmoro/literature-clock, elegantalchemist/literaryclock, kapoorankush/litclock, srosebattles/quoting_clock, colechang/Literary-Clock, CaptConrado/literaryclock and its own public-domain extras. They are for personal, non-commercial use; the quotes belong to their authors.
