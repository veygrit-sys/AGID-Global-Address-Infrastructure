// Imported only after a user requests 2D or the WebGL constructor fails.
import 'ol/ol.css';
import Map from 'ol/Map.js';
import View from 'ol/View.js';
import Feature from 'ol/Feature.js';
import Graticule from 'ol/layer/Graticule.js';
import TileLayer from 'ol/layer/Tile.js';
import VectorLayer from 'ol/layer/Vector.js';
import OSM from 'ol/source/OSM.js';
import VectorSource from 'ol/source/Vector.js';
import Point from 'ol/geom/Point.js';
import Polygon from 'ol/geom/Polygon.js';
import { fromLonLat, toLonLat } from 'ol/proj.js';
import { Circle, Fill, Stroke, Style } from 'ol/style.js';
import { MAX_GRID_LATITUDE } from './gridFallback';
import { getAdjacentAGIDCells, type AGIDResult } from './agid';

export function mountGrid(
  target: HTMLElement,
  initial: { lng: number; lat: number; zoom: number },
  pick: (lat: number, lon: number) => void,
  tileError: () => void,
) {
  const view = new View({
    center: fromLonLat([initial.lng, initial.lat]),
    zoom: initial.zoom + 1,
    maxZoom: 23,
    enableRotation: false,
    multiWorld: false,
  });
  const osm = new OSM();
  const streets = new TileLayer({ source: osm, visible: false });
  const lines = new Graticule({
    showLabels: true,
    strokeStyle: new Stroke({ color: '#48778b66', width: 1, lineDash: [4, 6] }),
  });
  const shapes = new VectorSource();
  const cells = new VectorLayer({ source: shapes });
  const map = new Map({ target, view, layers: [streets, lines, cells] });
  const key = (event: KeyboardEvent) => {
    if (event.key !== 'Enter' || event.target !== target) return;
    const [lon, lat] = toLonLat(view.getCenter()!);
    pick(lat, lon);
  };
  target.addEventListener('keydown', key);
  map.on('singleclick', (e) => {
    const [lon, lat] = toLonLat(e.coordinate);
    pick(lat, lon);
  });
  osm.on('tileloaderror', tileError);
  const edge = new Style({ stroke: new Stroke({ color: '#2563eb80', width: 1 }) });
  const current = new Style({
    stroke: new Stroke({ color: '#1d4ed8', width: 2 }),
    fill: new Fill({ color: '#2563eb30' }),
  });
  const dot = new Style({
    image: new Circle({
      radius: 6,
      fill: new Fill({ color: '#1d4ed8' }),
      stroke: new Stroke({ color: '#fff', width: 2 }),
    }),
    zIndex: 2,
  });

  return {
    streets(enabled: boolean) {
      streets.setVisible(enabled);
      lines.setVisible(!enabled);
    },
    select(point: AGIDResult | null, focus: boolean) {
      shapes.clear();
      if (!point || Math.abs(point.lat) > MAX_GRID_LATITUDE) return;
      const xy = fromLonLat([point.lon, point.lat]);
      if (focus) {
        view.setCenter(xy);
        view.setZoom(21);
      }
      const ring = (p: AGIDResult, style: Style) => {
        // Keep outlines continuous where adjacent cells wrap across 180°.
        const coords = p.polygon.map(([lon, lat]) =>
          fromLonLat([lon + Math.round((point.lon - lon) / 360) * 360, lat]),
        );
        const f = new Feature(new Polygon([coords]));
        f.setStyle(style);
        shapes.addFeature(f);
      };
      for (const n of getAdjacentAGIDCells(point)) ring(n.agid, edge);
      ring(point, current);
      const pin = new Feature(new Point(xy));
      pin.setStyle(dot);
      shapes.addFeature(pin);
    },
    dispose() {
      target.removeEventListener('keydown', key);
      osm.un('tileloaderror', tileError);
      map.dispose();
    },
  };
}
