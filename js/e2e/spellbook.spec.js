const {
  expect, test, openSite, selectWithPrompt, spellNames, tab,
} = require('./helpers');

const addSpell = (page, name) => selectWithPrompt(page, '-- Add spell --').selectOption({ label: name });
const removeSpell = (page, name) => selectWithPrompt(page, '-- Remove spell --').selectOption({ label: name });

test('a visitor builds a spellbook, and it survives a reload', async ({ page }) => {
  await openSite(page);
  await tab(page, 'Saved Spellbook').click();
  await expect(spellNames(page)).toHaveCount(0);

  await addSpell(page, 'Fireball');
  await addSpell(page, 'Aid');
  await addSpell(page, 'Sacred Flame');
  await expect(spellNames(page)).toHaveText(['Sacred Flame', 'Aid', 'Fireball']);

  await removeSpell(page, 'Aid');
  await expect(spellNames(page)).toHaveText(['Sacred Flame', 'Fireball']);

  // The spellbook has the same filters as the main list.
  await selectWithPrompt(page, '--Any level--').selectOption('3rd');
  await expect(spellNames(page)).toHaveText(['Fireball']);

  await page.reload();
  await expect(tab(page, 'Saved Spellbook')).toHaveCSS('font-weight', '700');
  await expect(spellNames(page)).toHaveText(['Fireball']);
  await selectWithPrompt(page, '--Any level--').selectOption('');
  await expect(spellNames(page)).toHaveText(['Sacred Flame', 'Fireball']);
});

test('a visitor backs up a spellbook and restores it in another browser', async ({ page, browser }) => {
  await openSite(page);
  await tab(page, 'Saved Spellbook').click();
  await addSpell(page, 'Detect Magic');
  await addSpell(page, 'Fireball');
  const backup = await page.locator('textarea').inputValue();
  expect(JSON.parse(backup).map((s) => s.name)).toEqual(['Detect Magic', 'Fireball']);

  // A new browser context has empty localStorage, like another device.
  const otherContext = await browser.newContext();
  const other = await otherContext.newPage();
  await openSite(other);
  await tab(other, 'Saved Spellbook').click();
  await expect(spellNames(other)).toHaveCount(0);

  await other.locator('textarea').fill(backup);
  await expect(spellNames(other)).toHaveText(['Detect Magic', 'Fireball']);
  await other.reload();
  await expect(spellNames(other)).toHaveText(['Detect Magic', 'Fireball']);
  await otherContext.close();
});

test('a spellbook saved before there were editions is still there', async ({ page }) => {
  await openSite(page);
  await tab(page, 'Saved Spellbook').click();
  await addSpell(page, 'Aid');
  await addSpell(page, 'Fireball');

  // Store it the way the site did before editions, under 'state'.
  await page.evaluate(() => {
    globalThis.localStorage.setItem('state', globalThis.localStorage.getItem('state:5e'));
    globalThis.localStorage.removeItem('state:5e');
  });
  await page.reload();
  await expect(spellNames(page)).toHaveText(['Aid', 'Fireball']);
  expect(await page.evaluate(() => globalThis.localStorage.getItem('state:5e'))).not.toBeNull();
});
