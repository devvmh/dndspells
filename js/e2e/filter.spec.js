const { test, expect } = require('@playwright/test');
const {
  headings, openSite, selectWithPrompt, spellNames,
} = require('./helpers');

const ALL_PHB = ['Sacred Flame', 'Detect Magic', 'Aid', 'Fireball'];

test('a visitor filters spells by class, level and school, then resets', async ({ page }) => {
  await openSite(page);

  await selectWithPrompt(page, '--Any class--').selectOption('Cleric');
  await expect(spellNames(page)).toHaveText(['Sacred Flame', 'Detect Magic', 'Aid']);

  await selectWithPrompt(page, '--Any level--').selectOption('1st');
  await expect(spellNames(page)).toHaveText(['Detect Magic']);

  await page.getByRole('button', { name: 'Reset all options' }).click();
  await expect(spellNames(page)).toHaveText(ALL_PHB);

  await selectWithPrompt(page, '--Any school--').selectOption('Evocation');
  await expect(spellNames(page)).toHaveText(['Sacred Flame', 'Fireball']);
});

test('a visitor filters ritual and concentration spells', async ({ page }) => {
  await openSite(page);

  await selectWithPrompt(page, '-- Ritual? --').selectOption('Ritual spells only');
  await expect(spellNames(page)).toHaveText(['Detect Magic']);
  await selectWithPrompt(page, '-- Ritual? --').selectOption('Exclude ritual spells');
  await expect(spellNames(page)).toHaveText(['Sacred Flame', 'Aid', 'Fireball']);
  await selectWithPrompt(page, '-- Ritual? --').selectOption('');

  await selectWithPrompt(page, '-- Concentration? --').selectOption('Concentration spells only');
  await expect(spellNames(page)).toHaveText(['Detect Magic']);
  await selectWithPrompt(page, '-- Concentration? --').selectOption('Exclude concentration spells');
  await expect(spellNames(page)).toHaveText(['Sacred Flame', 'Aid', 'Fireball']);
});

test('a visitor changes the grouping, and the choices survive a reload', async ({ page }) => {
  await openSite(page);

  await page.getByLabel('Group By School').check();
  await expect(headings(page)).toHaveText([
    'Cantrips - Evocation', '1st Level Spells - Divination',
    '2nd Level Spells - Abjuration', '3rd Level Spells - Evocation',
  ]);

  await page.getByLabel('Group by Level').uncheck();
  await expect(headings(page)).toHaveText(['Abjuration', 'Divination', 'Evocation']);
  await selectWithPrompt(page, '--Any class--').selectOption('Wizard');
  await expect(spellNames(page)).toHaveText(['Detect Magic', 'Fireball']);

  await page.reload();
  await expect(headings(page)).toHaveText(['Divination', 'Evocation']);
  await expect(spellNames(page)).toHaveText(['Detect Magic', 'Fireball']);
  await expect(selectWithPrompt(page, '--Any class--')).toHaveValue('Wizard');

  await page.getByLabel('Group by Level').uncheck();
  await page.getByLabel('Group By School').uncheck();
  await expect(headings(page)).toHaveText(['All Spells (ungrouped)']);
});
