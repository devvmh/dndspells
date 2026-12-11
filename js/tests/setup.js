import '@testing-library/jest-dom';

beforeEach(() => {
  window.localStorage.clear();
  window.history.replaceState({}, '', '/');
  document.cookie = 'csrftoken=test-csrf-token';
});
