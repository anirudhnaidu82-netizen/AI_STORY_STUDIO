export interface HealthResponse {
  status: string
  service: string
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
}
