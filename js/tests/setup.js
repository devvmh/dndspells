/* global beforeEach, afterEach, jest, window, document, console */
import '@testing-library/jest-dom';

// The app's propTypes are out of date and warn constantly; React 19 ignores
// propTypes entirely. Hide only those warnings so real errors stay visible.
const realConsoleError = console.error; // eslint-disable-line no-console

beforeEach(() => {
  window.localStorage.clear();
  window.history.replaceState({}, '', '/');
  document.cookie = 'csrftoken=test-csrf-token';
  jest.spyOn(console, 'error').mockImplementation((message, ...args) => {
    if (typeof message === 'string' && message.startsWith('Warning: Failed prop type')) return;
    realConsoleError(message, ...args);
  });
});

afterEach(() => {
  jest.restoreAllMocks();
});
