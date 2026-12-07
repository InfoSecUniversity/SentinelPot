# SentinelPot native Raspberry Pi 5 edition (prototype)

No Docker. Python 3 standard library + systemd. Intended for 64-bit Raspberry Pi OS. Low-interaction SSH banner, FTP username/password, HTTP fake login, RDP handshake decoys; SQLite/JSONL storage; heuristic AI prompt-injection indicators; local dashboard/API/CSV; GELF UDP and configurable syslog destinations. **Not** full interactive SSH/RDP, real AI agent emulation, or production-grade SIEM integration. No attacker code execution.

## Network plan (proposed, not configured automatically)
- Alta Labs honeypot VLAN **66**, gateway **192.168.66.1/24**.
- Reserve Pi **192.168.66.10** by DHCP reservation, gateway **192.168.66.1**. Confirm the subnet and VLAN ID do not conflict with existing networks.
- On Route10, Settings > Networks to create VLAN/network. Put the Pi's switch port in that VLAN (untagged/access). Configure explicit firewall isolation: deny VLAN 66 to all home LANs and router management; allow only a trusted management host to Pi administration; allow restricted egress for DNS/NTP/updates and approved SIEM destinations. **Test isolation before forwarding ports**.
- Settings > Firewall > Port-forward/NAT: forward TCP 2222, 2121, 8080, 33890 to 192.168.66.10 same ports. **Do not** forward TCP 9090 or actual SSH administration. Start with HTTP 8080 only, then expand after validation.
- Dynamic public IP is fine; verify ISP does not use CGNAT. DDNS is optional.
- Do not disable IPv6 protections. Validate IPv6 exposure separately.

## Install on Pi
1. Install/update 64-bit Raspberry Pi OS; enable SSH administration only from trusted management network. Install Python 3 and systemd (normally present).
2. Extract package and run `sudo ./install.sh`.
3. Check `sudo systemctl status sentinelpot` and `sudo journalctl -u sentinelpot -f`.
4. Local test: `curl http://127.0.0.1:8080/admin`. From a trusted device on permitted network test `curl http://192.168.66.10:8080/admin`.
5. Dashboard binds to 127.0.0.1:9090 **only**. On trusted PC tunnel: `ssh -L 9090:127.0.0.1:9090 pi@192.168.66.10`. Retrieve token via `sudo cat /etc/sentinelpot/sentinelpot.env`. API: `curl -H 'Authorization: Bearer TOKEN' http://127.0.0.1:9090/api/events`. The HTML dashboard also requires this header, so a browser needs a trusted local reverse proxy injecting it. Never expose 9090 publicly.
6. Stop: `sudo systemctl stop sentinelpot`. Restart after config: `sudo systemctl restart sentinelpot`.

## SIEM
Edit `/etc/sentinelpot/sentinelpot.env` (root only), then restart. `GELF_HOST` and `GELF_PORT` send UDP GELF to Graylog input. `ARCTIC_HOST`, `RAPID7_HOST`, `SENTINEL_HOST`, `SYSLOG_HOST` with corresponding `_PORT` and `_PROTO` (`tcp`/`udp`) forward RFC5424-like syslog to **approved collectors**. Arctic Wolf Sensor/vLC integration must be agreed with its team; Rapid7 InsightIDR needs a custom logs collector; Sentinel needs an AMA syslog collector/DCR. Raw syslog is not automatically parsed into detections. No TLS, retries, or durable delivery: use a private link/TLS relay and verify ingestion before relying on this.

## Limitations / hardening
- No geolocation, email/Teams-specific notifications, real-time websocket, ML, or full payload/command execution sessions. Scores are heuristics, not threat verdicts.
- Input is truncated at 4096 bytes. Event data may contain credentials; restrict access, set retention/rotation, and monitor disk usage. SD cards wear: SSD recommended for high event volume.
- Service listens on decoy ports, not 22/3389. Never forward actual management SSH. Router must enforce isolation and outbound restrictions; service hardening does not replace network controls.
- No active counter-exploitation or hack-back.
