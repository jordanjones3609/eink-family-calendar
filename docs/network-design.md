# Network design

The Kindle runs an unpatched, end-of-life OS with root SSH, so it is treated as an **untrusted IoT device** with the minimum access needed to function.

> The addressing below is an example. Replace it with your own, and don't publish your real subnets if you'd rather keep them private.

## Segments

| Segment | VLAN | Subnet (example) | Members |
|---------|------|------------------|---------|
| Trusted | 10 | 192.168.10.0/24 | Laptops, phones, NAS (`192.168.10.50`) |
| IoT | 30 | 192.168.30.0/24 | Kindle (`192.168.30.20`, DHCP reservation) |

The Kindle joins a dedicated **IoT SSID** mapped to VLAN 30. Its Wi-Fi radio is 2.4 GHz only, so make sure that band is enabled on the SSID.

![VLAN and SSID](../assets/screenshots/08-vlan-ssid-config.png)

![DHCP reservation](../assets/screenshots/09-dhcp-reservation.png)

## Traffic matrix

| From | To | Port | Action | Reason |
|------|----|------|--------|--------|
| Kindle (IoT) | NAS | TCP 8080 | **Allow** | Fetch `calendar.png` |
| Trusted | Kindle (IoT) | TCP 22 | **Allow** | Administration over SSH |
| Any | Any | established/related | **Allow** | Return traffic |
| IoT | Trusted and other private ranges | any | **Block** | Contain a compromised device |
| IoT | Internet | any | **Block** | Kindle needs no cloud access; stops Amazon phone-home and updates |

Order matters: place the allow rules above the blocks.

![Firewall rules](../assets/screenshots/10-firewall-rules.png)

## Verification

From a device on the IoT VLAN (or the Kindle itself over SSH where tools exist):

```bash
# Should succeed
curl -I http://192.168.10.50:8080/calendar.png

# Should fail or time out
curl -m 5 https://example.com
ping -c 2 192.168.10.1
```

From the trusted VLAN:

```bash
ssh root@192.168.30.20     # should work
```

![Isolation test](../assets/screenshots/16-isolation-test.png)

## Notes

- With no internet access the Kindle's clock may drift. The display script does not depend on accurate time.
- No DNS is needed because the script uses the NAS's IP address.

## Notes from my build

*Router/AP model, rule syntax, anything surprising.*
