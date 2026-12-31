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

## Insights

The street page's **Insights** tab checks a CSV log as soon as you open it. It looks for devices that move with you, new devices near your home at night, equipment that went quiet, and look-alike networks. Findings are leads, never proof. KML holds too little for most of these checks. For more on the checks and home sensors, see [Signal insights](../insights/).

**Ask AI** uses an Ollama model on your computer. Ollama does not accept pages opened by double-clicking, so serve this folder and open http://localhost:8000/wardrive-street-replay.html:

    python3 -m http.server 8000 --bind 127.0.0.1

On Windows use `py` in place of `python3`.

## Privacy

- **Don't commit real logs.** They show where you have been. The repo's `.gitignore` blocks the usual file types, but not screenshots.
- The street page may contact only OpenFreeMap, USGS and Ollama on your own computer. The map servers can see which areas you view, not your log.
- Devices you mark as yours are remembered in your browser. Your home position is not saved.
- The globe page loads D3, TopoJSON and a font from public servers.
- Each device gets one dot. The moving trail is your own. For an insight, the map marks where you were when that device was near you, and nothing more.

## Satellite view

Satellite photos cover the US and come from USGS. Close-up photos take several seconds to sharpen because the free server is slow. Building shapes are hidden in this view so the photos show.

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
