# Global marine areas

The reference implementation ships 230 additional named seas, straits, bays and estuaries. A coordinate lookup can return an optional `marineArea` with its catalogue ID, English display name and source key. The map's sea registry lists these entries under **Marine label**. Clicking a name opens a representative point. The CLI includes the same metadata in JSON and GeoJSON. For a decoded ID the label describes the reconstructed cell centre.

```sh
npm run agid -- encode --lat=-59 --lon=-64.69 --json
```

At NOAA's Drake Passage reference location, the display name is `Drake Passage` (Marine Regions ID 24160). The regional routing hint remains `SATL`. Each of the 188 previously assigned named-sea prefixes retains its assignment. A display area takes no new two-character prefix. Historic AGIDs decode using their original prefix and cell.

## How a name is chosen

Coordinates are matched against polygons with their interior rings intact. The narrowest containing feature by polygon footprint in longitude–latitude coordinates takes precedence; ties use the stable catalogue ID. This ordering chooses among overlapping names. It does not measure the area of an AGID cell.

The name layer is separate from the land/water decision. A legacy country hint lacking stronger evidence can be corrected only where a named area contains the coordinate and independent mapped ocean geometry certifies the physical water. The physical mask excludes shore-touching cells and a surrounding margin, including minor islands. Local high-resolution windows in narrow channels also require the corresponding feature ID. Regional land and island evidence, inland water, border evidence and coastal source disagreements retain precedence. A query with insufficient evidence can return the existing regional hint without a marine name. Newly issued IDs can acquire an existing marine prefix at points that previously had a coarse land hint. These corrections use the explicit per-feature parent in `src/data/marineRoutingParents.json`. At a passage between two seas, the parent is a routing convention. For example, both Turkish straits use the published Marmara Sea prefix when independent ocean evidence corrects a land hint, and Chesapeake Bay uses the North Atlantic prefix. The grid and packed cell do not change.

These geometries describe geographic names at their source map scales. Harbour approaches, tidal coastlines and navigational clearances require separate data.

The candidate polygon for Valparaíso Bay (MRGID 31694) had no area of intersection with the independent ocean geometry used for the physical check, so this release omits that candidate.

## Sources and reproduction

- **Natural Earth** supplies public-domain marine label areas, ocean geometry and minor islands. Natural Earth describes its marine labels as approximate. [Physical labels](https://www.naturalearthdata.com/downloads/10m-physical-vectors/10m-physical-labels/) · [Terms](https://www.naturalearthdata.com/about/terms-of-use/)
- **British Oceanographic Data Centre (2023)** supplies SeaVoX water-body extents v19, distributed by Flanders Marine Institute through Marine Regions under CC BY 4.0. The pinned Catalogue of Life mirror simplifies shapes. The source manifest documents the Turkish strait cut lines and the source Marmara Sea geometry. [Dataset DOI](https://doi.org/10.14284/590) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- **Flanders Marine Institute (VLIZ), Marine Regions Gazetteer**, supplies additional bay and inlet geometry under CC BY 4.0. AGID retains the supplied holes and multipart boundaries and adds display names, bounds and representative points. [Gazetteer](https://www.marineregions.org/gazetteer.php) · [Terms](https://www.marineregions.org/disclaimer.php) · [Pinned distribution](https://github.com/CatalogueOfLife/col-gazetteers/tree/74ee81272039daa301d883a6a2fa319410d76e63/mrgid)

Use Python 3 with GDAL/OGR, GEOS and NumPy. The source manifest pins the input checksums. The labels can be regenerated from the network or from a directory containing those inputs. The physical mask generator consumes the two checksum-pinned Natural Earth shapefiles listed in its header. Both generators emit their accompanying data shards alongside the manifest. The web build precaches these bundles for offline use.

```sh
python3 scripts/build-global-marine-labels.py
python3 scripts/build-physical-ocean-mask.py /path/to/natural-earth/10m_physical src/data/physicalOceanInterior.json
npm run verify:agid16
```

## Marine references

The reference map and CLI use **10 position characters / 6 sea-code characters**.
At 57° N, 3° E the display reads `0GRP5EKET3 / 1S0001`.

| Field | Example | Meaning |
| --- | --- | --- |
| Position | `0GRP5EKET3` | Existing ten-character AGID Base32 field, with unchanged cell geometry |
| Separator | `/` | Required between fields, with optional ASCII spaces |
| Sea code | `1S0001` | Hemisphere and ocean (1), feature type (1), serial (4) |

In the full map, open **Sea codes** in the layers menu to look up a water body by name or code. Selecting an entry locates its GeoNames representative point. A sea code on its own does not identify a specific grid cell.

The marine form omits the regional prefix, version character and checksum. Input is case-insensitive ASCII. Keep the slash to distinguish it from a checked AGID16. A valid-looking substitution can move a point within the same water body without detection. Confirm a critical location independently.

The map checks the pin and the decoded cell centre against its local water and land evidence. It excludes known inland waters and island holes. A coarse country hint can be overridden only with physical ocean evidence and an issued area match. The candidate list contains distinct codes whose areas cover both points. A unique match is shown automatically. For overlaps, select by code, even if several names coincide. The position alone is valid for marine cells and stays visible until a match is selected. A supplied code must match a candidate at the cell centre. Selecting a different area leaves the position unchanged.

`encodeAGID` and `encodeAGID16` retain their storage keys. Use `result.seaReference?.text ?? result.id` for display. `decodeSeaReference` returns the cell centre, position, selected code (possibly null) and candidates. The bare 12- and 16-character readers retain their original validation rules.

### Runtime data

The [build script](../scripts/build-sea-code-areas.py) joins the issued list to 28 Natural Earth v5.1.2 marine label features and the Celtic Sea polygon from SeaVoX v19 (MRGID 24208). It checks the Natural Earth input digest and reuses the packaged SeaVoX rings. These approximate display areas may differ from the IHO v3 areas in the separate download, especially at coasts and shared edges. They do not establish jurisdiction or navigable water.

```sh
python3 scripts/build-sea-code-areas.py
npm run verify:agid16
```

### Six-character sea codes

The [world marine registry](../data/marine-registry/) provides a separately downloadable name index and boundary database. Its six-character codes identify named water bodies. An AGID identifies a grid cell. The December 2026 registry contains 153,453 GeoNames records and 29 issued codes with indexed boundaries. Searching by coordinates returns every registered boundary covering the point, including shared edges. [Browse the issued codes](../data/marine-registry/issued_codes_20261213.csv).
