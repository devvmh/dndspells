/*
 * End-to-end tests of the React app with a mocked API. They describe what a
 * visitor and an admin can do today, so the React 19 upgrade and the 5e/5.5e
 * split can be checked against them.
 */
import React from 'react';
import {
  render, screen, waitFor, within, fireEvent,
} from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Root from '../src/Root';
import { SPELLS, CLASSES, spell } from './fixtures';
import { resetConfig } from '../src/config';

const STATE_VERSION = 3;

const respond = (ok, body) => Promise.resolve({
  ok,
  status: ok ? 200 : 403,
  json: () => Promise.resolve(body),
});

// Mirrors the Django API: anyone may GET, only a logged-in admin may PATCH.
const mockApi = ({ loggedIn = false } = {}) => {
  const fetchMock = jest.fn((url, options = {}) => {
    const method = options.method || 'GET';
    if (method === 'GET' && url === '/5e/api/spells.json') {
      return respond(true, SPELLS);
    }
    if (method === 'GET' && url === '/5e/api/whoami/') {
      return respond(true, { authenticated: loggedIn });
    }
    const match = url.match(/^\/5e\/api\/spells\/(\d+)\/$/);
    if (method === 'PATCH' && match) {
      if (!loggedIn) {
        return respond(false, { detail: 'Authentication credentials were not provided.' });
      }
      const current = SPELLS.find((s) => s.id === Number(match[1]));
      return respond(true, { ...current, ...JSON.parse(options.body) });
    }
    throw new Error(`Unexpected request: ${method} ${url}`);
  });
  window.fetch = fetchMock;
  return fetchMock;
};

const patchesTo = (fetchMock, url) => fetchMock.mock.calls
  .filter(([u, o]) => u === url && o && o.method === 'PATCH')
  .map(([, o]) => JSON.parse(o.body));

const savedState = (key = 'state:5e') => JSON.parse(window.localStorage.getItem(key));

const saveState = (state, key = 'state:5e') => window.localStorage.setItem(key, JSON.stringify({
  STATE_VERSION,
  sources: ['phb'],
  tabIndex: 1,
  authenticated: false,
  tabState: {},
  ...state,
}));

// Change the page's config (TEST_CONFIG in setup.js).
const changeConfig = (changes) => {
  const element = document.getElementById('app-config');
  element.textContent = JSON.stringify({ ...JSON.parse(element.textContent), ...changes });
  resetConfig();
};

const useEdition = (edition) => changeConfig({ edition });

const BOTH_EDITIONS = [
  { slug: '5e', label: '5e (2014)', path: '/5e/' },
  { slug: '5.5e', label: '5.5e (2024)', path: '/5.5e/' },
];

// Names in the spell table, in display order.
const shownSpells = (container) => Array.from(
  container.querySelectorAll('tr[class^="spell-"] td:first-child'),
).map((td) => td.textContent);

const renderApp = async ({ loggedIn = false } = {}) => {
  const fetchMock = mockApi({ loggedIn });
  const user = userEvent.setup();
  const utils = render(<Root classes={CLASSES} />);
  await waitFor(() => expect(screen.queryByText('Loading spells...')).not.toBeInTheDocument());
  // let the login check settle
  await waitFor(() => expect(fetchMock).toHaveBeenCalledWith('/5e/api/whoami/', expect.anything()));
  await waitFor(() => expect(savedState().authenticated).toBe(loggedIn));
  return { ...utils, user, fetchMock };
};

describe('loading', () => {
  test('shows a loading message until spells arrive', async () => {
    mockApi();
    render(<Root classes={CLASSES} />);
    expect(screen.getByText('Loading spells...')).toBeInTheDocument();
    await screen.findByText('Fireball');
  });

  test('fetches all spells once', async () => {
    const { fetchMock } = await renderApp();
    const gets = fetchMock.mock.calls.filter(([url]) => url === '/5e/api/spells.json');
    expect(gets).toHaveLength(1);
  });

  test('checks login without changing anything', async () => {
    const { fetchMock } = await renderApp();
    const [, options] = fetchMock.mock.calls.find(([url]) => url === '/5e/api/whoami/');
    expect(options.method).toBeUndefined(); // GET
    expect(fetchMock.mock.calls.filter(([, o]) => o && o.method === 'PATCH')).toEqual([]);
  });
});

describe('filter and group tab (default)', () => {
  test('shows only Player\'s Handbook spells by default, grouped by level', async () => {
    const { container } = await renderApp();
    expect(shownSpells(container)).toEqual(['Sacred Flame', 'Detect Magic', 'Aid', 'Fireball']);
    expect(screen.getByText('Cantrips')).toBeInTheDocument();
    expect(screen.getByText('3rd Level Spells')).toBeInTheDocument();
  });

  test('turning on another source shows its spells', async () => {
    const { container, user } = await renderApp();
    const xge = container.querySelector('input[name="xge"]');
    await user.click(xge);
    await user.click(document.body); // the checkbox applies on blur
    expect(shownSpells(container)).toContain('Absorb Elements');
    expect(savedState().sources).toEqual(['phb', 'xge']);
  });

  test('filters by class', async () => {
    const { container, user } = await renderApp();
    await user.selectOptions(screen.getByDisplayValue('--Any class--'), 'Cleric');
    expect(shownSpells(container)).toEqual(['Sacred Flame', 'Detect Magic', 'Aid']);
  });

  test('filters by level and school', async () => {
    const { container, user } = await renderApp();
    await user.selectOptions(screen.getByDisplayValue('--Any school--'), 'Evocation');
    expect(shownSpells(container)).toEqual(['Sacred Flame', 'Fireball']);
    await user.selectOptions(screen.getByDisplayValue('--Any level--'), 'cantrip');
    expect(shownSpells(container)).toEqual(['Sacred Flame']);
  });

  test('filters ritual and concentration spells', async () => {
    const { container, user } = await renderApp();
    await user.selectOptions(screen.getByDisplayValue('-- Ritual? --'), 'true');
    expect(shownSpells(container)).toEqual(['Detect Magic']);
    await user.selectOptions(screen.getByDisplayValue('Ritual spells only'), '');
    await user.selectOptions(screen.getByDisplayValue('-- Concentration? --'), 'false');
    expect(shownSpells(container)).toEqual(['Sacred Flame', 'Aid', 'Fireball']);
  });

  test('can group by school or not at all', async () => {
    const { container, user } = await renderApp();
    await user.click(screen.getByLabelText('Group By School'));
    expect(screen.getByText('Cantrips - Evocation')).toBeInTheDocument();
    await user.click(screen.getByLabelText('Group by Level'));
    expect(screen.getByRole('columnheader', { name: 'Divination' })).toBeInTheDocument();
    await user.click(screen.getByLabelText('Group By School'));
    expect(screen.getByText('All Spells (ungrouped)')).toBeInTheDocument();
    expect(shownSpells(container)).toHaveLength(4);
  });

  test('clicking a spell expands its details', async () => {
    const { container, user } = await renderApp();
    const row = container.querySelector(`tr.spell-${spell('Fireball').id}`);
    expect(within(container).queryByText(/150 feet/)).not.toBeInTheDocument();
    await user.click(row);
    expect(screen.getByText(/150 feet/)).toBeInTheDocument();
    expect(screen.getByText(/A bright streak flashes from your pointing finger/)).toBeInTheDocument();
  });

  test('reset puts the filters back', async () => {
    const { container, user } = await renderApp();
    await user.selectOptions(screen.getByDisplayValue('--Any class--'), 'Cleric');
    await user.click(screen.getByRole('button', { name: 'Reset all options' }));
    expect(shownSpells(container)).toHaveLength(4);
  });
});

describe('search tab', () => {
  const openSearch = async () => {
    const app = await renderApp();
    await app.user.click(screen.getByRole('button', { name: 'Search spells' }));
    return app;
  };

  test('needs at least three letters', async () => {
    const { container, user } = await openSearch();
    await user.type(screen.getByLabelText('Search spells by name:'), 'fi');
    expect(shownSpells(container)).toEqual([]);
    await user.type(screen.getByLabelText('Search spells by name:'), 're');
    expect(shownSpells(container)).toEqual(['Fireball']);
  });

  test('searches every source, not just the selected ones', async () => {
    const { container, user } = await openSearch();
    await user.type(screen.getByLabelText('Search spells by name:'), 'absorb');
    expect(shownSpells(container)).toEqual(['Absorb Elements']);
  });

  test('can search descriptions', async () => {
    const { container, user } = await openSearch();
    await user.type(screen.getByLabelText('Search spells by name:'), 'radiance');
    expect(shownSpells(container)).toEqual([]);
    await user.click(screen.getByLabelText('Search descriptions too:'));
    expect(shownSpells(container)).toEqual(['Sacred Flame']);
  });

  test('offers a link to share the search, in this edition', async () => {
    const { user } = await openSearch();
    await user.type(screen.getByLabelText('Search spells by name:'), 'fire');
    expect(screen.getByRole('link', { name: 'http://localhost/5e/?spell=fire' }))
      .toHaveAttribute('href', 'http://localhost/5e/?spell=fire');
  });

  test('a shared link opens the search for a returning visitor', async () => {
    saveState({ tabState: { 2: { query: '', searchDesc: false } } });
    window.history.replaceState({}, '', '/?spell=Fireball');
    const { container } = await renderApp();
    expect(screen.getByLabelText('Search spells by name:')).toHaveValue('Fireball');
    expect(shownSpells(container)).toEqual(['Fireball']);
  });

  // This used to crash: the search tab's state didn't exist yet.
  test('a shared link opens the search for a first-time visitor', async () => {
    window.history.replaceState({}, '', '/?spell=Fireball');
    const { container } = await renderApp();
    expect(screen.getByLabelText('Search spells by name:')).toHaveValue('Fireball');
    expect(screen.getByLabelText('Search descriptions too:')).not.toBeChecked();
    expect(shownSpells(container)).toEqual(['Fireball']);
  });

  test('a shared link keeps the visitor\'s other search settings', async () => {
    saveState({ tabState: { 2: { query: 'aid', searchDesc: true } } });
    window.history.replaceState({}, '', '/?spell=Fireball');
    await renderApp();
    expect(screen.getByLabelText('Search spells by name:')).toHaveValue('Fireball');
    expect(screen.getByLabelText('Search descriptions too:')).toBeChecked();
  });

  test('opening a shared link does not leak into the next fresh visit', async () => {
    window.history.replaceState({}, '', '/?spell=Fireball');
    const first = await renderApp();
    first.unmount();
    window.localStorage.clear();
    window.history.replaceState({}, '', '/');
    await renderApp();
    expect(screen.getByDisplayValue('--Any class--')).toBeInTheDocument();
  });
});

describe('saved spellbook tab', () => {
  const openSpellbook = async () => {
    const app = await renderApp();
    await app.user.click(screen.getByRole('button', { name: 'Saved Spellbook' }));
    return app;
  };

  test('adding and removing spells is saved in the browser', async () => {
    const { container, user } = await openSpellbook();
    await user.selectOptions(screen.getByDisplayValue('-- Add spell --'), 'Fireball');
    await user.selectOptions(screen.getByDisplayValue('-- Add spell --'), 'Aid');
    expect(shownSpells(container)).toEqual(['Aid', 'Fireball']);
    expect(savedState().tabState[5].spellbook.map((s) => s.id)).toEqual([8, 1]);

    await user.selectOptions(screen.getByDisplayValue('-- Remove spell --'), 'Aid');
    expect(shownSpells(container)).toEqual(['Fireball']);
    expect(savedState().tabState[5].spellbook.map((s) => s.id)).toEqual([8]);
  });

  test('a saved spellbook is there on the next visit', async () => {
    saveState({ tabIndex: 5, tabState: { 5: { spellbook: [spell('Fireball')], filtererState: null } } });
    const { container } = await renderApp();
    expect(shownSpells(container)).toEqual(['Fireball']);
  });

  test('the backup box holds the spellbook as JSON and restores from it', async () => {
    const { container, user } = await openSpellbook();
    await user.selectOptions(screen.getByDisplayValue('-- Add spell --'), 'Fireball');
    const backup = container.querySelector('textarea');
    expect(JSON.parse(backup.value).map((s) => s.name)).toEqual(['Fireball']);

    fireEvent.change(backup, { target: { value: JSON.stringify([spell('Detect Magic')]) } });
    expect(shownSpells(container)).toEqual(['Detect Magic']);
  });

  test('invalid backup text shows an error and keeps the spellbook', async () => {
    const alert = jest.spyOn(window, 'alert').mockImplementation(() => {});
    jest.spyOn(console, 'error').mockImplementation(() => {});
    const { container, user } = await openSpellbook();
    await user.selectOptions(screen.getByDisplayValue('-- Add spell --'), 'Fireball');
    fireEvent.change(container.querySelector('textarea'), { target: { value: 'not json' } });
    expect(alert).toHaveBeenCalledWith('Backup data was invalid :(');
    expect(shownSpells(container)).toEqual(['Fireball']);
  });
});

describe('saved state', () => {
  test('the current tab and filters are saved, but not the spells', async () => {
    const { user } = await renderApp();
    await user.click(screen.getByRole('button', { name: 'Search spells' }));
    const state = savedState();
    expect(state.STATE_VERSION).toBe(STATE_VERSION);
    expect(state.tabIndex).toBe('2');
    expect(state).not.toHaveProperty('spells');
  });

  test('state from an older version is ignored', async () => {
    window.localStorage.setItem('state:5e', JSON.stringify({ STATE_VERSION: 2, tabIndex: 5 }));
    const { container } = await renderApp();
    expect(screen.getByDisplayValue('--Any class--')).toBeInTheDocument();
    expect(shownSpells(container)).toHaveLength(4);
  });

  test('5e picks up state saved before there were editions', async () => {
    saveState({ sources: ['phb', 'xge'] }, 'state');
    const { container } = await renderApp();
    expect(shownSpells(container)).toContain('Absorb Elements');
    expect(savedState('state:5e').sources).toEqual(['phb', 'xge']);
    expect(savedState('state')).not.toBeNull(); // left for now
  });

  test('5e prefers its own state to the old one', async () => {
    saveState({ sources: ['phb', 'xge'] }, 'state');
    saveState({ sources: ['phb'] });
    const { container } = await renderApp();
    expect(shownSpells(container)).not.toContain('Absorb Elements');
  });

  test('each edition keeps its own state', async () => {
    saveState({ sources: ['phb', 'xge'] }, 'state');
    saveState({ sources: ['phb', 'xge'] });
    useEdition('5.5e');
    const { container, user } = await renderApp();
    expect(shownSpells(container)).not.toContain('Absorb Elements');
    await user.click(screen.getByRole('button', { name: 'Search spells' }));
    expect(savedState('state:5.5e').tabIndex).toBe('2');
    expect(savedState('state:5e').tabIndex).toBe(1);
  });
});

describe('visitors who are not logged in', () => {
  test('do not see the editing tabs', async () => {
    await renderApp();
    expect(screen.queryByRole('button', { name: 'Edit class assignments' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Edit true/false values' })).not.toBeInTheDocument();
  });

  test('do not get admin links', async () => {
    await renderApp();
    expect(screen.queryByRole('link', { name: 'Fireball' })).not.toBeInTheDocument();
  });

  test('are moved off an editing tab they had saved', async () => {
    saveState({ tabIndex: 3 });
    await renderApp();
    expect(screen.getByDisplayValue('--Any class--')).toBeInTheDocument();
    expect(savedState().tabIndex).toBe(1);
  });
});

describe('logged-in admins', () => {
  test('see the editing tabs and admin links', async () => {
    await renderApp({ loggedIn: true });
    expect(screen.getByRole('button', { name: 'Edit class assignments' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Edit true/false values' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Fireball' }))
      .toHaveAttribute('href', '/5e/admin/spells/spell/8/');
  });

  test('can add a class to a spell', async () => {
    const { user, fetchMock } = await renderApp({ loggedIn: true });
    await user.click(screen.getByRole('button', { name: 'Edit class assignments' }));
    expect(screen.getByText(/Not currently\s+Wizard\s+spells/)).toBeInTheDocument();

    const [notAssigned, assigned] = screen.getAllByRole('list');
    await user.click(within(notAssigned).getByText('Aid'));
    expect(patchesTo(fetchMock, '/5e/api/spells/1/')).toContainEqual({
      classes: ['Artificer', 'Cleric', 'Paladin', 'Wizard'],
    });
    await waitFor(() => expect(within(assigned).getByText('Aid')).toBeInTheDocument());
  });

  test('send the CSRF token from this edition\'s cookie when saving', async () => {
    document.cookie = 'csrftoken=another-editions-token';
    const { user, fetchMock } = await renderApp({ loggedIn: true });
    await user.click(screen.getByRole('button', { name: 'Edit class assignments' }));
    const [notAssigned] = screen.getAllByRole('list');
    await user.click(within(notAssigned).getByText('Aid'));
    const [, options] = fetchMock.mock.calls.find(([url]) => url === '/5e/api/spells/1/');
    expect(options.headers['X-CSRFToken']).toBe('test-csrf-token');
  });

  test('can remove a class from a spell', async () => {
    const { user, fetchMock } = await renderApp({ loggedIn: true });
    await user.click(screen.getByRole('button', { name: 'Edit class assignments' }));
    const [, assigned] = screen.getAllByRole('list');
    await user.click(within(assigned).getByText('Fireball'));
    expect(patchesTo(fetchMock, '/5e/api/spells/8/')).toEqual([{ classes: ['Sorcerer'] }]);
  });

  test('can toggle ritual and concentration', async () => {
    const { user, fetchMock } = await renderApp({ loggedIn: true });
    await user.click(screen.getByRole('button', { name: 'Edit true/false values' }));
    const row = screen.getByText('Fireball').closest('.row');
    const [ritual, concentration] = within(row).getAllByRole('checkbox');
    await user.click(ritual);
    await user.click(concentration);
    expect(patchesTo(fetchMock, '/5e/api/spells/8/')).toEqual([{ ritual: true }, { concentration: true }]);
  });
});

describe('edition switcher', () => {
  test('is hidden while the site offers one edition', async () => {
    await renderApp();
    expect(screen.queryByRole('link', { name: '5e (2014)' })).not.toBeInTheDocument();
  });

  test('links to each edition and marks the current one', async () => {
    changeConfig({ editions: BOTH_EDITIONS });
    await renderApp();
    expect(screen.getByRole('link', { name: '5e (2014)' })).toHaveAttribute('aria-current', 'page');
    const other = screen.getByRole('link', { name: '5.5e (2024)' });
    expect(other).toHaveAttribute('href', '/5.5e/');
    expect(other).not.toHaveAttribute('aria-current');
  });

  test('keeps a shared spell when switching', async () => {
    changeConfig({ editions: BOTH_EDITIONS });
    window.history.replaceState({}, '', '/5e/?spell=Fire Bolt');
    await renderApp();
    expect(screen.getByRole('link', { name: '5.5e (2024)' }))
      .toHaveAttribute('href', '/5.5e/?spell=Fire%20Bolt');
  });
});
