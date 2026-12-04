import { matchRegionalCoast } from './pearlRiverDelta';
import { oceaniaPolygonDetail } from './oceaniaPolygonDetail';
import { northAmericanPolygonDetail } from './northAmericanPolygonDetail';
import { caribbeanUsIslands } from './caribbeanUsReviewedGeography';
import { canadianIslands } from './canadianReviewedGeography';
import islands1 from '../data/african-islands/islands-1.json';
import islands2 from '../data/african-islands/islands-2.json';
import islands3 from '../data/african-islands/islands-3.json';
import islands4 from '../data/african-islands/islands-4.json';
import rivers from '../data/africanBorderRiversReviewed.json';
import { createSurveyRegion, type SurveyWindow } from './surveyRegion';
import { africanMainlandSource, matchAfricanMainland, queryAfricanMainland, type BorderNotice } from './africanMainland';
import { southAmerica } from './southAmericanReviewedGeography';
import { matchMesoamericanGeography, mesoamericanWindows, queryMesoamericanPolygons } from './mesoamericanReviewedGeography';
import {
  isReviewedShorelineSource, matchReviewedShoreline, queryReviewedShorelinePolygons,
  reviewedShorelineWindows, type ReviewedShorelineMatch,
} from './reviewedShorelines';

export type ReviewedOceanRegion = 'NEPC' | 'SEPC' | 'CARB' | 'NATL' | 'SATL' | 'ARCT' | 'STLA' | 'LABR' | 'HUDB'
  | 'NPAC' | 'BERI' | 'ALSK' | 'GMXC' | 'PHLS' | 'CALI' | 'SPAC' | 'NIND' | 'SIND';

export interface ReviewedGeographyMatch extends ReviewedShorelineMatch {
  surveyWindowId?: string;
  oceanRegion?: ReviewedOceanRegion;
  territoryPrefix?: string;
  policySurvey?: boolean;
  borderNotices?: BorderNotice[];
  adjacentRegions?: string[];
  mapDisagreement?: boolean;
}

const africanSurveys = createSurveyRegion([
  ...rivers.windows, ...islands1.windows, ...islands2.windows, ...islands3.windows, ...islands4.windows,
] as SurveyWindow[]);

// Detailed regional extracts can refine part of an earlier shoreline window.
const detailedWindows = [...canadianIslands.windows, ...caribbeanUsIslands.windows];
const polygonDetailWindows = [...northAmericanPolygonDetail.windows, ...oceaniaPolygonDetail.windows];
export const reviewedWindows = [
  ...polygonDetailWindows.map(w => ({ ...w, priority: 2 })),
  ...detailedWindows.map(w => ({ ...w, priority: 1 })),
  ...[...reviewedShorelineWindows, ...mesoamericanWindows, ...southAmerica.windows, ...africanSurveys.windows].map(w => ({ ...w, priority: 0 })),
];

const surveySources = new Set([...polygonDetailWindows, ...detailedWindows, ...mesoamericanWindows, ...southAmerica.windows, ...africanSurveys.windows].map(w => w.source));
export function isReviewedGeographySource(source: string) {
  return source === africanMainlandSource || isReviewedShorelineSource(source) || surveySources.has(source);
}

export function matchReviewedGeography(lat: number, lon: number): ReviewedGeographyMatch | undefined {
  // The regional coast is resolved with its own land/water agreement and footprint rules.
  if (matchRegionalCoast(lat, lon)) return;
  const detail = oceaniaPolygonDetail.match(lat, lon) ?? northAmericanPolygonDetail.match(lat, lon)
    ?? caribbeanUsIslands.match(lat, lon) ?? canadianIslands.match(lat, lon) ?? africanSurveys.match(lat, lon);
  if (detail) return detail;
  const shore = matchReviewedShoreline(lat, lon);
  if (shore?.surveyedIslandOwnership) return shore;
  const africa = matchAfricanMainland(lat, lon);
  if (africa?.borderNotices?.length) return africa;
  return matchMesoamericanGeography(lat, lon) ?? southAmerica.match(lat, lon) ?? shore ?? africa;
}

export function* queryReviewedPolygons(bounds: number[]) {
  yield* oceaniaPolygonDetail.query(bounds);
  yield* northAmericanPolygonDetail.query(bounds);
  yield* caribbeanUsIslands.query(bounds);
  yield* canadianIslands.query(bounds);
  yield* queryReviewedShorelinePolygons(bounds);
  yield* queryMesoamericanPolygons(bounds);
  yield* southAmerica.query(bounds);
  yield* africanSurveys.query(bounds);
  yield* queryAfricanMainland(bounds);
}
