# Kindle 4 Non-Touch: jailbreak and SSH

Device: Amazon Kindle 4 Non-Touch, model **D01100**. The jailbreak supports firmware **4.0.0 through 4.1.4**.

> Source of truth: the MobileRead wiki page *Kindle4NTHacking* and the linked forum threads (see main README). Re-read them before you start, as the community updates them. This document records what I actually did.

## 0. Prep

- Charge the device fully.
- Copy off anything you want to keep.
- Note the firmware version.

![Device Info](../assets/screenshots/01-kindle-device-info.png)
*Menu > Settings > Menu > Device Info. Blur the serial number.*

## 1. Apply the jailbreak

1. Download the Kindle 4 jailbreak from MobileRead thread `t=191158` and unzip it.
2. Over USB, copy `data.tar.gz`, `ENABLE_DIAGS` and the `diagnostic_logs` folder to the **root** of the Kindle drive.

   ![Files on root](../assets/screenshots/02-jailbreak-files-on-root.png)

3. Eject, then restart: Menu > Settings > Menu > Restart. The Kindle boots into diagnostics mode.
4. With the 5-way keypad choose `D) Exit, Reboot or Disable Diags`, then `R) Reboot System`, then `Q) To continue`.

   ![Diagnostics](../assets/screenshots/03-diagnostics-menu.png)

5. Wait about 20 seconds. After the automatic restart, a book titled **"You are Jailbroken"** should appear.

   ![Jailbroken](../assets/screenshots/04-you-are-jailbroken.png)

## 2. Install USBNetwork (SSH)

The jailbreak only installs a developer key. USBNetwork adds an SSH server.

1. Download `kindle-usbnetwork-0.xx.N-k4.zip` from MobileRead thread `t=88004`.
2. Follow its `README_FIRST.txt`. It installs via Menu > Settings > Menu > **Update Your Kindle**.
3. Edit `usbnet/etc/config` and set `USE_WIFI` to `true` so SSH is reachable over the LAN.

   ![USBNet config](../assets/screenshots/05-usbnetwork-config.png)

4. Toggle USBNetwork on (per the README, by typing `;un` in the search bar).
5. Connect with `ssh root@<kindle-ip>`.

   ![SSH](../assets/screenshots/06-ssh-session.png)

> Note: while USBNetwork is enabled the Kindle may not mount as a USB drive. Toggle it off to copy files by USB.

## 3. Hardening

```sh
mntroot rw
mv /etc/uks /etc/uks.disabled    # makes any update fail with error U007
mntroot ro
```

Undo this if you ever want to install another update package.

## 4. Recovery

The wiki recommends **Kubrick**, a Linux live disc, for debricking Kindle 4 devices.

## Notes from my build

*Add anything that differed from the guides: firmware version, quirks, time taken.*
