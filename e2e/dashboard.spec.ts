import { expect, test } from '@playwright/test'

test('dashboard loads and displays existing projects', async ({ page }) => {
  await page.goto('/')

  await expect(page).toHaveTitle('AI Story Studio')
  const projectNavigation = page.getByRole('navigation', { name: 'Story projects' })
  const projectRows = projectNavigation.getByRole('listitem')
  await expect(projectRows.first()).toBeVisible()
  expect(await projectRows.count()).toBeGreaterThan(0)
  for (const projectRow of await projectRows.all()) {
    await expect(projectRow).toBeVisible()
  }
})
