// Shared helpers for the end-to-end tests. The server's data is
// spells/tests/fixtures/spells.json: four Player's Handbook spells (Sacred
// Flame, Detect Magic, Aid, Fireball) and one Xanathar's spell (Absorb Elements).
const { test: base, expect } = require('@playwright/test');
const FIXTURE = require('../../spells/tests/fixtures/spells.json');

// Every test fails on uncaught errors or console.error in the page. The
// anonymous login check gets a 403, which the browser logs as a failed
// resource; that one is expected.
const test = base.extend({
  page: async ({ page }, use) => {
    const errors = [];
    page.on('pageerror', (error) => errors.push(error.message));
    page.on('console', (message) => {
      if (message.type() === 'error' && !message.text().startsWith('Failed to load resource')) {
        errors.push(message.text());
      }
    });
    await use(page);
    expect(errors, 'errors in the page').toEqual([]);
  },
});

const ADMIN_PASSWORD = process.env.E2E_ADMIN_PASSWORD || 'e2e-password';

// Rows of the spell table (each spell also has a description row, desc-<id>).
const spellRows = (page) => page.locator('tr[class^="spell-"]');

// Names in the spell table, in display order.
const spellNames = (page) => spellRows(page).locator('td:first-child');

const spellRow = (page, name) => spellRows(page).filter({
  has: page.locator('td:first-child', { hasText: name }),
});

// Group headings in the spell table, e.g. "Cantrips", "1st Level Spells".
const headings = (page) => page.locator('tbody tr th');

const tab = (page, name) => page.getByRole('button', { name, exact: true });

// A <select> identified by its first ("any") option, e.g. '--Any class--'.
const selectWithPrompt = (page, prompt) => page.locator('select', {
  has: page.locator('option', { hasText: prompt }),
});

const openSite = async (page, path = '/') => {
  await page.goto(path);
  await expect(page.getByText('Loading spells...')).toHaveCount(0);
};

const logIn = async (page) => {
  await page.goto('/admin/login/?next=/');
  await page.getByLabel('Username').fill('admin');
  await page.getByLabel('Password').fill(ADMIN_PASSWORD);
  await page.getByRole('button', { name: 'Log in' }).click();
  await expect(page).toHaveURL('/');
  await expect(page.getByText('Loading spells...')).toHaveCount(0);
};

const fixtureSpell = (name) => FIXTURE.spells.find((s) => s.name === name);

// A spell as the API currently returns it.
const fetchSpell = async (request, id) => {
  const response = await request.get(`/api/spells/${id}/`);
  expect(response.ok()).toBe(true);
  return response.json();
};

module.exports = {
  expect,
  test,
  fetchSpell,
  fixtureSpell,
  headings,
  logIn,
  openSite,
  selectWithPrompt,
  spellNames,
  spellRow,
  tab,
};
