pdf.js 6.4.299 (Mozilla, Apache 2.0: pdfjs-LICENSE.txt), from npm's
pdfjs-dist-6.4.299.tgz (sha512-AVl138zALtfaAPvADulE0PZThbYzCBS79nL4pOSL/6Sm/4AH5A21BD9VHt97OlCuzJuCpmeZtAtkinisF4Vb1g==),
its legacy build (polyfilled, for older Safari):

  pdfjs.js                     legacy/build/pdf.min.mjs
  pdfjs-worker.js              legacy/build/pdf.worker.min.mjs
  jbig2_nowasm_fallback.js     wasm/jbig2_nowasm_fallback.js     (jbig2-LICENSE.txt)
  jbig2.wasm                   wasm/jbig2.wasm                   (jbig2-LICENSE.txt)
  openjpeg.wasm                wasm/openjpeg.wasm                (openjpeg-LICENSE.txt)
  openjpeg_nowasm_fallback.js  wasm/openjpeg_nowasm_fallback.js  (openjpeg-LICENSE.txt)
  Foxit*.pfb                   standard_fonts/                   (foxit-LICENSE.txt)
  LiberationSans-*.ttf         standard_fonts/                   (liberation-LICENSE.txt)

Renamed .mjs to .js: the server serves static files by suffix, two folders
deep. Luna draws a note's PDFs with it where the browser shows only a PDF's
first page (a phone's). The scanned-page decoders are WebAssembly (a page in
7s, not 59, on a Pi); the server lets only pdfjs-worker.js compile it
(PDF_WORKER_CSP), and where that's refused pdf.js takes the JS fallbacks.
A font a PDF names but doesn't carry is drawn with the standard fonts here
(useSystemFonts off), as every PDF reader does, not the phone's own.

hls.js 1.5.17 (Dailymotion, Apache 2.0: hls-LICENSE.txt), npm's
dist/hls.min.js, as hls.js. Live TV plays a channel's HLS stream (.m3u8)
with it in browsers that don't play HLS themselves; it runs without its
worker, the page's CSP allowing media from blob: only.

MapLibre GL JS 6.23.1 (MapLibre contributors, BSD 3-clause: maplibre-LICENSE.txt),
from npm's maplibre-gl-6.23.1.tgz
(sha512-9vAWeyIugeEHxp64//YDmnQmM7jEBzpxrw6iZVqwYrDo8BSz1/9H5Dy3OzlaizwDVaZEXP5pf3BvNHZOlkMm9Q==),
the same bytes as in dist.zip of its release on GitHub
(sha256 d53d30e7a87847a9a68e9ec5fe6cdfe23e9432bd73c6c4e4612366f905b19acd):

  maplibre.js         dist/maplibre-gl.mjs
  maplibre-worker.js  dist/maplibre-gl-worker.mjs
  maplibre.css        dist/maplibre-gl.css

Renamed as pdf.js's are. map-ground.js loads them with the first map, tells
MapLibre where its worker is, and gives it a style of our own (map-style.js)
with no address in it but this server's. The names on the map are drawn in the
page's own Inter, so no font files of its own are needed.

PMTiles 4.5.0 (Protomaps, BSD 3-clause: pmtiles-LICENSE.txt, from its
repository), from npm's pmtiles-4.5.0.tgz
(sha512-CBeD4SoUluFziGdy/8k7FOjQxQy486n+929W/tWophauvMICpkZ26vGBWhDt/6b1FZQWNaf4jFdT/5+q0Wii5w==),
dist/pmtiles.js. It reads the map's one file piece by piece.
