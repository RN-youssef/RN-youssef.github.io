#!/usr/bin/env python3
"""Write record.json from Youssef's private record page, then commit and push it.

record.json is what https://rn-youssef.github.io/ reads for its counts (see
record.js). It holds summary numbers only: never a row, a hospital name or a date.

How to run it (the File data comes from the tools box, the push from the workspace):

    tools file read --file-id file-01MAJ7WJR4HRSVYBXXY3V6NRF4 --data --json > /tmp/record.json
    tools workspace put --path /tmp/record.json
    tools vault write-file --name "GitHub token for the portfolio repo" --key password --return-channel app_chat
    python3 .record/publish-record.py /tmp/record.json --repo /workspace/site

Add --dry-run to print the numbers and stop without committing.

Row format the page documents:
  placements detail: "kind · area · place · duration"   e.g. "Clinical · Intensive care · Kasr El-Aini Hospital, Cairo · 3 months"
  activities detail: "date · hours"                     e.g. "2026-12-20 · 8 h"
"""
import argparse
import datetime
import glob
import json
import os
import re
import subprocess
import sys

YEARS = re.compile(r"(\d+)\s*year", re.I)
MONTHS = re.compile(r"(\d+)\s*month", re.I)
HOURS = re.compile(r"(\d+(?:\.\d+)?)\s*h\b", re.I)
DATE = re.compile(r"(\d{4}-\d{2}-\d{2})")


def months_in(detail):
    years = YEARS.search(detail)
    months = MONTHS.search(detail)
    return (int(years.group(1)) * 12 if years else 0) + (int(months.group(1)) if months else 0)


def part(detail, index):
    pieces = [p.strip() for p in detail.split("·")]
    return pieces[index] if index < len(pieces) else ""


def rows_of(nodes, collection):
    node = nodes.get(collection) or {}
    out = []
    for child_id in node.get("children") or []:
        props = (nodes.get(child_id) or {}).get("props") or {}
        out.append({"title": str(props.get("title") or ""), "detail": str(props.get("detail") or "")})
    return out


def totals(payload):
    nodes = ((payload.get("data") or {}).get("nodes")) or {}
    placements = rows_of(nodes, "placements")
    activities = rows_of(nodes, "activities")

    clinical = [r for r in placements if part(r["detail"], 0).lower() == "clinical"]
    areas = {part(r["detail"], 1).lower() for r in clinical if part(r["detail"], 1)}

    def months_for(pattern):
        return sum(months_in(r["detail"]) for r in placements if re.search(pattern, r["title"], re.I))

    hours = sum(float(HOURS.search(r["detail"]).group(1)) for r in activities if HOURS.search(r["detail"]))
    dates = sorted(d.group(1) for d in (DATE.search(r["detail"]) for r in activities) if d)
    days = None
    if dates:
        first = datetime.date.fromisoformat(dates[0])
        days = (datetime.date.today() - first).days

    return {
        "updated": datetime.date.today().isoformat(),
        "clinicalMonths": sum(months_in(r["detail"]) for r in clinical),
        "clinicalPlacements": len(clinical),
        "clinicalAreas": len(areas),
        "hoursLogged": round(hours, 1),
        "daysOnRecord": days,
        "yearsOnRecord": round(days / 365.25, 1) if days is not None else None,
        "phonesMonths": months_for(r"call\s*cent(er|re)"),
        "salesMonths": months_for(r"sales"),
    }


def token_file(explicit):
    if explicit:
        return explicit
    found = glob.glob("/home/sandbox/.vault/*/password")
    if len(found) == 1:
        return found[0]
    sys.exit("No token file. Run: tools vault write-file --name \"GitHub token for the portfolio repo\" "
             "--key password --return-channel app_chat, then pass --token-file PATH.")


def git(repo, args, token_path):
    helper = ('!f() { echo username=x-access-token; echo "password=$(cat %s)"; }; f' % token_path)
    cmd = ["git", "-C", repo, "-c", "credential.helper=" + helper] + args
    return subprocess.run(cmd, capture_output=True, text=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data", help="JSON from: tools file read --file-id ... --data --json")
    ap.add_argument("--repo", default="/workspace/site")
    ap.add_argument("--token-file", default=None)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    with open(args.data, encoding="utf-8") as handle:
        payload = json.load(handle)

    numbers = totals(payload)
    print(json.dumps(numbers, indent=2))

    if args.dry_run:
        return

    target = os.path.join(args.repo, "record.json")
    with open(target, "w", encoding="utf-8") as handle:
        json.dump(numbers, handle, indent=2)
        handle.write("\n")

    token = token_file(args.token_file)
    message = "Update the counts on the record (%s)" % numbers["updated"]
    added = git(args.repo, ["add", "record.json"], token)
    if added.returncode != 0:
        sys.exit("git add failed:\n%s\n%s" % (added.stdout, added.stderr))

    staged = git(args.repo, ["diff", "--cached", "--quiet"], token)
    if staged.returncode == 0:
        print("record.json already matches the record: nothing to publish.")
        return

    done = git(args.repo, ["commit", "-m", message], token)
    if done.returncode != 0:
        sys.exit("git commit failed:\n%s\n%s" % (done.stdout, done.stderr))
    pushed = git(args.repo, ["push", "origin", "HEAD:main"], token)
    if pushed.returncode != 0:
        sys.exit("git push failed:\n%s\n%s" % (pushed.stdout, pushed.stderr))
    print("pushed:", pushed.stderr.strip().splitlines()[-1] if pushed.stderr.strip() else "ok")

    if numbers["clinicalMonths"] != 21 or numbers["clinicalPlacements"] != 5:
        print("\nNOTE: the headline counts moved. index.html still spells them out in prose: "
              "the h2 'Twenty-one months in hospitals and laboratories', the lede "
              "'Five placements in total: ...', and the meta/og descriptions. Read them and "
              "reword them by hand if the new numbers make them wrong.")


if __name__ == "__main__":
    main()
