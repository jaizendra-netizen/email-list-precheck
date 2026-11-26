"""Cheap, free pre-checks for a list of email addresses (stdlib only).

This does NOT prove a mailbox exists. It removes the addresses that no verification
service should be paid to look at: malformed, duplicate, role accounts and domains
that publish no mail records.
"""
import csv, json, re, urllib.parse, urllib.request

__version__ = "0.1.0"
DOH = "https://cloudflare-dns.com/dns-query"
GLOSSARY = {
    "verification": "https://www.onegtmlab.dev/glossary/email-verification",
    "bounce": "https://www.onegtmlab.dev/glossary/email-bounce",
    "mx": "https://www.onegtmlab.dev/glossary/mx-record",
}
ROLE_LOCALS = {
    "admin", "info", "sales", "support", "contact", "hello", "office", "team", "help", "billing",
    "marketing", "hr", "jobs", "careers", "press", "media", "abuse", "postmaster", "webmaster",
    "noreply", "no-reply", "donotreply", "do-not-reply", "service", "enquiries", "inquiries",
}
FREE_PROVIDERS = {
    "gmail.com", "googlemail.com", "yahoo.com", "outlook.com", "hotmail.com", "live.com",
    "icloud.com", "aol.com", "proton.me", "protonmail.com", "gmx.com", "mail.com", "yandex.com",
}
# Deliberately strict-but-practical: not the full RFC 5322 grammar.
EMAIL_RE = re.compile(
    r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]{1,64}@([A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+)$"
)


def check_syntax(addr):
    """Return (ok, reason). Rejects empty, double dots, edge dots, bad domains."""
    a = (addr or "").strip()
    if not a:
        return False, "empty"
    if len(a) > 254:
        return False, "longer than 254 characters"
    m = EMAIL_RE.match(a)
    if not m:
        return False, "does not look like local@domain"
    local = a.rsplit("@", 1)[0]
    if ".." in local or local.startswith(".") or local.endswith("."):
        return False, "bad dots in the local part"
    if not re.search(r"\.[A-Za-z]{2,}$", m.group(1)):
        return False, "domain has no valid top-level domain"
    return True, ""


def is_role(addr):
    return addr.split("@", 1)[0].lower().split("+", 1)[0] in ROLE_LOCALS


def is_free_provider(addr):
    return addr.rsplit("@", 1)[-1].lower() in FREE_PROVIDERS


def doh_mx(domain, timeout=10):
    """Return (mx_hosts, status). status is 'ok', 'no_mx' or 'nxdomain'; raises on network errors."""
    url = DOH + "?" + urllib.parse.urlencode({"name": domain, "type": "MX"})
    req = urllib.request.Request(url, headers={"accept": "application/dns-json", "User-Agent": "email-list-precheck/" + __version__})
    data = json.load(urllib.request.urlopen(req, timeout=timeout))
    if data.get("Status") == 3:
        return [], "nxdomain"
    hosts = []
    for a in data.get("Answer", []) or []:
        if a.get("type") == 15:
            parts = a.get("data", "").split()
            if len(parts) == 2 and parts[1] not in (".", ""):
                hosts.append(parts[1].rstrip("."))
    return hosts, ("ok" if hosts else "no_mx")


def precheck(rows, email_field="email", resolver=doh_mx, use_dns=True):
    """Annotate rows (list of dicts). Adds precheck_status, precheck_flags, precheck_detail."""
    seen, cache, out = {}, {}, []
    for i, row in enumerate(rows):
        r = dict(row)
        raw = (r.get(email_field) or "").strip()
        addr = raw.lower()
        flags, status, detail = [], "keep", ""
        ok, why = check_syntax(raw)
        if not ok:
            status, detail = "drop", "syntax: " + why
        else:
            if addr in seen:
                status, detail = "drop", "duplicate of row %d" % (seen[addr] + 2)
            else:
                seen[addr] = i
                if is_role(addr):
                    flags.append("role")
                if is_free_provider(addr):
                    flags.append("free_provider")
                if use_dns:
                    dom = addr.rsplit("@", 1)[1]
                    if dom not in cache:
                        try:
                            cache[dom] = resolver(dom)
                        except Exception as e:  # network trouble must not drop good rows
                            cache[dom] = ([], "dns_error")
                    hosts, st = cache[dom]
                    if st in ("nxdomain", "no_mx"):
                        status, detail = "drop", "domain has no MX record (%s)" % st
                    elif st == "dns_error":
                        flags.append("dns_unchecked")
        if status == "keep" and flags and "dns_unchecked" not in flags:
            status = "review"
            detail = "flags: " + ",".join(flags)
        r["precheck_status"], r["precheck_flags"], r["precheck_detail"] = status, ";".join(flags), detail
        out.append(r)
    return out


def summarise(rows):
    s = {"total": len(rows), "keep": 0, "review": 0, "drop": 0}
    for r in rows:
        s[r["precheck_status"]] += 1
    return s


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rd = csv.DictReader(f)
        return list(rd), rd.fieldnames or []


def write_csv(path, rows, fields):
    extra = [c for c in ("precheck_status", "precheck_flags", "precheck_detail") if c not in fields]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(fields) + extra)
        w.writeheader()
        w.writerows(rows)
