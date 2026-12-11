const { test, expect } = require('@playwright/test');
const { openSite, spellNames } = require('./helpers');

// The source checkboxes save on blur, so each change ends by moving focus away.
const setSource = async (page, source, checked) => {
  await page.locator(`input.spell-source-checkbox[name="${source}"]`).setChecked(checked);
  await page.keyboard.press('Tab');
};

test("a visitor adds Xanathar's spells, and the choice survives a reload", async ({ page }) => {
  await openSite(page);
  await expect(spellNames(page)).not.toContainText(['Absorb Elements']);

  await setSource(page, 'xge', true);
  await expect(spellNames(page)).toHaveText([
    'Sacred Flame', 'Detect Magic', 'Absorb Elements', 'Aid', 'Fireball',
  ]);

  await page.reload();
  await expect(page.locator('input.spell-source-checkbox[name="xge"]')).toBeChecked();
  await expect(spellNames(page)).toContainText(['Absorb Elements']);

  await setSource(page, 'phb', false);
  await expect(spellNames(page)).toHaveText(['Absorb Elements']);

  await setSource(page, 'xge', false);
  await expect(spellNames(page)).toHaveCount(0);
});

test('a visitor hides and shows the source list', async ({ page }) => {
  await openSite(page);

  await page.getByRole('button', { name: 'hide spell sources' }).click();
  await expect(page.locator('input.spell-source-checkbox')).toHaveCount(0);
  await page.getByRole('button', { name: 'show spell sources' }).click();
  await expect(page.locator('input.spell-source-checkbox')).toHaveCount(4);
});
