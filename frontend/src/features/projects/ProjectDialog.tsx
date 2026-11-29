import { useState, type FormEvent } from 'react'
import type { ProjectCreate, ProjectResponse } from '../../services/api'

interface ProjectDialogProps {
  project?: ProjectResponse
  isSaving: boolean
  error: string
  onClose: () => void
  onSave: (project: ProjectCreate) => Promise<void>
}

function ProjectDialog({ project, isSaving, error, onClose, onSave }: ProjectDialogProps) {
  const [name, setName] = useState(project?.name ?? '')
  const [description, setDescription] = useState(project?.description ?? '')
  const [validationError, setValidationError] = useState('')

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const cleanName = name.trim()
    if (!cleanName) {
      setValidationError('A project name is required.')
      return
    }
    setValidationError('')
    await onSave({ name: cleanName, description: description.trim() })
  }

  return (
    <div className="dialog-backdrop">
      <section className="studio-dialog" role="dialog" aria-modal="true" aria-labelledby="project-dialog-title">
        <div className="dialog-heading">
          <div>
            <p className="dialog-kicker">PROJECT DETAILS</p>
            <h2 id="project-dialog-title">{project ? 'Edit project' : 'Create a project'}</h2>
          </div>
          <button className="icon-button" type="button" onClick={onClose} aria-label="Close project dialog">×</button>
        </div>
        <form className="dialog-form" onSubmit={handleSubmit}>
          <label>
            Project name
            <input
              autoFocus
              value={name}
              onChange={(event) => setName(event.target.value)}
              maxLength={200}
              required
              placeholder="e.g. The Glass Orchard"
            />
          </label>
          <label>
            Project description
            <textarea
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              maxLength={5000}
              rows={4}
              placeholder="A short note about the story"
            />
          </label>
          {(validationError || error) && <p className="dialog-error" role="alert">{validationError || error}</p>}
          <div className="dialog-actions">
            <button className="quiet-button" type="button" onClick={onClose} disabled={isSaving}>Cancel</button>
            <button className="gold-button" type="submit" disabled={isSaving}>
              {isSaving ? 'Saving...' : project ? 'Save changes' : 'Create project'}
            </button>
          </div>
        </form>
      </section>
    </div>
  )
}

export default ProjectDialog
