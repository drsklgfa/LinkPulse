import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  scenarios: {
    redirect_load: {
      executor: 'ramping-vus',
      stages: [
        { duration: '15s', target: 25 },
        { duration: '30s', target: 100 },
        { duration: '15s', target: 0 },
      ],
    },
  },
  thresholds: {
    http_req_duration: ['p(95)<250'],
    http_req_failed: ['rate<0.01'],
  },
};

const BASE_URL = __ENV.BASE_URL || 'http://localhost:8000';
const SLUG = __ENV.SLUG || 'portfolio';

export default function () {
  const response = http.get(`${BASE_URL}/r/${SLUG}`, { redirects: 0 });
  check(response, { 'redirect status': (r) => [301, 302, 307, 308].includes(r.status) });
  sleep(0.1);
}
