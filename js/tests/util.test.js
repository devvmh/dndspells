/* global window, describe, test, expect */
import { getQueryParamByName } from '../src/util';

const visit = (search) => window.history.replaceState({}, '', `/${search}`);

describe('getQueryParamByName', () => {
  test('returns null when the parameter is missing', () => {
    visit('?other=1');
    expect(getQueryParamByName('spell')).toBeNull();
  });

  test('decodes the value', () => {
    visit('?spell=Detect%20Magic');
    expect(getQueryParamByName('spell')).toBe('Detect Magic');
  });

  test('finds the parameter among others', () => {
    visit('?a=1&spell=Aid&b=2');
    expect(getQueryParamByName('spell')).toBe('Aid');
  });

  test('strips everything except letters, numbers and spaces', () => {
    visit('?spell=%3Cscript%3EFire%20Bolt%3C%2Fscript%3E');
    expect(getQueryParamByName('spell')).toBe('scriptFire Boltscript');
  });
});
