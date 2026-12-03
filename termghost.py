#!/usr/bin/env python3
"""
TermGhost - Advanced Information Gathering Tool
================================================
A real recon CLI with a hacker-terminal look: Matrix-style binary rain
intro, a big ASCII banner, live progress lines, and a menu.

What it does (all real, public checks - no exploitation):
  1. Basic Info      - site title, IP, web server, CMS guess, Cloudflare,
                       robots.txt presence
  2. HTTP Headers    - all headers + security-headers check
  3. Geo IP Lookup   - country, region, city estimate, ISP, ASN, timezone
  4. DNS Records     - A, AAAA, MX, NS, TXT
  5. SSL Certificate - issuer, subject, expiry
  6. Open Ports      - common ports, connect check
  7. WHOIS           - registrar, creation and expiry dates
  8. Subdomains      - crt.sh certificate search
  9. Robots & Sitemap - robots.txt and sitemap.xml presence

Legal use only: run it on your own domains, your own lab, or targets
you have written permission / bug-bounty scope for. Never scan a
target without permission. No brute force, no exploitation.

The interface is inspired by the look of a Kali terminal customization
reel (green binary rain, big banner, live log dashboards). That reel
was cosmetic only; TermGhost is a real recon tool that wears the
same look. Every value it prints comes from a real check - nothing
is faked.

Python standard library only. No pip installs needed.
Author: Muhammad Zohaib (2026). License: MIT.
"""

import argparse
import datetime
import ipaddress
import json
import os
import random
import re
import socket
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

VERSION = "1.0.0"
AUTHOR = "Muhammad Zohaib"
USER_AGENT = "TermGhost/1.0 (defensive recon; +https://github.com/cyber-site783/termghost)"

# ---------------------------------------------------------------------------
# Colours (green hacker-terminal theme)
# ---------------------------------------------------------------------------
GREEN = "\033[92m"
BRIGHT_GREEN = "\033[1;92m"
DIM_GREEN = "\033[32m"
RED = "\033[91m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
BOLD = "\033[1m"
RESET = "\033[0m"

USE_COLOR = True


def color(text, code):
    """Wrap text in an ANSI colour code (or return it plain)."""
    if not USE_COLOR:
        return text
    return code + text + RESET


def log_line(message):
    """One timestamped live-log line, like the dashboards in the reel."""
    stamp = datetime.datetime.now().strftime("%H:%M:%S")
    print(color("[%s] " % stamp, DIM_GREEN) + message)


def ok(text):
    return color(text, GREEN)


def warn(text):
    return color(text, YELLOW)


def bad(text):
    return color(text, RED)


def info(text):
    return color(text, CYAN)


# ---------------------------------------------------------------------------
# Banner and binary-rain intro
# ---------------------------------------------------------------------------
BANNER = r"""
████████╗███████╗██████╗ ███╗   ███╗ ██████╗ ██╗  ██╗ ██████╗ ███████╗████████╗
╚══██╔══╝██╔════╝██╔══██╗████╗ ████║██╔════╝ ██║  ██║██╔═══██╗██╔════╝╚══██╔══╝
   ██║   █████╗  ██████╔╝██╔████╔██║██║  ███╗███████║██║   ██║███████╗   ██║
   ██║   ██╔══╝  ██╔══██╗██║╚██╔╝██║██║   ██║██╔══██║██║   ██║╚════██║   ██║
   ██║   ███████╗██║  ██║██║ ╚═╝ ██║╚██████╔╝██║  ██║╚██████╔╝███████║   ██║
   ╚═╝   ╚══════╝╚═╝  ╚═╝╚═╝     ╚═╝ ╚═════╝ ╚═╝  ╚═╝ ╚═════╝ ╚══════╝   ╚═╝
"""

BANNER_SUBTITLE = "Advanced Information Gathering Tool  |  v%s" % VERSION


def print_banner():
    print(color(BANNER, BRIGHT_GREEN))
    print(color("        " + BANNER_SUBTITLE, GREEN))
    print(color("        " + "-" * 58, DIM_GREEN))
    print(color("        Recon only. Permission first. No exploitation.",
                DIM_GREEN))
    print()


def binary_rain(seconds=2.5):
    """Short Matrix-style green 0/1 rain. Skipped when output is piped.

    Any keypress stops it early (POSIX terminals only).
    """
    if not sys.stdout.isatty():
        return
    width = 70
    end = time.time() + seconds
    try:
        import select
        has_select = True
    except ImportError:
        has_select = False
    while time.time() < end:
        line = "".join(random.choice("01") for _ in range(width))
        # Fade the rain: mostly dim green, a few bright chars.
        bright = "".join(
            color(ch, BRIGHT_GREEN) if random.random() < 0.06 else
            color(ch, DIM_GREEN)
            for ch in line
        )
        sys.stdout.write("\r" + bright)
        sys.stdout.flush()
        if has_select:
            ready, _, _ = select.select([sys.stdin], [], [], 0.12)
            if ready:
                sys.stdin.readline()
                break
        else:
            time.sleep(0.12)
    sys.stdout.write("\r" + " " * width + "\r")
    sys.stdout.flush()


# ---------------------------------------------------------------------------
# Demo data (offline mode - clearly labelled, never mixed with live data)
# ---------------------------------------------------------------------------
DEMO_TARGET = "example.com"

DEMO_DATA = {
    "target": "example.com",
    "demo": True,
    "basic": {
        "title": "Example Domain",
        "ip": "93.184.216.34",
        "server": "ECS (bsa) / 0.0.0",
        "cms": "Not detected",
        "cloudflare": False,
        "robots_txt": True,
    },
    "headers": {
        "all": {
            "Content-Type": "text/html; charset=UTF-8",
            "Server": "ECS (bsa) / 0.0.0",
            "Content-Length": "1256",
            "Connection": "keep-alive",
        },
        "security": {
            "Strict-Transport-Security": "MISSING",
            "Content-Security-Policy": "MISSING",
            "X-Content-Type-Options": "MISSING",
            "X-Frame-Options": "MISSING",
            "Referrer-Policy": "MISSING",
            "Permissions-Policy": "MISSING",
        },
        "missing_count": 6,
    },
    "geo": {
        "country": "United States",
        "country_code": "US",
        "region": "California",
        "city": "Los Angeles",
        "zip": "90009",
        "latitude": 34.0544,
        "longitude": -118.244,
        "timezone": "America/Los_Angeles",
        "isp": "Edgecast Inc.",
        "org": "Edgecast Inc.",
        "as": "AS15133 Edgecast Inc.",
    },
    "dns": {
        "A": ["93.184.216.34"],
        "AAAA": ["2606:2800:220:1:248:1893:25c8:1946"],
        "MX": ["0 ."],
        "NS": ["a.iana-servers.net.", "b.iana-servers.net."],
        "TXT": ["v=spf1 -all"],
    },
    "ssl": {
        "issuer": "DigiCert Inc",
        "subject": "example.com",
        "not_after": "2027-01-01 00:00:00",
        "tls_version": "TLSv1.3",
    },
    "ports": [
        {"port": 80, "service": "http", "state": "open"},
        {"port": 443, "service": "https", "state": "open"},
    ],
    "whois": {
        "registrar": "Reserved - Internet Assigned Numbers Authority",
        "creation": "1995-08-14",
        "expiry": "2026-08-13",
    },
    "subdomains": [
        "example.com",
        "www.example.com",
    ],
    "robots_sitemap": {
        "robots_txt": 200,
        "sitemap_xml": 404,
    },
}

# ---------------------------------------------------------------------------
# Constants for the checks
# ---------------------------------------------------------------------------
SECURITY_HEADERS = [
    "Strict-Transport-Security",
    "Content-Security-Policy",
    "X-Content-Type-Options",
    "X-Frame-Options",
    "Referrer-Policy",
    "Permissions-Policy",
]

COMMON_PORTS = [
    (21, "ftp"), (22, "ssh"), (23, "telnet"), (25, "smtp"),
    (53, "dns"), (80, "http"), (110, "pop3"), (143, "imap"),
    (443, "https"), (445, "smb"), (993, "imaps"), (995, "pop3s"),
    (1723, "pptp"), (3306, "mysql"), (3389, "rdp"),
    (5432, "postgresql"), (8080, "http-proxy"),
]

HTTP_TIMEOUT = 10
SOCKET_TIMEOUT = 5


def now_stamp():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# ---------------------------------------------------------------------------
# Low-level helpers (each returns real data or a clear failure reason)
# ---------------------------------------------------------------------------

def fetch_url(url, timeout=HTTP_TIMEOUT):
    """GET a URL. Returns (status, headers_dict, body_text, error).

    Follows the proxy settings of the environment, like a normal client.
    """
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", errors="ignore")
            headers = {k: v for k, v in resp.headers.items()}
            return resp.status, headers, body, None
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read().decode("utf-8", errors="ignore")
        except Exception:
            body = ""
        return exc.code, {k: v for k, v in exc.headers.items()}, body, None
    except Exception as exc:
        return None, {}, "", "request failed: %s" % exc


def normalise_target(raw):
    """Turn user input into a clean hostname. Returns (host, error)."""
    raw = (raw or "").strip()
    if not raw:
        return None, "empty target"
    if "://" in raw:
        try:
            raw = urllib.parse.urlparse(raw).netloc or raw
        except Exception:
            pass
    raw = raw.split("/")[0].split(":")[0].strip().lower()
    if not raw or len(raw) > 253:
        return None, "invalid target: %r" % raw
    if not re.match(r"^[a-z0-9._-]+$", raw):
        return None, "invalid target: %r" % raw
    if ".." in raw or raw.startswith((".", "-")) or raw.endswith((".", "-")):
        return None, "invalid target: %r" % raw
    return raw, None


def resolve_ip(host):
    """Resolve a hostname to its IPv4 address (and IPv6 if present)."""
    try:
        infos = socket.getaddrinfo(host, 80, proto=socket.IPPROTO_TCP)
    except socket.gaierror as exc:
        return None, None, "DNS resolution failed: %s" % exc
    except Exception as exc:
        return None, None, "DNS resolution failed: %s" % exc
    ipv4, ipv6 = None, None
    for info in infos:
        addr = info[4][0]
        try:
            parsed = ipaddress.ip_address(addr)
        except ValueError:
            continue
        if isinstance(parsed, ipaddress.IPv4Address) and ipv4 is None:
            ipv4 = addr
        elif isinstance(parsed, ipaddress.IPv6Address) and ipv6 is None:
            ipv6 = addr
    if ipv4 is None and ipv6 is None:
        return None, None, "DNS resolution returned no address"
    return ipv4, ipv6, None


def _is_ip_literal(host):
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def _is_proxy_ip(ip):
    """True when a domain resolved to a reserved/proxy address.

    Sandboxes that route through an egress proxy resolve public
    domains to CGNAT/benchmarking addresses (for example
    198.18.x.x). Any check that talks directly to that address
    (Geo, ports, TLS) would measure the proxy, not the target, so
    those checks are skipped with an honest reason. A target the
    user typed as an IP literal (their own lab) is never treated
    as a proxy address.
    """
    if not ip:
        return False
    try:
        return ipaddress.ip_address(ip).is_private
    except ValueError:
        return False


def geo_lookup(ip):
    """Public Geo IP data from the free ip-api.com JSON API (no key)."""
    url = "http://ip-api.com/json/%s?fields=status,message,country,countryCode,regionName,city,zip,lat,lon,timezone,isp,org,as,query" % ip
    status, _, body, err = fetch_url(url, timeout=HTTP_TIMEOUT)
    if err:
        return None, "Geo lookup failed: %s" % err
    try:
        data = json.loads(body)
    except Exception:
        return None, "Geo lookup returned unreadable data"
    if data.get("status") != "success":
        return None, "Geo lookup failed: %s" % data.get("message", "unknown")
    return {
        "country": data.get("country", ""),
        "country_code": data.get("countryCode", ""),
        "region": data.get("regionName", ""),
        "city": data.get("city", ""),
        "zip": data.get("zip", ""),
        "latitude": data.get("lat"),
        "longitude": data.get("lon"),
        "timezone": data.get("timezone", ""),
        "isp": data.get("isp", ""),
        "org": data.get("org", ""),
        "as": data.get("as", ""),
    }, None


def nslookup_query(host, rtype):
    """One DNS record type via the system nslookup tool (Kali has it).

    Returns (records_list, error). stdlib has no MX/NS/TXT queries, so
    nslookup is used; if it is missing, the check reports that honestly.
    """
    try:
        proc = subprocess.run(
            ["nslookup", "-type=%s" % rtype, host],
            capture_output=True, text=True, timeout=8,
        )
    except FileNotFoundError:
        return [], "nslookup not found on this system"
    except subprocess.TimeoutExpired:
        return [], "nslookup timed out"
    except Exception as exc:
        return [], "nslookup failed: %s" % exc
    out = proc.stdout + proc.stderr
    if "REFUSED" in out or "can't find" in out or "NXDOMAIN" in out:
        return [], ("DNS server refused the %s query "
                    "(this resolver only answers A records)" % rtype)
    records = []
    if rtype == "MX":
        for match in re.finditer(
                r"mail exchanger\s*=\s*\d+\s+(\S+)", out, re.IGNORECASE):
            records.append(match.group(1))
    elif rtype == "NS":
        for match in re.finditer(
                r"nameserver\s*=\s*(\S+)", out, re.IGNORECASE):
            records.append(match.group(1))
    elif rtype == "TXT":
        for match in re.finditer(r'text\s*=\s*"([^"]*)"', out, re.IGNORECASE):
            records.append(match.group(1))
        if not records:
            for match in re.finditer(r"text\s*=\s*(\S+)", out, re.IGNORECASE):
                records.append(match.group(1))
    records = sorted(set(records))
    return records, None


def ssl_cert_info(host):
    """Fetch the live TLS certificate of host:443. Returns (dict, error)."""
    context = ssl.create_default_context()
    try:
        with socket.create_connection((host, 443), timeout=SOCKET_TIMEOUT) as sock:
            with context.wrap_socket(sock, server_hostname=host) as ssock:
                cert = ssock.getpeercert()
                version = ssock.version()
    except Exception as exc:
        return None, "TLS connection failed: %s" % exc

    def name_part(entries, key):
        for item in entries:
            for k, v in item:
                if k == key:
                    return v
        return ""

    issuer = dict((k, v) for item in cert.get("issuer", []) for k, v in item)
    subject = dict((k, v) for item in cert.get("subject", []) for k, v in item)
    return {
        "issuer": issuer.get("organizationName", "") or
                  issuer.get("commonName", ""),
        "subject": subject.get("commonName", ""),
        "not_after": cert.get("notAfter", ""),
        "tls_version": version or "",
    }, None


def _probe_port(args):
    host, port, service = args
    try:
        with socket.create_connection((host, port), timeout=1.0):
            return {"port": port, "service": service, "state": "open"}
    except Exception:
        return {"port": port, "service": service, "state": "closed"}


def port_scan(host):
    """Connect-check the common ports, in parallel (fast, no raw sockets)."""
    jobs = [(host, port, service) for port, service in COMMON_PORTS]
    try:
        with ThreadPoolExecutor(max_workers=10) as pool:
            results = list(pool.map(_probe_port, jobs))
    except Exception as exc:
        return [], "port scan failed: %s" % exc
    results.sort(key=lambda r: r["port"])
    return results, None


def whois_lookup(host):
    """WHOIS via TCP port 43 (verisign for .com/.net, IANA otherwise)."""
    server = "whois.verisign-grs.com" if host.endswith((".com", ".net")) \
        else "whois.iana.org"
    try:
        with socket.create_connection((server, 43), timeout=SOCKET_TIMEOUT) as sock:
            sock.sendall((host + "\r\n").encode("utf-8"))
            sock.settimeout(SOCKET_TIMEOUT)
            chunks = []
            while True:
                try:
                    data = sock.recv(4096)
                except socket.timeout:
                    break
                if not data:
                    break
                chunks.append(data)
    except Exception as exc:
        return None, "WHOIS failed (port 43 unreachable?): %s" % exc
    text = b"".join(chunks).decode("utf-8", errors="ignore")

    def field(*names):
        for name in names:
            match = re.search(r"(?im)^\s*%s:\s*(.+?)\s*$" % re.escape(name),
                              text)
            if match:
                return match.group(1).strip()
        return ""

    registrar = field("Registrar", "registrar")
    creation = field("Creation Date", "Created On", "created")
    expiry = field("Registry Expiry Date", "Expiry Date",
                   "Expiration Date", "paid-till")
    if not registrar and not creation and not expiry:
        return None, "WHOIS returned no usable fields"
    return {
        "registrar": registrar,
        "creation": creation,
        "expiry": expiry,
    }, None


def crtsh_subdomains(host):
    """Subdomains from crt.sh certificate transparency search."""
    url = "https://crt.sh/?q=%%25.%s&output=json" % urllib.parse.quote(host)
    status, _, body, err = fetch_url(url, timeout=30)
    if err:
        return None, "crt.sh lookup failed: %s" % err
    try:
        entries = json.loads(body)
    except Exception:
        return None, "crt.sh returned unreadable data"
    names = set()
    for entry in entries:
        raw = entry.get("name_value", "")
        for name in raw.split("\n"):
            name = name.strip().lower()
            # Skip wildcards, email addresses and cert junk lines, and
            # keep only real hostnames under the target domain.
            if not name or "*" in name or "@" in name or " " in name:
                continue
            if not re.match(r"^[a-z0-9._-]+$", name):
                continue
            if name == host or name.endswith("." + host):
                names.add(name)
    return sorted(names), None

# ---------------------------------------------------------------------------
# The nine checks (each prints a live progress line while it runs)
# ---------------------------------------------------------------------------

def check_basic_info(host, ip):
    log_line("Basic Info ............ running")
    url = "http://%s/" % host
    status, headers, body, err = fetch_url(url)
    title = ""
    if body:
        match = re.search(r"<title[^>]*>(.*?)</title>", body,
                          re.IGNORECASE | re.DOTALL)
        if match:
            title = re.sub(r"\s+", " ", match.group(1)).strip()
    server = headers.get("Server", "") if headers else ""
    cloudflare = False
    if headers:
        lowered = {k.lower(): v for k, v in headers.items()}
        if "cf-ray" in lowered or "cloudflare" in server.lower():
            cloudflare = True
    cms = "Not detected"
    if body:
        low = body.lower()
        if "wp-content" in low or "wordpress" in low:
            cms = "WordPress (likely)"
        elif "joomla" in low:
            cms = "Joomla (likely)"
        elif "drupal" in low:
            cms = "Drupal (likely)"
        elif "shopify" in low:
            cms = "Shopify (likely)"
        else:
            gen = re.search(
                r'<meta[^>]+name=["\']generator["\'][^>]+content=["\']([^"\']+)',
                body, re.IGNORECASE)
            if gen:
                cms = gen.group(1).strip()
    robots_status, _, _, robots_err = fetch_url(
        "http://%s/robots.txt" % host)
    robots = robots_status == 200
    result = {
        "title": title or ("(no title found)" if not err else "(unreachable)"),
        "ip": ip or "(unresolved)",
        "server": server or "(not disclosed)",
        "cms": cms,
        "cloudflare": cloudflare,
        "robots_txt": robots,
    }
    if err:
        result["error"] = err
    log_line("Basic Info ............ " + ok("done"))
    return result


def check_http_headers(host):
    log_line("HTTP Headers .......... running")
    status, headers, _, err = fetch_url("http://%s/" % host)
    if err:
        log_line("HTTP Headers .......... " + bad("failed"))
        return {"all": {}, "security": {}, "missing_count": 6,
                "error": err}
    security = {}
    for name in SECURITY_HEADERS:
        found = None
        for key, value in headers.items():
            if key.lower() == name.lower():
                found = value
                break
        security[name] = found if found else "MISSING"
    missing = sum(1 for v in security.values() if v == "MISSING")
    log_line("HTTP Headers .......... " + ok("done") +
             " (%d/6 security headers missing)" % missing)
    return {"all": headers, "security": security, "missing_count": missing}


def check_geo(ip, proxy_ip=False):
    log_line("Geo IP Lookup ......... running")
    if proxy_ip:
        log_line("Geo IP Lookup ......... " + warn("skipped (proxy IP)"))
        return None, ("resolved IP is a proxy/reserved address - "
                      "no public Geo data exists here")
    if not ip:
        log_line("Geo IP Lookup ......... " + bad("skipped (no IP)"))
        return None, "no IP address resolved"
    data, err = geo_lookup(ip)
    if err:
        log_line("Geo IP Lookup ......... " + bad("failed"))
        return None, err
    log_line("Geo IP Lookup ......... " + ok("done"))
    return data, None


def check_dns(host, ipv4, ipv6):
    log_line("DNS Records ........... running")
    a_records = [ipv4] if ipv4 else []
    aaaa_records = [ipv6] if ipv6 else []
    mx, mx_err = nslookup_query(host, "MX")
    ns, ns_err = nslookup_query(host, "NS")
    txt, txt_err = nslookup_query(host, "TXT")
    result = {
        "A": a_records,
        "AAAA": aaaa_records,
        "MX": mx,
        "NS": ns,
        "TXT": txt,
    }
    notes = []
    if mx_err:
        notes.append("MX: %s" % mx_err)
    if ns_err:
        notes.append("NS: %s" % ns_err)
    if txt_err:
        notes.append("TXT: %s" % txt_err)
    if notes:
        result["notes"] = "; ".join(notes)
    log_line("DNS Records ........... " + ok("done"))
    return result


def check_ssl(host, proxy_ip=False):
    log_line("SSL Certificate ....... running")
    if proxy_ip:
        log_line("SSL Certificate ....... " + warn("skipped (proxy IP)"))
        return None, ("skipped: resolved IP is a proxy/reserved address "
                      "- direct TLS is intercepted here")
    data, err = ssl_cert_info(host)
    if err:
        log_line("SSL Certificate ....... " + bad("failed"))
        return None, err
    log_line("SSL Certificate ....... " + ok("done"))
    return data, None


def check_ports(host, ip, proxy_ip=False):
    log_line("Open Ports ............ running")
    if proxy_ip:
        log_line("Open Ports ............ " + warn("skipped (proxy IP)"))
        return [], ("skipped: resolved IP is a proxy/reserved address - "
                    "port results would be the proxy's, not the target's")
    target = ip or host
    results, err = port_scan(target)
    if err:
        log_line("Open Ports ............ " + bad("failed"))
        return [], err
    open_count = sum(1 for r in results if r["state"] == "open")
    log_line("Open Ports ............ " + ok("done") +
             " (%d open)" % open_count)
    return results, None


def check_whois(host):
    log_line("WHOIS ................. running")
    data, err = whois_lookup(host)
    if err:
        log_line("WHOIS ................. " + bad("failed"))
        return None, err
    log_line("WHOIS ................. " + ok("done"))
    return data, None


def check_subdomains(host):
    log_line("Subdomains (crt.sh) ... running")
    names, err = crtsh_subdomains(host)
    if err:
        log_line("Subdomains (crt.sh) ... " + bad("failed"))
        return [], err
    log_line("Subdomains (crt.sh) ... " + ok("done") +
             " (%d found)" % len(names))
    return names, None


def check_robots_sitemap(host):
    log_line("Robots & Sitemap ...... running")
    robots_status, _, _, _ = fetch_url("http://%s/robots.txt" % host)
    sitemap_status, _, _, _ = fetch_url("http://%s/sitemap.xml" % host)
    log_line("Robots & Sitemap ...... " + ok("done"))
    return {
        "robots_txt": robots_status,
        "sitemap_xml": sitemap_status,
    }


# ---------------------------------------------------------------------------
# Scan orchestration
# ---------------------------------------------------------------------------

def run_scan(host, demo=False):
    """Run all nine checks against host. Returns the full result dict."""
    print()
    print(color("  [*] Target: %s" % host, BOLD))
    print(color("  [*] Started: %s" % now_stamp(), DIM_GREEN))
    print()

    if demo:
        print(color("  [!] DEMO MODE - sample data, no live requests.",
                    YELLOW))
        print()
        result = dict(DEMO_DATA)
        result["target"] = host
        result["scanned_at"] = now_stamp()
        return result

    result = {
        "target": host,
        "demo": False,
        "scanned_at": now_stamp(),
        "errors": {},
    }

    ipv4, ipv6, resolve_err = resolve_ip(host)
    if resolve_err:
        result["errors"]["dns_resolve"] = resolve_err
        log_line("DNS resolve ........... " + bad("failed: %s" % resolve_err))
    else:
        log_line("DNS resolve ........... " + ok("done") +
                 " -> %s" % (ipv4 or ipv6))

    # A domain that resolves to a reserved address is behind an egress
    # proxy here; direct Geo/port/TLS checks would measure the proxy.
    proxy_ip = (not _is_ip_literal(host)) and _is_proxy_ip(ipv4 or ipv6)
    if proxy_ip:
        log_line("Note: %s resolved to %s (reserved/proxy address) - "
                 "Geo, ports and TLS are skipped here; on direct "
                 "internet they work." % (host, ipv4 or ipv6))
        result["errors"]["proxy_dns"] = (
            "%s resolved to %s, a reserved/proxy address - direct "
            "Geo, port and TLS checks would measure the proxy, not "
            "the target" % (host, ipv4 or ipv6))

    result["basic"] = check_basic_info(host, ipv4 or ipv6)
    result["headers"] = check_http_headers(host)

    geo, geo_err = check_geo(ipv4 or ipv6, proxy_ip)
    result["geo"] = geo
    if geo_err:
        result["errors"]["geo"] = geo_err

    result["dns"] = check_dns(host, ipv4, ipv6)

    ssl_data, ssl_err = check_ssl(host, proxy_ip)
    result["ssl"] = ssl_data
    if ssl_err:
        result["errors"]["ssl"] = ssl_err

    ports, ports_err = check_ports(host, ipv4 or ipv6, proxy_ip)
    result["ports"] = ports
    if ports_err:
        result["errors"]["ports"] = ports_err

    whois_data, whois_err = check_whois(host)
    result["whois"] = whois_data
    if whois_err:
        result["errors"]["whois"] = whois_err

    subs, subs_err = check_subdomains(host)
    result["subdomains"] = subs
    if subs_err:
        result["errors"]["subdomains"] = subs_err

    result["robots_sitemap"] = check_robots_sitemap(host)
    print()
    return result

# ---------------------------------------------------------------------------
# Report rendering (text file and JSON)
# ---------------------------------------------------------------------------

def _section(title):
    bar = "=" * 64
    return "\n%s\n%s\n%s\n" % (bar, title, bar)


def _kv(key, value, indent="  "):
    if value is None or value == "":
        value = "-"
    return "%s%-22s: %s\n" % (indent, key, value)


def render_text_report(result):
    """Plain-text report, saved next to the scan (or --output)."""
    out = []
    out.append("TermGhost v%s - Advanced Information Gathering Report"
               % VERSION)
    out.append("Target      : %s" % result.get("target", "-"))
    out.append("Scanned at  : %s" % result.get("scanned_at", "-"))
    if result.get("demo"):
        out.append("Mode        : DEMO (sample data - not live results)")
    out.append("")

    basic = result.get("basic") or {}
    out.append(_section("1. BASIC INFO"))
    out.append(_kv("Site title", basic.get("title")))
    out.append(_kv("IP address", basic.get("ip")))
    out.append(_kv("Web server", basic.get("server")))
    out.append(_kv("CMS", basic.get("cms")))
    out.append(_kv("Cloudflare", "Detected" if basic.get("cloudflare")
                   else "Not detected"))
    out.append(_kv("robots.txt", "Present" if basic.get("robots_txt")
                   else "Not found"))
    if basic.get("error"):
        out.append(_kv("Note", basic["error"]))

    headers = result.get("headers") or {}
    out.append(_section("2. HTTP HEADERS"))
    all_headers = headers.get("all") or {}
    if all_headers:
        for key, value in sorted(all_headers.items()):
            out.append(_kv(key, value))
    else:
        out.append("  (no headers retrieved)")
        if headers.get("error"):
            out.append(_kv("Note", headers["error"]))
    out.append("")
    out.append("  Security headers:")
    for name in SECURITY_HEADERS:
        value = (headers.get("security") or {}).get(name, "MISSING")
        out.append(_kv(name, value))
    out.append(_kv("Missing count",
                   headers.get("missing_count", "-")))

    geo = result.get("geo")
    out.append(_section("3. GEO IP LOOKUP"))
    if geo:
        out.append(_kv("Country", "%s (%s)" % (geo.get("country", "-"),
                                               geo.get("country_code", "-"))))
        out.append(_kv("Region", geo.get("region")))
        out.append(_kv("City", geo.get("city")))
        out.append(_kv("ZIP", geo.get("zip")))
        out.append(_kv("Latitude", geo.get("latitude")))
        out.append(_kv("Longitude", geo.get("longitude")))
        out.append(_kv("Timezone", geo.get("timezone")))
        out.append(_kv("ISP", geo.get("isp")))
        out.append(_kv("Organisation", geo.get("org")))
        out.append(_kv("ASN", geo.get("as")))
        maps = ""
        if geo.get("latitude") is not None and geo.get("longitude") is not None:
            maps = ("https://maps.google.com/?q=%s,%s"
                    % (geo["latitude"], geo["longitude"]))
            out.append(_kv("Google Maps", maps))
    else:
        out.append("  (no Geo data)")
        if result.get("errors", {}).get("geo"):
            out.append(_kv("Note", result["errors"]["geo"]))

    dns = result.get("dns") or {}
    out.append(_section("4. DNS RECORDS"))
    for rtype in ("A", "AAAA", "MX", "NS", "TXT"):
        values = dns.get(rtype) or []
        out.append(_kv(rtype, ", ".join(values) if values else "(none)"))
    if dns.get("notes"):
        out.append(_kv("Note", dns["notes"]))

    ssl_data = result.get("ssl")
    out.append(_section("5. SSL CERTIFICATE"))
    if ssl_data:
        out.append(_kv("Issuer", ssl_data.get("issuer")))
        out.append(_kv("Subject", ssl_data.get("subject")))
        out.append(_kv("Expires", ssl_data.get("not_after")))
        out.append(_kv("TLS version", ssl_data.get("tls_version")))
    else:
        out.append("  (no certificate retrieved)")
        if result.get("errors", {}).get("ssl"):
            out.append(_kv("Note", result["errors"]["ssl"]))

    out.append(_section("6. OPEN PORTS"))
    ports = result.get("ports") or []
    open_ports = [p for p in ports if p.get("state") == "open"]
    if open_ports:
        for item in open_ports:
            out.append("  %-6s %-12s open\n" % (item["port"],
                                                 item["service"]))
    else:
        out.append("  (no open ports found in the common list)")
    if result.get("errors", {}).get("ports"):
        out.append(_kv("Note", result["errors"]["ports"]))

    whois_data = result.get("whois")
    out.append(_section("7. WHOIS"))
    if whois_data:
        out.append(_kv("Registrar", whois_data.get("registrar")))
        out.append(_kv("Created", whois_data.get("creation")))
        out.append(_kv("Expires", whois_data.get("expiry")))
    else:
        out.append("  (no WHOIS data)")
        if result.get("errors", {}).get("whois"):
            out.append(_kv("Note", result["errors"]["whois"]))

    subs = result.get("subdomains") or []
    out.append(_section("8. SUBDOMAINS (crt.sh)"))
    if subs:
        for name in subs:
            out.append("  %s\n" % name)
    else:
        out.append("  (none found)")
        if result.get("errors", {}).get("subdomains"):
            out.append(_kv("Note", result["errors"]["subdomains"]))

    rs = result.get("robots_sitemap") or {}
    out.append(_section("9. ROBOTS.TXT & SITEMAP.XML"))
    out.append(_kv("robots.txt HTTP", rs.get("robots_txt")))
    out.append(_kv("sitemap.xml HTTP", rs.get("sitemap_xml")))

    errors = result.get("errors") or {}
    if errors:
        out.append(_section("NOTES - CHECKS THAT COULD NOT COMPLETE"))
        for key, message in errors.items():
            out.append(_kv(key, message))

    out.append("")
    out.append("Generated by TermGhost v%s. Use only on targets you own or "
               "have written permission to test." % VERSION)
    # Every line gets exactly one newline, even lines built without one.
    return "".join(line if line.endswith("\n") else line + "\n"
                   for line in out)


def render_json(result):
    return json.dumps(result, indent=2, default=str)


def save_report(result, output_path, as_json):
    """Write the report file. Returns the path written."""
    if as_json:
        content = render_json(result)
    else:
        content = render_text_report(result)
    with open(output_path, "w", encoding="utf-8") as handle:
        handle.write(content)
    return output_path


def print_summary(result):
    """Short on-screen summary after a scan (the dashboard feel)."""
    print(color("=" * 64, DIM_GREEN))
    print(color("  SCAN SUMMARY", BOLD))
    print(color("=" * 64, DIM_GREEN))
    basic = result.get("basic") or {}
    print("  Target      : %s" % result.get("target", "-"))
    print("  Title       : %s" % basic.get("title", "-"))
    print("  IP          : %s" % basic.get("ip", "-"))
    print("  Server      : %s" % basic.get("server", "-"))
    print("  Cloudflare  : %s" % ("Yes" if basic.get("cloudflare")
                                  else "No"))
    geo = result.get("geo") or {}
    if geo:
        print("  Location    : %s, %s, %s" % (
            geo.get("city", "-"), geo.get("region", "-"),
            geo.get("country", "-")))
        print("  ISP         : %s" % geo.get("isp", "-"))
    headers = result.get("headers") or {}
    print("  Sec headers : %s/6 missing" % headers.get("missing_count", "-"))
    ports = result.get("ports") or []
    open_ports = [str(p["port"]) for p in ports if p.get("state") == "open"]
    errors = result.get("errors") or {}
    if open_ports:
        print("  Open ports  : %s" % ", ".join(open_ports))
    elif errors.get("ports"):
        print("  Open ports  : skipped (see report)")
    else:
        print("  Open ports  : none found")
    subs = result.get("subdomains") or []
    print("  Subdomains  : %d found" % len(subs))
    if errors:
        print(color("  Unfinished  : %d check(s) could not complete - "
                    "see the report for reasons." % len(errors), YELLOW))
    print(color("=" * 64, DIM_GREEN))

# ---------------------------------------------------------------------------
# Menu (GRIM / HornEye style) and CLI entry point
# ---------------------------------------------------------------------------

def show_menu():
    print(color("  [A] Start scanning", BRIGHT_GREEN))
    print(color("  [B] Back", GREEN))
    print(color("  [Q] Quit", GREEN))
    print()


def do_scan_flow(target, args):
    """Validate the target, run the scan, print and save the report."""
    host, err = normalise_target(target)
    if err:
        print(bad("  [!] %s" % err))
        return 2
    result = run_scan(host, demo=args.demo)
    if not args.json:
        print_summary(result)

    if args.json:
        print()
        print(render_json(result))

    output_path = args.output
    if not output_path:
        base = "termghost-report"
        output_path = base + (".json" if args.json else ".txt")
    try:
        saved = save_report(result, output_path, args.json)
        print()
        # In --json mode stdout ends with the JSON block, so the
        # save confirmation goes to stderr (the file is pure JSON).
        print(ok("  [+] Report saved: %s" % saved),
              file=sys.stderr if args.json else sys.stdout)
    except Exception as exc:
        print(bad("  [!] Could not save the report: %s" % exc))
        return 1
    return 0


def interactive_menu(args):
    """The menu loop. [A] scan, [B] back, [Q] quit."""
    while True:
        print_banner()
        show_menu()
        try:
            choice = input(color("  termghost> ", BRIGHT_GREEN)).strip().upper()
        except (EOFError, KeyboardInterrupt):
            print()
            print(color("  Bye.", DIM_GREEN))
            return 0
        if choice == "Q":
            print(color("  Bye.", DIM_GREEN))
            return 0
        if choice == "B":
            print(color("  Already at the main menu.", DIM_GREEN))
            print()
            continue
        if choice == "A":
            try:
                target = input("  Target domain or IP: ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                continue
            if not target:
                print(bad("  [!] No target given."))
                print()
                continue
            code = do_scan_flow(target, args)
            print()
            try:
                input(color("  Press Enter to go back to the menu... ",
                            DIM_GREEN))
            except (EOFError, KeyboardInterrupt):
                print()
                return 0
            print()
            continue
        print(bad("  [!] Unknown option. Use A, B or Q."))
        print()


def build_parser():
    parser = argparse.ArgumentParser(
        prog="termghost",
        description="TermGhost - Advanced Information Gathering Tool. "
                    "Recon only: use on your own domains, your own lab, "
                    "or targets you have written permission to test.",
        epilog="Example: python3 termghost.py example.com")
    parser.add_argument("target", nargs="?", default=None,
                        help="domain or IP to scan (example.com)")
    parser.add_argument("--target", dest="target_opt", default=None,
                        help="domain or IP to scan (same as the "
                             "positional target)")
    parser.add_argument("--output", "-o", default=None,
                        help="save the report to this file")
    parser.add_argument("--json", action="store_true",
                        help="print and save the report as JSON")
    parser.add_argument("--no-intro", action="store_true",
                        help="skip the binary-rain intro")
    parser.add_argument("--no-color", action="store_true",
                        help="disable ANSI colours")
    parser.add_argument("--demo", action="store_true",
                        help="offline demo with built-in sample data")
    parser.add_argument("--version", "-v", action="store_true",
                        help="print the version and exit")
    return parser


def main(argv=None):
    global USE_COLOR
    args = build_parser().parse_args(argv)

    if args.version:
        print("TermGhost %s" % VERSION)
        return 0

    if args.no_color or not sys.stdout.isatty():
        USE_COLOR = False

    if not args.no_intro:
        binary_rain()

    target = args.target_opt or args.target
    if target:
        print_banner()
        return do_scan_flow(target, args)

    if args.demo:
        # Demo with no target still scans the built-in example target.
        print_banner()
        return do_scan_flow(DEMO_TARGET, args)

    if not sys.stdin.isatty():
        print("Usage: python3 termghost.py [target] [--demo] [--json] "
              "[-o FILE]")
        print("Run with a target, or run interactively in a terminal "
              "for the menu.")
        return 2

    return interactive_menu(args)


if __name__ == "__main__":
    sys.exit(main())
