# email-list-precheck

Free pre-checks for a CSV of email addresses, run **before** you pay an email verification API to look at them.
It drops malformed and duplicate addresses and domains that publish no MX record, and flags role accounts
(`info@`, `sales@`) and free providers for review. Python 3.8+, standard library only. MX records are read over DNS-over-HTTPS.

```bash
python -m email_list_precheck leads.csv --out leads_prechecked.csv
python -m email_list_precheck leads.csv --field work_email --no-dns   # offline, syntax/duplicates/role only
python -m email_list_precheck leads.csv --json
```

Each row gets three new columns: `precheck_status` (`keep`, `review` or `drop`), `precheck_flags` and `precheck_detail`.
Exit code is 1 when at least one row was dropped.

## Example (live run, 27 Nov 2026)

Input: `someone@google.com`, `info@cloudflare.com`, `x@gmail.com`, a repeat of the first row, `oops@nonexistent-zz-qq-1234.com`, `bad@@x`.

| email | precheck_status | detail |
|---|---|---|
| someone@google.com | keep | |
| info@cloudflare.com | review | flags: role |
| x@gmail.com | review | flags: free_provider |
| someone@google.com | drop | duplicate of row 2 |
| oops@nonexistent-zz-qq-1234.com | drop | domain has no MX record (nxdomain) |
| bad@@x | drop | syntax: does not look like local@domain |

## What this does not do

It cannot tell you whether a mailbox exists: that needs an SMTP-level check by a verification service. What it removes
is the part of a list that no service should be paid to look at, so the paid step sees fewer rows.
When you reach that step, the OneGTMLab directory reviews four email verification APIs (Bouncer, MillionVerifier, NeverBounce
and ZeroBounce) with their cost per call, plans, rate limits, keys and MCP support, each read from the vendor's own pages:
[Email verification APIs](https://www.onegtmlab.dev/tool-directory/verification).

Background reading from the glossary: [email verification](https://www.onegtmlab.dev/glossary/email-verification),
[email bounce](https://www.onegtmlab.dev/glossary/email-bounce) and [MX record](https://www.onegtmlab.dev/glossary/mx-record).

## Test

```bash
python -m unittest discover -s tests -v   # fake resolver, no network
```

## Licence

MIT. Made by [OneGTMLab](https://www.onegtmlab.dev), GTM engineering for B2B teams.
