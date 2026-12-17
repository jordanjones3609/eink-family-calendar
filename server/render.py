#!/usr/bin/env python3
"""Render merged iCal feeds to a 600x800 grayscale PNG for a Kindle 4 (non-touch)
and serve it over HTTP on the LAN."""

import logging
import os
import sys
import threading
import time
from dataclasses import dataclass, field
from datetime import date, datetime, time as dtime, timedelta
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from zoneinfo import ZoneInfo

import recurring_ical_events
import requests
from icalendar import Calendar
from PIL import Image, ImageDraw, ImageFont

# ---------- config ----------
TZ = ZoneInfo(os.environ.get("TZ", "America/New_York"))
W, H = 600, 800                      # Kindle 4 NT screen, portrait
DAYS = int(os.environ.get("DAYS_AHEAD", "7"))
REFRESH = int(os.environ.get("REFRESH_MINUTES", "15")) * 60
OUT_DIR = Path(os.environ.get("OUT_DIR", "/data"))
PORT = int(os.environ.get("PORT", "8080"))
OUT_FILE = OUT_DIR / "calendar.png"

FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

M = 20                # side margin
HEADER_BOTTOM = 100
FOOTER_H = 34
HEAD_H = 32           # day heading height
ROW_H = 30            # event row height

log = logging.getLogger("kindle-calendar")


# ---------- data ----------
@dataclass
class Source:
    name: str
    label: str
    url: str


@dataclass
class Event:
    title: str
    start: datetime
    end: datetime
    all_day: bool
    labels: list = field(default_factory=list)


def load_sources():
    sources = []
    for i in range(1, 10):
        url = os.environ.get(f"CAL{i}_URL", "").strip()
        if not url:
            continue
        name = os.environ.get(f"CAL{i}_NAME", f"Calendar {i}")
        label = os.environ.get(f"CAL{i}_LABEL", name[:1]).strip().upper()[:2] or "?"
        sources.append(Source(name, label, url))
    return sources


def to_local(value, is_date):
    if is_date:
        return datetime.combine(value, dtime.min, TZ)
    if value.tzinfo is None:
        return value.replace(tzinfo=TZ)
    return value.astimezone(TZ)


def fetch_events(src, start, end):
    r = requests.get(src.url, timeout=30, headers={"User-Agent": "kindle-calendar/1.0"})
    r.raise_for_status()
    cal = Calendar.from_ical(r.content)
    events = []
    for comp in recurring_ical_events.of(cal).between(start, end):
        if str(comp.get("STATUS", "")).upper() == "CANCELLED":
            continue
        raw_start, raw_end = comp.start, comp.end
        all_day = isinstance(raw_start, date) and not isinstance(raw_start, datetime)
        events.append(
            Event(
                title=str(comp.get("SUMMARY", "(no title)")).strip() or "(no title)",
                start=to_local(raw_start, all_day),
                end=to_local(raw_end, all_day),
                all_day=all_day,
                labels=[src.label],
            )
        )
    return events


def merge_duplicates(events):
    """An event both of you are invited to appears in both feeds: show one row, two badges."""
    merged = {}
    for e in events:
        key = (e.title.lower(), e.start, e.end, e.all_day)
        if key in merged:
            for lab in e.labels:
                if lab not in merged[key].labels:
                    merged[key].labels.append(lab)
        else:
            merged[key] = e
    return list(merged.values())


def events_on(day, events):
    d0 = datetime.combine(day, dtime.min, TZ)
    d1 = d0 + timedelta(days=1)
    out = []
    for e in events:
        if e.start < d1 and (e.end > d0 or (e.start == e.end and e.start >= d0)):
            out.append(e)
    out.sort(key=lambda e: (not e.all_day, e.start, e.title.lower()))
    return out


# ---------- drawing ----------
def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


F_WEEKDAY = font(FONT_BOLD, 44)
F_DATE = font(FONT_REG, 22)
F_DAYHEAD = font(FONT_BOLD, 20)
F_EVENT = font(FONT_REG, 20)
F_TIME = font(FONT_BOLD, 17)
F_BADGE = font(FONT_BOLD, 15)
F_SMALL = font(FONT_REG, 15)


def fit(draw, text, fnt, max_w):
    if draw.textlength(text, font=fnt) <= max_w:
        return text
    while text and draw.textlength(text + "…", font=fnt) > max_w:
        text = text[:-1]
    return text.rstrip() + "…"


def fmt_time(dt):
    h, m = dt.hour, dt.minute
    suffix = "a" if h < 12 else "p"
    h12 = h % 12 or 12
    return f"{h12}{suffix}" if m == 0 else f"{h12}:{m:02d}{suffix}"


def badge(draw, x, y, label, style):
    """Grayscale-friendly badges: style 0 = solid black, 1 = outlined, 2 = mid-gray."""
    bw, bh = 24, 22
    box = (x, y, x + bw, y + bh)
    if style == 0:
        draw.rectangle(box, fill=0)
        ink = 255
    elif style == 1:
        draw.rectangle(box, fill=255, outline=0, width=2)
        ink = 0
    else:
        draw.rectangle(box, fill=110)
        ink = 255
    tw = draw.textlength(label, font=F_BADGE)
    draw.text((x + (bw - tw) / 2, y + 2), label, font=F_BADGE, fill=ink)


def draw_event(draw, e, day, y, styles):
    d0 = datetime.combine(day, dtime.min, TZ)
    x = M
    for lab in e.labels[:2]:
        badge(draw, x, y + 2, lab, styles.get(lab, 0))
        x += 27
    time_x = M + 58
    if e.all_day:
        t = "All day"
    elif e.start < d0:
        t = "cont."
    else:
        t = fmt_time(e.start)
    draw.text((time_x, y + 5), t, font=F_TIME, fill=0)
    title_x = time_x + 80
    draw.text((title_x, y + 3), fit(draw, e.title, F_EVENT, W - M - title_x), font=F_EVENT, fill=0)


def day_label(day, today):
    if day == today:
        return f"TODAY  {day.strftime('%a %b %d').replace(' 0', ' ')}"
    if day == today + timedelta(days=1):
        return f"Tomorrow  {day.strftime('%a %b %d').replace(' 0', ' ')}"
    return day.strftime("%A %b %d").replace(" 0", " ")


def render(events, sources, now, healthy):
    img = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(img)
    today = now.date()
    styles = {s.label: i % 3 for i, s in enumerate(sources)}

    # header
    d.text((M, 8), now.strftime("%A"), font=F_WEEKDAY, fill=0)
    d.text((M, 60), now.strftime("%B %d, %Y").replace(" 0", " "), font=F_DATE, fill=0)
    d.rectangle((M, HEADER_BOTTOM - 4, W - M, HEADER_BOTTOM - 1), fill=0)

    # body
    y = HEADER_BOTTOM + 8
    limit = H - FOOTER_H
    truncated = False
    for offset in range(DAYS):
        day = today + timedelta(days=offset)
        rows = events_on(day, events)
        n_rows = max(len(rows), 1)
        room = (limit - y - HEAD_H) // ROW_H
        if room < 1:
            truncated = True
            break

        # day heading (inverted bar for today)
        if offset == 0:
            d.rectangle((M, y, W - M, y + HEAD_H - 6), fill=0)
            d.text((M + 8, y + 1), day_label(day, today), font=F_DAYHEAD, fill=255)
        else:
            d.text((M + 2, y + 1), day_label(day, today), font=F_DAYHEAD, fill=0)
            d.line((M, y + HEAD_H - 5, W - M, y + HEAD_H - 5), fill=120, width=1)
        y += HEAD_H

        if not rows:
            d.text((M + 8, y + 3), "Nothing scheduled", font=F_SMALL, fill=130)
            y += ROW_H - 6
            continue

        shown = rows if n_rows <= room else rows[: max(room - 1, 0)]
        for e in shown:
            draw_event(d, e, day, y, styles)
            y += ROW_H
        if len(shown) < len(rows):
            d.text((M + 8, y + 3), f"+ {len(rows) - len(shown)} more", font=F_SMALL, fill=90)
            y += ROW_H
            truncated = True
            break
        y += 6

    if truncated:
        d.text((W - M - 130, limit - 22), "more not shown", font=F_SMALL, fill=110)

    # footer: legend + freshness
    fy = H - FOOTER_H + 6
    d.line((M, fy - 4, W - M, fy - 4), fill=0, width=1)
    x = M
    for s in sources:
        badge(d, x, fy, s.label, styles[s.label])
        x += 30
        d.text((x, fy + 2), s.name, font=F_SMALL, fill=0)
        x += int(d.textlength(s.name, font=F_SMALL)) + 14
    stamp = ("Updated " if healthy else "! SYNC FAILED, last try ") + fmt_time(now)
    d.text((W - M - d.textlength(stamp, font=F_SMALL), fy + 2), stamp, font=F_SMALL, fill=0)

    return img


def save_atomic(img):
    tmp = OUT_FILE.with_suffix(".tmp")
    img.save(tmp, format="PNG")   # 8-bit grayscale, non-interlaced: what eips -g wants
    os.replace(tmp, OUT_FILE)     # Kindle never downloads a half-written file


# ---------- server ----------
class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, fmt, *args):
        log.debug("http: " + fmt, *args)


def serve():
    handler = partial(Handler, directory=str(OUT_DIR))
    ThreadingHTTPServer(("0.0.0.0", PORT), handler).serve_forever()


# ---------- main loop ----------
def main():
    logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"),
                        format="%(asctime)s %(levelname)s %(message)s")
    sources = load_sources()
    if not sources:
        sys.exit("No calendars configured. Set CAL1_URL (and CAL2_URL...) in .env")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    threading.Thread(target=serve, daemon=True).start()
    log.info("Serving %s on :%d, %d calendar(s), refresh every %ds",
             OUT_FILE.name, PORT, len(sources), REFRESH)

    cache = {}
    while True:
        now = datetime.now(TZ)
        start = datetime.combine(now.date(), dtime.min, TZ)
        end = start + timedelta(days=DAYS)
        healthy = True
        for s in sources:
            try:
                cache[s.label] = fetch_events(s, start, end)
                log.info("%s: %d events", s.name, len(cache[s.label]))
            except Exception:
                healthy = False
                log.exception("Failed to fetch %s (showing cached data)", s.name)
        try:
            all_events = merge_duplicates([e for evs in cache.values() for e in evs])
            save_atomic(render(all_events, sources, now, healthy))
        except Exception:
            log.exception("Render failed")
        time.sleep(REFRESH)


if __name__ == "__main__":
    main()
