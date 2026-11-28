import { useEffect, useState, type FormEvent } from 'react'
import { api, type ProjectResponse } from '../../services/api'

function messageFrom(error: unknown): string {
  return error instanceof Error ? error.message : 'Something went wrong. Please try again.'
}

function ProjectsPanel() {
  const [projects, setProjects] = useState<ProjectResponse[]>([])
  const [isSaving, setIsSaving] = useState(false)
  const [loadResult, setLoadResult] = useState<{ key: number; error?: string } | null>(null)
  const [formError, setFormError] = useState('')
  const [projectName, setProjectName] = useState('')
  const [description, setDescription] = useState('')
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    let isCurrent = true

    api.getProjects()
      .then((result) => {
        if (!isCurrent) return
        setProjects(result)
        setLoadResult({ key: reloadKey })
      })
      .catch((error: unknown) => {
        if (isCurrent) setLoadResult({ key: reloadKey, error: messageFrom(error) })
      })

    return () => {
      isCurrent = false
    }
  }, [reloadKey])

  const isLoading = loadResult?.key !== reloadKey
  const loadError = loadResult?.key === reloadKey ? loadResult.error ?? '' : ''

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFormError('')
    const name = projectName.trim()
    if (!name) {
      setFormError('Enter a project name before creating the project.')
      return
    }

    setIsSaving(true)
    try {
      const project = await api.createProject({
        name,
        description: description.trim(),
      })
      setProjects((currentProjects) => [project, ...currentProjects])
      setProjectName('')
      setDescription('')
    } catch (error: unknown) {
      setFormError(messageFrom(error))
    } finally {
      setIsSaving(false)
    }
  }

  return (
    <section className="projects-panel" aria-labelledby="projects-title">
      <div className="projects-panel__heading">
        <div>
          <p className="eyebrow">Your workspace</p>
          <h2 id="projects-title">Projects</h2>
        </div>
        <button
          className="text-button"
          type="button"
          onClick={() => setReloadKey((key) => key + 1)}
          disabled={isLoading}
        >
          Refresh list
        </button>
      </div>

      <form className="project-form" onSubmit={handleSubmit}>
        <label>
          Project name
          <input
            name="name"
            value={projectName}
            onChange={(event) => setProjectName(event.target.value)}
            maxLength={200}
            required
            placeholder="Name your story project"
          />
        </label>
        <label>
          Description <span className="field-optional">Optional</span>
          <textarea
            name="description"
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            maxLength={5000}
            rows={3}
            placeholder="What is this project about?"
          />
        </label>
        {formError && <p className="form-error" role="alert">{formError}</p>}
        <button className="primary-button" type="submit" disabled={isSaving}>
          {isSaving ? 'Creating project...' : 'Create project'}
        </button>
      </form>

      <div className="project-list" aria-live="polite">
        {isLoading && <p className="list-message">Loading projects...</p>}
        {!isLoading && loadError && (
          <div className="list-error" role="alert">
            <p>{loadError}</p>
            <button className="text-button" type="button" onClick={() => setReloadKey((key) => key + 1)}>
              Try again
            </button>
          </div>
        )}
        {!isLoading && !loadError && projects.length === 0 && (
          <p className="list-message">No projects yet. Create one to begin your workspace.</p>
        )}
        {!isLoading && !loadError && projects.length > 0 && (
          <ul className="project-list__items">
            {projects.map((project) => (
              <li className="project-item" key={project.id}>
                <div>
                  <h3>{project.name}</h3>
                  <p>{project.description || 'No description'}</p>
                </div>
                <time dateTime={project.updated_at}>
                  Updated {new Date(project.updated_at).toLocaleDateString()}
                </time>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  )
}

export default ProjectsPanel
