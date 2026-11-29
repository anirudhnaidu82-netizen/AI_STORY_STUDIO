import BackendStatus from '../../components/BackendStatus'
import type { ProjectResponse } from '../../services/api'

interface ProjectSidebarProps {
  projects: ProjectResponse[]
  selectedProjectId: number | null
  isLoading: boolean
  error: string
  connectionState: 'checking' | 'connected' | 'disconnected'
  connectionMessage: string
  onCreate: () => void
  onOpen: (projectId: number) => void
  onEdit: (project: ProjectResponse) => void
  onRetry: () => void
}

function ProjectSidebar({
  projects,
  selectedProjectId,
  isLoading,
  error,
  connectionState,
  connectionMessage,
  onCreate,
  onOpen,
  onEdit,
  onRetry,
}: ProjectSidebarProps) {
  return (
    <aside className="story-sidebar">
      <a className="studio-brand" href="/" aria-label="AI Story Studio home">
        <span className="studio-brand__mark" aria-hidden="true">AS</span>
        <span>
          <strong>AI Story Studio</strong>
          <small>WRITER'S ROOM</small>
        </span>
      </a>

      <button className="sidebar-create-button" type="button" onClick={onCreate}>
        <span aria-hidden="true">+</span> New project
      </button>

      <nav className="project-navigation" aria-label="Story projects">
        <div className="sidebar-section-heading">
          <span>PROJECT LIBRARY</span>
          <span className="project-count">{projects.length.toString().padStart(2, '0')}</span>
        </div>
        {isLoading && <p className="sidebar-message">Loading projects...</p>}
        {!isLoading && error && (
          <div className="sidebar-error" role="alert">
            <p>{error}</p>
            <button type="button" onClick={onRetry}>Retry</button>
          </div>
        )}
        {!isLoading && !error && projects.length === 0 && (
          <p className="sidebar-message">Your story library is empty.</p>
        )}
        {!isLoading && !error && projects.length > 0 && (
          <ul className="sidebar-project-list">
            {projects.map((project) => (
              <li className="sidebar-project" key={project.id}>
                <button
                  className={`sidebar-project__open${project.id === selectedProjectId ? ' is-active' : ''}`}
                  type="button"
                  onClick={() => onOpen(project.id)}
                  aria-current={project.id === selectedProjectId ? 'page' : undefined}
                >
                  <span className="sidebar-project__glyph" aria-hidden="true">{project.name.slice(0, 1).toUpperCase()}</span>
                  <span className="sidebar-project__name">{project.name}</span>
                </button>
                <button
                  className="sidebar-project__edit"
                  type="button"
                  onClick={() => onEdit(project)}
                  aria-label={`Edit ${project.name}`}
                  title="Edit project"
                >
                  <span aria-hidden="true">···</span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </nav>

      <div className="sidebar-footer">
        <BackendStatus state={connectionState} message={connectionMessage} />
        <p>LOCAL WORKSPACE <span aria-hidden="true">·</span> SQLITE</p>
      </div>
    </aside>
  )
}

export default ProjectSidebar
