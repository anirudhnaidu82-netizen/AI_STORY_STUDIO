import { useState } from 'react'
import type { ChapterResponse, ProjectResponse } from '../../services/api'
import CharacterPanel from '../characters/CharacterPanel'
import OutlinePanel from '../outline/OutlinePanel'
import ScenePanel from '../scenes/ScenePanel'

type StudioSection = 'outline' | 'scenes' | 'characters'

interface EpisodeStudioProps {
  project: ProjectResponse
  chapter: ChapterResponse
  onBack: () => void
}

function EpisodeStudio({ project, chapter, onBack }: EpisodeStudioProps) {
  const [section, setSection] = useState<StudioSection>('outline')

  return (
    <section className="chapter-workspace episode-studio" aria-labelledby="episode-studio-title">
      <button className="back-link" type="button" onClick={onBack}><span aria-hidden="true">←</span> Episodes in {project.name}</button>
      <div className="episode-heading">
        <div>
          <p className="workspace-kicker">EPISODE {chapter.position.toString().padStart(2, '0')} · STORY OUTLINE STUDIO</p>
          <h1 id="episode-studio-title">{chapter.title}</h1>
          <p className="episode-summary">{chapter.content || 'Shape the outline, scenes and cast for this episode.'}</p>
        </div>
        <span className="episode-mark" aria-hidden="true">STORY<br />STUDIO</span>
      </div>
      <nav className="studio-tabs" aria-label="Episode workspace">
        {([
          ['outline', 'Outline'],
          ['scenes', 'Scenes'],
          ['characters', 'Characters'],
        ] as const).map(([key, label]) => (
          <button
            className={`studio-tab${section === key ? ' is-active' : ''}`}
            type="button"
            key={key}
            onClick={() => setSection(key)}
            aria-current={section === key ? 'page' : undefined}
          >{label}</button>
        ))}
      </nav>
      {section === 'outline' && <OutlinePanel projectId={project.id} chapterId={chapter.id} />}
      {section === 'scenes' && <ScenePanel projectId={project.id} chapterId={chapter.id} />}
      {section === 'characters' && <CharacterPanel projectId={project.id} />}
    </section>
  )
}

export default EpisodeStudio
