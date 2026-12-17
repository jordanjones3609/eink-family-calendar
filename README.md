# 📅 E-Ink Family Calendar: Reviving a Jailbroken Kindle with Docker, iCal and VLAN Segmentation

> A homelab project that turns a discontinued Kindle 4 (model D01100) into an always-on, low-power family calendar that merges two Google Calendars, while keeping the device isolated on its own network segment.

![Finished Kindle calendar](assets/screenshots/00-hero-final-photo.png)
*Figure 1. The finished project.*

---

## Table of contents

1. [Overview](#overview)
2. [Project status](#project-status)
3. [Architecture](#architecture)
4. [Design decisions](#design-decisions)
5. [Hardware and software](#hardware-and-software)
6. [Skills demonstrated](#skills-demonstrated)
7. [Build log](#build-log)
8. [Security considerations](#security-considerations)
9. [Results](#results)
10. [Challenges and lessons learned](#challenges-and-lessons-learned)
11. [Future improvements](#future-improvements)
12. [Repository layout](#repository-layout)
13. [Quick start (server)](#quick-start-server)
14. [References](#references)

---

## Overview

**Problem.** My wife and I each keep our own Google Calendar, and there was no single glanceable place to see the family's week. Tablets and smart displays are power-hungry, always lit, and tend to become another cloud-connected device on the network.

**Solution.** An old Kindle 4 Non-Touch has a 6" E Ink screen that draws power only when the image changes, which makes it a good fit for a wall calendar. The Kindle's CPU, RAM and TLS stack are far too old to talk to Google directly, so the Kindle does **no calendar logic at all**. A Docker container on my NAS pulls both calendars, merges them, renders a 600×800 grayscale image, and serves it over the LAN. The Kindle just downloads the image and displays it.

**Goals**

- Merge two Google Calendars automatically, with no manual updates
- Run on existing homelab hardware (NAS + Docker)
- Keep the Kindle isolated on an IoT VLAN with no internet access
- Fail gracefully: show stale data and a visible warning instead of a blank screen
- Document the whole build as a reproducible lab

---

## Project status

| Phase | Description | Status |
|-------|-------------|--------|
| 1 | Calendar renderer (Python + Docker) | ✅ Built and tested with synthetic calendars |
| 2 | Kindle jailbreak + SSH | ⬜ In progress |
| 3 | Network segmentation (VLAN, DHCP reservation, firewall) | ⬜ Planned |
| 4 | Deploy renderer on NAS with real calendars | ⬜ Planned |
| 5 | Kindle refresh script | ⬜ Planned (see [`kindle/`](kindle/)) |
| 6 | Failure testing and documentation | ⬜ Planned |

*Update this table as you go. Honest status is a feature in a portfolio project.*

---

## Architecture

```mermaid
flowchart LR
  subgraph Google["Google Calendar"]
    G1["Calendar: me"]
    G2["Calendar: wife"]
  end
  subgraph NAS["NAS (trusted VLAN) running Docker"]
    R["render.py<br/>fetch, merge, draw PNG"]
    S["HTTP server :8080<br/>/calendar.png"]
  end
  K["Kindle 4 NT<br/>IoT VLAN<br/>wget + eips -g"]
  G1 -- "iCal feed (HTTPS)" --> R
  G2 -- "iCal feed (HTTPS)" --> R
  R --> S
  K -- "HTTP GET every 15 min" --> S
```

![Hand-drawn network diagram](assets/screenshots/07-network-diagram.png)
*Figure 2. Network layout showing VLANs and allowed flows.*

**Data flow**

1. The container downloads each calendar's private iCal feed every 15 minutes.
2. Recurring events are expanded, cancelled events dropped, and duplicates (events both of us are invited to) merged into one row with two badges.
3. Pillow draws a 600×800 8-bit grayscale PNG and writes it atomically.
4. The Kindle fetches the PNG over HTTP and draws it with its built-in `eips` tool.

---

## Design decisions

| Decision | Why | Trade-off |
|----------|-----|-----------|
| Render on the server, not the Kindle | The Kindle's OS and TLS libraries are too old for modern Google endpoints, and it has very little CPU/RAM | One more service to run |
| Secret iCal URLs instead of the Google Calendar API | No OAuth app, tokens or consent screens to maintain; works for any calendar app | The URL is a bearer secret. Anyone holding it can read the calendar. It can be revoked by resetting it in Google |
| Output a single PNG | Trivial client, trivial to test in a browser, easy to cache | No interactivity (the K4 has no touchscreen) |
| Atomic file writes (temp file then rename) | The Kindle never downloads a half-written image | None |
| Show cached data plus a footer warning on failure | A wall calendar that silently goes blank is worse than one that says "sync failed" | Slightly stale data possible |
| Isolate the Kindle on an IoT VLAN | It runs an unpatched, end-of-life OS with root SSH | Needs VLAN-capable router/AP |
| Plain HTTP on the LAN | Kindle's TLS stack can't be trusted for modern certificates | Mitigated by VLAN and a single-port firewall rule |

---

## Hardware and software

| Component | Detail |
|-----------|--------|
| Display device | Amazon Kindle 4 Non-Touch, model D01100, 6" E Ink, 600×800, 16-level grayscale |
| Server | UGREEN DXP2800 NAS running Docker |
| Network | VLAN-capable router/AP with an IoT SSID *(fill in your model)* |
| Server stack | Python 3.12, `icalendar`, `recurring-ical-events`, `requests`, Pillow |
| Packaging | Docker, Docker Compose |
| Kindle tooling | Community jailbreak, USBNetwork (SSH), `eips` display tool |

---

## Skills demonstrated

- **Networking:** VLAN design, SSID-to-VLAN mapping, DHCP reservations, stateful firewall rules, least-privilege flows, isolation testing
- **Security:** threat modelling for an end-of-life IoT device, secret handling (`.env`, `.gitignore`), disabling firmware updates, sanitising screenshots
- **Containers and Linux:** Dockerfile and Compose, non-root container user, volume-free stateless service, SSH, BusyBox shell on embedded Linux
- **Python:** iCal parsing and recurrence expansion, timezone handling, image rendering, resilient polling loop with caching
- **Documentation:** architecture diagrams, decision tables, reproducible build log

---

## Build log

### Phase 1: Calendar renderer

The renderer was written and tested first, using synthetic calendars, so the Kindle work could be developed against a known-good image. Test data covers a recurring weekday event, a cancelled event (must not appear), a long title (must truncate), a multi-day all-day event, and an event on both calendars (must merge).

![Sample render from synthetic test calendars](assets/screenshots/sample-render.png)
*Figure 3. Output of the renderer using synthetic test data. Solid badge = calendar 1, outlined badge = calendar 2, both badges = shared event. Today is the inverted bar.*

Code: [`server/render.py`](server/render.py)

### Phase 2: Jailbreak and SSH

Full steps and notes: [`docs/jailbreak.md`](docs/jailbreak.md)

![Kindle Device Info](assets/screenshots/01-kindle-device-info.png)
*Figure 4. Firmware version check (the jailbreak supports 4.0.0 to 4.1.4).*

![Jailbreak files on Kindle root](assets/screenshots/02-jailbreak-files-on-root.png)
*Figure 5. Jailbreak files copied to the USB root.*

![Kindle diagnostics menu](assets/screenshots/03-diagnostics-menu.png)
*Figure 6. Diagnostics mode, used to apply the jailbreak.*

![You are Jailbroken](assets/screenshots/04-you-are-jailbroken.png)
*Figure 7. Success indicator: the "You are Jailbroken" book appears.*

![USBNetwork config](assets/screenshots/05-usbnetwork-config.png)
*Figure 8. USBNetwork configured to allow SSH over Wi-Fi.*

![SSH session](assets/screenshots/06-ssh-session.png)
*Figure 9. First SSH session into the Kindle.*

### Phase 3: Network segmentation

Full design, rules and test commands: [`docs/network-design.md`](docs/network-design.md)

![IoT VLAN and SSID](assets/screenshots/08-vlan-ssid-config.png)
*Figure 10. IoT VLAN and SSID.*

![DHCP reservation](assets/screenshots/09-dhcp-reservation.png)
*Figure 11. Fixed address for the Kindle via DHCP reservation.*

![Firewall rules](assets/screenshots/10-firewall-rules.png)
*Figure 12. Firewall rules: the Kindle may reach only the NAS on one port.*

![Isolation test](assets/screenshots/16-isolation-test.png)
*Figure 13. Proof the rules work: NAS reachable, internet and other LANs blocked.*

### Phase 4: Deploying the server

1. Get each calendar's **Secret address in iCal format** from Google Calendar settings.

   ![Google Calendar iCal setting (URL blurred)](assets/screenshots/11-google-ical-setting.png)
   *Figure 14. Where the iCal address lives. The URL itself must never be published.*

2. Copy `server/.env.example` to `server/.env`, fill in the URLs, and start the stack.

   ![docker compose up](assets/screenshots/12-docker-compose-up.png)
   *Figure 15. Build and start.*

3. Verify it's fetching and rendering.

   ![Container logs](assets/screenshots/13-container-logs.png)
   *Figure 16. Logs show both calendars fetched.*

   ![NAS Docker UI](assets/screenshots/14-nas-docker-ui.png)
   *Figure 17. Container running on the NAS.*

   ![calendar.png in browser](assets/screenshots/15-browser-calendar-png.png)
   *Figure 18. The served image, loaded in a browser.*

### Phase 5: Kindle refresh script

The Kindle-side script (wake Wi-Fi, download the PNG, draw it with `eips`, sleep) lives in [`kindle/`](kindle/). *Document what you tested and any quirks here.*

![Kindle close-up](assets/screenshots/17-kindle-closeup.png)
*Figure 19. The Kindle displaying the live calendar.*

### Phase 6: Failure testing

| Test | Expected | Result |
|------|----------|--------|
| Block NAS internet access | Cached calendar stays up; footer shows `SYNC FAILED` | *fill in* |
| Restart the container | Image regenerates on startup; server back up | *fill in* |
| Kindle reboot | Refresh loop resumes | *fill in* |
| Kindle tries to reach internet | Blocked by firewall | *fill in* |

![Sync failure footer](assets/screenshots/18-sync-failure-test.png)
*Figure 20. Graceful degradation: cached data plus a visible warning.*

---

## Security considerations

| Risk | Mitigation |
|------|------------|
| Kindle runs an end-of-life OS with root SSH | Isolated on IoT VLAN; no internet; firewall allows only Kindle → NAS:8080 |
| Secret iCal URLs grant read access to calendars | Stored only in `.env` (git-ignored); can be revoked by resetting the URL in Google Calendar |
| Calendar image served over unauthenticated HTTP | LAN-only, reachable only from the Kindle's VLAN and trusted VLAN; contains event titles only |
| Unwanted firmware update could undo the jailbreak | Update keys disabled on the Kindle (see [`docs/jailbreak.md`](docs/jailbreak.md)) |
| Container compromise | Runs as non-root; only one port exposed; no secrets other than the iCal URLs |
| Leaking personal data in this repo | Screenshot sanitising checklist in [`assets/screenshots/README.md`](assets/screenshots/README.md) |

---

## Results

*Fill in after the build: for example, refresh interval, how it behaved over a week, how much power the Kindle used, how often the family actually looked at it.*

---

## Challenges and lessons learned

*Replace these prompts with real entries. Interviewers love specific problems.*

| Challenge | What happened | How I fixed it | What I learned |
|-----------|---------------|----------------|----------------|
| | | | |
| | | | |
| | | | |

---

## Future improvements

- Add a weather strip using a free API, rendered by the same container
- Put the image behind a reverse proxy with a basic health check, and monitor it with Uptime Kuma
- Push a Home Assistant notification if the render hasn't succeeded in N hours
- Build a **touchscreen** version (Raspberry Pi + display) for interactivity, and compare power use and cost with this E Ink build
- Add a month view alongside the agenda view

---

## Repository layout

```
.
├── README.md
├── server/                  # Dockerised calendar renderer
│   ├── render.py
│   ├── Dockerfile
│   ├── docker-compose.yml
│   ├── requirements.txt
│   └── .env.example         # copy to .env (never commit .env)
├── kindle/                  # Kindle-side scripts
├── docs/
│   ├── jailbreak.md
│   ├── network-design.md
│   └── troubleshooting.md
└── assets/screenshots/      # images + checklist
```

---

## Quick start (server)

```bash
git clone https://github.com/<your-username>/eink-family-calendar.git
cd eink-family-calendar/server
cp .env.example .env        # add your iCal URLs and timezone
docker compose up -d --build
```

Then open `http://<server-ip>:8080/calendar.png`.

Configuration (all via `.env`):

| Variable | Default | Meaning |
|----------|---------|---------|
| `CAL1_URL`, `CAL2_URL` … `CAL9_URL` | none | Secret iCal addresses |
| `CALn_NAME`, `CALn_LABEL` | `Calendar n`, first letter | Name and 1–2 letter badge |
| `TZ` | `America/New_York` | Timezone for display |
| `DAYS_AHEAD` | `7` | Days shown |
| `REFRESH_MINUTES` | `15` | Poll interval |

---

## References

- MobileRead Wiki, *Kindle4NTHacking* (jailbreak and SSH overview): https://wiki.mobileread.com/wiki/Kindle4NTHacking
- MobileRead forum, Kindle 4 jailbreak thread: https://www.mobileread.com/forums/showthread.php?t=191158
- MobileRead forum, USBNetwork hack: https://www.mobileread.com/forums/showthread.php?t=88004

Thanks to the MobileRead community, whose reverse-engineering work makes this possible.

> **Disclaimer.** This project modifies a device I own. It is not affiliated with Amazon. Follow the jailbreak instructions at your own risk, and back up the device first.

---

## License

MIT, see [LICENSE](LICENSE).

**Author:** *Your Name* · [LinkedIn](https://www.linkedin.com/) · [Portfolio](https://github.com/)
