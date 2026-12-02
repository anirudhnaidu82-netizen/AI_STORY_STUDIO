import { expect, test } from '@playwright/test'

test('opens the AI Story Studio workspace', async ({ page }) => {
  await page.goto('/')
  await expect(page).toHaveTitle('AI Story Studio')
})
