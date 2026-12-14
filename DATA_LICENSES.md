# AGID Data License Index

Last updated: 2026-12-05

This file is the top-level entry point for AGID data-license handling. It
separates software licensing from geographic, postal, map, trade, carrier,
official-source, and other external datasets.

AGID source code and AGID-owned documentation are governed by the licenses
declared in `LICENSE`, `LICENSE_POLICY.md`, package manifests, or document
front matter. Third-party data is not automatically covered by those licenses.

## Büsingen administrative boundary

The Büsingen subset uses **Federal Office of Topography swisstopo**, swissBOUNDARIES3D
2026-01. The official CH and DE administrative areas were transformed to WGS84
and checked for complete, non-overlapping coverage of the local window.
Display the source credit with this boundary in maps and published or redistributed
data. The source archive, SHA-256 and attribution are recorded in the
[subset](src/data/buesingenBoundary.json). [Official terms of use](https://www.swisstopo.admin.ch/en/terms-of-use-free-geodata-and-geoservices)

## Global land country agreement grid

The offline grid uses public-domain Natural Earth v5.1.2 map units, disputed areas and rivers, the FieldMaps international USGS/LSIB 2025-07-29 administrative polygons, and GSHHG 2.3.7 full-resolution land and lake masks. The GSHHG-derived masks are distributed under LGPL v3 or later, © Paul Wessel and Walter H. F. Smith. The independent IANA and OurAirports validation fixtures are public domain. Input editions, attribution, build steps and validation are in the [country inference guide](docs/country-interior-quality.md). [GSHHG notice](scripts/data/national-island-points/licenses/GSHHG-LICENSE.txt) · [LGPL text](scripts/data/national-island-points/licenses/COPYING.LESSERv3)

## Regional coasts and islands

The Natural Earth Map Units and Ocean extracts use the public-domain 1:10m layers from natural-earth-vector v5.1.2. The Pearl River Delta land polygons use the public-domain USGS coastline edition of FieldMaps International ADM0 dated 2025-07-29. The manifests in both extracts record checksums and coverage. [Natural Earth terms](https://www.naturalearthdata.com/about/terms-of-use/) · [FieldMaps distributions](https://fieldmaps.io/data/adm0/)

## Worldwide islands and Japanese territorial display

The browser's island extracts use Natural Earth v5.1.2 and the FieldMaps USGS/LSIB public-domain edition. The Japanese shoreline extract is adapted from MLIT National Land Numerical Information, Administrative Areas N03 (2026), under CC BY 4.0. Sources, transformations, checksums and attribution are retained in each extract's manifest. The separately downloadable GSHHG full-resolution geometry is subject to LGPL and includes its license notices. [MLIT N03](https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-N03-2026.html) · [Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/) · [FieldMaps](https://fieldmaps.io/data/adm0/) · [High-resolution pack](docs/high-resolution-island-pack.md)

## Europe, the Mediterranean and overseas territories

The European continental and offshore extracts adapt Natural Earth v5.1.2 (public domain), FieldMaps international USGS/LSIB 2025-07-29 (public domain) and GSHHG full resolution 2.3.7, © Paul Wessel and Walter H. F. Smith (LGPL v3 or later). The source geometry transformations and input versions are recorded in the [regional guide](docs/europe-mediterranean-boundaries.md). [Natural Earth terms](https://www.naturalearthdata.com/about/terms-of-use/) · [FieldMaps](https://fieldmaps.io/data/adm0/) · [GSHHG notice](scripts/data/national-island-points/licenses/GSHHG-LICENSE.txt) · [LGPL](scripts/data/national-island-points/licenses/COPYING.LESSERv3)

The Bidasoa and Îles du Salut extracts adapt IGN BD TOPO® hydrography, coastal limits, place names and municipal geometry. Source feature identifiers and revision dates are included. © IGN, under Licence Ouverte 2.0. [BD TOPO](https://geoservices.ign.fr/bdtopo) · [Licence Ouverte](https://www.etalab.gouv.fr/licence-ouverte-open-licence/)

The Märket subdivision uses coordinates published in the Finland–Sweden boundary demarcation and a derived dry-ground mask. © ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium (CC BY 4.0). The mask selects and erodes the connected land component, then clips it to the administrative outline. [National Land Survey of Finland](https://www.maanmittauslaitos.fi/en/stateboundaries) · [ESA WorldCover data terms](https://esa-worldcover.org/en/data-access)

## Europe-wide frontier atlas

| Dataset | Attribution and reuse |
| --- | --- |
| Boundary lines and country sides | U.S. Department of State LSIB v11.4 of 24 February 2025, FieldMaps USGS/LSIB International of 29 July 2025, Natural Earth v5.1.2. Public-domain editions. Original lines have been quantized and indexed. Original administrative faces were clipped to local tiles. [LSIB](https://geodata.state.gov/geonetwork/srv/api/records/3bdb81a0-c1b9-439a-a0b1-85dac30c59b2) · [FieldMaps](https://fieldmaps.io/data/adm0/) · [Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/) |
| Neighbour inventory | GeoNames, CC BY 4.0. AGID cross-referenced neighbouring codes and applied the documented territory exceptions. [GeoNames](https://www.geonames.org/export/) · [Code inventory](scripts/data/europe-frontiers/scope.json) |
| Maritime lines | Flanders Marine Institute (2023). Maritime Boundaries Geodatabase, version 12. Selected bilateral lines are indexed with original IDs, designations and cited evidence. [Boundary polylines](https://doi.org/10.14284/632) · [Geodatabase](https://doi.org/10.14284/628) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| Treaty coordinates and joint administrative areas | Published coordinates from Canada, the Kingdom of Denmark and Greenland, Article 4 (2022), the French Republic and the Kingdom of the Netherlands, Annex A (2023), and the 2006 Finland–Sweden demarcation. Luxembourg ACT INSPIRE joint territory polygons, CC0. [Tartupaluk](https://www.retsinformation.dk/api/pdf/239124) · [Saint-Martin](https://zoek.officielebekendmakingen.nl/trb-2023-66.html) · [ACT](https://data.public.lu/en/datasets/inspire-annex-i-theme-administrative-units-condominium-2/) |
| Monaco coastline and administrative area | © OpenStreetMap contributors, via Geofabrik, 24 November 2026. The complete adapted Monaco database is separately available under ODbL 1.0. Coastline ways were polygonized and intersected with relation 1124039. [Adapted database](src/data/monaco-osm-shoreline.json) · [Original snapshot](https://download.geofabrik.de/europe/monaco-261124.osm.pbf) · [Attribution](https://www.openstreetmap.org/copyright) · [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) |

The atlas also indexes the national and cadastral extracts credited below, including an indexed copy of the separately downloadable Serbian ODbL line. [Feature provenance](src/data/europe-frontiers/sources.json) · [Scope, transformations and validation](docs/europe-frontier-atlas.md)

## European inland borders and exclaves

The administrative outlines are clipped, reprojected where necessary, rounded to seven decimal places and delta-encoded in distinct JSON files. The runtime compares the two editions at query time. Exact input datasets, retrieval URLs and transformation scripts are listed in the [inland border guide](docs/europe-complex-borders.md).

| Source | Credit and reuse terms |
| --- | --- |
| Vennbahn municipalities and holes | FPS Finance, General Administration of Patrimonial Documentation (GAPD), Belgian CadGIS, CC BY 4.0. The bundled snapshot retains a geometry, municipality key and revision for each of six municipalities. [Official record and terms](https://www.geo.be/catalog/details/63b98ade-71dc-11eb-8bf5-3448ed25ad7c?l=en) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| German state boundary and water surfaces | Land NRW, Geobasis NRW. DVG1 and INSPIRE ATKIS Basis-DLM physical hydrography are distributed under Datenlizenz Deutschland – Zero 2.0. [DVG1](https://www.opengeodata.nrw.de/produkte/geobasis/vkg/dvg/dvg1/) · [WFS terms](https://www.wfs.nrw.de/geobasis/wfs_nw_inspire-gewaesser-physisch_atkis-basis-dlm?SERVICE=WFS&REQUEST=GetCapabilities) · [License](https://www.govdata.de/dl-de/zero-2-0) |
| Austrian and Bavarian cadastral boundaries | © BEV 2026, VGD 2026-04-01, CC BY 4.0, transformed with the BEV GIS-Grid 2021. Datenquelle: Bayerische Vermessungsverwaltung – www.geodaten.bayern.de, ALKIS, CC BY 4.0. [BEV](https://doi.org/10.48677/2d7b8f24-deb9-42eb-82f2-c7c1c7ff7075) · [Bayern](https://www.ldbv.bayern.de/produkte/liegenschaftsinformationen/verwalt_grenzen.html) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| Bosnian detached polygon | geoBoundaries gbOpen BIH-ADM0-45210373, Wikimedia Commons, public domain per the release. [Source and license record](https://www.geoboundaries.org/api/current/gbOpen/BIH/ADM0/) |
| Serbian interior ring | © OpenStreetMap contributors, via Wambacher and geoBoundaries gbOpen SRB-ADM0-94879208. The complete separately distributed adapted database is available under ODbL 1.0. [Download the derivative database](src/data/europe-border-surveys/medjurecje-srb.json) · [Source and license record](https://www.geoboundaries.org/api/current/gbOpen/SRB/ADM0/) · [OSM attribution](https://www.openstreetmap.org/copyright) · [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) |
| Water-class masks and other physical layers | © ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium, CC BY 4.0. Water pixels were extracted, eroded and vectorized. The GSHHG 2.3.7 layers are distributed under LGPL v3 or later. [ESA terms](https://esa-worldcover.org/en/data-access) · [GSHHG notice](scripts/data/national-island-points/licenses/GSHHG-LICENSE.txt) · [LGPL](scripts/data/national-island-points/licenses/COPYING.LESSERv3) |

## United States and Canada shoreline extracts

The regional shoreline, North Rock and cross-border lake island extracts use the following sources. The regional guide describes their coverage, survey control points and reproducible builds. [US and Canadian shorelines](docs/us-canada-shorelines.md)

| Source | Credit and terms |
| --- | --- |
| GSHHG 2.3.7 full resolution | Paul Wessel and Walter H. F. Smith. GSHHG geometry derivatives, including the generalized-shoreline exclusion in the North Rock extract, are available under the GNU Lesser General Public License. [GSHHG notice](scripts/data/national-island-points/licenses/GSHHG-LICENSE.txt) · [LGPL text](scripts/data/national-island-points/licenses/COPYING.LESSERv3) |
| FieldMaps international USGS/LSIB edition, 2025-07-29 | Public-domain administrative geometry from FieldMaps. [Dataset and source editions](https://fieldmaps.io/data/adm0/) |
| Statistics Canada 2021 Census cartographic boundaries | Adapted from Statistics Canada, 2021 Census Boundary Files, provinces and territories. This does not constitute an endorsement by Statistics Canada of this product. [Statistics Canada Open Licence](https://www.statcan.gc.ca/en/terms-conditions/open-licence) |
| Ontario Hydro Network – Waterbody | Contains information licensed under the [Open Government Licence – Ontario](https://www.ontario.ca/page/open-government-licence-ontario). Ontario Ministry of Natural Resources. [Source layer](https://ws.lioservices.lrc.gov.on.ca/arcgis2/rest/services/LIO_OPEN_DATA/LIO_Open01/MapServer/25) |
| Great Lakes Islands (International) | Ontario Ministry of Natural Resources © King’s Printer for Ontario, 2023. Contains information licensed under the Open Government Licence – Ontario. [Dataset](https://geohub.lio.gov.on.ca/datasets/lio::great-lakes-islands-international) · [Licence](https://www.ontario.ca/page/open-government-licence-ontario) |
| TIGER/Line 2025 Area Hydrography | Source: U.S. Census Bureau, 2025 TIGER/Line Shapefiles. The extracts have been modified by AGID. [Area Hydrography](https://www2.census.gov/geo/tiger/TIGER2025/AREAWATER/) · [Documentation](https://www.census.gov/programs-surveys/geography/technical-documentation/complete-technical-documentation/tiger-geo-line.html) |
| CanVec 1:50,000 New Brunswick Land and Hydro (2019 release) | Natural Resources Canada. Contains information licensed under the Open Government Licence – Canada. [Land archive](https://ftp.maps.canada.ca/pub/nrcan_rncan/vector/canvec/shp/Land/canvec_50K_NB_Land_shp.zip) · [Hydro archive](https://ftp.maps.canada.ca/pub/nrcan_rncan/vector/canvec/shp/Hydro/canvec_50K_NB_Hydro_shp.zip) · [Licence](https://open.canada.ca/en/open-government-licence-canada/) |
| US–Canada digital boundary v1.3, sections 11, 13 and 20 | © International Boundary Commission. Contains information licensed under the Open Government Licence – Canada. AGID uses the cartographic line to locate land on each side of the border. [Dataset](https://www.internationalboundarycommission.org/en/maps-coordinates/coordinates.php) · [Archive with Canadian and US metadata](https://www.internationalboundarycommission.org/uploads/shapefile/us-canada-boundary-v1-3.zip) · [Licence](https://open.canada.ca/en/open-government-licence-canada) |
| National Hydro Network (NHN), work unit 05NFC00 v2.0 | Natural Resources Canada. Contains information licensed under the Open Government Licence – Canada. AGID joins the Metigoshe island pieces along their shared administrative edge and intersects the resulting island and lake polygons with US hydrography. [Dataset](https://open.canada.ca/data/dataset/a4b190fe-e090-4e6d-881e-b87956c07977) · [Work unit archive](https://ftp.maps.canada.ca/pub/nrcan_rncan/vector/geobase_nhn_rhn/shp_en/05/nhn_rhn_05nfc00_shp_en.zip) · [Licence](https://open.canada.ca/en/open-government-licence-canada) |
| National Hydrography Dataset (NHD), Lake Memphremagog and Lake Metigoshe waterbodies | U.S. Geological Survey, U.S. public domain. AGID extracts lake surfaces and island rings from the high-resolution waterbody layer (object IDs 2771880 and 2166435). [Dataset](https://www.usgs.gov/national-hydrography/national-hydrography-dataset) · [Source layer](https://hydro.nationalmap.gov/arcgis/rest/services/nhd/MapServer/12) · [USGS terms](https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits) |

The Québec Commission de toponymie entry verifies the name and transboundary extent of Île de la Province. The USDA Farm Service Agency’s public-domain National Agriculture Imagery Program imagery from 2019, 2022 and 2023 was consulted to evaluate the northern shallows of Lake Metigoshe. The extract links these verification records and derives its geometry from the three datasets listed above. [Québec gazetteer](https://toponymie.gouv.qc.ca/ct/ToposWeb/Fiche.aspx?no_seq=141213) · [NAIP imagery service and credits](https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPImagery/ImageServer) · [2023 acquisition](https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPImagery/ImageServer/117792)

## Detailed Canadian island extracts

AGID clips official island outlines to the land and water evidence listed in each window. The regional guide identifies the local areas, adaptations and reproduction commands. [Canadian small islands and channels](docs/canadian-small-islands.md)

| Dataset | Credit and terms |
| --- | --- |
| Freshwater Atlas – Islands, marine features | Province of British Columbia, GeoBC. Contains information licensed under the Open Government Licence – British Columbia. [Source](https://open.canada.ca/data/dataset/4483aeea-df26-4b83-a565-934c769e74de) · [Licence](https://www2.gov.bc.ca/gov/content/data/open-data/open-government-licence-bc) |
| Canadian Geographical Names Database | Natural Resources Canada. Contains information licensed under the Open Government Licence – Canada. The extracts retain the version of the selected island geometry in each build script. [Database](https://natural-resources.canada.ca/maps-tools-publications/tools-applications/canadian-geographical-names-database) · [Licence](https://open.canada.ca/en/open-government-licence-canada) |
| CanVec, 1:50,000 hydrographic features | Natural Resources Canada. Contains information licensed under the Open Government Licence – Canada. AGID extracts permanent marine water polygons for the Hudson Bay and James Bay windows. [Source files](https://ftp.maps.canada.ca/pub/nrcan_rncan/vector/canvec/) · [Licence](https://open.canada.ca/en/open-government-licence-canada) |
| ArcticDEM mosaics v4.1 | Porter et al. (2023), Polar Geospatial Center and Byrd Polar and Climate Research Center. AGID compares terrain with nearby marine elevations in two Arctic windows. The dataset is distributed on the AWS Registry of Open Data under CC BY 4.0. [Mosaic dataset](https://doi.org/10.7910/DVN/3VDC4W) · [Registry and licence](https://registry.opendata.aws/pgc-arcticdem/) · [Acknowledgements](https://www.pgc.umn.edu/guides/user-services/acknowledgement-policy/) |
| ADMIN EXPRESS COG, commune 97502 | © IGN France. Selected Saint-Pierre coastal polygons are clipped and intersected with physical land evidence. [Source](https://geoservices.ign.fr/adminexpress) · [Licence Ouverte 2.0](https://www.data.gouv.fr/pages/legal/licences/etalab-2-0) |

The Ontario, International Boundary Commission, Statistics Canada and U.S. Census sources are credited in the United States and Canada table above. The ESA WorldCover and Copernicus DEM credits and terms below also apply to the Canadian extracts that use these products. Each survey records the editions it used.

## United States–Mexico border and Central America

The local geography extracts distinguish land cover, water and administrative boundaries. The [regional guide](docs/mesoamerican-geography.md) lists the sites, source editions and reproduction commands.

| Source | Credit and transformations |
| --- | --- |
| ESA WorldCover 10 m 2020 v100 and 2021 v200 | © ESA WorldCover project 2020 / Contains modified Copernicus Sentinel data (2020) processed by ESA WorldCover consortium. © ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium. AGID derives local land and water polygons from selected land-cover classes. Zanaga et al., [2020 dataset](https://doi.org/10.5281/zenodo.5571936) and [2021 dataset](https://doi.org/10.5281/zenodo.7254221). [Product terms](https://esa-worldcover.org/en/data-access) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| FieldMaps International ADM0, USGS coastline / LSIB, 2025-07-29 | FieldMaps, U.S. Department of State, U.S. Geological Survey. Public domain. AGID extracts local country boundaries and clips selected land polygons to physical evidence. [Source and terms for the USGS edition](https://fieldmaps.io/data/adm0/) |
| JRC Global Surface Water occurrence v1.4 (1984–2021) | Source: EC JRC/Google. AGID uses local Landsat water-occurrence pixels to screen land and water classes. Pekel, Cottam, Gorelick & Belward (2016), [High-resolution mapping of global surface water and its long-term changes](https://doi.org/10.1038/nature20584). [Copernicus terms and attribution](https://global-surface-water.appspot.com/download) · [v1.4 product and terms](https://developers.google.com/earth-engine/datasets/catalog/JRC_GSW1_4_GlobalSurfaceWater) |
| Costa Rica COD-AB v01, national boundary | Costa Rica National Statistics Office and UN OCHA FIS/HDX. Boundary geometry from 21 June 2022, reviewed 6 December 2024. AGID intersects the national polygon with the FieldMaps administrative line and land evidence. [HDX dataset](https://data.humdata.org/dataset/cod-ab-cri) · [CC BY 3.0 IGO](https://creativecommons.org/licenses/by/3.0/igo/) |
| USIBWC United States–Mexico International Boundary (US_MexicoIB) | International Boundary and Water Commission, United States and Mexico; National Institute of Geography and Statistics, Mexico; United States Geological Survey. The feature metadata identify this as public-domain information with public use and no access or use constraint. AGID extracts the local cartographic segments to cut the independently mapped land at each crossing. [USIBWC feature source](https://gisserver.ibwc.gov/agsserver/rest/services/USIBWCPublic/US_MexicoIB/FeatureServer/0) · [Layer credits and terms](https://gisserver.ibwc.gov/agsserver/rest/services/USIBWCPublic/US_MexicoIB/FeatureServer/0/metadata) · [Agency GIS information](https://www.ibwc.gov/gis-program/) |
| National Hydrography Dataset (NHD) | U.S. Geological Survey, public domain. AGID extracts local water features for comparison with satellite land-cover classes. [USGS NHD](https://www.usgs.gov/national-hydrography/national-hydrography-dataset) · [USGS copyright and credits](https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits) |
| GSHHG 2.3.7, full resolution | Paul Wessel and Walter H. F. Smith. AGID extracts physical island geometry. The derived GSHHG shoreline data are distributed under the GNU Lesser General Public License. [GSHHG](https://www.soest.hawaii.edu/pwessel/gshhg/) · [Source notice](scripts/data/national-island-points/licenses/GSHHG-LICENSE.txt) · [LGPL text](scripts/data/national-island-points/licenses/COPYING.LESSERv3) |

## South American border and island extracts

The regional JSON files include modified ESA WorldCover 2020 v100 and 2021 v200 land-cover pixels converted to local land and water polygons. Country and island geometries also draw on FieldMaps International ADM0 (USGS/LSIB, 2025-07-29) and GSHHG 2.3.7. The Andean extracts and the Fernando de Noronha extract also use JRC Global Surface Water occurrence v1.4 (1984–2021). The credits, release links and redistribution terms for these shared datasets appear in the preceding table. Each extract identifies the source editions and adaptations for its individual windows. [South American coverage, verification and build instructions](docs/south-american-geography.md) · [ESA WorldCover attribution](https://esa-worldcover.org/en/data-access) · [FieldMaps USGS source](https://fieldmaps.io/data/adm0/) · [GSHHG licence](scripts/data/national-island-points/licenses/GSHHG-LICENSE.txt)

The Tabatinga and Santana do Livramento municipal polygons come from the Instituto Brasileiro de Geografia e Estatística (IBGE), Malha Municipal Digital. These polygons are adapted to retain agreement with FieldMaps on dry urban land. IBGE distributes the grid and derived data under a licence compatible with CC BY 4.0 and describes its role as a statistical representation of the boundary. [Municipal grid](https://www.ibge.gov.br/geociencias/organizacao-do-territorio/malhas-territoriais/15774-malhas.html) · [IBGE usage terms, p. 8](https://www.ibge.gov.br/biblioteca/visualizacao/livros/liv102152.pdf) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## African border, river and island extracts

The African mainland files adapt Natural Earth v5.1.2 and the public-domain FieldMaps USGS/LSIB edition of 2025-07-29. The selected river and Lake Malawi windows contain modified ESA WorldCover 2020 v100 and 2021 v200 data under CC BY 4.0. The island shoreline extracts derived from GSHHG 2.3.7 are available under the GNU Lesser General Public License, with source, licence text and credits in the table above. Each detailed window records its source editions, attribution and links. [Coverage and regeneration](docs/african-borders-and-islands.md) · [ESA WorldCover attribution](https://esa-worldcover.org/en/data-access) · [GSHHG source notice](scripts/data/national-island-points/licenses/GSHHG-LICENSE.txt)

Argentina’s Instituto Geográfico Nacional (IGN), *Límite internacional*, features 40604 and 40669, supplies the cartographic lines used on Tierra del Fuego and Martín García. The source layer permits use with appropriate credit to the Instituto Geográfico Nacional de la República Argentina. AGID extracts portions of the lines and combines them with physical land polygons. [IGN geoservices](https://www.ign.gob.ar/NuestrasActividades/InformacionGeoespacial/ServiciosOGC) · [Layer metadata and use terms](https://www.ign.gob.ar/capas-sig/metadata/linea_de_limite_FA004.pdf)

The Oyapock bridge exclusion uses the Institut national de l’information géographique et forestière (IGN France) BD TOPO® survey line for *Pont de l’Oyapock*, feature `CONSLINE0000001371313056`, dated 2024-03-13. AGID removes the area around the line from its two-dimensional land and water evidence. Source: IGN, BD TOPO®, Licence Ouverte / Open Licence 2.0. [BD TOPO®](https://geoservices.ign.fr/bdtopo) · [IGN RGE licence metadata](https://www.data.gouv.fr/datasets/referentiel-a-grande-echelle-rge) · [Licence Ouverte 2.0](https://www.data.gouv.fr/pages/legal/licences/etalab-2-0)

Copernicus GLO-30 Public is used in the Fernando de Noronha extract to compare mapped dry land and sea with surface elevation. The resulting polygons are produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30. Redistributions incorporating this extract must retain the notices and meet Article 6 of the GLO-30 Public licence. [Product credits](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM) · [GLO-30-F licence, pp. 22–24](https://dataspace.copernicus.eu/sites/default/files/media/files/2025-06/copernicus_contributing_mission_data_access_v2_cop_dem_licenses.pdf)

## Caribbean and United States island extracts

Each window records the source surveys used to identify the island interior, its region, and the adjacent water. The guide lists the study areas and the reproducible transformations. [Caribbean and United States island survey guide](docs/caribbean-us-islands.md)

- The U.S. coastal, inland and territorial extracts include adapted U.S. Census Bureau TIGER/Line 2025 hydrography. NOAA Office of Coast Survey ENC Direct to GIS, chart US5NYCDF, supplies the surveyed bridge polygon excluded from the water surface at Ellis Island. [U.S. Census Bureau](https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.html) · [NOAA ENC Direct to GIS](https://nauticalcharts.noaa.gov/data/gis-data-and-services.html)
- The French Caribbean extracts use IGN France ADMIN EXPRESS COG and BD TOPO® geometries, adapted under Licence Ouverte 2.0. The source credits for Natural Earth, FieldMaps ADM0 (USGS/LSIB), ESA WorldCover, JRC Global Surface Water, and Copernicus GLO-30 above apply to the windows that use them. [IGN](https://geoservices.ign.fr/) · [Licence Ouverte 2.0](https://www.data.gouv.fr/pages/legal/licences/etalab-2-0)
- The Midway Atoll coastline derives from GSHHG 2.3.7 by Paul Wessel and Walter H. F. Smith. AGID intersects it with historical water occurrence and elevation to retain supported land and water interiors. The GSHHG-derived data retain their LGPL terms. [GSHHG notice](scripts/data/national-island-points/licenses/GSHHG-LICENSE.txt) · [LGPL text](scripts/data/national-island-points/licenses/COPYING.LESSERv3)

The detailed North American and Caribbean polygon extracts adapt the TIGER/Line 2025 area hydrography and roads, the U.S. Fish and Wildlife Service National Wetlands Inventory (marine and estuarine intertidal polygons), Ontario Great Lakes Islands and Ontario Hydro Network, and both ESA WorldCover editions credited above. The Mexican extracts adapt INEGI's December 2025 Marco Geoestadístico and use GeoNames locality records to identify two named lagoons. Each window lists the actual inputs and attribution. [U.S. Fish and Wildlife Service wetlands data](https://www.fws.gov/program/national-wetlands-inventory/download-state-wetlands-data) · [INEGI terms](https://www.inegi.org.mx/inegi/terminos.html) · [GeoNames licence](https://www.geonames.org/export/) · [Extracts and reproduction instructions](docs/north-america-caribbean-polygon-quality.md)

## Oceania island, lagoon and inland-water polygons

AGID derives local geometries from the following inputs. Each window records its editions, adaptations, evidence and attribution. The WorldCover, EC JRC, FieldMaps and Copernicus WorldDEM-30 notices above apply to the extracts using those sources. [Oceania coverage and reproduction guide](docs/oceania-polygon-quality.md)

| Data | Source and reuse information |
| --- | --- |
| Australian coastal islands and inland waters | © Commonwealth of Australia (Geoscience Australia) 2016. Adapted under CC BY 4.0. The two high-tide shoreline editions used near Dyer and Wallace islands are credited to the Western Australian Department of Primary Industries and Regional Development and Landgate (DPIRD-094, CC BY 4.0). [Geoscience Australia](https://services.ga.gov.au/gis/rest/services/) · [WA data catalogue](https://catalogue.data.wa.gov.au/dataset/high-resolution-national-high-tide-coastline-history-dpird-094) |
| New Zealand Topo50 | Source: LINZ Data Service, licensed for reuse under CC BY 4.0. The coastline and island polygon extracts are modified from data distributed by the Department of Conservation. [LINZ Topo50 coastlines and islands](https://data.linz.govt.nz/layer/51153-nz-coastlines-and-islands-polygons-topo-150k/) |
| Hansen Global Forest Change 2024 v1.12 | Hansen/UMD/Google/USGS/NASA. Hansen et al. (2013), “High-Resolution Global Maps of 21st-Century Forest Cover Change,” Science 342, 850–853, doi:10.1126/science.1244693. Native land/water mask and tree-cover subsets are intersected with WorldCover. [Data and CC BY 4.0 terms](https://storage.googleapis.com/earthenginepartners-hansen/GFC-2024-v1.12/download.html) |
| NOAA ETOPO 2022 | NOAA National Centers for Environmental Information, 2022. ETOPO 2022 15 Arc-Second Global Relief Model. Modified local bathymetric subsets corroborate deep offshore water. [Dataset](https://doi.org/10.25921/fd45-gt74) |
| Micronesian coastal and reef surveys distributed by PacIOOS | USAID 2017 Marshall Islands conservation targets, SPC/GEM and USGS 2016 FSM shoreline, and Conservation Society of Pohnpei 2016 reef targets. PacIOOS metadata allows use and redistribution, disclaims warranties and advises against legal use. The derived polygons preserve source attribution. [Marshall Islands reef targets](https://www.pacioos.hawaii.edu/metadata/mh_mgd_all_conservtarg_reefs.html) · [FSM shoreline](https://www.pacioos.hawaii.edu/metadata/fm_spcusgs_all_shoreline.html) · [FSM reef targets](https://www.pacioos.hawaii.edu/metadata/fm_ej_all_conservtarg_reefveg.html) |
| Palau shallow-water habitat and shoreline | NOAA National Centers for Coastal Ocean Science. Source metadata lists no access constraints and specifies “Not for navigation”. [Shoreline](https://www.fisheries.noaa.gov/inport/item/39063) · [Benthic habitats](https://www.fisheries.noaa.gov/inport/item/39425) |

## Canonical Policy

- Detailed policy: `docs/data-licenses.md`
- License split and open-core policy: `LICENSE_POLICY.md`
- Security boundary: `docs/agid-security.md`
- Standard boundary: `docs/agid-standard.md`

## Source Categories

| Category | Handling rule |
| --- | --- |
| OpenStreetMap-derived data | Preserve ODbL attribution and share-alike obligations where applicable. |
| Government open data | Follow each government or agency license, attribution, and redistribution term. |
| Postal authority data and APIs | Use under source terms; do not imply official deliverability unless supported by the source. |
| Open geographic datasets | Preserve license, citation, version, and redistribution limits. |
| Space agency and Earth-observation datasets | Preserve mission, product, and provider terms; do not bundle uncertain data as redistributable. |
| Trade, tariff, customs, and carrier data | Keep terms and allowed-use metadata separate from AGID software. |
| Commercial or restricted sources | Do not bundle into public data packs unless redistribution is explicitly allowed. |

## Address OSS Stack

The operational catalog is defined in
'src/lib/openSourceAddressStack.ts' and explained in
'docs/open-source-address-stack.md'.

| Component | Handling rule |
| --- | --- |
| libpostal | MIT software; keep model and training-data provenance separate. Use only through the loopback-only sidecar for private address text. |
| Photon | Apache-2.0 software; preserve ODbL attribution and obligations for OSM-derived indexes. |
| Pelias | MIT software and an optional self-hosted geocoder; record every imported dataset license independently. |
| Overture Addresses | Treat as a versioned, source-specific, license-gated dataset. Do not treat alpha address IDs as stable AGIDs. |

## Required Manifest Fields

Every redistributable AGID data pack should include a manifest with:

- `source_id`
- `source_name`
- `source_url`
- `provider`
- `coverage_region`
- `license_or_terms`
- `retrieved_at` or `source_version`
- `redistribution_status`
- `allowed_use`
- `transformed_fields`
- `freshness`
- `confidence_notes`

## Default Rule

When license or redistribution status is unclear, the source may be referenced
as an evidence candidate, but it must not be bundled in a redistributable data
pack. In code and manifests, unclear sources should resolve to:

```text
License review required before redistribution
```

This status is compatible with research and source discovery. It is not a claim
that the data can be redistributed.

## World marine registry (2026-12-13)

The [offline marine registry](data/marine-registry/) contains GeoNames names, aliases and representative points (CC BY 4.0), ocean matches derived from Flanders Marine Institute's *Global Oceans and Seas*, v1 (CC BY 4.0), and lake matches from Natural Earth (public domain). The 29 selected, compressed and indexed IHO v3 boundary geometries and their derivatives are licensed separately under **CC BY-NC-SA 4.0**. The archive includes source editions, attribution, modifications and terms. [GeoNames](https://www.geonames.org/export/) · [GOaS v1](https://doi.org/10.14284/542) · [Natural Earth lakes](https://www.naturalearthdata.com/downloads/10m-physical-vectors/10m-lakes/) · [IHO Sea Areas v3](https://doi.org/10.14284/323) · [Boundary licence](https://creativecommons.org/licenses/by-nc-sa/4.0/)

The map and CLI index in [seaCodeAreas.json](src/data/seaCodeAreas.json) associates 29 [issued codes](data/marine-registry/issued_codes_20261213.csv) and GeoNames names and IDs (CC BY 4.0) with 28 [Natural Earth marine label areas](https://www.naturalearthdata.com/downloads/10m-physical-vectors/10m-physical-labels/) (public domain) and the existing [SeaVoX v19 Celtic Sea feature](https://www.marineregions.org/gazetteer.php?p=details&id=24208) (British Oceanographic Data Centre, 2023, CC BY 4.0). The [builder](scripts/build-sea-code-areas.py) groups polygons, indexes bounds and references shared rings. IHO v3 geometry remains in the separate download.
