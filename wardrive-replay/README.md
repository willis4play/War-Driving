# Wardriving replay

Replay your own WiGLE and Kismet logs on a map, through time. Everything runs in the browser and your logs are never uploaded.

| Page | What it is | Map |
|---|---|---|
| `wardrive-street-replay.html` | Download it and double-click. Streets, satellite, stops and nearby shop lookup. | Live, needs internet |
| `globe/index.html` | Lighter globe with coastlines, states and counties. | Bundled outlines |

## Load a log

Click **Open WiGLE file** and pick one or more `.csv`, `.csv.gz`, `.kml` or `.kmz` files. CSV is better: it can hold many sightings per network, while KML holds one.

Convert a Kismet log first, changing both file names to yours:

    kismetdb_to_wiglecsv --in yourlog.kismet --out yourlog.csv

To run the globe, serve its folder and open http://localhost:8000:

    python3 -m http.server 8000 --bind 127.0.0.1 -d globe

## Privacy

- **Don't commit real logs.** They show where you have been. The repo's `.gitignore` blocks the usual file types, but not screenshots.
- The street page may contact only OpenFreeMap and USGS. They can see which areas you view, not your log.
- The globe page loads D3, TopoJSON and a font from public servers.
- Each device gets one dot. The moving trail is your own; the pages do not draw trails for other people's devices.

## Accuracy

- WiGLE logs networks your phone heard, not ones it joined.
- Indoor GPS can be off by several stores, so shop matches are guesses.
- Shop names are today's names from OpenStreetMap.

## Build and test

The CSV/KML reader and the sample trips live in `globe/index.html`. The build copies them into the street page, so rebuild after changing either page.

From this folder:

    npm install
    npm run build
    pip install playwright && playwright install chromium
    npm test

The sample trips are simulated.

## License and credits

MIT License, see [`LICENSE`](../LICENSE). Bundled and loaded work by others keeps its own terms, listed in [`THIRD_PARTY.md`](THIRD_PARTY.md).
