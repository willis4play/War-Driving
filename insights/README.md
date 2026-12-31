# Signal insights

Checks your own WiGLE or Kismet logs for patterns worth a second look. Findings are leads, **never proof**. Everything runs on your computer. It needs Python 3.9 or newer and nothing else.

| Check | What it looks for | Log to use |
|---|---|---|
| Moving with you | A device near you in several places on different days | WiGLE CSV from your travels |
| Always with you | Something on nearly every trip: yours, or hidden in your bag or car | WiGLE CSV |
| Near home at night | A new, strong signal late at night, compared with your normal | Kismet sensor at home |
| Unusual night | More unfamiliar activity than normal, even if a phone changes its address | Kismet sensor at home |
| Gone quiet | Your camera or router stopped being heard | Kismet sensor at home |
| Look-alike network | An open copy of a secured name, or your name from unknown equipment | Either |
| Camera-like name | A close device named like a camera | Either |

## Try it on simulated data

Windows PowerShell, from this folder:

    py make_demo.py
    py insights.py demo-travel.csv demo-home.csv --home "36.20,-115.20"

On Linux or Mac use `python3` in place of `py`. Open `insights-report.html` to read the result.

## Use your own logs

    py insights.py "C:\path\to\log1.csv" "C:\path\to\log2.csv" --known known.txt --ai qwen3

- `--known` is a text file of your own devices, one per line: `AA:BB:CC:DD:EE:FF My watch`
- `--home "LAT,LON"` marks your home. It is worked out for you if every log comes from one spot.
- `--mine "Your Wi-Fi"` raises a flag when equipment not in your known list uses that name.
- `--ai MODEL` lets an Ollama model on your computer investigate. Models with tool support work best.
- `--json findings.json` writes the findings for another agent to read. That file includes device addresses.
- `--baseline-nights 7` and `--strong -65` tune the home check.

## Watching your home

The WiGLE app barely logs repeat sightings while you sit still, so use a Kismet sensor. Kismet needs a location for its WiGLE export, so give a fixed sensor a virtual GPS in its configuration, with your own coordinates:

    gps=virtual:lat=36.20,lon=-115.20

Log at least 4 nights. Two weeks is better. Do not use the `--exclude` option of `kismetdb_to_wiglecsv` around your home, or there will be nothing to check.

## What the AI can and cannot do

- It gets read-only tools over the findings. It cannot run commands, change files or go online.
- It sees short ids, names, times and signal strengths, not device addresses or coordinates.
- The script refuses an Ollama address outside your computer or private network.
- It can be wrong. The evidence is printed beside its summary.

## Limits

- Many phones and trackers change address regularly, so a real follower can be missed. Keep the unwanted tracker alerts on your iPhone or Android turned on.
- Silent, cellular-only or out-of-range devices cannot be seen.
- The tool does not identify owners or look up where a device lives, on purpose.
- If you feel at risk, do not confront anyone over a report. Keep the logs and contact the police or a victim support service.

Test with `python3 test_insights.py`.
