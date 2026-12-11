const { test, expect } = require('@playwright/test');
const {
  openSite, spellNames, tab,
} = require('./helpers');

test('a visitor searches by name and description, then follows the share link', async ({ page }) => {
  await openSite(page);
  await tab(page, 'Search spells').click();
  const query = page.getByLabel('Search spells by name:');

  // Fewer than three letters shows nothing.
  await query.fill('fi');
  await expect(spellNames(page)).toHaveCount(0);

  await query.fill('fire');
  await expect(spellNames(page)).toHaveText(['Fireball']);

  // "bolsters" is only in Aid's description.
  await query.fill('bolsters');
  await expect(spellNames(page)).toHaveCount(0);
  await page.getByLabel('Search descriptions too:').check();
  await expect(spellNames(page)).toHaveText(['Aid']);

  // Search results always show the spell details.
  await expect(page.locator('.desc-1')).toContainText('Range:30 feet');

  const shareLink = page.getByRole('link', { name: /\?spell=bolsters$/ });
  await expect(shareLink).toBeVisible();
  await shareLink.click();
  await expect(page).toHaveURL('/?spell=bolsters');
  await expect(query).toHaveValue('bolsters');
  await expect(spellNames(page)).toHaveText(['Aid']);
});

// Shared links used to crash the app for visitors who had never opened the
// search tab.
test('a first-time visitor opens a shared spell link', async ({ page }) => {
  const errors = [];
  page.on('pageerror', (error) => errors.push(error.message));

  await openSite(page, '/?spell=Fireball');

  await expect(tab(page, 'Search spells')).toHaveCSS('font-weight', '700');
  await expect(page.getByLabel('Search spells by name:')).toHaveValue('Fireball');
  await expect(spellNames(page)).toHaveText(['Fireball']);
  await expect(page.locator('.desc-8')).toContainText('Range:150 feet');
  expect(errors).toEqual([]);
});
