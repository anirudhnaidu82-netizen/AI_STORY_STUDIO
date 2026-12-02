import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { randomUUID } from 'node:crypto'
import { Buffer } from 'node:buffer'
import { deflateSync } from 'node:zlib'
import { expect, test, type Page } from '@playwright/test'

const projectName = 'AUTOMATED_TEST_PROJECT'
const chapterTitle = 'Automated Test Episode'
const updatedChapterTitle = 'Automated Test Episode Revised'
const heroName = 'Automated Hero'
const unusedCharacterName = 'Temporary Unused Character'
let heroId = ''
let projectId = 0

interface ProjectIdentity {
  id: number
  name: string
  created_at: string
  preexistingProjectIds: number[]
}

async function reopenEpisode(page: Page) {
  await page.goto('/')
  await page.getByRole('navigation', { name: 'Story projects' })
    .getByRole('button', { name: projectName, exact: true }).click()
  await expect(page.getByRole('heading', { name: projectName, exact: true })).toBeVisible()
  const chapter = page.locator('.chapter-row').filter({ hasText: updatedChapterTitle })
  await expect(chapter).toBeVisible()
  await chapter.getByRole('button', { name: 'Open studio' }).click()
  await expect(page.getByRole('heading', { name: updatedChapterTitle, exact: true })).toBeVisible()
}

async function createBeat(page: Page, title: string, summary: string, seconds: number) {
  await page.getByRole('button', { name: /Add beat/ }).click()
  const dialog = page.getByRole('dialog')
  await dialog.getByLabel('Beat title').fill(title)
  await dialog.getByLabel('What happens?').fill(summary)
  await dialog.getByLabel('Estimated duration (seconds)').fill(String(seconds))
  await dialog.getByRole('button', { name: 'Save beat' }).click()
  await expect(page.getByText('Story beat added.', { exact: true })).toBeVisible()
}

async function addScreenplayEntry(
  page: Page,
  values: { type: string; language: string; content: string; character?: string },
) {
  await page.getByRole('button', { name: /Add entry/ }).click()
  const dialog = page.getByRole('dialog')
  await dialog.getByLabel('Entry type').selectOption(values.type)
  await dialog.getByLabel('Language label').selectOption(values.language)
  if (values.character) {
    await dialog.getByLabel('Character (optional)').selectOption(values.character)
  }
  await dialog.getByLabel('Text').fill(values.content)
  await dialog.getByRole('button', { name: 'Add entry', exact: true }).click()
  await expect(page.getByText('Screenplay entry added.', { exact: true })).toBeVisible()
}

async function screenplayContents(page: Page): Promise<string[]> {
  return page.locator('.screenplay-entry__content').evaluateAll((nodes) =>
    nodes.map((node) => node.textContent ?? ''),
  )
}

async function waitForScreenplayLoad(page: Page) {
  await expect.poll(async () => (
    await page.locator('.screenplay-entry').count()
      + await page.getByText('This scene has no screenplay entries yet.').count()
  )).toBeGreaterThan(0)
}

async function redSpriteCenterX(page: Page, timeSeconds: number): Promise<number> {
  return page.locator('video[controls]').evaluate(async (video, time) => {
    const player = video as HTMLVideoElement
    await new Promise<void>((resolve, reject) => {
      const timeout = window.setTimeout(() => reject(new Error('Timed out seeking rendered animation video.')), 10_000)
      player.addEventListener('seeked', () => {
        window.clearTimeout(timeout)
        resolve()
      }, { once: true })
      player.currentTime = time
    })
    const canvas = document.createElement('canvas')
    canvas.width = player.videoWidth
    canvas.height = player.videoHeight
    const context = canvas.getContext('2d', { willReadFrequently: true })
    if (!context) throw new Error('Canvas context is unavailable for the rendered video check.')
    context.drawImage(player, 0, 0)
    const { data } = context.getImageData(0, 0, canvas.width, canvas.height)
    let totalX = 0
    let count = 0
    for (let pixel = 0; pixel < data.length; pixel += 4) {
      if (data[pixel] > 150 && data[pixel + 1] < 100 && data[pixel + 2] > 130) {
        totalX += (pixel / 4) % canvas.width
        count++
      }
    }
    if (count === 0) throw new Error(`No character sprite pixels found at ${time}s.`)
    return totalX / count
  }, timeSeconds)
}

// The test runner source was created through a Windows console that encoded
// these sample strings as Windows-1252. Restore the original UTF-8 test text.
function restoreUtf8Text(value: string): string {
  const windows1252: Record<number, number> = {
    0x20ac: 0x80, 0x201a: 0x82, 0x0192: 0x83, 0x201e: 0x84, 0x2026: 0x85,
    0x2020: 0x86, 0x2021: 0x87, 0x02c6: 0x88, 0x2030: 0x89, 0x0160: 0x8a,
    0x2039: 0x8b, 0x0152: 0x8c, 0x017d: 0x8e, 0x2018: 0x91, 0x2019: 0x92,
    0x201c: 0x93, 0x201d: 0x94, 0x2022: 0x95, 0x2013: 0x96,
    0x02dc: 0x98, 0x2122: 0x99, 0x0161: 0x9a, 0x203a: 0x9b, 0x0153: 0x9c,
    0x017e: 0x9e, 0x0178: 0x9f,
  }
  const bytes: number[] = []
  for (const character of value) {
    const codePoint = character.codePointAt(0)!
    if (codePoint <= 0xff) {
      bytes.push(codePoint)
    } else if (windows1252[codePoint] !== undefined) {
      bytes.push(windows1252[codePoint])
    } else {
      bytes.push(...new TextEncoder().encode(character))
    }
  }
  try {
    return new TextDecoder('utf-8', { fatal: true }).decode(Uint8Array.from(bytes))
  } catch {
    throw new Error(`Invalid recovered UTF-8 test content: ${bytes.map((byte) => byte.toString(16).padStart(2, '0')).join(' ')}`)
  }
}

function crc32(bytes: Buffer): number {
  let crc = 0xffffffff
  for (const byte of bytes) {
    crc ^= byte
    for (let bit = 0; bit < 8; bit++) crc = (crc >>> 1) ^ (crc & 1 ? 0xedb88320 : 0)
  }
  return (crc ^ 0xffffffff) >>> 0
}

function pngChunk(type: string, data: Buffer): Buffer {
  const typeBytes = Buffer.from(type, 'ascii')
  const length = Buffer.alloc(4)
  length.writeUInt32BE(data.length)
  const checksum = Buffer.alloc(4)
  checksum.writeUInt32BE(crc32(Buffer.concat([typeBytes, data])))
  return Buffer.concat([length, typeBytes, data, checksum])
}

function makeTestSpritePng(): Buffer {
  const width = 32
  const height = 40
  const scanlines: Buffer[] = []
  for (let y = 0; y < height; y++) {
    const row = Buffer.alloc(1 + width * 4)
    for (let x = 0; x < width; x++) {
      const offset = 1 + x * 4
      if (Math.hypot(x - width / 2, y - height / 2) <= 13) {
        row[offset] = 240
        row[offset + 1] = 30
        row[offset + 2] = 220
        row[offset + 3] = 255
      }
    }
    scanlines.push(row)
  }
  const ihdr = Buffer.alloc(13)
  ihdr.writeUInt32BE(width, 0)
  ihdr.writeUInt32BE(height, 4)
  ihdr[8] = 8
  ihdr[9] = 6
  return Buffer.concat([
    Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]),
    pngChunk('IHDR', ihdr),
    pngChunk('IDAT', deflateSync(Buffer.concat(scanlines))),
    pngChunk('IEND', Buffer.alloc(0)),
  ])
}

function makeTestSpriteSheetPng(): Buffer {
  const frameWidth = 32
  const frameHeight = 40
  const columns = 4
  const colors = [[240, 30, 20], [30, 230, 40], [30, 60, 240], [240, 220, 20]]
  const width = frameWidth * columns
  const scanlines: Buffer[] = []
  for (let y = 0; y < frameHeight; y++) {
    const row = Buffer.alloc(1 + width * 4)
    for (let x = 0; x < width; x++) {
      const localX = x % frameWidth
      if (Math.hypot(localX - frameWidth / 2, y - frameHeight / 2) <= 13) {
        const offset = 1 + x * 4
        const color = colors[Math.floor(x / frameWidth)]
        row[offset] = color[0]
        row[offset + 1] = color[1]
        row[offset + 2] = color[2]
        row[offset + 3] = 255
      }
    }
    scanlines.push(row)
  }
  const ihdr = Buffer.alloc(13)
  ihdr.writeUInt32BE(width, 0)
  ihdr.writeUInt32BE(frameHeight, 4)
  ihdr[8] = 8
  ihdr[9] = 6
  return Buffer.concat([
    Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]),
    pngChunk('IHDR', ihdr),
    pngChunk('IDAT', deflateSync(Buffer.concat(scanlines))),
    pngChunk('IEND', Buffer.alloc(0)),
  ])
}

function makeFaceOverlayPng(kind: 'happy' | 'sad' | 'open' | 'closed'): Buffer {
  const width = 32
  const height = 40
  const colors = {
    happy: [20, 235, 30],
    sad: [240, 220, 20],
    open: [20, 50, 240],
    closed: [240, 240, 240],
  }
  const yStart = kind === 'happy' || kind === 'sad' ? 7 : 23
  const yEnd = kind === 'happy' || kind === 'sad' ? 12 : 28
  const scanlines: Buffer[] = []
  for (let y = 0; y < height; y++) {
    const row = Buffer.alloc(1 + width * 4)
    for (let x = 0; x < width; x++) {
      if (x >= 13 && x <= 19 && y >= yStart && y <= yEnd) {
        const offset = 1 + x * 4
        const color = colors[kind]
        row[offset] = color[0]
        row[offset + 1] = color[1]
        row[offset + 2] = color[2]
        row[offset + 3] = 255
      }
    }
    scanlines.push(row)
  }
  const ihdr = Buffer.alloc(13)
  ihdr.writeUInt32BE(width, 0)
  ihdr.writeUInt32BE(height, 4)
  ihdr[8] = 8
  ihdr[9] = 6
  return Buffer.concat([
    Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]),
    pngChunk('IHDR', ihdr),
    pngChunk('IDAT', deflateSync(Buffer.concat(scanlines))),
    pngChunk('IEND', Buffer.alloc(0)),
  ])
}

test('creates and verifies one complete episode workflow', async ({ page }) => {
  test.setTimeout(180_000)

  await test.step('dashboard and dedicated test project', async () => {
    await page.goto('/')
    const projectNavigation = page.getByRole('navigation', { name: 'Story projects' })
    const visibleProjects = projectNavigation.getByRole('listitem')
    await expect(visibleProjects.first()).toBeVisible()
    expect(await visibleProjects.count()).toBeGreaterThan(0)

    const baselineResponse = await page.request.get('http://localhost:8000/api/projects')
    expect(baselineResponse.ok()).toBeTruthy()
    const baselineProjects = await baselineResponse.json() as { id: number; name: string }[]
    const existingTestProjects = baselineProjects.filter((project) => project.name === projectName)
    let identity: ProjectIdentity
    if (existingTestProjects.length > 0) {
      const previousRun = JSON.parse(await readFile('test-results/created-project.json', 'utf8')) as ProjectIdentity
      expect(existingTestProjects).toHaveLength(1)
      expect(existingTestProjects[0].id).toBe(previousRun.id)
      projectId = previousRun.id
      const existingChapterResponse = await page.request.get(
        `http://localhost:8000/api/projects/${previousRun.id}/chapters`,
      )
      expect(existingChapterResponse.ok()).toBeTruthy()
      const chapters = await existingChapterResponse.json() as { title: string }[]
      expect(chapters.length).toBeLessThanOrEqual(1)
      if (chapters.length === 1) {
        expect(['Automated Test Episode', updatedChapterTitle]).toContain(chapters[0].title)
      }
      const characterResponse = await page.request.get(
        `http://localhost:8000/api/projects/${previousRun.id}/characters`,
      )
      expect(characterResponse.ok()).toBeTruthy()
      const characters = await characterResponse.json() as { name: string }[]
      expect(characters.length).toBeGreaterThan(0)
      expect(characters.every((character) => [heroName, unusedCharacterName].includes(character.name))).toBe(true)
      identity = previousRun
      await projectNavigation.getByRole('button', { name: projectName, exact: true }).click()
    } else {
      await page.getByRole('button', { name: 'New project' }).click()
      const dialog = page.getByRole('dialog')
      const name = dialog.getByLabel('Project name')
      expect(await name.evaluate((input: HTMLInputElement) => input.required)).toBe(true)
      expect(await name.evaluate((input: HTMLInputElement) => input.checkValidity())).toBe(false)
      await dialog.getByLabel('Project description').fill('Created only by the Playwright test suite.')
      await dialog.getByLabel('Project name').fill(projectName)
      const createResponsePromise = page.waitForResponse((response) =>
        response.url().endsWith('/api/projects') && response.request().method() === 'POST',
      )
      await dialog.getByRole('button', { name: 'Create project' }).click()
      const createResponse = await createResponsePromise
      expect(createResponse.ok()).toBeTruthy()
      const createdProject = await createResponse.json() as ProjectIdentity
      identity = {
        ...createdProject,
        preexistingProjectIds: baselineProjects.map((project) => project.id),
      }
      projectId = identity.id
      await mkdir('test-results', { recursive: true })
      await writeFile('test-results/created-project.json', JSON.stringify(identity, null, 2), 'utf8')
    }
    await expect(page.getByRole('heading', { name: projectName, exact: true })).toBeVisible()
  })

  await test.step('chapter required fields, editing and refresh persistence', async () => {
    await page.getByRole('button', { name: /Add chapter/ }).click()
    const dialog = page.getByRole('dialog')
    const title = dialog.getByLabel('Chapter title')
    expect(await title.evaluate((input: HTMLInputElement) => input.required)).toBe(true)
    expect(await title.evaluate((input: HTMLInputElement) => input.checkValidity())).toBe(false)
    await dialog.getByRole('button', { name: 'Add chapter' }).click()
    await expect(dialog).toBeVisible()
    await dialog.getByRole('button', { name: 'Cancel' }).click()

    let chapterRow = page.locator('.chapter-row').filter({ hasText: /Automated Test Episode/ })
    if (await chapterRow.count() === 0) {
      await page.getByRole('button', { name: /Add chapter/ }).click()
      const createDialog = page.getByRole('dialog')
      await createDialog.getByLabel('Chapter title').fill(chapterTitle)
      await createDialog.getByLabel('Working notes').fill('A first episode draft.')
      await createDialog.getByRole('button', { name: 'Add chapter' }).click()
      await expect(page.locator('.chapter-row').filter({ hasText: chapterTitle })).toBeVisible()
      chapterRow = page.locator('.chapter-row').filter({ hasText: chapterTitle })
    }
    await chapterRow.getByRole('button', { name: 'Edit' }).click()
    const editDialog = page.getByRole('dialog')
    await editDialog.getByLabel('Chapter title').fill(updatedChapterTitle)
    await editDialog.getByLabel('Working notes').fill('Revised notes survive a refresh.')
    await editDialog.getByRole('button', { name: 'Save chapter' }).click()
    await expect(page.locator('.chapter-row')).toContainText(updatedChapterTitle)

    await page.goto('/')
    await page.getByRole('navigation', { name: 'Story projects' })
      .getByRole('button', { name: projectName, exact: true }).click()
    const refreshedChapter = page.locator('.chapter-row').filter({ hasText: updatedChapterTitle })
    await expect(refreshedChapter).toContainText('Revised notes survive a refresh.')
    await refreshedChapter.getByRole('button', { name: 'Open studio' }).click()
  })

  await test.step('character CRUD and reusable profile persistence', async () => {
    await page.getByRole('button', { name: 'Characters', exact: true }).click()
    await expect.poll(async () => (
      await page.locator('.asset-card').count() + await page.getByText('No character profiles yet.').count()
    )).toBeGreaterThan(0)
    let heroCard = page.locator('.asset-card').filter({ hasText: heroName })
    let chosenHeroDescription = 'Blue scarf and a brass compass'
    if (await heroCard.count() === 0) {
      await page.getByRole('button', { name: /Add character/ }).click()
      const createDialog = page.getByRole('dialog')
      await createDialog.getByLabel('Character name').fill(heroName)
      await createDialog.getByLabel('Story role').fill('Hero')
      await createDialog.getByLabel('Visual description').fill('Blue scarf and a brass compass')
      await createDialog.getByLabel('Personality').fill('Curious and kind')
      await createDialog.getByLabel('Notes').fill('Created by the E2E suite')
      const characterResponsePromise = page.waitForResponse((response) =>
        response.url().includes('/api/projects/')
          && response.url().endsWith('/characters')
          && response.request().method() === 'POST',
      )
      await createDialog.getByRole('button', { name: 'Add character' }).click()
      const characterResponse = await characterResponsePromise
      expect(characterResponse.ok()).toBeTruthy()
      heroId = String((await characterResponse.json() as { id: number }).id)
    } else {
      const response = await page.request.get(`http://localhost:8000/api/projects/${projectId}/characters`)
      const existingCharacters = await response.json() as { id: number; name: string }[]
      const hero = existingCharacters.find((character) => character.name === heroName
        && character.visual_description === 'A red scarf and a brass compass')
        ?? existingCharacters.find((character) => character.name === heroName)
      expect(hero).toBeDefined()
      heroId = String(hero!.id)
      chosenHeroDescription = hero!.visual_description
      heroCard = page.locator('.asset-card').filter({ hasText: heroName })
        .filter({ hasText: chosenHeroDescription }).first()
    }
    await expect(heroCard.first()).toBeVisible()

    heroCard = page.locator('.asset-card').filter({ hasText: heroName })
      .filter({ hasText: chosenHeroDescription }).first()
    await heroCard.getByRole('button', { name: 'Edit' }).click()
    const editDialog = page.getByRole('dialog')
    await editDialog.getByLabel('Visual description').fill('A red scarf and a brass compass')
    await editDialog.getByLabel('Personality').fill('Patient, brave and thoughtful')
    await editDialog.getByRole('button', { name: 'Save character' }).click()
    await expect(page.locator('.asset-card').filter({ hasText: 'A red scarf and a brass compass' })).toBeVisible()

    let unusedCard = page.locator('.asset-card').filter({ hasText: unusedCharacterName }).first()
    if (await unusedCard.count() === 0) {
      await page.getByRole('button', { name: /Add character/ }).click()
      const createDialog = page.getByRole('dialog')
      await createDialog.getByLabel('Character name').fill(unusedCharacterName)
      await createDialog.getByRole('button', { name: 'Add character' }).click()
      unusedCard = page.locator('.asset-card').filter({ hasText: unusedCharacterName })
    }
    await expect(unusedCard).toBeVisible()
    page.once('dialog', (confirmation) => confirmation.accept())
    await unusedCard.getByRole('button', { name: 'Delete' }).click()
    await expect(page.getByText('Character deleted.', { exact: true })).toBeVisible()
    await expect(page.locator('.asset-card').filter({ hasText: unusedCharacterName })).toHaveCount(0)

    await reopenEpisode(page)
    await page.getByRole('button', { name: 'Characters', exact: true }).click()
    await expect(page.locator('.asset-card').filter({ hasText: 'A red scarf and a brass compass' })).toBeVisible()
    await expect(page.locator('.asset-card').filter({ hasText: 'Patient, brave and thoughtful' })).toBeVisible()
  })

  await test.step('outline editing, ordering and refresh persistence', async () => {
    await page.getByRole('button', { name: 'Outline', exact: true }).click()
    await expect.poll(async () => (
      await page.locator('.story-item__copy h3').count() + await page.getByText('The outline is ready to begin.').count()
    )).toBeGreaterThan(0)
    let beatTitles = await page.locator('.story-item__copy h3').allTextContents()
    if (!beatTitles.includes('Arrival')) await createBeat(page, 'Arrival', 'A traveler reaches the village.', 35)
    if (!beatTitles.includes('Discovery of the map')) await createBeat(page, 'Discovery', 'A hidden map is found.', 50)

    const discovery = page.locator('.story-item').filter({ hasText: /Discovery/ })
    await discovery.getByRole('button', { name: 'Edit' }).click()
    const dialog = page.getByRole('dialog')
    await dialog.getByLabel('Beat title').fill('Discovery of the map')
    await dialog.getByLabel('What happens?').fill('The hero finds an old map under the tree.')
    await dialog.getByRole('button', { name: 'Save beat' }).click()

    beatTitles = await page.locator('.story-item__copy h3').allTextContents()
    if (beatTitles.indexOf('Discovery of the map') === 0) {
      await page.getByRole('button', { name: 'Move Arrival up' }).click()
      await expect(page.getByText('Beat order saved.', { exact: true })).toBeVisible()
    }
    await page.getByRole('button', { name: 'Move Discovery of the map up' }).click()
    await expect(page.getByText('Beat order saved.', { exact: true })).toBeVisible()
    await expect(page.locator('.story-item__copy h3')).toHaveText(['Discovery of the map', 'Arrival'])
    await reopenEpisode(page)
    await expect(page.locator('.story-item__copy h3')).toHaveText(['Discovery of the map', 'Arrival'])
  })

  await test.step('scenes, character assignment, beat links and ordering', async () => {
    await page.getByRole('navigation', { name: 'Episode workspace' }).getByRole('button', { name: 'Scenes', exact: true }).click()
    await expect.poll(async () => (
      await page.locator('.scene-item').count() + await page.getByText('No scenes yet.').count()
    )).toBeGreaterThan(0)
    let sceneTitles = await page.locator('.scene-item .story-item__copy h3').allTextContents()
    if (!sceneTitles.includes('Courtyard at dusk')) {
      await page.getByRole('button', { name: /Add scene/ }).click()
      const createDialog = page.getByRole('dialog')
      await createDialog.getByLabel('Scene title').fill('Courtyard at dusk')
      await createDialog.getByLabel('Scene summary').fill('The hero notices the map symbol.')
      await createDialog.getByLabel('Outline beat').selectOption({ label: '1. Discovery of the map' })
      await createDialog.getByRole('checkbox', { name: heroName }).first().check()
      await createDialog.getByRole('button', { name: 'Save scene' }).click()
    }
    if (!sceneTitles.includes('River crossing')) {
      await page.getByRole('button', { name: /Add scene/ }).click()
      const createDialog = page.getByRole('dialog')
      await createDialog.getByLabel('Scene title').fill('River crossing')
      await createDialog.getByLabel('Scene summary').fill('The river blocks the path.')
      await createDialog.getByLabel('Outline beat').selectOption({ label: '2. Arrival' })
      await createDialog.getByRole('checkbox', { name: heroName }).first().check()
      await createDialog.getByRole('button', { name: 'Save scene' }).click()
    }
    await expect(page.locator('.scene-item').filter({ hasText: 'Courtyard at dusk' }).first()).toContainText(heroName)
    await expect(page.locator('.scene-item').filter({ hasText: 'Courtyard at dusk' }).first()).toContainText('Discovery of the map')

    const riverScene = page.locator('.scene-item').filter({ hasText: 'River crossing' }).first()
    await riverScene.getByRole('button', { name: 'Edit' }).click()
    const sceneDialog = page.getByRole('dialog')
    await sceneDialog.getByLabel('Scene summary').fill('Revised: the hero finds stepping stones.')
    await sceneDialog.getByRole('button', { name: 'Save scene' }).click()

    sceneTitles = await page.locator('.scene-item .story-item__copy h3').allTextContents()
    if (sceneTitles.indexOf('River crossing') === 0) {
      await page.locator('.scene-item').filter({ hasText: 'Courtyard at dusk' }).first()
        .getByRole('button', { name: 'Move Courtyard at dusk up' }).click()
      await expect(page.getByText('Scene order saved.', { exact: true })).toBeVisible()
    }
    await page.locator('.scene-item').filter({ hasText: 'River crossing' }).first()
      .getByRole('button', { name: 'Move River crossing up' }).click()
    await expect(page.getByText('Scene order saved.', { exact: true })).toBeVisible()
    await expect.poll(async () => (await page.locator('.scene-item .story-item__copy h3').allTextContents()).slice(0, 2))
      .toEqual(['River crossing', 'Courtyard at dusk'])
    await reopenEpisode(page)
    await page.getByRole('navigation', { name: 'Episode workspace' }).getByRole('button', { name: 'Scenes', exact: true }).click()
    await expect.poll(async () => (await page.locator('.scene-item .story-item__copy h3').allTextContents()).slice(0, 2))
      .toEqual(['River crossing', 'Courtyard at dusk'])
    await expect(page.locator('.scene-item').filter({ hasText: 'Revised: the hero finds stepping stones.' }).first()).toBeVisible()
  })

  await test.step('multilingual screenplay CRUD, exact text, ordering and persistence', async () => {
    const courtyard = page.locator('.scene-item').filter({ hasText: 'Courtyard at dusk' }).first()
    await courtyard.getByRole('button', { name: 'Screenplay' }).click()
    await waitForScreenplayLoad(page)

    const entries = [
      { type: 'scene_description', language: 'te', content: 'గ్రామం, సాయంత్రం.\nచంద్రకాంతి నేలపై పడుతుంది.' },
      { type: 'action', language: 'en', content: 'He opens the old letter.' },
      { type: 'dialogue', language: 'te', content: 'తెలుగు సంభాషణ పరీక్ష.', character: heroId },
      { type: 'dialogue', language: 'hi', content: 'हिन्दी संवाद परीक्षण।', character: heroId },
      { type: 'dialogue', language: 'en', content: 'The river remembers everything!', character: heroId },
      { type: 'dialogue', language: 'te-en', content: "ఇది mixed dialogue, isn't it?", character: heroId },
      { type: 'dialogue', language: 'hi-en', content: 'यह mixed dialogue है — listen!', character: heroId },
      { type: 'dialogue', language: 'te-hi-en', content: 'తెలుగు और हिन्दी — English!\nరెండో పంక్తి, दूसरी पंक्ति.', character: heroId },
      { type: 'narration', language: 'te', content: 'వాన మొదలైంది...' },
      { type: 'transition', language: 'en', content: 'DISSOLVE TO: DAWN.' },
    ].map((entry) => ({ ...entry, content: restoreUtf8Text(entry.content) }))
    const revisedAction = 'He opens the old letter.\nIt reads: "Go home!"'
    for (const entry of entries) {
      const currentContents = await screenplayContents(page)
      if (entry.content === 'He opens the old letter.' && currentContents.includes(revisedAction)) continue
      if (!currentContents.includes(entry.content)) await addScreenplayEntry(page, entry)
    }

    const expectedDialogue = page.locator('.screenplay-entry').filter({ hasText: entries[2].content })
    await expect(expectedDialogue).toContainText(heroName)
    const expectedContents = entries.map((entry) => entry.content === 'He opens the old letter.'
      ? revisedAction
      : entry.content)

    const actionEntry = page.locator('.screenplay-entry').filter({ hasText: 'He opens the old letter.' }).first()
    await actionEntry.getByRole('button', { name: 'Edit' }).click()
    const editDialog = page.getByRole('dialog')
    await editDialog.getByLabel('Text').fill(revisedAction)
    await editDialog.getByRole('button', { name: 'Save entry' }).click()
    await expect(page.getByText('Screenplay entry saved.', { exact: true })).toBeVisible()
    expect([...(await screenplayContents(page))].sort()).toEqual([...expectedContents].sort())
    const beforeReorder = await screenplayContents(page)

    await page.getByRole('button', { name: 'Move entry 1 down' }).click()
    await expect(page.getByText('Screenplay order saved.', { exact: true })).toBeVisible()
    const reorderedContents = [...beforeReorder]
    ;[reorderedContents[0], reorderedContents[1]] = [reorderedContents[1], reorderedContents[0]]
    expect(await screenplayContents(page)).toEqual(reorderedContents)

    const transitionEntry = page.locator('.screenplay-entry').filter({ hasText: 'DISSOLVE TO: DAWN.' })
    page.once('dialog', (confirmation) => confirmation.accept())
    await transitionEntry.getByRole('button', { name: 'Delete' }).click()
    await expect(page.getByText('Screenplay entry deleted.', { exact: true })).toBeVisible()
    const retainedContents = reorderedContents.filter((content) => content !== 'DISSOLVE TO: DAWN.')
    expect(await screenplayContents(page)).toEqual(retainedContents)

    await reopenEpisode(page)
    await page.getByRole('navigation', { name: 'Episode workspace' }).getByRole('button', { name: 'Scenes', exact: true }).click()
    await page.locator('.scene-item').filter({ hasText: 'Courtyard at dusk' }).first()
      .getByRole('button', { name: 'Screenplay' }).click()
    await waitForScreenplayLoad(page)
    expect(await screenplayContents(page)).toEqual(retainedContents)
  })

  await test.step('safe deletion rejects referenced scene and character without data loss', async () => {
    await page.locator('.screenplay-workspace').getByRole('button', { name: /Scenes/ }).click()
    const scene = page.locator('.scene-item').filter({ hasText: 'Courtyard at dusk' }).first()
    page.once('dialog', (confirmation) => confirmation.accept())
    await scene.getByRole('button', { name: 'Delete' }).click()
    await expect(page.getByRole('alert')).toContainText('Scene has screenplay entries')
    await expect(page.locator('.scene-item').filter({ hasText: 'Courtyard at dusk' }).first()).toBeVisible()

    await page.getByRole('button', { name: 'Characters', exact: true }).click()
    const heroCard = page.locator('.asset-card').filter({ hasText: heroName })
      .filter({ hasText: 'A red scarf and a brass compass' }).first()
    page.once('dialog', (confirmation) => confirmation.accept())
    await heroCard.getByRole('button', { name: 'Delete' }).click()
    await expect(page.getByRole('alert')).toContainText('Character is assigned to one or more scenes')
    await expect(page.locator('.asset-card').filter({ hasText: heroName }).first()).toBeVisible()
  })

  await test.step('render an episode scene and play the generated video', async () => {
    const chapterResponse = await page.request.get(`http://localhost:8000/api/projects/${projectId}/chapters`)
    expect(chapterResponse.ok()).toBeTruthy()
    const chapters = await chapterResponse.json() as { id: number; title: string }[]
    const chapter = chapters.find((item) => item.title === updatedChapterTitle)
    expect(chapter).toBeTruthy()
    const sceneResponse = await page.request.get(
      `http://localhost:8000/api/projects/${projectId}/chapters/${chapter!.id}/scenes`,
    )
    expect(sceneResponse.ok()).toBeTruthy()
    const scenes = await sceneResponse.json() as {
      id: number
      title: string
      estimated_duration_seconds: number | null
    }[]
    const renderScene = scenes.find((item) => item.title === 'River crossing')
    expect(renderScene).toBeTruthy()

    await page.getByRole('navigation', { name: 'Episode workspace' })
      .getByRole('button', { name: 'Scenes', exact: true }).click()
    const imageFilename = 'village_sunset.png'
    await page.getByLabel('Background image filename for River crossing').fill(imageFilename)

    const renderResponsePromise = page.waitForResponse((response) =>
      response.url().endsWith(`/api/projects/${projectId}/chapters/${chapter!.id}/render`)
      && response.request().method() === 'POST',
    )
    await page.getByRole('button', { name: 'Render Episode', exact: true }).click()
    const renderResponse = await renderResponsePromise
    expect(renderResponse.status()).toBe(201)
    const submittedPayload = renderResponse.request().postDataJSON() as {
      scenes: { scene_id: number; image_filename: string; duration_seconds: number }[]
    }
    expect(submittedPayload.scenes).toEqual([{
      scene_id: renderScene!.id,
      image_filename: imageFilename,
      duration_seconds: renderScene!.estimated_duration_seconds && renderScene!.estimated_duration_seconds > 0
        ? renderScene!.estimated_duration_seconds
        : 5,
    }])
    const renderedVideo = await renderResponse.json() as {
      project_id: number
      chapter_id: number
      filename: string
      relative_path: string
      scene_count: number
    }
    expect(renderedVideo.project_id).toBe(projectId)
    expect(renderedVideo.chapter_id).toBe(chapter!.id)
    expect(renderedVideo.scene_count).toBe(1)
    expect(renderedVideo.filename).toMatch(/^chapter_\d+_[0-9a-f]{32}\.mp4$/)

    const renderArtifactsPath = 'test-results/rendered-videos.json'
    let renderArtifacts: { project_id: number; chapter_id: number; filename: string }[] = []
    try {
      renderArtifacts = JSON.parse(await readFile(renderArtifactsPath, 'utf8')) as typeof renderArtifacts
    } catch {
      await mkdir('test-results', { recursive: true })
    }
    renderArtifacts.push({
      project_id: projectId,
      chapter_id: chapter!.id,
      filename: renderedVideo.filename,
    })
    await writeFile(renderArtifactsPath, JSON.stringify(renderArtifacts, null, 2), 'utf8')

    await expect(page.getByRole('status').filter({ hasText: 'Episode rendered:' }))
      .toContainText(renderedVideo.filename)
    const player = page.locator('video[controls]')
    await expect(player).toBeVisible()
    const videoUrl = await player.getAttribute('src')
    expect(videoUrl).toBe(`/api/renders/${renderedVideo.filename}`)
    const videoResponse = await page.request.get(new URL(videoUrl!, page.url()).toString())
    expect(videoResponse.status()).toBe(200)
    expect(videoResponse.headers()['content-type']).toContain('video/mp4')
    expect(Number(videoResponse.headers()['content-length'])).toBeGreaterThan(0)
  })

  await test.step('animate one transparent character sprite with keyframes', async () => {
    const chapterResponse = await page.request.get(`http://localhost:8000/api/projects/${projectId}/chapters`)
    const chapters = await chapterResponse.json() as { id: number; title: string }[]
    const chapter = chapters.find((item) => item.title === updatedChapterTitle)
    expect(chapter).toBeTruthy()
    const sceneResponse = await page.request.get(
      `http://localhost:8000/api/projects/${projectId}/chapters/${chapter!.id}/scenes`,
    )
    const scenes = await sceneResponse.json() as { id: number; title: string; estimated_duration_seconds: number | null }[]
    const scene = scenes.find((item) => item.title === 'River crossing')
    expect(scene).toBeTruthy()

    const spriteFilename = `e2e_character_${randomUUID().replaceAll('-', '')}.png`
    await writeFile(`workspace/assets/images/${spriteFilename}`, makeTestSpritePng(), { flag: 'wx' })
    const spriteArtifactPath = 'test-results/generated-sprites.json'
    let spriteArtifacts: { project_id: number; filename: string }[] = []
    try {
      spriteArtifacts = JSON.parse(await readFile(spriteArtifactPath, 'utf8')) as typeof spriteArtifacts
    } catch {
      await mkdir('test-results', { recursive: true })
    }
    spriteArtifacts.push({ project_id: projectId, filename: spriteFilename })
    await writeFile(spriteArtifactPath, JSON.stringify(spriteArtifacts, null, 2), 'utf8')

    const animationDetails = page.locator('.episode-render-scene').filter({ hasText: 'River crossing' })
      .locator('details')
    if (!(await animationDetails.evaluate((details) => (details as HTMLDetailsElement).open))) {
      await animationDetails.locator('summary').click()
    }
    await page.getByLabel('Character sprite filename for River crossing').fill(spriteFilename)
    await page.getByLabel('Stop X for River crossing').fill('900')
    const renderResponsePromise = page.waitForResponse((response) =>
      response.url().endsWith(`/api/projects/${projectId}/chapters/${chapter!.id}/render`)
      && response.request().method() === 'POST',
    )
    await page.getByRole('button', { name: 'Render Episode', exact: true }).click()
    const renderResponse = await renderResponsePromise
    expect(renderResponse.status()).toBe(201)
    const requestBody = renderResponse.request().postDataJSON() as {
      scenes: { scene_id: number; character_animation?: { sprite_filename: string; keyframes: { time_seconds: number; x: number; y: number; scale: number; rotation_degrees: number; opacity: number }[] } }[]
    }
    expect(requestBody.scenes).toHaveLength(1)
    expect(requestBody.scenes[0].scene_id).toBe(scene!.id)
    expect(requestBody.scenes[0].character_animation?.sprite_filename).toBe(spriteFilename)
    expect(requestBody.scenes[0].character_animation?.keyframes.length).toBeGreaterThanOrEqual(2)
    expect(requestBody.scenes[0].character_animation?.keyframes.at(-1)?.x).toBe(900)

    const renderedVideo = await renderResponse.json() as { filename: string; relative_path: string }
    const renderArtifactsPath = 'test-results/rendered-videos.json'
    let renderArtifacts: { project_id: number; chapter_id: number; filename: string }[] = []
    try {
      renderArtifacts = JSON.parse(await readFile(renderArtifactsPath, 'utf8')) as typeof renderArtifacts
    } catch {
      await mkdir('test-results', { recursive: true })
    }
    renderArtifacts.push({ project_id: projectId, chapter_id: chapter!.id, filename: renderedVideo.filename })
    await writeFile(renderArtifactsPath, JSON.stringify(renderArtifacts, null, 2), 'utf8')

    await expect(page.getByRole('status').filter({ hasText: 'Episode rendered:' }))
      .toContainText(renderedVideo.filename)
    const player = page.locator('video[controls]')
    await expect(player).toBeVisible()
    const playerUrl = await player.getAttribute('src')
    const videoResponse = await page.request.get(new URL(playerUrl!, page.url()).toString())
    expect(videoResponse.status()).toBe(200)
    expect(videoResponse.headers()['content-type']).toContain('video/mp4')
    await expect.poll(() => player.evaluate((video) => (video as HTMLVideoElement).readyState))
      .toBeGreaterThan(0)
    const expectedDuration = scene!.estimated_duration_seconds && scene!.estimated_duration_seconds > 0
      ? scene!.estimated_duration_seconds
      : 5
    expect(await player.evaluate((video) => (video as HTMLVideoElement).duration))
      .toBeCloseTo(expectedDuration, 1)
    const centerWhileMoving = await redSpriteCenterX(page, expectedDuration * 0.4)
    const centerAfterStopping = await redSpriteCenterX(page, expectedDuration * 0.9)
    expect(centerAfterStopping - centerWhileMoving).toBeGreaterThan(300)
  })

  await test.step('render looping frame-based walk from a configured sprite sheet', async () => {
    const chapterResponse = await page.request.get(`http://localhost:8000/api/projects/${projectId}/chapters`)
    const chapters = await chapterResponse.json() as { id: number; title: string }[]
    const chapter = chapters.find((item) => item.title === updatedChapterTitle)
    expect(chapter).toBeTruthy()
    const sceneResponse = await page.request.get(
      `http://localhost:8000/api/projects/${projectId}/chapters/${chapter!.id}/scenes`,
    )
    const scenes = await sceneResponse.json() as { id: number; title: string; estimated_duration_seconds: number | null }[]
    const scene = scenes.find((item) => item.title === 'River crossing')
    expect(scene).toBeTruthy()

    const sheetFilename = `e2e_sheet_${randomUUID().replaceAll('-', '')}.png`
    await writeFile(`workspace/assets/images/${sheetFilename}`, makeTestSpriteSheetPng(), { flag: 'wx' })
    const spriteArtifactPath = 'test-results/generated-sprites.json'
    const spriteArtifacts = JSON.parse(await readFile(spriteArtifactPath, 'utf8')) as { project_id: number; filename: string }[]
    spriteArtifacts.push({ project_id: projectId, filename: sheetFilename })
    await writeFile(spriteArtifactPath, JSON.stringify(spriteArtifacts, null, 2), 'utf8')

    const sheetAnimationDetails = page.locator('.episode-render-scene').filter({ hasText: 'River crossing' })
      .locator('details')
    if (!(await sheetAnimationDetails.evaluate((details) => (details as HTMLDetailsElement).open))) {
      await sheetAnimationDetails.locator('summary').click()
    }
    await page.getByLabel('Animation source for River crossing').selectOption('sprite_sheet')
    await page.getByLabel('Character sprite filename for River crossing').fill(sheetFilename)
    await page.getByLabel('Frame width for River crossing').fill('32')
    await page.getByLabel('Frame height for River crossing').fill('40')
    await page.getByLabel('Columns for River crossing').fill('4')
    await page.getByLabel('Rows for River crossing').fill('1')
    await page.getByLabel('Selected state row for River crossing').fill('0')
    await page.getByLabel('Animation FPS for River crossing').fill('4')
    await page.getByLabel('Playback speed for River crossing').fill('1')
    await page.getByLabel('Animation state for River crossing').selectOption('walk')
    await page.getByLabel('Facing direction for River crossing').selectOption('right')
    await page.getByLabel('Loop animation for River crossing').check()
    await page.getByLabel('Start X for River crossing').fill('640')
    await page.getByLabel('Stop X for River crossing').fill('640')

    const renderResponsePromise = page.waitForResponse((response) =>
      response.url().endsWith(`/api/projects/${projectId}/chapters/${chapter!.id}/render`)
        && response.request().method() === 'POST',
    )
    await page.getByRole('button', { name: 'Render Episode', exact: true }).click()
    const renderResponse = await renderResponsePromise
    expect(renderResponse.status()).toBe(201)
    const requestBody = renderResponse.request().postDataJSON() as {
      scenes: { character_animation?: {
        sprite_filename: string
        sprite_sheet: { frame_width: number; frame_height: number; columns: number; rows: number; state_row: number }
        animation_state: string
        animation_fps: number
        playback_speed: number
        loop: boolean
        facing: string
      } }[]
    }
    const animation = requestBody.scenes[0].character_animation
    expect(animation?.sprite_filename).toBe(sheetFilename)
    expect(animation?.sprite_sheet).toEqual({
      frame_width: 32, frame_height: 40, columns: 4, rows: 1, state_row: 0,
    })
    expect(animation?.animation_state).toBe('walk')
    expect(animation?.animation_fps).toBe(4)
    expect(animation?.playback_speed).toBe(1)
    expect(animation?.loop).toBe(true)
    expect(animation?.facing).toBe('right')

    const renderedVideo = await renderResponse.json() as { filename: string }
    const renderArtifactsPath = 'test-results/rendered-videos.json'
    const renderArtifacts = JSON.parse(await readFile(renderArtifactsPath, 'utf8')) as { project_id: number; chapter_id: number; filename: string }[]
    renderArtifacts.push({ project_id: projectId, chapter_id: chapter!.id, filename: renderedVideo.filename })
    await writeFile(renderArtifactsPath, JSON.stringify(renderArtifacts, null, 2), 'utf8')
    await expect(page.getByRole('status').filter({ hasText: 'Episode rendered:' })).toContainText(renderedVideo.filename)
    const player = page.locator('video[controls]')
    await expect.poll(() => player.evaluate((video) => (video as HTMLVideoElement).readyState)).toBeGreaterThan(0)
    const sampleColor = async (timeSeconds: number) => player.evaluate(async (video, time) => {
      const playerElement = video as HTMLVideoElement
      await new Promise<void>((resolve, reject) => {
        const timeout = window.setTimeout(() => reject(new Error('Timed out sampling sprite sheet frame.')), 10_000)
        playerElement.addEventListener('seeked', () => {
          window.clearTimeout(timeout)
          resolve()
        }, { once: true })
        playerElement.currentTime = time
      })
      const canvas = document.createElement('canvas')
      canvas.width = playerElement.videoWidth
      canvas.height = playerElement.videoHeight
      const context = canvas.getContext('2d')
      if (!context) throw new Error('Canvas context is unavailable for the sprite sheet check.')
      context.drawImage(playerElement, 0, 0)
      return [...context.getImageData(640, 540, 1, 1).data.slice(0, 3)]
    }, timeSeconds)
    const firstSample = await sampleColor(0.9)
    const secondSample = await sampleColor(1.15)
    expect(firstSample).not.toEqual(secondSample)
  })

  await test.step('render timed expressions and dialogue mouth animation', async () => {
    const riverScene = page.locator('.scene-item').filter({ hasText: 'River crossing' }).first()
    await riverScene.getByRole('button', { name: 'Screenplay' }).click()
    await waitForScreenplayLoad(page)
    const dialogueText = 'The moon is listening.'
    if (!(await screenplayContents(page)).includes(dialogueText)) {
      await addScreenplayEntry(page, {
        type: 'dialogue', language: 'en', content: dialogueText, character: heroId,
      })
    }
    await page.locator('.screenplay-workspace').getByRole('button', { name: /Scenes/ }).click()

    const chapterResponse = await page.request.get(`http://localhost:8000/api/projects/${projectId}/chapters`)
    const chapters = await chapterResponse.json() as { id: number; title: string }[]
    const chapter = chapters.find((item) => item.title === updatedChapterTitle)
    expect(chapter).toBeTruthy()
    const sceneResponse = await page.request.get(
      `http://localhost:8000/api/projects/${projectId}/chapters/${chapter!.id}/scenes`,
    )
    const scenes = await sceneResponse.json() as { id: number; title: string }[]
    const scene = scenes.find((item) => item.title === 'River crossing')
    expect(scene).toBeTruthy()
    const screenplayResponse = await page.request.get(
      `http://localhost:8000/api/projects/${projectId}/chapters/${chapter!.id}/scenes/${scene!.id}/screenplay`,
    )
    expect(screenplayResponse.ok()).toBeTruthy()
    const entries = await screenplayResponse.json() as { id: number; entry_type: string; content: string }[]
    const dialogue = entries.find((entry) => entry.entry_type === 'dialogue' && entry.content === dialogueText)
    expect(dialogue).toBeTruthy()

    const artifactPath = 'test-results/generated-sprites.json'
    const spriteArtifacts = JSON.parse(await readFile(artifactPath, 'utf8')) as { project_id: number; filename: string }[]
    const baseSprite = spriteArtifacts.find((artifact) => artifact.project_id === projectId
      && artifact.filename.startsWith('e2e_character_'))
    expect(baseSprite).toBeTruthy()
    const faceFiles = {} as Record<'happy' | 'sad' | 'open' | 'closed', string>
    for (const state of ['happy', 'sad', 'open', 'closed'] as const) {
      const filename = `e2e_face_${state}_${randomUUID().replaceAll('-', '')}.png`
      await writeFile(`workspace/assets/images/${filename}`, makeFaceOverlayPng(state), { flag: 'wx' })
      spriteArtifacts.push({ project_id: projectId, filename })
      faceFiles[state] = filename
    }
    await writeFile(artifactPath, JSON.stringify(spriteArtifacts, null, 2), 'utf8')

    const animationDetails = page.locator('.episode-render-scene').filter({ hasText: 'River crossing' })
      .locator('details')
    if (!(await animationDetails.evaluate((details) => (details as HTMLDetailsElement).open))) {
      await animationDetails.locator('summary').click()
    }
    await page.getByLabel('Background image filename for River crossing').fill('village_sunset.png')
    await page.getByLabel('Character sprite filename for River crossing').fill(baseSprite!.filename)
    await page.getByLabel('Start X for River crossing').fill('640')
    await page.getByLabel('Start Y for River crossing').fill('360')
    await page.getByLabel('Stop X for River crossing').fill('640')
    await page.getByLabel('Stop Y for River crossing').fill('360')
    await page.getByLabel('Start scale for River crossing').fill('1')
    await page.getByLabel('Stop scale for River crossing').fill('1')
    for (const state of ['happy', 'sad'] as const) {
      await page.getByLabel(`${state[0].toUpperCase() + state.slice(1)} expression overlay filename for River crossing`)
        .fill(faceFiles[state])
    }
    await page.getByLabel('Add expression change for River crossing').click()
    await page.getByLabel('Add expression change for River crossing').click()
    await page.getByLabel('Expression change 1 time for River crossing').fill('0')
    await page.getByLabel('Expression change 1 state for River crossing').selectOption('happy')
    await page.getByLabel('Expression change 2 time for River crossing').fill('1')
    await page.getByLabel('Expression change 2 state for River crossing').selectOption('sad')
    await page.getByLabel('open mouth overlay filename for River crossing', { exact: true }).fill(faceFiles.open)
    await page.getByLabel('closed mouth overlay filename for River crossing', { exact: true }).fill(faceFiles.closed)
    await page.getByLabel('Mouth sequence for River crossing').fill('open, closed')
    await page.getByLabel(`Dialogue start time for River crossing entry ${dialogue!.id}`).fill('0.2')
    await page.getByLabel(`Dialogue duration for River crossing entry ${dialogue!.id}`).fill('1.2')

    const renderResponsePromise = page.waitForResponse((response) =>
      response.url().endsWith(`/api/projects/${projectId}/chapters/${chapter!.id}/render`)
        && response.request().method() === 'POST',
    )
    await page.getByRole('button', { name: 'Render Episode', exact: true }).click()
    const renderResponse = await renderResponsePromise
    expect(renderResponse.status()).toBe(201)
    const requestBody = renderResponse.request().postDataJSON() as {
      scenes: { character_animation?: { facial_animation?: {
        expression_keyframes: { time_seconds: number; expression: string }[]
        dialogue_timings: { screenplay_entry_id: number; start_time_seconds: number; duration_seconds: number }[]
        mouth_sequence: string[]
      } } }[]
    }
    const facialAnimation = requestBody.scenes[0].character_animation?.facial_animation
    expect(facialAnimation?.expression_keyframes).toEqual([
      { time_seconds: 0, expression: 'happy' },
      { time_seconds: 1, expression: 'sad' },
    ])
    expect(facialAnimation?.dialogue_timings).toEqual([{
      screenplay_entry_id: dialogue!.id, start_time_seconds: 0.2, duration_seconds: 1.2,
    }])
    expect(facialAnimation?.mouth_sequence).toEqual(['open', 'closed'])

    const renderedVideo = await renderResponse.json() as { filename: string }
    const renderArtifactsPath = 'test-results/rendered-videos.json'
    const renderArtifacts = JSON.parse(await readFile(renderArtifactsPath, 'utf8')) as { project_id: number; chapter_id: number; filename: string }[]
    renderArtifacts.push({ project_id: projectId, chapter_id: chapter!.id, filename: renderedVideo.filename })
    await writeFile(renderArtifactsPath, JSON.stringify(renderArtifacts, null, 2), 'utf8')
    await expect(page.getByRole('status').filter({ hasText: 'Episode rendered:' })).toContainText(renderedVideo.filename)
    const player = page.locator('video[controls]')
    await expect.poll(() => player.evaluate((video) => (video as HTMLVideoElement).readyState)).toBeGreaterThan(0)
    const samplePixel = async (timeSeconds: number, y: number) => player.evaluate(async (video, point) => {
      const playerElement = video as HTMLVideoElement
      await new Promise<void>((resolve, reject) => {
        const timeout = window.setTimeout(() => reject(new Error('Timed out sampling facial animation.')), 10_000)
        playerElement.addEventListener('seeked', () => {
          window.clearTimeout(timeout)
          resolve()
        }, { once: true })
        playerElement.currentTime = point.time
      })
      const canvas = document.createElement('canvas')
      canvas.width = playerElement.videoWidth
      canvas.height = playerElement.videoHeight
      const context = canvas.getContext('2d')
      if (!context) throw new Error('Canvas context is unavailable for the facial animation check.')
      context.drawImage(playerElement, 0, 0)
      return [...context.getImageData(640, point.y, 1, 1).data.slice(0, 3)]
    }, { time: timeSeconds, y })
    expect(await samplePixel(0.9, 350)).not.toEqual(await samplePixel(1.2, 350))
    expect(await samplePixel(0.9, 366)).not.toEqual(await samplePixel(1.1, 366))
  })
})
