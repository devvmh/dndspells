import '@testing-library/jest-dom';
import { resetConfig } from '../src/config';
import fixture from '../../spells/tests/fixtures/spells.json';

// As spells/views.py renders it for the 5e app under /5e/.
export const TEST_CONFIG = {
  edition: '5e',
  apiBase: '/5e/api/',
  adminBase: '/5e/admin/',
  csrfCookieName: 'csrftoken_5e',
  classes: fixture.classes.map((name) => ({ name })),
  sources: ['phb', 'xge', 'tce'],
  defaultSources: ['phb'],
  dataVersion: '5.1765500000000000',
  editions: [{ slug: '5e', label: '5e (2014)', path: '/5e/' }],
};

beforeEach(() => {
  window.localStorage.clear();
  window.history.replaceState({}, '', '/5e/');
  document.cookie = 'csrftoken_5e=test-csrf-token';
  document.getElementById('app-config')?.remove();
  const script = document.createElement('script');
  script.id = 'app-config';
  script.type = 'application/json';
  script.textContent = JSON.stringify(TEST_CONFIG);
  document.head.appendChild(script);
  resetConfig();
});
