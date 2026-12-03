# TermGhost

**TermGhost — Your Own Advanced Information Gathering Tool, beginner friendly.**

A real recon CLI that wears a hacker-terminal look: a short Matrix-style
green binary-rain intro, a big green ASCII `TERMGHOST` banner, live
timestamped progress lines, and a menu. When you start it, the terminal
looks like the hacker-movie screens from the reels: green 0/1 rain, the
big banner, live-log dashboards. The difference is that every line
TermGhost prints after that is **real output from real checks** —
nothing is faked, no "Access granted" theatre, no made-up results.

## What it checks (9 sections, one target)

| # | Section | What it shows |
|---|---------|---------------|
| 1 | Basic Info | Site title, IP, web server, CMS guess, Cloudflare detected, robots.txt |
| 2 | HTTP Headers | All response headers + which of the 6 security headers are missing |
| 3 | Geo IP Lookup | Country, region, city estimate, ISP, ASN, timezone, Google Maps link |
| 4 | DNS Records | A, AAAA, MX, NS, TXT |
| 5 | SSL Certificate | Issuer, subject, expiry date, TLS version |
| 6 | Open Ports | Connect check on 17 common ports (21, 22, 23, 25, 53, 80, 110, 143, 443, 445, 993, 995, 1723, 3306, 3389, 5432, 8080) |
| 7 | WHOIS | Registrar, creation date, expiry date |
| 8 | Subdomains | crt.sh certificate-transparency search |
| 9 | Robots & Sitemap | robots.txt and sitemap.xml presence (HTTP status) |

Every scan saves a text report and can also output JSON.

## Install

Nothing to install. Python 3.8+ only, standard library only.

```bash
git clone https://github.com/cyber-site783/termghost.git
cd termghost
```

## Usage

Interactive menu (the full terminal look):

```bash
python3 termghost.py
```

```
  [A] Start scanning
  [B] Back
  [Q] Quit
```

Direct scan (no menu):

```bash
python3 termghost.py example.com
python3 termghost.py example.com --json -o report.json
python3 termghost.py --demo
```

Quick demo (one command — runs the offline demo, then a live lookup):

```bash
bash demo.sh
```

## Options

| Option | What it does |
|---|---|
| `target` | Domain or IP to scan (example: `example.com`) |
| `-o, --output FILE` | Save the report to this file |
| `--json` | Print and save the report as JSON (the saved file is pure JSON; on stdout the JSON block comes last, after the banner and live-log lines) |
| `--no-intro` | Skip the binary-rain intro |
| `--no-color` | Disable ANSI colours |
| `--demo` | Offline demo with built-in sample data (no network) |
| `-v, --version` | Print the version and exit |

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Scan completed |
| 1 | Scan completed, but the report could not be saved |
| 2 | Usage error (no target, invalid target) |

## Visual demo vs real tool — read this

The look is inspired by a Kali terminal-customisation reel
("CIPHERGHOST"). That reel was **cosmetic only** — its own caption
says "A visual terminal demonstration — not a real cyberattack", and
it has no download, no menu and no real function. TermGhost borrows
only the *look* (rain, banner, live-log dashboards) and puts a **real**
recon engine behind it. If a check cannot reach its source, TermGhost
prints the reason — it never invents a value.

## Legal use

Use TermGhost **only** on:

- your own domains and systems,
- your own lab (for example your VirtualBox Kali / Windows lab),
- targets you have **written permission** to test, or that are in
  scope for a bug-bounty program you joined.

No exploitation, no brute force, no scanning without permission.
Unauthorised scanning can break the law where you live (in Pakistan,
see PECA 2016). The test target used during development is
`example.com` only.

## Sandbox limits (honest note)

This tool was built in a sandbox that reaches the internet through a
proxy. In that environment:

- DNS resolves through the proxy, and `nslookup` (used for MX/NS/TXT)
  may be missing or blocked — the DNS section then reports the reason.
- When a domain resolves to a reserved/proxy address (for example
  `198.18.x.x`), Geo, port and TLS checks are **skipped with a reason
  printed** instead of measuring the proxy — reporting the proxy's
  open ports as the target's would be a lie. A target you type as an
  IP literal (your own lab) is always scanned normally.
- Direct TLS connections may be intercepted or blocked — the SSL
  section then reports the failure instead of a certificate.
- Port 43 (WHOIS) may be blocked — the WHOIS section then reports it.
- Direct TCP port connects may be blocked — the port section then
  reports closed/unreachable.

On a Kali machine with direct internet, these sections show their
real live values. Nothing is faked to hide a blocked check.

## Troubleshooting

- `python3: can't open file 'termghost.py'` — run it from inside the
  `termghost` folder (`cd termghost` first).
- A section says "failed" with a reason — that is the tool telling
  you the truth about a blocked source (see "Sandbox limits" above).
  Check your internet connection and try again.
- The menu does not appear when you pipe input — the menu needs an
  interactive terminal. Use `python3 termghost.py example.com` for
  scripts and pipes.
- The intro rain does not show when output is piped — that is
  intentional; the rain only plays on a real terminal. Use
  `--no-intro` to skip it always.

## License

MIT — see `LICENSE`.
