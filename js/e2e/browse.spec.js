const { test, expect } = require('@playwright/test');
const {
  headings, openSite, spellNames, spellRow, tab,
} = require('./helpers');

test('a first-time visitor sees the spell list grouped by level', async ({ page }) => {
  await openSite(page);

  await expect(tab(page, 'Filter and group spells')).toHaveCSS('font-weight', '700');
  await expect(tab(page, 'Search spells')).toBeVisible();
  await expect(tab(page, 'Saved Spellbook')).toBeVisible();
  await expect(tab(page, 'Edit class assignments')).toHaveCount(0);
  await expect(tab(page, 'Edit true/false values')).toHaveCount(0);

  await expect(headings(page)).toHaveText([
    'Cantrips', '1st Level Spells', '2nd Level Spells', '3rd Level Spells',
  ]);
  // Only the Player's Handbook is selected by default, so no Absorb Elements.
  await expect(spellNames(page)).toHaveText(['Sacred Flame', 'Detect Magic', 'Aid', 'Fireball']);
  await expect(spellRow(page, 'Fireball')).toContainText('Sorcerer, Wizard');
  await expect(spellRow(page, 'Detect Magic')).toContainText('Divination (ritual)');
});

test('a visitor expands a spell to read its details', async ({ page }) => {
  await openSite(page);
  const details = page.locator('.desc-8');

  await expect(details).not.toContainText('Range');
  await spellRow(page, 'Fireball').click();
  await expect(details).toContainText('Casting:1 action');
  await expect(details).toContainText('Range:150 feet');
  await expect(details).toContainText('Components:V, S, M (A tiny ball of bat guano and sulfur.)');
  await expect(details).toContainText('Duration: Instantaneous');

  // Concentration spells say so in the duration.
  await spellRow(page, 'Detect Magic').click();
  await expect(page.locator('.desc-13')).toContainText('Duration:Concentration,  Up to 10 minutes');
  await expect(details).not.toContainText('Range');

  await spellRow(page, 'Detect Magic').click();
  await expect(page.locator('.desc-13')).not.toContainText('Range');

  await page.getByLabel('Show full descriptions').check();
  await expect(page.getByText('Range:')).toHaveCount(4);
});
