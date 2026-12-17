# Screenshot checklist

Every image in this repo is currently a gray placeholder. Replace each file with your real screenshot or photo **using the same file name** and the README will update automatically. Delete this checklist when you're done, or keep it as a TODO.

`sample-render.png` is a real render of the calendar renderer using **synthetic test calendars** (no personal data).

## Before you upload any image

- Blur or crop **secret iCal URLs** completely. Anyone with the URL can read the calendar.
- Redact Kindle **serial numbers**, **MAC addresses**, your **public IP**, and Wi-Fi **passwords**.
- Check photos for visible mail, addresses, or family names on the calendar. Use a test calendar for the hero photo if needed.
- Prefer PNG for screenshots and JPEG (under ~500 KB) for photos.

| # | File | What it shows | Tips | Done |
|---|------|---------------|------|------|
| 0 | `00-hero-final-photo.png` | HERO: photo of the finished Kindle calendar on a wall or desk | Best shot of the finished project. This is the first image visitors see. | [ ] |
| 1 | `01-kindle-device-info.png` | Kindle Device Info screen | Menu > Settings > Menu > Device Info. Show the firmware version. Blur the serial number. | [ ] |
| 2 | `02-jailbreak-files-on-root.png` | Jailbreak files copied to the Kindle drive root | File manager showing data.tar.gz, ENABLE_DIAGS and diagnostic_logs at the root. | [ ] |
| 3 | `03-diagnostics-menu.png` | Kindle in diagnostics mode | Photo of the diagnostics menu (D, R, Q options). | [ ] |
| 4 | `04-you-are-jailbroken.png` | 'You are Jailbroken' book in the library | Photo of the Kindle home screen showing the new book. | [ ] |
| 5 | `05-usbnetwork-config.png` | USBNetwork config with USE_WIFI enabled | Screenshot of usbnet/etc/config. Redact nothing sensitive here. | [ ] |
| 6 | `06-ssh-session.png` | SSH session into the Kindle | Terminal showing ssh login plus uname -a and ls. Redact serial numbers and MAC addresses. | [ ] |
| 7 | `07-network-diagram.png` | Network diagram (optional hand-made version) | draw.io / Excalidraw diagram: Trusted VLAN, IoT VLAN, NAS, Kindle, firewall. | [ ] |
| 8 | `08-vlan-ssid-config.png` | IoT VLAN and SSID configuration | Router/AP screen showing the IoT VLAN ID and SSID mapping. Blur the Wi-Fi password. | [ ] |
| 9 | `09-dhcp-reservation.png` | Kindle DHCP reservation | Router page showing the Kindle's static lease. Blur the full MAC address. | [ ] |
| 10 | `10-firewall-rules.png` | Firewall rules for the IoT VLAN | The rule list: allow Kindle to NAS:8080, block everything else. | [ ] |
| 11 | `11-google-ical-setting.png` | Google Calendar secret iCal address setting | Calendar settings page. BLUR OR CROP THE SECRET URL COMPLETELY. | [ ] |
| 12 | `12-docker-compose-up.png` | docker compose up -d --build output | Terminal showing a successful build and container start. | [ ] |
| 13 | `13-container-logs.png` | Container logs showing fetch results | docker logs kindle-calendar, showing '2 calendars, N events' lines. | [ ] |
| 14 | `14-nas-docker-ui.png` | Container running in the NAS Docker UI | NAS admin UI showing the kindle-calendar container as running. | [ ] |
| 15 | `15-browser-calendar-png.png` | calendar.png loaded in a browser | Browser at http://NAS-IP:8080/calendar.png with the real rendered image. | [ ] |
| 16 | `16-isolation-test.png` | Isolation test results | Terminal from the IoT VLAN: NAS:8080 reachable, internet and other LANs blocked. | [ ] |
| 17 | `17-kindle-closeup.png` | Close-up of the Kindle display | Clear photo of the screen showing today's events and the footer. | [ ] |
| 18 | `18-sync-failure-test.png` | Failure test: SYNC FAILED footer | Photo or screenshot after cutting the NAS internet to show cached data and the failure notice. | [ ] |
