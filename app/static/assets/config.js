window.LINKPULSE_CONFIG = window.LINKPULSE_CONFIG || {
  demoMode: location.hostname.endsWith('github.io') || location.protocol === 'file:' || new URLSearchParams(location.search).get('demo') === '1',
  apiBase: '',
  websocketBase: ''
};
