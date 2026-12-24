# record.json

The counts on this site come from Youssef's private record page
(`https://files.instinct.com/qskrollo26c7-rn-youssef-record`). That page is his;
this file is the only thing that leaves it, and it holds summary numbers only.

- `record.js` reads `record.json` and writes the numbers into the pages.
- If `record.json` is missing or unreadable, the pages keep the numbers written
  in their HTML, so nothing breaks.

## What the fields feed

| field | where |
| --- | --- |
| `clinicalMonths` | `/` hero proof row, the stats strip, the credentials row |
| `clinicalPlacements` | `/` stats strip |
| `hoursLogged` | `/` credentials row, shown only once there is something to show |
| `daysOnRecord` | `/` credentials row, shown only once a date is known |
| `phonesMonths` | `/data-entry/` stats strip |
| `salesMonths` | `/data-entry/` stats strip |

`clinicalAreas` and `yearsOnRecord` are published but not shown anywhere yet.

## Publishing after a change

From the private page, "Send it to my site" wakes Instinct. The same thing by hand:

```bash
tools file read --file-id file-01MAJ7WJR4HRSVYBXXY3V6NRF4 --data --json > /tmp/record.json
tools workspace put --path /tmp/record.json
tools vault write-file --name "GitHub token for the portfolio repo" --key password --return-channel app_chat
python3 .record/publish-record.py /tmp/record.json --repo <clone of this repo>
```

Check the live page after GitHub Pages rebuilds (about a minute).
