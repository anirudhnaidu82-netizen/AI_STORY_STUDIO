import type { ProjectResponse } from '../../services/api'
import CharacterPanel from './CharacterPanel'

interface CharacterWorkspaceProps {
  project: ProjectResponse
  onBack: () => void
}

function CharacterWorkspace({ project, onBack }: CharacterWorkspaceProps) {
  return (
    <section className="chapter-workspace" aria-labelledby="character-library-title">
      <button className="back-link" type="button" onClick={onBack}><span aria-hidden="true">←</span> Episodes</button>
      <div className="project-heading">
        <div>
          <p className="workspace-kicker">REUSABLE STORY ASSETS</p>
          <h1 id="character-library-title">{project.name}</h1>
          <p className="project-description">Build a consistent cast for this story and reuse characters in any episode.</p>
        </div>
        <span className="character-library-mark" aria-hidden="true">CAST</span>
      </div>
      <CharacterPanel projectId={project.id} />
    </section>
  )
}

export default CharacterWorkspace
