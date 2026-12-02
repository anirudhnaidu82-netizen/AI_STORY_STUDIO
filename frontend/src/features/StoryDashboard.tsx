import { useEffect, useState } from 'react'
import ChapterDialog from './chapters/ChapterDialog'
import ChapterWorkspace from './chapters/ChapterWorkspace'
import EpisodeStudio from './chapters/EpisodeStudio'
import CharacterWorkspace from './characters/CharacterWorkspace'
import ProjectDialog from './projects/ProjectDialog'
import ProjectSidebar from './projects/ProjectSidebar'
import EpisodeProductionWorkspace from './production/EpisodeProductionWorkspace'
import {
  api,
  type ChapterCreate,
  type ChapterResponse,
  type ProjectCreate,
  type ProjectResponse,
} from '../services/api'

interface StoryDashboardProps {
  connectionState: 'checking' | 'connected' | 'disconnected'
  connectionMessage: string
}

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : 'Something went wrong. Please try again.'
}

function StoryDashboard({ connectionState, connectionMessage }: StoryDashboardProps) {
  const [projects, setProjects] = useState<ProjectResponse[]>([])
  const [projectLoad, setProjectLoad] = useState<{ key: number; error?: string } | null>(null)
  const [reloadKey, setReloadKey] = useState(0)
  const [selectedProject, setSelectedProject] = useState<ProjectResponse | null>(null)
  const [selectedProjectId, setSelectedProjectId] = useState<number | null>(null)
  const [chapters, setChapters] = useState<ChapterResponse[]>([])
  const [activeChapter, setActiveChapter] = useState<ChapterResponse | null>(null)
  const [showCharacterLibrary, setShowCharacterLibrary] = useState(false)
  const [showProductionWorkspace, setShowProductionWorkspace] = useState(false)
  const [isOpeningProject, setIsOpeningProject] = useState(false)
  const [chapterError, setChapterError] = useState('')
  const [isProjectDialogOpen, setIsProjectDialogOpen] = useState(false)
  const [editingProject, setEditingProject] = useState<ProjectResponse | undefined>()
  const [projectDialogError, setProjectDialogError] = useState('')
  const [isSavingProject, setIsSavingProject] = useState(false)
  const [isChapterDialogOpen, setIsChapterDialogOpen] = useState(false)
  const [editingChapter, setEditingChapter] = useState<ChapterResponse | undefined>()
  const [chapterDialogError, setChapterDialogError] = useState('')
  const [isSavingChapter, setIsSavingChapter] = useState(false)
  const [deletingChapterId, setDeletingChapterId] = useState<number | null>(null)

  useEffect(() => {
    let isCurrent = true
    api.getProjects()
      .then((result) => {
        if (!isCurrent) return
        setProjects(result)
        setProjectLoad({ key: reloadKey })
      })
      .catch((error: unknown) => {
        if (isCurrent) setProjectLoad({ key: reloadKey, error: errorMessage(error) })
      })
    return () => {
      isCurrent = false
    }
  }, [reloadKey])

  const isLoadingProjects = projectLoad?.key !== reloadKey
  const projectListError = projectLoad?.key === reloadKey ? projectLoad.error ?? '' : ''

  async function openProject(projectId: number) {
    setSelectedProjectId(projectId)
    setSelectedProject(null)
    setActiveChapter(null)
    setShowCharacterLibrary(false)
    setChapters([])
    setChapterError('')
    setIsOpeningProject(true)
    try {
      const [project, projectChapters] = await Promise.all([
        api.getProject(projectId),
        api.getChapters(projectId),
      ])
      setSelectedProject(project)
      setChapters(projectChapters)
    } catch (error: unknown) {
      setChapterError(errorMessage(error))
    } finally {
      setIsOpeningProject(false)
    }
  }

  function showCreateProject() {
    setEditingProject(undefined)
    setProjectDialogError('')
    setIsProjectDialogOpen(true)
  }

  function showEditProject(project: ProjectResponse) {
    setEditingProject(project)
    setProjectDialogError('')
    setIsProjectDialogOpen(true)
  }

  async function saveProject(payload: ProjectCreate) {
    setIsSavingProject(true)
    setProjectDialogError('')
    try {
      const project = editingProject
        ? await api.updateProject(editingProject.id, {
            name: payload.name,
            description: payload.description ?? '',
          })
        : await api.createProject(payload)

      setProjects((current) => {
        const existing = current.some((item) => item.id === project.id)
        return existing
          ? current.map((item) => item.id === project.id ? project : item)
          : [project, ...current]
      })
      if (selectedProjectId === project.id || !editingProject) {
        setSelectedProject(project)
        setSelectedProjectId(project.id)
        if (!editingProject) {
          setChapters([])
          setActiveChapter(null)
          setShowCharacterLibrary(false)
        }
      }
      setIsProjectDialogOpen(false)
      setEditingProject(undefined)
    } catch (error: unknown) {
      setProjectDialogError(errorMessage(error))
    } finally {
      setIsSavingProject(false)
    }
  }

  function showCreateChapter() {
    setEditingChapter(undefined)
    setChapterDialogError('')
    setIsChapterDialogOpen(true)
  }

  function showEditChapter(chapter: ChapterResponse) {
    setEditingChapter(chapter)
    setChapterDialogError('')
    setIsChapterDialogOpen(true)
  }

  async function saveChapter(payload: ChapterCreate) {
    if (!selectedProject) return
    setIsSavingChapter(true)
    setChapterDialogError('')
    try {
      const chapter = editingChapter
        ? await api.updateChapter(selectedProject.id, editingChapter.id, {
            title: payload.title,
            content: payload.content ?? '',
          })
        : await api.createChapter(selectedProject.id, payload)
      setChapters((current) => {
        const existing = current.some((item) => item.id === chapter.id)
        const updated = existing
          ? current.map((item) => item.id === chapter.id ? chapter : item)
          : [...current, chapter]
        return updated.sort((left, right) => left.position - right.position)
      })
      setIsChapterDialogOpen(false)
      setEditingChapter(undefined)
    } catch (error: unknown) {
      setChapterDialogError(errorMessage(error))
    } finally {
      setIsSavingChapter(false)
    }
  }

  async function removeChapter(chapter: ChapterResponse) {
    if (!selectedProject || !window.confirm(`Delete “${chapter.title}”? This cannot be undone.`)) return
    setDeletingChapterId(chapter.id)
    setChapterError('')
    try {
      await api.deleteChapter(selectedProject.id, chapter.id)
      setChapters((current) => current.filter((item) => item.id !== chapter.id))
    } catch (error: unknown) {
      setChapterError(errorMessage(error))
    } finally {
      setDeletingChapterId(null)
    }
  }

  function returnToLibrary() {
    setSelectedProject(null)
    setSelectedProjectId(null)
    setActiveChapter(null)
    setShowCharacterLibrary(false)
    setChapters([])
    setChapterError('')
  }

  return (
    <div className="story-dashboard">
      <ProjectSidebar
        projects={projects}
        selectedProjectId={selectedProjectId}
        isLoading={isLoadingProjects}
        error={projectListError}
        connectionState={connectionState}
        connectionMessage={connectionMessage}
        onCreate={showCreateProject}
        onOpen={openProject}
        onEdit={showEditProject}
        onRetry={() => setReloadKey((key) => key + 1)}
      />

      <main className="dashboard-main">
        <header className="dashboard-topbar">
          <div>
            <p className="workspace-kicker">STORY DEVELOPMENT</p>
            <p className="dashboard-breadcrumb">{selectedProject?.name ?? 'Your story archive'}</p>
          </div>
          <button className="quiet-button" type="button" onClick={() => setShowProductionWorkspace((value) => !value)}>
            {showProductionWorkspace ? 'Story archive' : 'Episode production'}
          </button>
        </header>

        {showProductionWorkspace ? <EpisodeProductionWorkspace onBack={() => setShowProductionWorkspace(false)} /> : null}
        {!showProductionWorkspace && isOpeningProject && <p className="workspace-state" role="status">Opening project...</p>}
        {!showProductionWorkspace && !selectedProject && !isOpeningProject && selectedProjectId !== null && (
          <section className="workspace-load-error" role="alert">
            <h1>Project could not be opened</h1>
            <p>{chapterError}</p>
            <button className="quiet-button" type="button" onClick={() => void openProject(selectedProjectId)}>Try again</button>
          </section>
        )}
        {!showProductionWorkspace && !selectedProject && !isOpeningProject && selectedProjectId === null && (
          <section className="dashboard-welcome">
            <p className="workspace-kicker">A QUIET PLACE TO BEGIN</p>
            <h1>Every story<br />starts somewhere.</h1>
            <p className="dashboard-welcome__copy">
              Gather your ideas, shape a project, and build its chapters at your own pace.
            </p>
            {projectListError && <p className="workspace-error" role="alert">{projectListError}</p>}
            {projects.length === 0 && !isLoadingProjects && !projectListError && (
              <p className="workspace-state">Your library is ready for its first story.</p>
            )}
            <button className="gold-button" type="button" onClick={showCreateProject}>＋ Create a story project</button>
          </section>
        )}
        {!showProductionWorkspace && selectedProject && !isOpeningProject && (
          activeChapter ? (
            <EpisodeStudio
              project={selectedProject}
              chapter={activeChapter}
              onBack={() => setActiveChapter(null)}
            />
          ) : showCharacterLibrary ? (
            <CharacterWorkspace
              project={selectedProject}
              onBack={() => setShowCharacterLibrary(false)}
            />
          ) : (
            <ChapterWorkspace
              project={selectedProject}
              chapters={chapters}
              isLoading={false}
              error={chapterError}
              deletingChapterId={deletingChapterId}
              onEditProject={() => showEditProject(selectedProject)}
              onCreateChapter={showCreateChapter}
              onEditChapter={showEditChapter}
              onDeleteChapter={removeChapter}
              onOpenStudio={setActiveChapter}
              onManageCharacters={() => setShowCharacterLibrary(true)}
              onBack={returnToLibrary}
            />
          )
        )}
      </main>

      {isProjectDialogOpen && (
        <ProjectDialog
          key={editingProject?.id ?? 'new-project'}
          project={editingProject}
          isSaving={isSavingProject}
          error={projectDialogError}
          onClose={() => setIsProjectDialogOpen(false)}
          onSave={saveProject}
        />
      )}
      {isChapterDialogOpen && (
        <ChapterDialog
          key={editingChapter?.id ?? 'new-chapter'}
          chapter={editingChapter}
          isSaving={isSavingChapter}
          error={chapterDialogError}
          onClose={() => setIsChapterDialogOpen(false)}
          onSave={saveChapter}
        />
      )}
    </div>
  )
}

export default StoryDashboard
