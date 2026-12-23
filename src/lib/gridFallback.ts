import { encodeAGID, type AGIDResult } from './agid';
import { decodeAgidToResult } from './agidSelection';

export const MAX_GRID_LATITUDE = 85.05112878;

// A tile request, network error or invalid style is not a WebGL startup failure.
export function isWebGLStartupFailure(error: unknown) {
  return error instanceof Error && /Failed to initialize WebGL/i.test(error.message);
}

export function parseGridQuery(input: string): AGIDResult | null {
  const value = input.trim();
  if (!value.includes(',')) return decodeAgidToResult(value);
  const parts = value.split(',').map((s) => s.trim());
  if (parts.length !== 2 || !parts.every((s) => /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)$/.test(s))) return null;
  const [lat, lon] = parts.map(Number);
  if (Math.abs(lat) > 90 || Math.abs(lon) > 180) return null;
  return encodeAGID(lat, lon);
}
