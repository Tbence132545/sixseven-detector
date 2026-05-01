# sixseven

Watches your screen and pings a Discord webhook whenever it sees `67`, `6-7`, or "six seven".

OCR is local (PaddleOCR), so nothing leaves your machine except the Discord post.

## Run

```
pip install -r requirements.txt
cp .env.example .env   # paste in your webhook URL
./run.sh
```

First run downloads ~20MB of OCR models into `~/.paddlex/`.

On macOS the first capture triggers a Screen Recording permission prompt — grant it to the terminal/IDE that ran python, then start it again.

## Env vars

- `SIXSEVEN_WEBHOOK_URL` — Discord webhook (required)
- `SIXSEVEN_INTERVAL` — seconds between captures, default `2.0`
- `SIXSEVEN_MONITOR` — monitor index (`1` = primary, `0` = all stitched), default `1`
- `SIXSEVEN_OCR_LANG` — Paddle language code, default `en`

## Notes

The same hit in roughly the same screen position is suppressed for 60s, otherwise scrolling past a `67` would spam the channel.

The number regex requires non-digit context on both sides so it ignores years, IDs, and version numbers like `1.67.2`.
