# SentinelPot native Raspberry Pi 5 edition (prototype)

About SentinelPot

SentinelPot is an open-source honeypot project that started with a simple idea: I wanted to build something unique that I could call my own.

With the help of AI, I turned that idea into a working project. I'm not a professional programmer, just an everyday Information Security Administrator with a passion for cybersecurity, learning, and experimenting with new technologies.

I decided to share SentinelPot on GitHub because I believe great projects get even better when people collaborate.

Whether you're a developer, security researcher, cybersecurity enthusiast, or someone who just enjoys tinkering, your contributions are welcome!

SentinelPot is designed for Raspberry Pi and is currently being developed and tested on a Raspberry Pi 5 8GB of Ram. With the Raspberry Pi OS.

If you see something that could be improved, fixed, or expanded, please feel free to contribute. Pull requests, suggestions, and new ideas are always appreciated.

Let's build something great together!

## Install on Pi
1. Install/update 64-bit Raspberry Pi OS; enable SSH administration only from trusted management network. Install Python 3 and systemd (normally present).
2. Extract package and run `sudo ./install.sh`.
3. Check `sudo systemctl status sentinelpot` and `sudo journalctl -u sentinelpot -f`.
4. Local test: `curl http://127.0.0.1:8080/admin`. From a trusted device on permitted network test `curl http://x.x.x.x:8080/admin`.
5. Dashboard binds to 127.0.0.1:9090 **only**. On trusted PC tunnel: `ssh -L 9090:127.0.0.1:9090 pi@x.x.x.x`. Retrieve token via `sudo cat /etc/sentinelpot/sentinelpot.env`. API: `curl -H 'Authorization: Bearer TOKEN' http://127.0.0.1:9090/api/events`. The HTML dashboard also requires this header, so a browser needs a trusted local reverse proxy injecting it. Never expose 9090 publicly.
6. Stop: `sudo systemctl stop sentinelpot`. Restart after config: `sudo systemctl restart sentinelpot`.

## SIEM
Edit `/etc/sentinelpot/sentinelpot.env` (root only), then restart. `GELF_HOST` and `GELF_PORT` send UDP GELF to Graylog input. `ARCTIC_HOST`, `RAPID7_HOST`, `SENTINEL_HOST`, `SYSLOG_HOST` with corresponding `_PORT` and `_PROTO` (`tcp`/`udp`) forward RFC5424-like syslog to **approved collectors**. Arctic Wolf Sensor/vLC integration must be agreed with its team; Rapid7 InsightIDR needs a custom logs collector; Sentinel needs an AMA syslog collector/DCR. Raw syslog is not automatically parsed into detections. No TLS, retries, or durable delivery: use a private link/TLS relay and verify ingestion before relying on this.

## Limitations / hardening
- No geolocation, email/Teams-specific notifications, real-time websocket, ML, or full payload/command execution sessions. Scores are heuristics, not threat verdicts.
- Input is truncated at 4096 bytes. Event data may contain credentials; restrict access, set retention/rotation, and monitor disk usage. SD cards wear: SSD recommended for high event volume.
- Service listens on decoy ports, not 22/3389. Never forward actual management SSH. Router must enforce isolation and outbound restrictions; service hardening does not replace network controls.
- No active counter-exploitation or hack-back.
