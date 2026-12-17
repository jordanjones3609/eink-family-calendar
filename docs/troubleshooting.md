# Troubleshooting

| Symptom | Likely cause | What to check |
|---------|--------------|---------------|
| `calendar.png` returns 404 | First render hasn't finished | `docker logs kindle-calendar`; wait for the first fetch cycle |
| Footer says `SYNC FAILED` | Google unreachable, or an iCal URL is wrong or was reset | Open the iCal URL in a browser; check NAS DNS and internet access |
| Event missing | Event cancelled, outside `DAYS_AHEAD`, or on a calendar that isn't configured | Compare with Google Calendar; check `CALn_URL` values |
| Times are wrong by hours | `TZ` not set to your timezone | Set `TZ` in `.env` and restart the container |
| Container exits at start | No `CAL1_URL` configured | Check `.env` exists in the same folder as `docker-compose.yml` |
| Kindle shows nothing after the jailbreak | Jailbreak step skipped or interrupted | Redo the diagnostics-mode steps; see recovery notes in [`jailbreak.md`](jailbreak.md) |
| Kindle won't mount over USB | USBNetwork is enabled | Toggle it off, then plug in |
| SSH over Wi-Fi refused | `USE_WIFI` not enabled, or firewall rule missing | Check `usbnet/etc/config` and the Trusted → IoT SSH rule |

## Useful commands

```bash
docker compose logs -f              # live logs
docker compose restart              # force an immediate re-render
curl -sI http://<server-ip>:8080/calendar.png
```
