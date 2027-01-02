// How the map looks: our own simple style for the file in data/maps (the
// shapes and names are Protomaps' basemap, version 4, from OpenStreetMap).
// Dark and light. No address in it but the file's, no pictures, and the names
// are written in the page's own Inter.
"use strict";

const MAP_COLORS = {
  dark: { land: "#1b1e22", green: "#1e2a23", town: "#20242a", sand: "#2a2822", water: "#10283a", building: "#272c33", path: "#3a4038", minor: "#343a43", major: "#47505c", highway: "#8a6a35", edge: "#14171a", rail: "#3c424b", border: "#6b7480",
    name: "#dfe4ea", small: "#9ba5b1", street: "#aab4c0", wet: "#5f93b8", halo: "#14171a" },
  light: { land: "#f3f1ec", green: "#d5e6cd", town: "#ebe8e1", sand: "#f1e6c8", water: "#a9d3ea", building: "#dcd7cd", path: "#cdc4b2", minor: "#ffffff", major: "#ffffff", highway: "#f7c978", edge: "#cfc9bd", rail: "#bdb7ac", border: "#9a8fa5",
    name: "#2a2d33", small: "#5f6570", street: "#4a4f59", wet: "#3c7ca3", halo: "#ffffff" },
};
const MAP_FONT = ["Inter"];
const MAP_RTL = ["ar", "fa", "he", "ur"]; // written from right to left, which MapLibre can't do without another program

// A name in your language where there's one; where a place writes in letters
// of its own, the English one before that.
function mapName(language) {
  const own = `name:${language}`;
  return ["coalesce", ...(MAP_RTL.includes(language) ? [] : [["get", own]]),
    ["case", ["has", "script"], ["coalesce", ["get", "name:en"], ["match", ["get", "script"], ["Arabic", "Hebrew"], "", ["get", "name"]]], ["get", "name"]], ""];
}

// The whole style. file: what /api/map says of it. tilt: for a map seen from
// behind the wheel, with wider streets and fewer names.
function mapStyle(file, { dark = true, language = "en", tilt = false } = {}) {
  const c = MAP_COLORS[dark ? "dark" : "light"], name = mapName(language), more = tilt ? 1.5 : 1;
  const grow = (base, ...stops) => ["interpolate", ["exponential", base], ["zoom"], ...stops.map((n, i) => (i % 2 ? n * more : n))];
  const kind = (...kinds) => ["match", ["get", "kind"], kinds, true, false];
  const shape = ["==", ["geometry-type"], "Polygon"], drawn = ["==", ["geometry-type"], "LineString"], spot = ["==", ["geometry-type"], "Point"];
  const fill = (id, layer, color, filter, extra = {}, paint = {}) => ({ id, type: "fill", source: "map", "source-layer": layer, filter, paint: { "fill-color": color, ...paint }, ...extra });
  const line = (id, layer, color, width, filter, extra = {}, paint = {}) => ({ id, type: "line", source: "map", "source-layer": layer, filter, layout: { "line-cap": "round", "line-join": "round" }, paint: { "line-color": color, "line-width": width, ...paint }, ...extra });
  const word = (id, layer, filter, size, color, layout = {}, extra = {}) => ({ id, type: "symbol", source: "map", "source-layer": layer, filter,
    layout: { "text-field": name, "text-font": MAP_FONT, "text-size": size, "text-max-width": 8, "text-padding": 6, ...layout }, paint: { "text-color": color, "text-halo-color": c.halo, "text-halo-width": 1.4 }, ...extra });
  const solid = ["all", drawn, ["!", ["has", "is_tunnel"]]], street = (...kinds) => ["all", solid, kind(...kinds)], under = (...kinds) => ["all", drawn, ["has", "is_tunnel"], kind(...kinds)];
  const widths = { minor: grow(1.6, 12, 0.4, 15, 3, 18, 16), major: grow(1.6, 7, 0.4, 12, 2, 15, 6, 18, 22), highway: grow(1.6, 4, 0.5, 10, 2, 14, 6, 18, 26) };
  const edge = (w) => w.map((n, i) => (i > 3 && i % 2 === 0 ? n + 1.6 : n));
  return {
    version: 8, name: "adlerOS",
    sources: { map: { type: "vector", url: `pmtiles://${location.origin}${file.url}`, attribution: "© OpenStreetMap contributors" } },
    layers: [
      { id: "land", type: "background", paint: { "background-color": c.land } },
      fill("cover", "landcover", ["match", ["get", "kind"], ["forest", "grassland", "scrub"], c.green, ["barren"], c.sand, ["urban_area"], c.town, c.land], shape, { maxzoom: 9 }, { "fill-opacity": ["interpolate", ["linear"], ["zoom"], 6, 0.8, 9, 0] }),
      fill("town", "landuse", c.town, ["all", shape, kind("residential", "industrial", "commercial", "railway", "aerodrome", "hospital", "school", "university", "college", "neighbourhood")]),
      fill("green", "landuse", c.green, ["all", shape, kind("park", "forest", "wood", "grass", "meadow", "nature_reserve", "national_park", "golf_course", "garden", "cemetery", "recreation_ground", "pitch", "playground", "orchard", "scrub", "allotments", "village_green")]),
      fill("sand", "landuse", c.sand, ["all", shape, kind("beach", "sand")]),
      fill("water", "water", c.water, shape),
      line("river", "water", c.water, grow(1.4, 8, 0.6, 14, 2.5, 18, 9), drawn),
      line("runway", "roads", c.minor, grow(1.6, 10, 1, 18, 60), ["all", drawn, kind("aeroway")], { minzoom: 10 }),
      fill("building", "buildings", c.building, ["all", shape, kind("building", "building_part")], { minzoom: 14 }, { "fill-opacity": ["interpolate", ["linear"], ["zoom"], 14, 0, 15.5, 1] }),
      line("tunnel", "roads", c.major, widths.major, under("highway", "major_road"), { minzoom: 9 }, { "line-opacity": 0.4 }),
      line("tunnel-small", "roads", c.minor, widths.minor, under("minor_road"), { minzoom: 13 }, { "line-opacity": 0.5 }),
      line("path", "roads", c.path, grow(1.5, 14, 0.6, 18, 3), street("path"), { minzoom: tilt ? 16 : 14 }, { "line-dasharray": [2, 1.5] }),
      line("rail", "roads", c.rail, grow(1.4, 9, 0.5, 15, 1.4, 18, 3), street("rail"), { minzoom: 9 }),
      line("minor-edge", "roads", c.edge, edge(widths.minor), street("minor_road"), { minzoom: 13 }),
      line("major-edge", "roads", c.edge, edge(widths.major), street("major_road"), { minzoom: 10 }),
      line("highway-edge", "roads", c.edge, edge(widths.highway), street("highway"), { minzoom: 9 }),
      line("minor", "roads", c.minor, widths.minor, street("minor_road"), { minzoom: 12 }),
      line("major", "roads", c.major, widths.major, street("major_road"), { minzoom: 7 }),
      line("highway", "roads", c.highway, widths.highway, street("highway"), { minzoom: 4 }),
      line("ferry", "roads", c.wet, 1, ["all", drawn, kind("ferry")], { minzoom: 9 }, { "line-dasharray": [4, 3] }),
      line("border-region", "boundaries", c.border, 0.7, ["all", drawn, kind("region")], { minzoom: 5 }, { "line-dasharray": [3, 3], "line-opacity": 0.5 }),
      line("border", "boundaries", c.border, grow(1.3, 2, 0.6, 10, 1.8), ["all", drawn, kind("country")], {}, { "line-opacity": 0.8 }),
      word("water-name", "water", ["all", spot, kind("water", "lake", "ocean", "sea", "bay", "other")], 12, c.wet, { "text-letter-spacing": 0.05 }, { minzoom: 5 }),
      word("river-name", "water", ["all", drawn, kind("river", "canal")], 11, c.wet, { "symbol-placement": "line", "symbol-spacing": 500 }, { minzoom: 12 }),
      word("street-name", "roads", ["all", drawn, kind("minor_road", "major_road", "highway")], tilt ? 15 : 11.5, c.street, { "symbol-placement": "line", "symbol-spacing": tilt ? 600 : 320 }, { minzoom: tilt ? 15 : 14 }),
      word("road-number", "roads", ["all", drawn, kind("highway", "major_road"), ["has", "shield_text"]], tilt ? 14 : 10.5, c.name, { "text-field": ["get", "shield_text"], "symbol-placement": "line", "symbol-spacing": 400, "text-rotation-alignment": "viewport", "text-pitch-alignment": "viewport" }, { minzoom: 9 }),
      word("quarter", "places", kind("neighbourhood", "macrohood"), 11.5, c.small, {}, { minzoom: 13, maxzoom: tilt ? 14 : 17 }),
      word("town-name", "places", kind("locality"), ["interpolate", ["linear"], ["zoom"], 4, ["case", [">", ["coalesce", ["get", "population_rank"], 0], 11], 13, 10.5], 12, ["case", [">", ["coalesce", ["get", "population_rank"], 0], 9], 20, 13.5]], c.name, { "symbol-sort-key": ["-", 0, ["coalesce", ["get", "population_rank"], 0]] }, { maxzoom: 15 }),
      word("region-name", "places", kind("region"), 11, c.small, { "text-letter-spacing": 0.12, "text-transform": "uppercase" }, { minzoom: 5, maxzoom: 9 }),
      word("country-name", "places", kind("country"), ["interpolate", ["linear"], ["zoom"], 2, 11, 7, 17], c.name, { "text-letter-spacing": 0.06 }, { maxzoom: 8 }),
    ],
  };
}
