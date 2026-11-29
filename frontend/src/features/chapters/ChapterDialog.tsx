import { useState, type FormEvent } from 'react'
import type { ChapterCreate, ChapterResponse } from '../../services/api'

interface ChapterDialogProps {
  chapter?: ChapterResponse
  isSaving: boolean
  error: string
  onClose: () => void
  onSave: (chapter: ChapterCreate) => Promise<void>
}

function ChapterDialog({ chapter, isSaving, error, onClose, onSave }: ChapterDialogProps) {
  const [title, setTitle] = useState(chapter?.title ?? '')
  const [content, setContent] = useState(chapter?.content ?? '')
  const [validationError, setValidationError] = useState('')

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const cleanTitle = title.trim()
    if (!cleanTitle) {
      setValidationError('A chapter title is required.')
      return
    }
    setValidationError('')
    await onSave({ title: cleanTitle, content: content.trim() })
  }

  return (
    <div className="dialog-backdrop">
      <section className="studio-dialog" role="dialog" aria-modal="true" aria-labelledby="chapter-dialog-title">
        <div className="dialog-heading">
          <div>
            <p className="dialog-kicker">CHAPTER DRAFT</p>
            <h2 id="chapter-dialog-title">{chapter ? 'Edit chapter' : 'Add a chapter'}</h2>
          </div>
          <button className="icon-button" type="button" onClick={onClose} aria-label="Close chapter dialog">×</button>
        </div>
        <form className="dialog-form" onSubmit={handleSubmit}>
          <label>
            Chapter title
            <input
              autoFocus
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              maxLength={200}
              required
              placeholder="Chapter title"
            />
          </label>
          <label>
            Working notes
            <textarea
              value={content}
              onChange={(event) => setContent(event.target.value)}
              maxLength={100000}
              rows={8}
              placeholder="Capture the events, beats or draft text for this chapter..."
            />
          </label>
          {(validationError || error) && <p className="dialog-error" role="alert">{validationError || error}</p>}
          <div className="dialog-actions">
            <button className="quiet-button" type="button" onClick={onClose} disabled={isSaving}>Cancel</button>
            <button className="gold-button" type="submit" disabled={isSaving}>
              {isSaving ? 'Saving...' : chapter ? 'Save chapter' : 'Add chapter'}
            </button>
          </div>
        </form>
      </section>
    </div>
  )
}

export default ChapterDialog
