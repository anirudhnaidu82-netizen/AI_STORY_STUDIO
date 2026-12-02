import type { ChapterResponse, ProjectResponse } from '../../services/api'

interface ChapterWorkspaceProps {
  project: ProjectResponse
  chapters: ChapterResponse[]
  isLoading: boolean
  error: string
  deletingChapterId: number | null
  onEditProject: () => void
  onCreateChapter: () => void
  onEditChapter: (chapter: ChapterResponse) => void
  onDeleteChapter: (chapter: ChapterResponse) => void
  onOpenStudio: (chapter: ChapterResponse) => void
  onManageCharacters: () => void
  onBack: () => void
}

function ChapterWorkspace({
  project,
  chapters,
  isLoading,
  error,
  deletingChapterId,
  onEditProject,
  onCreateChapter,
  onEditChapter,
  onDeleteChapter,
  onOpenStudio,
  onManageCharacters,
  onBack,
}: ChapterWorkspaceProps) {
  return (
    <section className="chapter-workspace" aria-labelledby="active-project-title">
      <button className="back-link" type="button" onClick={onBack}>
        <span aria-hidden="true">←</span> Project library
      </button>
      <div className="project-heading">
        <div>
          <p className="workspace-kicker">STORY PROJECT</p>
          <h1 id="active-project-title">{project.name}</h1>
          <p className="project-description">{project.description || 'No project description yet.'}</p>
        </div>
        <div className="project-heading-actions">
          <button className="quiet-button" type="button" onClick={onManageCharacters}>Characters</button>
          <button className="quiet-button" type="button" onClick={onEditProject}>Edit project</button>
        </div>
      </div>

      <div className="chapter-section-heading">
        <div>
          <p className="workspace-kicker">STRUCTURE</p>
          <h2>Chapters <span>{chapters.length.toString().padStart(2, '0')}</span></h2>
        </div>
        <button className="gold-button" type="button" onClick={onCreateChapter}>＋ Add chapter</button>
      </div>

      {error && <p className="workspace-error" role="alert">{error}</p>}
      {isLoading && <p className="workspace-state" role="status">Loading chapters...</p>}
      {!isLoading && !error && chapters.length === 0 && (
        <div className="empty-chapters">
          <span aria-hidden="true">✦</span>
          <h3>The first page is still blank.</h3>
          <p>Add a chapter to begin shaping this story.</p>
          <button className="quiet-button" type="button" onClick={onCreateChapter}>Create first chapter</button>
        </div>
      )}
      {!isLoading && chapters.length > 0 && (
        <ol className="chapter-list">
          {chapters.map((chapter) => (
            <li className="chapter-row" key={chapter.id}>
              <span className="chapter-number">{chapter.position.toString().padStart(2, '0')}</span>
              <div className="chapter-copy">
                <h3>{chapter.title}</h3>
                <p>{chapter.content || 'No chapter notes yet.'}</p>
              </div>
              <time dateTime={chapter.updated_at}>{new Date(chapter.updated_at).toLocaleDateString()}</time>
              <div className="chapter-actions">
                <button className="gold-button" type="button" onClick={() => onOpenStudio(chapter)}>Open studio</button>
                <button className="quiet-button" type="button" onClick={() => onEditChapter(chapter)}>Edit</button>
                <button
                  className="danger-button"
                  type="button"
                  onClick={() => onDeleteChapter(chapter)}
                  disabled={deletingChapterId === chapter.id}
                >
                  {deletingChapterId === chapter.id ? 'Deleting...' : 'Delete'}
                </button>
              </div>
            </li>
          ))}
        </ol>
      )}
    </section>
  )
}

export default ChapterWorkspace
