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

test('Episode Production reads the structured Episode 1 workspace', async () => {
  const requests = []
  globalThis.fetch = async (url, options) => {
    requests.push({ url, options })
    return mockJsonResponse({
      episode: { metadata: { id: 'ep01', title: 'THE UNFINISHED LINE' } },
      assets: [], character_readiness: [], background_readiness: [], scene_readiness: [],
      validation: { valid: false, errors: ['Missing background'] },
    })
  }

  const result = await api.getEpisodeProduction()
  assert.equal(requests[0].url, '/api/production/ep01')
  assert.equal(result.episode.metadata.title, 'THE UNFINISHED LINE')
  assert.deepEqual(result.validation.errors, ['Missing background'])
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

test('character CRUD uses project-scoped routes and sends profile fields', async () => {
  const requests = []
  globalThis.fetch = async (url, options = {}) => {
    requests.push({ url, options })
    if (options.method === 'DELETE') return new Response(null, { status: 204 })
    return mockJsonResponse({ id: 4, project_id: 8, name: 'Meera' })
  }

  await api.getCharacters(8)
  await api.createCharacter(8, { name: 'Meera', role: 'Hero' })
  await api.updateCharacter(8, 4, {
    name: 'Meera', role: 'Hero', visual_description: 'Teal sari', personality: 'Brave', notes: '',
  })
  await api.deleteCharacter(8, 4)

  assert.deepEqual(requests.map(({ url, options }) => [url, options.method ?? 'GET']), [
    ['/api/projects/8/characters', 'GET'],
    ['/api/projects/8/characters', 'POST'],
    ['/api/projects/8/characters/4', 'PUT'],
    ['/api/projects/8/characters/4', 'DELETE'],
  ])
  assert.deepEqual(JSON.parse(requests[1].options.body), { name: 'Meera', role: 'Hero' })
})

test('outline beat CRUD and reordering use chapter-scoped routes', async () => {
  const requests = []
  globalThis.fetch = async (url, options = {}) => {
    requests.push({ url, options })
    if (options.method === 'DELETE') return new Response(null, { status: 204 })
    return mockJsonResponse({ id: 12, chapter_id: 3, title: 'Discovery', position: 1 })
  }

  await api.getOutlineBeats(8, 3)
  await api.createOutlineBeat(8, 3, { title: 'Discovery', estimated_duration_seconds: 30 })
  await api.updateOutlineBeat(8, 3, 12, {
    title: 'The discovery', summary: 'Revised', estimated_duration_seconds: 40,
  })
  await api.reorderOutlineBeats(8, 3, [12, 13])
  await api.deleteOutlineBeat(8, 3, 12)

  assert.deepEqual(requests.map(({ url, options }) => [url, options.method ?? 'GET']), [
    ['/api/projects/8/chapters/3/outline-beats', 'GET'],
    ['/api/projects/8/chapters/3/outline-beats', 'POST'],
    ['/api/projects/8/chapters/3/outline-beats/12', 'PUT'],
    ['/api/projects/8/chapters/3/outline-beats/order', 'PATCH'],
    ['/api/projects/8/chapters/3/outline-beats/12', 'DELETE'],
  ])
  assert.deepEqual(JSON.parse(requests[3].options.body), { ordered_ids: [12, 13] })
})

test('scene CRUD and reordering use the backend payload contract', async () => {
  const requests = []
  globalThis.fetch = async (url, options = {}) => {
    requests.push({ url, options })
    if (options.method === 'DELETE') return new Response(null, { status: 204 })
    return mockJsonResponse({ id: 20, chapter_id: 3, title: 'Courtyard', character_ids: [4] })
  }

  await api.getScenes(8, 3)
  await api.createScene(8, 3, { title: 'Courtyard', character_ids: [4] })
  await api.updateScene(8, 3, 20, {
    title: 'Courtyard', summary: 'At dusk', outline_beat_id: 12,
    estimated_duration_seconds: 45, character_ids: [4],
  })
  await api.reorderScenes(8, 3, [20, 21])
  await api.deleteScene(8, 3, 20)

  assert.deepEqual(requests.map(({ url, options }) => [url, options.method ?? 'GET']), [
    ['/api/projects/8/chapters/3/scenes', 'GET'],
    ['/api/projects/8/chapters/3/scenes', 'POST'],
    ['/api/projects/8/chapters/3/scenes/20', 'PUT'],
    ['/api/projects/8/chapters/3/scenes/order', 'PATCH'],
    ['/api/projects/8/chapters/3/scenes/20', 'DELETE'],
  ])
  assert.deepEqual(JSON.parse(requests[3].options.body), { ordered_ids: [20, 21] })
})

test('chapter rendering sends scene image assignments and builds a safe video URL', async () => {
  const requests = []
  globalThis.fetch = async (url, options = {}) => {
    requests.push({ url, options })
    return mockJsonResponse({
      project_id: 8,
      chapter_id: 3,
      filename: 'chapter_3_0123456789abcdef0123456789abcdef.mp4',
      relative_path: 'renders/chapter_3_0123456789abcdef0123456789abcdef.mp4',
      scene_count: 1,
    }, 201)
  }

  const scenes = [{ scene_id: 20, image_filename: 'village_sunset.png', duration_seconds: 10 }]
  const result = await api.renderChapter(8, 3, scenes)

  assert.equal(requests[0].url, '/api/projects/8/chapters/3/render')
  assert.equal(requests[0].options.method, 'POST')
  assert.deepEqual(JSON.parse(requests[0].options.body), { scenes })
  assert.equal(result.filename, 'chapter_3_0123456789abcdef0123456789abcdef.mp4')
  assert.equal(api.renderedVideoUrl(result.filename), `/api/renders/${result.filename}`)
})

test('chapter rendering sends the simple character keyframe structure unchanged', async () => {
  let requestBody
  globalThis.fetch = async (_url, options = {}) => {
    requestBody = JSON.parse(options.body)
    return mockJsonResponse({
      project_id: 8,
      chapter_id: 3,
      filename: 'chapter_3_0123456789abcdef0123456789abcdef.mp4',
      relative_path: 'renders/chapter_3_0123456789abcdef0123456789abcdef.mp4',
      scene_count: 1,
    }, 201)
  }
  const keyframes = [
    { time_seconds: 0, x: -100, y: 500, scale: 0.6, rotation_degrees: 0, opacity: 0 },
    { time_seconds: 1, x: 640, y: 500, scale: 0.8, rotation_degrees: 5, opacity: 1 },
    { time_seconds: 4, x: 640, y: 500, scale: 0.8, rotation_degrees: 5, opacity: 1 },
  ]
  await api.renderChapter(8, 3, [{
    scene_id: 20,
    image_filename: 'village_sunset.png',
    duration_seconds: 4,
    character_animation: { sprite_filename: 'hero_sprite.png', keyframes },
  }])

  assert.deepEqual(requestBody.scenes[0].character_animation, {
    sprite_filename: 'hero_sprite.png', keyframes,
  })
})

test('chapter rendering sends sprite sheet layout and playback controls unchanged', async () => {
  let requestBody
  globalThis.fetch = async (_url, options = {}) => {
    requestBody = JSON.parse(options.body)
    return mockJsonResponse({
      project_id: 8,
      chapter_id: 3,
      filename: 'chapter_3_0123456789abcdef0123456789abcdef.mp4',
      relative_path: 'renders/chapter_3_0123456789abcdef0123456789abcdef.mp4',
      scene_count: 1,
    }, 201)
  }
  const characterAnimation = {
    sprite_filename: 'hero_sheet.png',
    keyframes: [
      { time_seconds: 0, x: -100, y: 500, scale: 0.6, rotation_degrees: 0, opacity: 0 },
      { time_seconds: 4, x: 640, y: 500, scale: 0.8, rotation_degrees: 0, opacity: 1 },
    ],
    sprite_sheet: { frame_width: 64, frame_height: 80, columns: 6, rows: 3, state_row: 1 },
    animation_state: 'walk',
    animation_fps: 12,
    playback_speed: 1.5,
    loop: true,
    facing: 'left',
  }

  await api.renderChapter(8, 3, [{
    scene_id: 20,
    image_filename: 'village_sunset.png',
    duration_seconds: 4,
    character_animation: characterAnimation,
  }])

  assert.deepEqual(requestBody.scenes[0].character_animation, characterAnimation)
})

test('chapter rendering sends expression cues and screenplay-linked dialogue timing', async () => {
  let requestBody
  globalThis.fetch = async (_url, options = {}) => {
    requestBody = JSON.parse(options.body)
    return mockJsonResponse({
      project_id: 8,
      chapter_id: 3,
      filename: 'chapter_3_0123456789abcdef0123456789abcdef.mp4',
      relative_path: 'renders/chapter_3_0123456789abcdef0123456789abcdef.mp4',
      scene_count: 1,
    }, 201)
  }
  const facialAnimation = {
    expression_overlays: { happy: 'happy.png', sad: 'sad.png' },
    expression_keyframes: [
      { time_seconds: 0, expression: 'happy' },
      { time_seconds: 2, expression: 'sad' },
    ],
    mouth_overlays: { closed: 'closed.png', open: 'open.png' },
    dialogue_timings: [{ screenplay_entry_id: 38, start_time_seconds: 0.5, duration_seconds: 1.5 }],
    mouth_sequence: ['slightly_open', 'open', 'closed'],
    mouth_state_duration_seconds: 0.18,
  }
  await api.renderChapter(8, 3, [{
    scene_id: 20,
    image_filename: 'village_sunset.png',
    duration_seconds: 4,
    character_animation: {
      sprite_filename: 'hero.png',
      keyframes: [
        { time_seconds: 0, x: 100, y: 500, scale: 1, rotation_degrees: 0, opacity: 0 },
        { time_seconds: 4, x: 640, y: 500, scale: 1, rotation_degrees: 0, opacity: 1 },
      ],
      facial_animation: facialAnimation,
    },
  }])
  assert.deepEqual(requestBody.scenes[0].character_animation.facial_animation, facialAnimation)
})

test('screenplay CRUD and reordering use scene-scoped routes and exact payloads', async () => {
  const requests = []
  const entry = {
    id: 31, scene_id: 20, entry_type: 'dialogue', content: 'నమస్తే!\nनमस्ते — hello…',
    character_id: 4, language_code: 'te-hi-en', position: 1,
    created_at: '2026-01-01T00:00:00', updated_at: '2026-01-01T00:00:00',
  }
  globalThis.fetch = async (url, options = {}) => {
    requests.push({ url, options })
    if (options.method === 'DELETE') return new Response(null, { status: 204 })
    if ((options.method ?? 'GET') === 'GET') return mockJsonResponse([entry])
    return mockJsonResponse({ ...entry, ...(options.body ? JSON.parse(options.body) : {}) })
  }

  const route = '/api/projects/8/chapters/3/scenes/20/screenplay'
  assert.equal((await api.getScreenplayEntries(8, 3, 20))[0].content, entry.content)
  await api.createScreenplayEntry(8, 3, 20, {
    entry_type: 'dialogue', content: entry.content, character_id: 4, language_code: 'te-hi-en',
  })
  await api.updateScreenplayEntry(8, 3, 20, 31, {
    entry_type: 'dialogue', content: 'తిరిగి\nफिर\nagain!', character_id: 4, language_code: 'te-hi-en',
  })
  await api.reorderScreenplayEntries(8, 3, 20, [32, 31])
  await api.deleteScreenplayEntry(8, 3, 20, 31)

  assert.deepEqual(requests.map(({ url, options }) => [url, options.method ?? 'GET']), [
    [route, 'GET'], [route, 'POST'], [`${route}/31`, 'PUT'], [`${route}/order`, 'PATCH'], [`${route}/31`, 'DELETE'],
  ])
  assert.deepEqual(JSON.parse(requests[1].options.body), {
    entry_type: 'dialogue', content: entry.content, character_id: 4, language_code: 'te-hi-en',
  })
  assert.deepEqual(JSON.parse(requests[2].options.body), {
    entry_type: 'dialogue', content: 'తిరిగి\nफिर\nagain!', character_id: 4, language_code: 'te-hi-en',
  })
  assert.deepEqual(JSON.parse(requests[3].options.body), { ordered_ids: [32, 31] })
})

test('screenplay API payloads support each backend language label without changing text', async () => {
  const languages = ['te', 'en', 'hi', 'te-en', 'hi-en', 'te-hi', 'te-hi-en']
  const requests = []
  globalThis.fetch = async (_url, options = {}) => {
    requests.push(options)
    return mockJsonResponse({ id: requests.length, scene_id: 20, ...JSON.parse(options.body) })
  }

  for (const language_code of languages) {
    const content = 'తెలుగు, हिन्दी! English?\nLine two…'
    const result = await api.createScreenplayEntry(8, 3, 20, {
      entry_type: 'scene_description', content, character_id: null, language_code,
    })
    assert.equal(result.content, content)
    assert.deepEqual(JSON.parse(requests.at(-1).body), {
      entry_type: 'scene_description', content, character_id: null, language_code,
    })
  }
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
