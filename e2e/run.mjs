import { DatabaseSync } from 'node:sqlite'
import { spawnSync } from 'node:child_process'
import { readFile } from 'node:fs/promises'
import { existsSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const repoRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const testProjectName = 'AUTOMATED_TEST_PROJECT'

function databasePath() {
  const databaseUrl = process.env.AI_STORY_STUDIO_DATABASE_URL
  if (!databaseUrl) return path.join(repoRoot, 'workspace', 'ai_story_studio.db')
  const match = databaseUrl.match(/^sqlite:\/\/\/(.+)$/)
  if (!match || match[1] === ':memory:') {
    throw new Error('E2E safety check stopped: the configured database is not a file-based SQLite database.')
  }
  let filename = decodeURIComponent(match[1])
  if (process.platform === 'win32' && /^\/[A-Za-z]:\//.test(filename)) filename = filename.slice(1)
  return path.resolve(repoRoot, filename)
}

async function preflight() {
  const [frontend, health, apiProjects] = await Promise.all([
    fetch('http://localhost:5173'),
    fetch('http://localhost:8000/api/health'),
    fetch('http://localhost:8000/api/projects'),
  ])
  if (!frontend.ok || !health.ok || !apiProjects.ok) {
    throw new Error('E2E safety check stopped: confirm the existing frontend and backend servers are running.')
  }

  const projects = await apiProjects.json()
  const matchingTestProjects = projects.filter((project) => project.name === testProjectName)
  if (matchingTestProjects.length > 0) {
    const identityPath = path.join(repoRoot, 'test-results', 'created-project.json')
    if (matchingTestProjects.length !== 1 || !existsSync(identityPath)) {
      throw new Error(`E2E safety check stopped: ${testProjectName} exists without a matching suite identity record. It was left untouched.`)
    }
    const identity = JSON.parse(await readFile(identityPath, 'utf8'))
    const match = matchingTestProjects[0]
    if (match.id !== identity.id || match.created_at !== identity.created_at
      || identity.preexistingProjectIds.includes(identity.id)) {
      throw new Error(`E2E safety check stopped: existing ${testProjectName} does not match this suite's recorded project. It was left untouched.`)
    }
    const chaptersResponse = await fetch(`http://localhost:8000/api/projects/${identity.id}/chapters`)
    const charactersResponse = await fetch(`http://localhost:8000/api/projects/${identity.id}/characters`)
    if (!chaptersResponse.ok || !charactersResponse.ok) {
      throw new Error(`E2E safety check stopped: retained test project could not be read. It was left untouched.`)
    }
    const chapters = await chaptersResponse.json()
    const characters = await charactersResponse.json()
    if (chapters.length > 1 || chapters.some((chapter) =>
      !['Automated Test Episode', 'Automated Test Episode Revised'].includes(chapter.title))) {
      throw new Error('E2E safety check stopped: retained test project contains unexpected chapters. It was left untouched.')
    }
    if (characters.some((character) => !['Automated Hero', 'Temporary Unused Character'].includes(character.name))) {
      throw new Error('E2E safety check stopped: retained test project contains unexpected characters. It was left untouched.')
    }
    if (chapters.length === 1) {
      const [beats, scenes] = await Promise.all([
        fetch(`http://localhost:8000/api/projects/${identity.id}/chapters/${chapters[0].id}/outline-beats`),
        fetch(`http://localhost:8000/api/projects/${identity.id}/chapters/${chapters[0].id}/scenes`),
      ])
      if (!beats.ok || !scenes.ok) {
        throw new Error('E2E safety check stopped: retained test project outline or scenes could not be read.')
      }
      const beatRows = await beats.json()
      const sceneRows = await scenes.json()
      if (beatRows.some((beat) => !['Arrival', 'Discovery', 'Discovery of the map'].includes(beat.title))
        || sceneRows.some((scene) => !['Courtyard at dusk', 'River crossing'].includes(scene.title))) {
        throw new Error('E2E safety check stopped: retained test project has unexpected outline or scenes. It was left untouched.')
      }
      for (const scene of sceneRows) {
        const screenplay = await fetch(
          `http://localhost:8000/api/projects/${identity.id}/chapters/${chapters[0].id}/scenes/${scene.id}/screenplay`,
        )
        if (!screenplay.ok || (await screenplay.json()).length > 10) {
          throw new Error('E2E safety check stopped: retained test screenplay could not be verified. It was left untouched.')
        }
      }
    }
    console.log(`E2E preflight verified test project ${identity.id} and its known partial workflow state for safe resume.`)
  }

  const database = new DatabaseSync(databasePath(), { readOnly: true })
  try {
    const rows = database.prepare('SELECT id, name FROM projects ORDER BY id').all()
    const apiRows = projects.map(({ id, name }) => ({ id, name })).sort((left, right) => left.id - right.id)
    if (JSON.stringify(rows) !== JSON.stringify(apiRows)) {
      throw new Error('E2E safety check stopped: the live API and local SQLite project lists do not match.')
    }
    console.log(`E2E preflight passed: live servers are reachable; ${rows.length} projects match SQLite.`)
  } finally {
    database.close()
  }
}

try {
  await preflight()
} catch (error) {
  console.error(error instanceof Error ? error.message : String(error))
  process.exitCode = 1
  process.exit()
}

const playwrightCli = path.join(repoRoot, 'node_modules', '@playwright', 'test', 'cli.js')
const result = spawnSync(process.execPath, [playwrightCli, 'test', ...process.argv.slice(2)], {
  cwd: repoRoot,
  stdio: 'inherit',
  windowsHide: true,
})
if (result.error) {
  console.error(`Could not start Playwright: ${result.error.message}`)
  process.exitCode = 1
} else {
  process.exitCode = result.status ?? 1
}
