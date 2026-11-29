import assert from 'node:assert/strict'
import { afterEach, test } from 'node:test'

import { api } from '../src/services/api.ts'

const originalFetch = globalThis.fetch

afterEach(() => {
  globalThis.fetch = originalFetch
})

function mockJsonResponse(payload, status = 200) {
  return Response.json(payload, { status })
}

test('health and project reads use the API routes', async () => {
  const requests = []
  globalThis.fetch = async (url, options) => {
    requests.push({ url, options })
    if (url === '/api/health') {
      return mockJsonResponse({ status: 'ok', service: 'ai-story-studio-backend' })
    }
    if (url === '/api/projects') {
      return mockJsonResponse([{ id: 8, name: 'Story', description: '', created_at: '', updated_at: '' }])
    }
    return mockJsonResponse({ id: 8, name: 'Story', description: '', created_at: '', updated_at: '' })
  }

  assert.equal((await api.getHealth()).status, 'ok')
  assert.equal((await api.getProjects()).length, 1)
  assert.equal((await api.getProject(8)).id, 8)
  assert.deepEqual(requests.map((request) => request.url), [
    '/api/health',
    '/api/projects',
    '/api/projects/8',
  ])
})

test('project create and update send schema-shaped JSON', async () => {
  const requests = []
  globalThis.fetch = async (url, options) => {
    requests.push({ url, options })
    return mockJsonResponse({ id: 8, name: 'Updated', description: 'Notes' })
  }

  await api.createProject({ name: 'New story', description: 'Premise' })
  await api.updateProject(8, { name: 'Updated', description: 'Notes' })

  assert.equal(requests[0].options.method, 'POST')
  assert.deepEqual(JSON.parse(requests[0].options.body), {
    name: 'New story',
    description: 'Premise',
  })
  assert.equal(requests[1].url, '/api/projects/8')
  assert.equal(requests[1].options.method, 'PUT')
  assert.deepEqual(JSON.parse(requests[1].options.body), {
    name: 'Updated',
    description: 'Notes',
  })
})

test('chapter list, create, update and delete use project-scoped routes', async () => {
  const requests = []
  globalThis.fetch = async (url, options) => {
    requests.push({ url, options })
    return options.method === 'DELETE'
      ? new Response(null, { status: 204 })
      : mockJsonResponse({ id: 3, project_id: 8, title: 'Chapter', content: '', position: 1 })
  }

  await api.getChapters(8)
  await api.createChapter(8, { title: 'Chapter', content: 'Draft' })
  await api.updateChapter(8, 3, { title: 'Revised', content: 'New draft' })
  await api.deleteChapter(8, 3)

  assert.deepEqual(requests.map((request) => [request.url, request.options.method ?? 'GET']), [
    ['/api/projects/8/chapters', 'GET'],
    ['/api/projects/8/chapters', 'POST'],
    ['/api/projects/8/chapters/3', 'PUT'],
    ['/api/projects/8/chapters/3', 'DELETE'],
  ])
})

test('API errors surface FastAPI validation messages', async () => {
  globalThis.fetch = async () => mockJsonResponse(
    { detail: [{ msg: 'Chapter title cannot be blank.' }] },
    422,
  )

  await assert.rejects(
    api.createChapter(8, { title: ' ' }),
    /Chapter title cannot be blank\./,
  )
})
