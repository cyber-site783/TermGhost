# TermGhost

**TermGhost — Your Own Advanced Information Gathering Tool, beginner friendly.**

A real recon CLI that wears a hacker-terminal look: a short Matrix-style
green binary-rain intro, a big green ASCII `TERMGHOST` banner, and a
menu. When you start it, the terminal looks like the hacker-movie
screens from the reels: green 0/1 rain, the big banner. The difference
is that every line TermGhost prints after that is **real output from
real checks** — nothing is faked, no "Access granted" theatre, no
made-up results.

**v2 output fix:** every section prints its heading first and then its
full data directly underneath it, on the screen, as the scan runs.
There are no "running" / "done" status lines any more — a status word
is not data. If a check fails or times out, the honest reason is
printed under that heading instead of leaving the section empty.

## What it checks (9 sections, one target)

| # | Section | What it shows |
|---|---------|---------------|
| 1 | Basic Info | Site title, IP, web server, CMS guess, Cloudflare detected, robots.txt |
| 2 | HTTP Headers | All response headers + which of the 6 security headers are missing |
| 3 | Geo IP Lookup | Country, region, city estimate, ISP, ASN, timezone, Google Maps link |
| 4 | DNS Records | A, AAAA, MX, NS, TXT |
| 5 | SSL Certificate | Issuer, subject, expiry date, TLS version |
| 6 | Open Ports | Connect check on 17 common TCP ports (21, 22, 23, 25, 53, 80, 110, 143, 443, 445, 993, 995, 1723, 3306, 3389, 5432, 8080) **plus UDP probes** (53 DNS, 123 NTP, 161 SNMP) — every open port is listed with its protocol, e.g. `22/tcp` or `53/udp`; UDP silence is reported honestly as `open|filtered` |
| 7 | WHOIS | Registrar, creation date, expiry date, name servers, domain status, registrant organisation — plus the full raw WHOIS response |
| 8 | Subdomains | crt.sh certificate-transparency search — **the full list, no cut-off** (a target with 68 subdomains shows all 68, with the total count) |
| 9 | Robots & Sitemap | robots.txt **content** (not just its status) and sitemap.xml **URLs found**, plus any sitemaps declared inside robots.txt |

Every scan saves a text report and can also output JSON.

## What changed in v2

v1 printed only `running` / `done` lines on the screen and hid the
real data in the saved report file — so it looked like sections were
stuck. v2 fixes the output flow:

- No "running" / "done" lines anywhere. Each section heading is
  followed immediately by its data, on the screen.
- Basic Info, HTTP Headers and Geo IP now print their full data live
  (title, IP, web server, Cloudflare, all headers, country, city,
  ISP, ASN, Google Maps link).
- Open Ports shows every open port with its protocol (`22/tcp`,
  `53/udp`) and adds UDP probing.
- WHOIS prints the full response, not just three fields.
- Subdomains print the complete list from crt.sh — no truncation
  (verified with 3,423 subdomains on a large target). Big domains
  return megabytes of certificates, so the crt.sh fetch now has a
  90-second timeout and one retry.
- robots.txt prints its actual content; sitemap.xml prints the URLs
  it contains.
- When a check cannot complete, the section prints the honest reason
  instead of a bare status word — never an empty section.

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
| `--json` | Print and save the report as JSON (the saved file is pure JSON; on stdout the JSON block comes last, after the banner and section output) |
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
only the *look* (rain, banner) and puts a **real**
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
- crt.sh answers slowly through a proxy (a big domain's certificate
  list can be megabytes) — the lookup has a 90-second timeout and one
  retry; if it still fails, the section prints the reason instead of
  an empty list.

On a Kali machine with direct internet, these sections show their
real live values. Nothing is faked to hide a blocked check.

## Troubleshooting

- `python3: can't open file 'termghost.py'` — run it from inside the
  `termghost` folder (`cd termghost` first).
- A section shows a `[!]` reason instead of data — that is the tool
  telling you the truth about a blocked source (see "Sandbox limits"
  above). Check your internet connection and try again.
- The menu does not appear when you pipe input — the menu needs an
  interactive terminal. Use `python3 termghost.py example.com` for
  scripts and pipes.
- The intro rain does not show when output is piped — that is
  intentional; the rain only plays on a real terminal. Use
  `--no-intro` to skip it always.

## License

MIT — see `LICENSE`.
