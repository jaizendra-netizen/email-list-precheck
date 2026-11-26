import argparse, json, sys
from . import GLOSSARY, precheck, read_csv, summarise, write_csv


def main(argv=None):
    p = argparse.ArgumentParser(prog="email-list-precheck", description="Free pre-checks for a CSV of email addresses.")
    p.add_argument("csv", help="input CSV with a header row")
    p.add_argument("--field", default="email", help="column holding the address (default: email)")
    p.add_argument("--out", help="write the annotated CSV here")
    p.add_argument("--no-dns", action="store_true", help="skip the MX lookups (offline mode)")
    p.add_argument("--json", action="store_true", help="print the summary as JSON")
    a = p.parse_args(argv)
    rows, fields = read_csv(a.csv)
    if a.field not in fields:
        print("column %r not found; columns are: %s" % (a.field, ", ".join(fields)), file=sys.stderr)
        return 2
    res = precheck(rows, a.field, use_dns=not a.no_dns)
    s = summarise(res)
    if a.out:
        write_csv(a.out, res, fields)
    if a.json:
        print(json.dumps(s))
    else:
        print("rows %(total)d  keep %(keep)d  review %(review)d  drop %(drop)d" % s)
        print("Next: send the keep and review rows to a verification API. What that is: " + GLOSSARY["verification"])
    return 0 if s["drop"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
