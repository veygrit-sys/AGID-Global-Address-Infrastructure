/** Decode a WGS84 line from base64-encoded, zigzag-varint coordinate deltas. */
export function unpackMapLine(encoded: string, scale: number): number[][] {
  const bytes = atob(encoded);
  const points: number[][] = [];
  let offset = 0, x = 0, y = 0;
  function next() {
    let total = 0, factor = 1, byte: number;
    do {
      byte = bytes.charCodeAt(offset++);
      total += (byte & 127) * factor;
      factor *= 128;
    } while (byte >= 128);
    return total % 2 ? -(total + 1) / 2 : total / 2;
  }
  while (offset < bytes.length) {
    x += next();
    y += next();
    points.push([x / scale, y / scale]);
  }
  return points;
}

export function unpackMapRing(encoded: string, scale: number): number[][] {
  const points = unpackMapLine(encoded, scale);
  if (points.length) points.push(points[0]);
  return points;
}

// Base-32 signed deltas, [longitude, latitude], dataset-specific scale. Keep
// arithmetic outside JS signed bitwise overflow for the first longitude.
export function unpackRing(text: string, scale: number): number[][] {
  const ring: number[][] = [];
  let offset = 0;
  let x = 0;
  let y = 0;
  function nextDelta() {
    let packed = 0;
    let multiplier = 1;
    let digit: number;
    do {
      digit = text.charCodeAt(offset++) - 63;
      packed += (digit & 31) * multiplier;
      multiplier *= 32;
    } while (digit >= 32);
    return packed % 2 === 1 ? -(packed + 1) / 2 : packed / 2;
  }
  while (offset < text.length) {
    x += nextDelta();
    y += nextDelta();
    ring.push([x / scale, y / scale]);
  }
  return ring;
}
