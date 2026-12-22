import tailwindcss from '@tailwindcss/vite';
import react from '@vitejs/plugin-react';
import path from 'path';
import { defineConfig, loadEnv } from 'vite';
import { VitePWA } from 'vite-plugin-pwa';
import { localIslandPackPlugin } from './scripts/local-island-pack-plugin';

function manualVendorChunk(id: string) {
  const normalizedId = id.replace(/\\/g, '/');

  // Keep independently versioned boundary extracts cacheable across app-only changes.
  const marineRings = normalizedId.match(/\/src\/data\/global-marine-labels\/rings-(\d+)\.json$/);
  if (marineRings) return 'geography-marine-rings-' + marineRings[1];
  const physicalRows = normalizedId.match(/\/src\/data\/physical-ocean-interior\/(north|south)-rows\.json$/);
  if (physicalRows) return 'geography-ocean-interior-' + physicalRows[1];
  if (normalizedId.endsWith('/src/data/physicalOceanInterior.json')) return 'geography-ocean-interior';
  const polygonDetail = normalizedId.match(/\/src\/data\/(naLakes|naMexico|naEstuary|caribbean|caribbeanAntilles|oceania(?:Australasia|Melanesia|Micronesia|Polynesia|IslandLakes))PolygonDetail\.json$/);
  if (polygonDetail) return `geography-${polygonDetail[1]}-polygon-detail`;
  const reviewedRegion = normalizedId.match(/\/src\/data\/(africanBorderRivers|usMexico|northernCentralAmerica|southernCentralAmerica|southAmerica(?:North|South|Andes|Offshore)|canada(?:Arctic|Atlantic|Freshwater|Hudson|Pacific)|us(?:AtlanticIslands|PacificIslands|PacificTerritories)|(?:caribbeanTerritorial|lesserAntilles|greaterAntilles)Islands)Reviewed\.json$/);
  if (reviewedRegion) return `geography-${reviewedRegion[1]}-reviewed`;
  if (normalizedId.endsWith('/src/data/usCanadaDividedLakeIslands.json')) return 'geography-us-canada-divided-lake-islands';
  if (normalizedId.endsWith('/src/data/pearlRiverDelta.json')) return 'geography-pearl-delta';
  const countryInterior = normalizedId.match(/\/src\/data\/country-interiors\/rows-(\d+)\.json$/);
  if (countryInterior) return 'geography-country-interior-' + countryInterior[1];
  const frontier = normalizedId.match(/\/src\/data\/europe-frontier(?:s|-sides)\/((?:lines|sides)-\d+)\.json$/);
  if (frontier) return 'geography-frontier-' + frontier[1];
  const islandPart = normalizedId.match(/\/src\/data\/(global-islands|minorIslands|territorial-exclaves|african-frontiers|african-islands|us-canada-shorelines|europe-shorelines|europe-overview|europe-border-surveys)\/([a-zA-Z0-9-]+)\.json$/);
  if (islandPart) return `geography-${islandPart[1]}-${islandPart[2]}`;
  if (normalizedId.endsWith('/src/data/japaneseRemoteIslands.json')) return 'geography-japanese-remote-islands';
  if (normalizedId.endsWith('/src/data/japaneseIslandView.json')) return 'geography-japanese-islands';
  if (normalizedId.endsWith('/src/data/islandBorderReview.json')) return 'geography-island-border-review';
  if (normalizedId.endsWith('/src/data/disputedIslandGeometry.json')) return 'geography-island-disputes';
  if (normalizedId.endsWith('/src/data/countryMapUnits.json')) return 'geography-map-units';

  if (!normalizedId.includes('/node_modules/')) return undefined;

  if (
    normalizedId.includes('/react/') ||
    normalizedId.includes('/react-dom/') ||
    normalizedId.includes('/scheduler/')
  ) {
    return 'vendor-react';
  }

  if (normalizedId.includes('/maplibre-gl/')) return 'vendor-maplibre';
  if (normalizedId.includes('/pmtiles/')) return 'vendor-pmtiles';
  if (normalizedId.includes('/ol/')) return 'vendor-openlayers';

  if (normalizedId.includes('/html5-qrcode/')) {
    return 'vendor-qr-scanner';
  }

  if (normalizedId.includes('/qrcode.react/')) {
    return 'vendor-qr-display';
  }

  if (normalizedId.includes('/@turf/')) return 'vendor-geo-turf';
  if (normalizedId.includes('/open-location-code/')) return 'vendor-geo-code';
  if (
    normalizedId.includes('/geokdbush/') ||
    normalizedId.includes('/kdbush/') ||
    normalizedId.includes('/ngraph.') ||
    normalizedId.includes('/minisearch/')
  ) {
    return 'vendor-search';
  }

  if (normalizedId.includes('/dexie/')) {
    return 'vendor-storage';
  }

  if (normalizedId.includes('/opencc-js/')) return 'vendor-language-opencc';
  if (normalizedId.includes('/pinyin-pro/')) return 'vendor-language-pinyin';
  if (normalizedId.includes('/franc-min/')) return 'vendor-language-detect';
  if (normalizedId.includes('/cldr-core/') || normalizedId.includes('/cldr-localenames-modern/')) return 'vendor-language-cldr';
  if (normalizedId.includes('/yaml/')) return 'vendor-yaml';
  if (normalizedId.includes('/lucide-react/')) return 'vendor-icons';
  if (normalizedId.includes('/file-saver/')) return 'vendor-export';
  if (normalizedId.includes('/viem/') || normalizedId.includes('/wagmi/') || normalizedId.includes('/@tanstack/')) return 'vendor-web3';
  if (normalizedId.includes('/snarkjs/')) return 'vendor-zk';
  if (normalizedId.includes('/@google/genai/')) return 'vendor-ai';

  return 'vendor-misc';
}

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, '.', '');
  return {
    plugins: [
      localIslandPackPlugin(process.env.AGID_ISLAND_PACK_PATH || env.AGID_ISLAND_PACK_PATH,
        process.env.AGID_ISLAND_PACK_PYTHON || env.AGID_ISLAND_PACK_PYTHON),
      react(),
      tailwindcss(),
      VitePWA({
        registerType: 'prompt',
        injectRegister: null,
        includeAssets: ['agid-logo.png', 'agid-logo.jpg', 'pwa-icon.svg'],
        manifest: {
          id: '/',
          name: 'AGID - Absolute Grid Identity',
          short_name: 'AGID',
          description:
            'A deterministic global grid ID system for address, maritime, and location intelligence.',
          lang: 'en',
          dir: 'ltr',
          theme_color: '#0f172a',
          background_color: '#0f172a',
          display: 'standalone',
          display_override: ['window-controls-overlay', 'standalone', 'browser'],
          orientation: 'any',
          scope: '/',
          start_url: '/',
          categories: ['maps', 'navigation', 'utilities', 'productivity'],
          icons: [
            {
              src: '/agid-logo.png',
              sizes: '192x192',
              type: 'image/png',
              purpose: 'any maskable',
            },
            {
              src: '/agid-logo.png',
              sizes: '512x512',
              type: 'image/png',
              purpose: 'any maskable',
            },
            {
              src: '/pwa-icon.svg',
              sizes: 'any',
              type: 'image/svg+xml',
              purpose: 'any',
            },
          ],
          shortcuts: [
            {
              name: 'POS',
              short_name: 'POS',
              description: 'Open the AGID POS handoff surface.',
              url: '/pos',
              icons: [{ src: '/pwa-icon.svg', sizes: 'any', type: 'image/svg+xml' }],
            },
            {
              name: 'Field Handoff',
              short_name: 'Field',
              description: 'Open the offline-capable field handoff surface.',
              url: '/field',
              icons: [{ src: '/pwa-icon.svg', sizes: 'any', type: 'image/svg+xml' }],
            },
            {
              name: 'Address Portal',
              short_name: 'Portal',
              description: 'Open the address portal.',
              url: '/portal',
              icons: [{ src: '/pwa-icon.svg', sizes: 'any', type: 'image/svg+xml' }],
            },
          ],
        },
        workbox: {
          cleanupOutdatedCaches: true,
          clientsClaim: true,
          globPatterns: ['**/*.{js,css,html,ico,png,svg,webmanifest,woff2}'],
          globIgnores: [
            'assets/[A-Z][A-Z]*-*.js', 'assets/geography-frontier-*.js',
            'assets/vendor-openlayers-*.{js,css}', 'assets/openLayersGrid-*.{js,css}',
          ],
          navigateFallback: '/index.html',
          navigateFallbackDenylist: [/^\/api\//, /^\/embed(?:\/|$)/],
          maximumFileSizeToCacheInBytes: 6 * 1024 * 1024,
          runtimeCaching: [
            {
              // Cache the optional renderer after first use, without downloading it on install.
              urlPattern: /\/assets\/(?:vendor-openlayers|openLayersGrid)-[\w-]+\.(?:js|css)$/,
              handler: 'CacheFirst',
              options: {
                cacheName: 'agid-2d-renderer-v1',
                expiration: { maxEntries: 8, maxAgeSeconds: 60 * 60 * 24 * 90 },
                cacheableResponse: { statuses: [200] },
              },
            },
            {
              urlPattern: /\/assets\/geography-frontier-(?:lines|sides)-\d+-[\w-]+\.js$/,
              handler: 'CacheFirst',
              options: {
                cacheName: 'agid-frontier-pages-v1',
                expiration: { maxEntries: 180, maxAgeSeconds: 60 * 60 * 24 * 90 },
                cacheableResponse: { statuses: [200] },
              },
            },
            {
              urlPattern: ({ request }) => request.destination === 'font',
              handler: 'CacheFirst',
              options: {
                cacheName: 'agid-fonts-v1',
                expiration: {
                  maxEntries: 16,
                  maxAgeSeconds: 60 * 60 * 24 * 365,
                },
                cacheableResponse: {
                  statuses: [0, 200],
                },
              },
            },
            {
              urlPattern: ({ request, url }) => (
                request.destination === 'image'
                && (
                  url.origin === self.location.origin
                  || /(?:openfreemap|openmaptiles|tile|tiles)\./i.test(url.hostname)
                )
              ),
              handler: 'CacheFirst',
              options: {
                cacheName: 'agid-map-and-app-images-v1',
                expiration: {
                  maxEntries: 800,
                  maxAgeSeconds: 60 * 60 * 24 * 14,
                },
                cacheableResponse: {
                  statuses: [0, 200],
                },
              },
            },
            {
              urlPattern: ({ url }) => url.pathname.startsWith('/api/'),
              handler: 'NetworkOnly',
              options: {
                cacheName: 'agid-api-network-only-v1',
              },
            },
          ],
        },
        devOptions: {
          enabled: false,
        },
      }),
    ],
    define: {
      'process.env.GEMINI_API_KEY': JSON.stringify(env.GEMINI_API_KEY),
    },
    resolve: {
      alias: {
        '@': path.resolve(__dirname, '.'),
      },
    },
    build: {
      // Keep Vite's generic warning aligned with scripts/verify-build-chunk-budget.ts.
      // The dedicated budget script still fails unknown oversized chunks.
      chunkSizeWarningLimit: 1200,
      rollupOptions: {
        input: {
          main: path.resolve(__dirname, 'index.html'),
          embed: path.resolve(__dirname, 'embed.html'),
        },
        output: {
          manualChunks: manualVendorChunk,
        },
      },
    },
    server: {
      // HMR is disabled in AI Studio via DISABLE_HMR env var.
      // Do not modifyâfile watching is disabled to prevent flickering during agent edits.
      hmr: process.env.DISABLE_HMR !== 'true',
    },
  };
});
