export interface HealthResponse {
  status: string
  service: string
}

export interface ProductionWorkspaceResponse {
  episode: {
    metadata: { id: string; title: string; series: string; episode_number: number; target_duration_seconds: number; status: string }
    scenes: { id: string; order: number; title: string; duration_seconds: number }[]
  }
  assets: { id: string; category: string; filename: string; path: string; format: string; width: number | null; height: number | null; has_transparency: boolean | null; readiness: string; exists: boolean; notes: string }[]
  character_readiness: { id: string; name: string; readiness: string }[]
  background_readiness: { id: string; name: string; readiness: string }[]
  scene_readiness: {
    id: string; order: number; title: string; duration_seconds: number; location: string
    characters: string[]; dialogue: { speaker: string; text: string }[]; readiness: string
  }[]
  validation: { valid: boolean; errors: string[] }
}

export interface ProjectCreate {
  name: string
  description?: string
}

export interface ProjectUpdate {
  name: string
  description: string
}

export interface ProjectResponse {
  id: number
  name: string
  description: string
  created_at: string
  updated_at: string
}

export interface ChapterCreate {
  title: string
  content?: string
}

export interface ChapterUpdate {
  title: string
  content: string
}

export interface ChapterResponse {
  id: number
  project_id: number
  title: string
  content: string
  position: number
  created_at: string
  updated_at: string
}

export interface CharacterCreate {
  name: string
  role?: string | null
  visual_description?: string
  personality?: string
  notes?: string
}

export interface CharacterUpdate {
  name: string
  role: string | null
  visual_description: string
  personality: string
  notes: string
}

export interface CharacterResponse extends CharacterUpdate {
  id: number
  project_id: number
  created_at: string
  updated_at: string
}

export interface OutlineBeatCreate {
  title: string
  summary?: string
  estimated_duration_seconds?: number | null
}

export interface OutlineBeatUpdate {
  title: string
  summary: string
  estimated_duration_seconds: number | null
}

export interface OutlineBeatResponse extends OutlineBeatUpdate {
  id: number
  chapter_id: number
  position: number
  created_at: string
  updated_at: string
}

export interface SceneCreate {
  title: string
  summary?: string
  outline_beat_id?: number | null
  estimated_duration_seconds?: number | null
  character_ids?: number[]
}

export interface SceneUpdate {
  title: string
  summary: string
  outline_beat_id: number | null
  estimated_duration_seconds: number | null
  character_ids: number[]
}

export interface SceneResponse extends SceneUpdate {
  id: number
  chapter_id: number
  position: number
  created_at: string
  updated_at: string
}

export type ScreenplayEntryType =
  | 'scene_description'
  | 'action'
  | 'dialogue'
  | 'narration'
  | 'transition'

export type ScreenplayLanguageCode =
  | 'te'
  | 'en'
  | 'hi'
  | 'te-en'
  | 'hi-en'
  | 'te-hi'
  | 'te-hi-en'

export interface ScreenplayEntryCreate {
  entry_type: ScreenplayEntryType
  content: string
  character_id?: number | null
  language_code: ScreenplayLanguageCode
}

export interface ScreenplayEntryUpdate {
  entry_type: ScreenplayEntryType
  content: string
  character_id: number | null
  language_code: ScreenplayLanguageCode
}

export interface ScreenplayEntryResponse extends ScreenplayEntryUpdate {
  id: number
  scene_id: number
  position: number
  created_at: string
  updated_at: string
}

export interface SceneRenderAssignment {
  scene_id: number
  image_filename: string
  duration_seconds?: number
  character_animation?: CharacterAnimation
}

export interface CharacterAnimationKeyframe {
  time_seconds: number
  x: number
  y: number
  scale: number
  rotation_degrees: number
  opacity: number
}

export interface CharacterAnimation {
  sprite_filename: string
  keyframes: CharacterAnimationKeyframe[]
  sprite_sheet?: {
    frame_width: number
    frame_height: number
    columns: number
    rows: number
    state_row: number
  }
  animation_state?: 'idle' | 'walk' | 'run'
  animation_fps?: number
  playback_speed?: number
  loop?: boolean
  facing?: 'left' | 'right'
  facial_animation?: {
    expression_overlays?: Partial<Record<'neutral' | 'happy' | 'sad' | 'angry' | 'surprised', string>>
    expression_keyframes?: { time_seconds: number; expression: 'neutral' | 'happy' | 'sad' | 'angry' | 'surprised' }[]
    mouth_overlays?: Partial<Record<'closed' | 'slightly_open' | 'open' | 'wide_open', string>>
    dialogue_timings?: { screenplay_entry_id: number; start_time_seconds: number; duration_seconds: number }[]
    mouth_sequence?: ('closed' | 'slightly_open' | 'open' | 'wide_open')[]
    mouth_state_duration_seconds?: number
  }
}

export interface ChapterRenderResponse {
  project_id: number
  chapter_id: number
  filename: string
  relative_path: string
  scene_count: number
}

interface ErrorPayload {
  detail?: unknown
}

function errorMessage(payload: unknown, status: number): string {
  if (typeof payload === 'object' && payload !== null && 'detail' in payload) {
    const detail = (payload as ErrorPayload).detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail)) {
      const messages = detail
        .map((item: unknown) => {
          if (typeof item === 'object' && item !== null && 'msg' in item) {
            return String(item.msg)
          }
          return ''
        })
        .filter(Boolean)
      if (messages.length > 0) return messages.join('. ')
    }
  }
  return `The backend returned an unexpected response (${status}).`
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers)
  if (options.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  let response: Response
  try {
    response = await fetch(`/api${path}`, { ...options, headers })
  } catch {
    throw new Error('Cannot reach the backend. Check that the FastAPI server is running.')
  }

  const payload: unknown = await response.json().catch(() => undefined)
  if (!response.ok) {
    throw new Error(errorMessage(payload, response.status))
  }
  return payload as T
}

export const api = {
  getHealth: () => request<HealthResponse>('/health'),
  getEpisodeProduction: () => request<ProductionWorkspaceResponse>('/production/ep01'),
  getProjects: () => request<ProjectResponse[]>('/projects'),
  getProject: (projectId: number) => request<ProjectResponse>(`/projects/${projectId}`),
  createProject: (project: ProjectCreate) =>
    request<ProjectResponse>('/projects', {
      method: 'POST',
      body: JSON.stringify(project),
    }),
  updateProject: (projectId: number, project: ProjectUpdate) =>
    request<ProjectResponse>(`/projects/${projectId}`, {
      method: 'PUT',
      body: JSON.stringify(project),
    }),
  getChapters: (projectId: number) =>
    request<ChapterResponse[]>(`/projects/${projectId}/chapters`),
  createChapter: (projectId: number, chapter: ChapterCreate) =>
    request<ChapterResponse>(`/projects/${projectId}/chapters`, {
      method: 'POST',
      body: JSON.stringify(chapter),
    }),
  updateChapter: (projectId: number, chapterId: number, chapter: ChapterUpdate) =>
    request<ChapterResponse>(`/projects/${projectId}/chapters/${chapterId}`, {
      method: 'PUT',
      body: JSON.stringify(chapter),
    }),
  deleteChapter: (projectId: number, chapterId: number) =>
    request<void>(`/projects/${projectId}/chapters/${chapterId}`, { method: 'DELETE' }),
  getCharacters: (projectId: number) =>
    request<CharacterResponse[]>(`/projects/${projectId}/characters`),
  createCharacter: (projectId: number, character: CharacterCreate) =>
    request<CharacterResponse>(`/projects/${projectId}/characters`, {
      method: 'POST',
      body: JSON.stringify(character),
    }),
  updateCharacter: (projectId: number, characterId: number, character: CharacterUpdate) =>
    request<CharacterResponse>(`/projects/${projectId}/characters/${characterId}`, {
      method: 'PUT',
      body: JSON.stringify(character),
    }),
  deleteCharacter: (projectId: number, characterId: number) =>
    request<void>(`/projects/${projectId}/characters/${characterId}`, { method: 'DELETE' }),
  getOutlineBeats: (projectId: number, chapterId: number) =>
    request<OutlineBeatResponse[]>(`/projects/${projectId}/chapters/${chapterId}/outline-beats`),
  createOutlineBeat: (projectId: number, chapterId: number, beat: OutlineBeatCreate) =>
    request<OutlineBeatResponse>(`/projects/${projectId}/chapters/${chapterId}/outline-beats`, {
      method: 'POST',
      body: JSON.stringify(beat),
    }),
  updateOutlineBeat: (
    projectId: number,
    chapterId: number,
    beatId: number,
    beat: OutlineBeatUpdate,
  ) => request<OutlineBeatResponse>(
    `/projects/${projectId}/chapters/${chapterId}/outline-beats/${beatId}`,
    { method: 'PUT', body: JSON.stringify(beat) },
  ),
  deleteOutlineBeat: (projectId: number, chapterId: number, beatId: number) =>
    request<void>(`/projects/${projectId}/chapters/${chapterId}/outline-beats/${beatId}`, {
      method: 'DELETE',
    }),
  reorderOutlineBeats: (projectId: number, chapterId: number, orderedIds: number[]) =>
    request<OutlineBeatResponse[]>(
      `/projects/${projectId}/chapters/${chapterId}/outline-beats/order`,
      { method: 'PATCH', body: JSON.stringify({ ordered_ids: orderedIds }) },
    ),
  getScenes: (projectId: number, chapterId: number) =>
    request<SceneResponse[]>(`/projects/${projectId}/chapters/${chapterId}/scenes`),
  createScene: (projectId: number, chapterId: number, scene: SceneCreate) =>
    request<SceneResponse>(`/projects/${projectId}/chapters/${chapterId}/scenes`, {
      method: 'POST',
      body: JSON.stringify(scene),
    }),
  updateScene: (projectId: number, chapterId: number, sceneId: number, scene: SceneUpdate) =>
    request<SceneResponse>(`/projects/${projectId}/chapters/${chapterId}/scenes/${sceneId}`, {
      method: 'PUT',
      body: JSON.stringify(scene),
    }),
  deleteScene: (projectId: number, chapterId: number, sceneId: number) =>
    request<void>(`/projects/${projectId}/chapters/${chapterId}/scenes/${sceneId}`, {
      method: 'DELETE',
    }),
  reorderScenes: (projectId: number, chapterId: number, orderedIds: number[]) =>
    request<SceneResponse[]>(`/projects/${projectId}/chapters/${chapterId}/scenes/order`, {
      method: 'PATCH',
      body: JSON.stringify({ ordered_ids: orderedIds }),
    }),
  renderChapter: (projectId: number, chapterId: number, scenes: SceneRenderAssignment[]) =>
    request<ChapterRenderResponse>(`/projects/${projectId}/chapters/${chapterId}/render`, {
      method: 'POST',
      body: JSON.stringify({ scenes }),
    }),
  renderedVideoUrl: (filename: string) => `/api/renders/${encodeURIComponent(filename)}`,
  getScreenplayEntries: (projectId: number, chapterId: number, sceneId: number) =>
    request<ScreenplayEntryResponse[]>(
      `/projects/${projectId}/chapters/${chapterId}/scenes/${sceneId}/screenplay`,
    ),
  createScreenplayEntry: (
    projectId: number,
    chapterId: number,
    sceneId: number,
    entry: ScreenplayEntryCreate,
  ) => request<ScreenplayEntryResponse>(
    `/projects/${projectId}/chapters/${chapterId}/scenes/${sceneId}/screenplay`,
    { method: 'POST', body: JSON.stringify(entry) },
  ),
  updateScreenplayEntry: (
    projectId: number,
    chapterId: number,
    sceneId: number,
    entryId: number,
    entry: ScreenplayEntryUpdate,
  ) => request<ScreenplayEntryResponse>(
    `/projects/${projectId}/chapters/${chapterId}/scenes/${sceneId}/screenplay/${entryId}`,
    { method: 'PUT', body: JSON.stringify(entry) },
  ),
  deleteScreenplayEntry: (projectId: number, chapterId: number, sceneId: number, entryId: number) =>
    request<void>(
      `/projects/${projectId}/chapters/${chapterId}/scenes/${sceneId}/screenplay/${entryId}`,
      { method: 'DELETE' },
    ),
  reorderScreenplayEntries: (
    projectId: number,
    chapterId: number,
    sceneId: number,
    orderedIds: number[],
  ) => request<ScreenplayEntryResponse[]>(
    `/projects/${projectId}/chapters/${chapterId}/scenes/${sceneId}/screenplay/order`,
    { method: 'PATCH', body: JSON.stringify({ ordered_ids: orderedIds }) },
  ),
}
