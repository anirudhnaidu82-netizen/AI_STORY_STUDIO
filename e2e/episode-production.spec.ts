import { expect, test } from '@playwright/test'

test('opens the Episode 1 production workspace and shows validation gaps', async ({ page }) => {
  await page.route('**/api/health', (route) => route.fulfill({ json: { status: 'ok', service: 'AI Story Studio' } }))
  await page.route('**/api/projects', (route) => route.fulfill({ json: [] }))
  await page.route('**/api/production/ep01', (route) => route.fulfill({ json: {
    episode: { metadata: { id: 'ep01', title: 'THE UNFINISHED LINE', series: 'THE LAST LEDGER', episode_number: 1, target_duration_seconds: 78, status: 'assets_needed' }, scenes: [] },
    assets: [{ id: 'background_village_sunset', category: 'background', filename: 'village_sunset.png', path: 'workspace/assets/images/village_sunset.png', format: 'PNG', width: 1672, height: 941, has_transparency: false, readiness: 'reference', exists: true, notes: 'Unassigned reference.' }],
    character_readiness: [{ id: 'richard_hayes', name: 'Richard Hayes', readiness: 'missing' }],
    background_readiness: [{ id: 'private_study', name: 'Private study', readiness: 'missing' }],
    scene_readiness: [
      { id: 'scene_1_the_last_entry', order: 1, title: 'THE LAST ENTRY', duration_seconds: 19, location: 'Private study', characters: ['Richard Hayes'], dialogue: [{ speaker: 'Richard Hayes', text: 'Ethan must never find out what happened that night...' }], readiness: 'missing' },
      { id: 'scene_2_the_hospital', order: 2, title: 'THE HOSPITAL', duration_seconds: 19, location: 'Hospital room', characters: ['Richard Hayes', 'Daniel Hayes', 'Victoria Hayes', 'Ethan Hayes'], dialogue: [{ speaker: 'Daniel Hayes', text: 'The doctors said we should prepare for the worst.' }], readiness: 'missing' },
      { id: 'scene_3_the_warning', order: 3, title: 'THE WARNING', duration_seconds: 20, location: 'Living room', characters: ['Ethan Hayes', 'Daniel Hayes', 'Victoria Hayes'], dialogue: [{ speaker: 'Ethan Hayes', text: 'What was Dad writing before he collapsed?' }], readiness: 'missing' },
      { id: 'scene_4_the_unfinished_line', order: 4, title: 'THE UNFINISHED LINE', duration_seconds: 20, location: 'Private study', characters: ['Ethan Hayes'], dialogue: [{ speaker: 'Ethan Hayes', text: 'What did you do, Dad?' }], readiness: 'missing' },
    ],
    validation: { valid: false, errors: ['Missing character asset for Richard Hayes'] },
  } }))

  await page.goto('/')
  await page.getByRole('button', { name: 'Episode production' }).click()
  await expect(page.getByRole('heading', { name: 'THE UNFINISHED LINE', exact: true })).toBeVisible()
  await expect(page.locator('.production-scenes').getByText('Characters: Richard Hayes', { exact: true })).toBeVisible()
  await expect(page.getByText('4 scenes · 78s total')).toBeVisible()
  await expect(page.getByText('1. THE LAST ENTRY')).toBeVisible()
  await expect(page.getByText('4. THE UNFINISHED LINE')).toBeVisible()
  await expect(page.getByText(/Missing background asset for Private study/).first()).toBeVisible()
  await expect(page.getByText(/Not ready · 1 issue\(s\) to resolve/)).toBeVisible()
})
