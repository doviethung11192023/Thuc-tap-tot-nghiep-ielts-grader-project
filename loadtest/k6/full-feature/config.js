// Shared configuration, scenario presets (base, stress, spike, soak), and thresholds.
export const BASE_URL = (__ENV.BASE_URL || 'https://moonlab.live').replace(/\/+$/, '');
const DEFAULT_API_URL = BASE_URL.includes('://moonlab.live')
  ? 'https://api.moonlab.live/api/v1'
  : `${BASE_URL}/api/v1`;
export const API_URL = (__ENV.API_URL || DEFAULT_API_URL).replace(/\/+$/, '');
export const SCENARIO = (__ENV.SCENARIO || 'base').toLowerCase();
export const MODE = (__ENV.MODE || 'weighted').toLowerCase();
export const PRESET = (__ENV.PRESET || 'safe').toLowerCase();
export const ENABLE_WRITES = __ENV.ENABLE_WRITES === 'true';

export const ROLE_WEIGHTS = {
  student: Number(__ENV.WEIGHT_STUDENT || 0.72),
  public: Number(__ENV.WEIGHT_PUBLIC || 0.13),
  expert: Number(__ENV.WEIGHT_EXPERT || 0.08),
  admin: Number(__ENV.WEIGHT_ADMIN || 0.07),
};

const SCENARIO_DEFS = {
  safe: {
    base: { executor: 'constant-vus', vus: 2, duration: '30s', gracefulStop: '15s' },
    stress: {
      executor: 'ramping-vus',
      startVUs: 1,
      gracefulRampDown: '15s',
      stages: [
        { duration: '15s', target: 3 },
        { duration: '20s', target: 6 },
        { duration: '20s', target: 10 },
        { duration: '15s', target: 0 },
      ],
    },
    spike: {
      executor: 'ramping-vus',
      startVUs: 1,
      gracefulRampDown: '15s',
      stages: [
        { duration: '10s', target: 2 },
        { duration: '10s', target: 12 },
        { duration: '20s', target: 12 },
        { duration: '10s', target: 2 },
        { duration: '10s', target: 0 },
      ],
    },
    soak: { executor: 'constant-vus', vus: 3, duration: '2m', gracefulStop: '15s' },
  },
  standard: {
    base: {
      executor: 'ramping-vus',
      startVUs: 0,
      gracefulRampDown: '30s',
      stages: [
        { duration: '30s', target: 15 },
        { duration: '3m', target: 15 },
        { duration: '30s', target: 0 },
      ],
    },
    stress: {
      executor: 'ramping-vus',
      startVUs: 0,
      gracefulRampDown: '30s',
      stages: [
        { duration: '1m', target: 25 },
        { duration: '2m', target: 50 },
        { duration: '2m', target: 100 },
        { duration: '2m', target: 150 },
        { duration: '1m', target: 0 },
      ],
    },
    spike: {
      executor: 'ramping-vus',
      startVUs: 0,
      gracefulRampDown: '30s',
      stages: [
        { duration: '30s', target: 10 },
        { duration: '15s', target: 120 },
        { duration: '1m', target: 120 },
        { duration: '30s', target: 10 },
        { duration: '30s', target: 0 },
      ],
    },
    soak: {
      executor: 'ramping-vus',
      startVUs: 0,
      gracefulRampDown: '30s',
      stages: [
        { duration: '1m', target: 30 },
        { duration: '15m', target: 30 },
        { duration: '1m', target: 0 },
      ],
    },
  },
};

export function buildOptions() {
  const presetMap = SCENARIO_DEFS[PRESET];
  if (!presetMap) throw new Error(`Invalid PRESET "${PRESET}". Use "safe" or "standard".`);
  const scenarioCfg = presetMap[SCENARIO];
  if (!scenarioCfg) throw new Error(`Invalid SCENARIO "${SCENARIO}". Use base|stress|spike|soak.`);

  return {
    scenarios: { [SCENARIO]: scenarioCfg },
    summaryTrendStats: ['avg', 'min', 'med', 'max', 'p(90)', 'p(95)', 'p(99)'],
    thresholds: {
      http_req_failed: ['rate<0.02'],
      http_req_duration: ['p(95)<1500'],
      'http_req_duration{role:public}': ['p(95)<1500'],
      'http_req_duration{role:student}': ['p(95)<1500'],
      'http_req_duration{role:expert}': ['p(95)<1500'],
      'http_req_duration{role:admin}': ['p(95)<2000'],
      checks: ['rate>0.98'],
    },
  };
}
