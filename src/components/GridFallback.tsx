import React, { useEffect, useRef, useState } from 'react';
import { encodeAGID, type AGIDResult } from '../lib/agid';
import { parseGridQuery, MAX_GRID_LATITUDE } from '../lib/gridFallback';
import { displayAGID } from '../lib/seaReference';
import { resolveInitialMapView } from '../lib/initialMapView';
import { APP_LANGUAGE_STORAGE_KEY } from '../lib/languageSettings';
import type { mountGrid } from '../lib/openLayersGrid';

type Grid = ReturnType<typeof mountGrid>;

function language() {
  try {
    return localStorage.getItem(APP_LANGUAGE_STORAGE_KEY) || 'ja';
  } catch {
    return 'ja';
  }
}

// No MapLibre refs, geocoder, address or account state. Coordinate and ID input
// remain available even when the optional OpenLayers chunk is unavailable.
export function GridFallback({
  unavailable,
  previous,
  retry,
}: {
  unavailable: boolean;
  previous?: AGIDResult | null;
  retry: (point: AGIDResult | null) => void;
}) {
  const [ja] = useState(() => language().startsWith('ja'));
  const [initial] = useState(() =>
    resolveInitialMapView({
      search: window.location.search,
      width: window.innerWidth,
      detailZoom: 19,
      timeZone: Intl.DateTimeFormat().resolvedOptions().timeZone,
      languages: navigator.languages,
    }),
  );
  const [selection, setSelection] = useState<{ point: AGIDResult; focus: boolean } | null>(() => {
    if (previous) return { point: previous, focus: true };
    if (!initial.shouldSelectInitialPoint) return null;
    // The camera clamps latitude for Mercator. Keep the actual pin even at the poles.
    const lat = Number(new URLSearchParams(window.location.search).get('lat'));
    if (Math.abs(lat) > 90) return null;
    return { point: encodeAGID(lat, initial.lng), focus: false };
  });
  const [query, setQuery] = useState('');
  const [invalid, setInvalid] = useState(false);
  const [roads, setRoads] = useState(false);
  const [tileError, setTileError] = useState(false);
  const [status, setStatus] = useState<'loading' | 'ready' | 'failed'>('loading');
  const [copied, setCopied] = useState<'ok' | 'failed' | null>(null);
  const target = useRef<HTMLDivElement>(null);
  const renderer = useRef<Grid | null>(null);

  useEffect(() => {
    let active = true;
    import('../lib/openLayersGrid')
      .then(({ mountGrid }) => {
        if (!active || !target.current) return;
        renderer.current = mountGrid(
          target.current,
          initial,
          (lat, lon) => {
            setInvalid(false);
            setQuery('');
            setSelection({ point: encodeAGID(lat, lon), focus: false });
          },
          () => setTileError(true),
        );
        setStatus('ready');
      })
      .catch(() => {
        if (active) setStatus('failed');
      });
    return () => {
      active = false;
      renderer.current?.dispose();
      renderer.current = null;
    };
  }, [initial]);
  useEffect(() => {
    renderer.current?.select(selection?.point ?? null, selection?.focus ?? false);
    setCopied(null);
  }, [selection, status]);
  useEffect(() => {
    renderer.current?.streets(roads);
  }, [roads, status]);

  const point = selection?.point;
  const label = point ? displayAGID(point) : '';
  const outside = point && Math.abs(point.lat) > MAX_GRID_LATITUDE;
  const button =
    'rounded-lg border border-slate-300 bg-white px-3 py-2 font-medium text-slate-800 hover:bg-slate-50';
  return (
    <main
      lang={ja ? 'ja' : 'en'}
      className="flex h-dvh flex-col overflow-auto bg-white text-sm text-slate-900"
    >
      <header className="flex flex-wrap items-center justify-between gap-2 px-4 py-3">
        <div>
          <h1 className="font-bold tracking-tight text-lg">AGID · 2D</h1>
          {unavailable && (
            <p role="status" className="text-slate-600">
              {ja
                ? 'WebGLを起動できないため、2Dに切り替えました。'
                : 'WebGL could not start. Switched to 2D.'}
            </p>
          )}
        </div>
        <button type="button" className={button} onClick={() => retry(point ?? null)}>
          {ja ? '通常地図を開く' : 'Open standard map'}
        </button>
      </header>
      <form
        className="flex gap-2 px-4 pb-3"
        onSubmit={(e) => {
          e.preventDefault();
          const found = parseGridQuery(query);
          setInvalid(!found);
          setSelection(found ? { point: found, focus: true } : null);
        }}
      >
        <input
          aria-label={ja ? 'AGID または緯度と経度' : 'AGID or latitude and longitude'}
          placeholder={ja ? 'AGID または 緯度, 経度' : 'AGID or latitude, longitude'}
          className="min-w-0 flex-1 rounded-lg border border-slate-300 px-3 py-2 text-base"
          aria-invalid={invalid}
          autoComplete="off"
          spellCheck={false}
          maxLength={100}
          value={query}
          onChange={(e) => {
            setQuery(e.target.value);
            setInvalid(false);
          }}
        />
        <button type="submit" className="rounded-lg bg-blue-700 px-5 font-bold text-white">
          {ja ? '表示' : 'Show'}
        </button>
      </form>
      {invalid && (
        <p className="px-4 pb-3 text-red-700" role="alert">
          {ja
            ? 'IDまたは座標を確認してください。例 43.0687, 141.3508'
            : 'Check the ID or coordinates. Example 43.0687, 141.3508'}
        </p>
      )}
      <div className="relative min-h-48 flex-1 bg-slate-100">
        <div
          className="absolute inset-0"
          tabIndex={0}
          role="region"
          ref={target}
          aria-label={
            ja
              ? '2D地図。矢印で移動、Enterで中心を選択'
              : '2D map. Arrow keys to pan, Enter to select center'
          }
        />
        {status !== 'ready' && (
          <p className="absolute inset-0 grid place-items-center px-6 text-center" role="status">
            {status === 'loading'
              ? ja
                ? '地図を読み込み中…'
                : 'Loading map…'
              : ja
                ? '地図を読み込めません。上の入力欄でIDと座標を変換できます。'
                : 'Map unavailable. Use the input above to convert IDs and coordinates.'}
          </p>
        )}
      </div>
      <section className="space-y-3 border-t border-slate-200 p-4 pb-[max(1rem,env(safe-area-inset-bottom))]">
        {status === 'ready' && (
          <label className="flex items-center gap-2 text-slate-700">
            <input
              type="checkbox"
              checked={roads}
              className="size-5"
              onChange={(e) => {
                setRoads(e.target.checked);
                setTileError(false);
              }}
            />
            {ja
              ? '背景地図を表示（表示範囲をOpenStreetMapに送信）'
              : 'Load background tiles from OpenStreetMap for this area'}
          </label>
        )}
        {roads && tileError && (
          <p role="status">
            {ja ? '背景地図の一部を取得できません。' : 'Some background tiles are unavailable.'}
          </p>
        )}
        <div aria-live="polite">
          {point ? (
            <>
              <div className="flex flex-wrap items-center gap-3">
                <output className="select-all font-mono text-xl font-semibold">{label}</output>
                <button
                  type="button"
                  className={button}
                  onClick={async () => {
                    try {
                      await navigator.clipboard.writeText(label);
                      setCopied('ok');
                    } catch {
                      setCopied('failed');
                    }
                  }}
                >
                  {copied === 'ok' ? (ja ? 'コピー済み' : 'Copied') : ja ? 'コピー' : 'Copy'}
                </button>
                {copied === 'failed' && (
                  <span>{ja ? 'IDを選択してコピーしてください。' : 'Select the ID to copy manually.'}</span>
                )}
              </div>
              <p className="mt-1 text-slate-700">
                {point.coordinateSource === 'cell'
                  ? ja
                    ? 'セル基準点'
                    : 'Cell reference'
                  : ja
                    ? '選択位置'
                    : 'Selected point'}{' '}
                {point.lat.toFixed(7)}, {point.lon.toFixed(7)}
              </p>
              {outside && <p>{ja ? 'この緯度は地図の表示範囲外です。' : 'Latitude outside map limits.'}</p>}
            </>
          ) : (
            status === 'ready' && (
              <p>
                {ja
                  ? '地図をタップするか、IDまたは座標を入力してください。'
                  : 'Tap the map or enter an ID or coordinates.'}
              </p>
            )
          )}
        </div>
      </section>
    </main>
  );
}
