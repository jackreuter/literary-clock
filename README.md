# Literary Clock

Tells the time with a line from a book, every minute of the day. Static site in `public/`, served by a Cloudflare Worker at https://literary-clock.reuter.casa.

- Quotes: [JohannesNE/literature-clock](https://github.com/JohannesNE/literature-clock) (CC BY-NC-SA 2.5), originally collected by Guardian readers. Raw CSV in `data/`.
- Rebuild `public/quotes.json` after changing the CSV: `python3 scripts/build_quotes.py`
- Run locally: `npx wrangler dev --port 3204`, then open http://localhost:3204
- Deploy: `npx wrangler deploy`

URL options: `?time=HH:MM` pins a minute, `?theme=dark|light`, `?mature=1` includes quotes marked mature. Tap the page for another quote for the same minute.
