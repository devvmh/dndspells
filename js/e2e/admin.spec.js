// These tests change spells on the server. afterEach puts them back, even
// when a test fails, so the other tests see the fixture data.
const { test, expect } = require('@playwright/test');
const {
  fetchSpell, fixtureSpell, logIn, openSite, spellRow, tab,
} = require('./helpers');

test.afterEach(async ({ page }) => {
  const cookies = await page.context().cookies();
  const csrf = cookies.find((c) => c.name === 'csrftoken');
  if (!csrf || !cookies.some((c) => c.name === 'sessionid')) return; // never logged in
  await Promise.all(['Aid', 'Sacred Flame'].map(async (name) => {
    const { id, classes, ritual } = fixtureSpell(name);
    const response = await page.request.patch(`/api/spells/${id}/`, {
      data: { classes, ritual },
      headers: { 'X-CSRFToken': csrf.value },
    });
    expect(response.ok()).toBe(true);
  }));
});

test('an anonymous visitor cannot edit spells', async ({ page, request }) => {
  await openSite(page);
  await expect(tab(page, 'Edit class assignments')).toHaveCount(0);
  await expect(spellRow(page, 'Fireball').getByRole('link')).toHaveCount(0);

  const response = await request.patch('/api/spells/8/', { data: { ritual: true } });
  expect(response.status()).toBe(403);
});

test('an admin logs in and assigns a spell to a class', async ({ page, request }) => {
  await logIn(page);
  await expect(tab(page, 'Edit true/false values')).toBeVisible();
  // Logged in, spell names link to the Django admin.
  await expect(spellRow(page, 'Fireball').getByRole('link', { name: 'Fireball' }))
    .toHaveAttribute('href', '/admin/spells/spell/8/');

  await tab(page, 'Edit class assignments').click();
  await page.getByLabel("Which class's spells are you adding to?").selectOption('Bard');
  const notAssigned = page.locator('td', { hasText: 'Not currently Bard spells:' });
  const assigned = page.locator('td', { hasText: 'Currently assigned Bard spells:' });
  await expect(assigned.locator('li')).toHaveText(['Detect Magic']);

  await notAssigned.locator('li', { hasText: 'Sacred Flame' }).click();
  await expect(assigned.locator('li')).toHaveText(['Detect Magic', 'Sacred Flame']);
  expect((await fetchSpell(request, 69)).classes).toEqual(['Bard', 'Cleric']);

  await page.reload();
  await expect(assigned.locator('li')).toHaveText(['Detect Magic', 'Sacred Flame']);

  await assigned.locator('li', { hasText: 'Sacred Flame' }).click();
  await expect(assigned.locator('li')).toHaveText(['Detect Magic']);
  expect((await fetchSpell(request, 69)).classes).toEqual(['Cleric']);
});

test('an admin marks a spell as a ritual', async ({ page, request }) => {
  await logIn(page);
  await tab(page, 'Edit true/false values').click();
  const [ritual] = await page.locator('.row', { has: page.locator('strong', { hasText: /^Aid$/ }) })
    .locator('input[type=checkbox]').all();

  await expect(ritual).not.toBeChecked();
  // The checkbox changes once the server has saved it, so click() rather
  // than check(), which expects an immediate change.
  await ritual.click();
  await expect(ritual).toBeChecked();
  expect((await fetchSpell(request, 1)).ritual).toBe(true);

  await tab(page, 'Filter and group spells').click();
  await expect(spellRow(page, 'Aid')).toContainText('Abjuration (ritual)');

  await tab(page, 'Edit true/false values').click();
  await ritual.click();
  await expect(ritual).not.toBeChecked();
  expect((await fetchSpell(request, 1)).ritual).toBe(false);
});
