import { existsSync } from 'node:fs'
import { lstat, readFile, unlink, writeFile } from 'node:fs/promises'
import { spawnSync } from 'node:child_process'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const repoRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const identityPath = path.join(repoRoot, 'test-results', 'created-project.json')
const cleanupPath = path.join(repoRoot, 'test-results', 'cleanup.json')
const renderedVideosPath = path.join(repoRoot, 'test-results', 'rendered-videos.json')
const generatedSpritesPath = path.join(repoRoot, 'test-results', 'generated-sprites.json')
const cleanupScript = path.join(repoRoot, 'e2e', 'safe-cleanup.mjs')

export default class SafeCleanupReporter {
  hadFailedAttempt = false

  onTestEnd(_test, result) {
    if (result.status !== 'passed') this.hadFailedAttempt = true
  }

  async onEnd(result) {
    if (result.status !== 'passed' || this.hadFailedAttempt) {
      console.log('E2E cleanup skipped: at least one test attempt failed; preserve test data for debugging.')
      return
    }
    if (!existsSync(identityPath)) {
      console.log('E2E cleanup skipped: this run did not record a created test project ID.')
      return
    }

    const identity = JSON.parse(await readFile(identityPath, 'utf8'))
    const liveProject = await fetch(`http://localhost:8000/api/projects/${identity.id}`)
    if (!liveProject.ok) {
      console.log(`E2E cleanup skipped: live API did not confirm project ${identity.id}.`)
      return
    }
    const liveRecord = await liveProject.json()
    if (liveRecord.name !== identity.name || liveRecord.created_at !== identity.created_at) {
      console.log(`E2E cleanup skipped: project ${identity.id} did not match the recorded identity.`)
      return
    }

    const renderedVideoFiles = []
    if (existsSync(renderedVideosPath)) {
      const artifacts = JSON.parse(await readFile(renderedVideosPath, 'utf8'))
      const rendersDirectory = path.resolve(repoRoot, 'workspace', 'renders')
      for (const artifact of artifacts) {
        if (artifact.project_id !== identity.id
          || !Number.isInteger(artifact.chapter_id)
          || !new RegExp(`^chapter_${artifact.chapter_id}_[0-9a-f]{32}\\.mp4$`).test(artifact.filename)) {
          console.log('E2E cleanup skipped: rendered video identity could not be verified.')
          return
        }
        const videoPath = path.resolve(rendersDirectory, artifact.filename)
        if (path.dirname(videoPath) !== rendersDirectory) {
          console.log('E2E cleanup skipped: rendered video path was outside workspace/renders.')
          return
        }
        try {
          const videoStat = await lstat(videoPath)
          if (!videoStat.isFile() || videoStat.isSymbolicLink()) {
            console.log('E2E cleanup skipped: generated video was not a regular file.')
            return
          }
          renderedVideoFiles.push(videoPath)
        } catch {
          console.log(`E2E cleanup skipped: generated video could not be verified (${artifact.filename}).`)
          return
        }
      }
    }

    const generatedSpriteFiles = []
    if (existsSync(generatedSpritesPath)) {
      const artifacts = JSON.parse(await readFile(generatedSpritesPath, 'utf8'))
      const imagesDirectory = path.resolve(repoRoot, 'workspace', 'assets', 'images')
      for (const artifact of artifacts) {
        if (artifact.project_id !== identity.id
          || !/^e2e_(?:(?:character|sheet)_[0-9a-f]{32}|face_(?:happy|sad|open|closed)_[0-9a-f]{32})\.png$/.test(artifact.filename)) {
          console.log('E2E cleanup skipped: generated sprite identity could not be verified.')
          return
        }
        const spritePath = path.resolve(imagesDirectory, artifact.filename)
        if (path.dirname(spritePath) !== imagesDirectory) {
          console.log('E2E cleanup skipped: generated sprite path was outside workspace/assets/images.')
          return
        }
        try {
          const spriteStat = await lstat(spritePath)
          if (!spriteStat.isFile() || spriteStat.isSymbolicLink()) {
            console.log('E2E cleanup skipped: generated sprite was not a regular file.')
            return
          }
          generatedSpriteFiles.push(spritePath)
        } catch {
          console.log(`E2E cleanup skipped: generated sprite could not be verified (${artifact.filename}).`)
          return
        }
      }
    }

    const cleanup = spawnSync(process.execPath, [cleanupScript, identityPath], {
      cwd: repoRoot,
      encoding: 'utf8',
      windowsHide: true,
    })
    if (cleanup.stdout) process.stdout.write(cleanup.stdout)
    if (cleanup.stderr) process.stderr.write(cleanup.stderr)
    if (cleanup.status !== 0) {
      console.log(`E2E cleanup skipped: database identity check failed; project ${identity.id} is preserved.`)
      return
    }

    for (const videoPath of renderedVideoFiles) await unlink(videoPath)
    for (const spritePath of generatedSpriteFiles) await unlink(spritePath)

    const verification = await fetch(`http://localhost:8000/api/projects/${identity.id}`)
    if (verification.status !== 404) {
      console.log(`E2E cleanup verification failed for project ${identity.id}; inspect the live API.`)
      return
    }

    await writeFile(cleanupPath, JSON.stringify({ project_id: identity.id, status: 'deleted-and-verified' }, null, 2), 'utf8')
    await unlink(identityPath)
    if (existsSync(renderedVideosPath)) await unlink(renderedVideosPath)
    if (existsSync(generatedSpritesPath)) await unlink(generatedSpritesPath)
    console.log(`E2E cleanup passed: deleted and verified only test project ${identity.id}.`)
  }
}
