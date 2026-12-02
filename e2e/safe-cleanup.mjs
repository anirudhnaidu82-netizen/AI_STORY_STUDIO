import { DatabaseSync } from 'node:sqlite'
import { readFile } from 'node:fs/promises'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const repoRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')

function projectDatabasePath() {
  const databaseUrl = process.env.AI_STORY_STUDIO_DATABASE_URL
  if (!databaseUrl) return path.join(repoRoot, 'workspace', 'ai_story_studio.db')
  const match = databaseUrl.match(/^sqlite:\/\/\/(.+)$/)
  if (!match || match[1] === ':memory:') throw new Error('Configured database is not file-based SQLite.')
  let filename = decodeURIComponent(match[1])
  if (process.platform === 'win32' && /^\/[A-Za-z]:\//.test(filename)) filename = filename.slice(1)
  return path.resolve(repoRoot, filename)
}

function normalizeUtc(value) {
  const stringValue = String(value).replace(' ', 'T')
  const utcValue = /(?:Z|[+-]\d\d:\d\d)$/.test(stringValue) ? stringValue : `${stringValue}Z`
  const date = new Date(utcValue)
  if (Number.isNaN(date.getTime())) throw new Error('Project creation timestamp could not be verified.')
  return date.toISOString()
}

const identity = JSON.parse(await readFile(process.argv[2], 'utf8'))
if (identity.name !== 'AUTOMATED_TEST_PROJECT') throw new Error('Refusing cleanup: unexpected project name.')
if (identity.preexistingProjectIds.includes(identity.id)) throw new Error('Refusing cleanup: project ID existed before this run.')

const database = new DatabaseSync(projectDatabasePath())
try {
  database.exec('PRAGMA foreign_keys=ON')
  const existing = database.prepare('SELECT id, name, created_at FROM projects WHERE id = ?').get(identity.id)
  if (!existing || existing.name !== identity.name) throw new Error('SQLite did not contain the recorded test project.')
  if (normalizeUtc(existing.created_at) !== normalizeUtc(identity.created_at)) {
    throw new Error('SQLite creation time did not match the API record.')
  }

  database.exec('BEGIN IMMEDIATE')
  try {
    database.prepare(
      `DELETE FROM screenplay_entries WHERE scene_id IN (
        SELECT scenes.id FROM scenes
        JOIN chapters ON chapters.id = scenes.chapter_id
        WHERE chapters.project_id = ?
      )`,
    ).run(identity.id)
    const result = database.prepare('DELETE FROM projects WHERE id = ? AND name = ?')
      .run(identity.id, identity.name)
    if (result.changes !== 1) throw new Error('Expected to remove exactly the recorded test project.')
    if (database.prepare('SELECT id FROM projects WHERE id = ?').get(identity.id)) {
      throw new Error('Test project still exists after cleanup.')
    }
    database.exec('COMMIT')
  } catch (error) {
    database.exec('ROLLBACK')
    throw error
  }
  console.log(`SQLite cleanup removed project ${identity.id} (${identity.name}) and its dependent test data.`)
} finally {
  database.close()
}
