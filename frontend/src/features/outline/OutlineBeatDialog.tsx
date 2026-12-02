import { useState, type FormEvent } from 'react'
import type { OutlineBeatResponse, OutlineBeatUpdate } from '../../services/api'

interface OutlineBeatDialogProps {
  beat?: OutlineBeatResponse
  isSaving: boolean
  error: string
  onClose: () => void
  onSave: (beat: OutlineBeatUpdate) => Promise<void>
}

function OutlineBeatDialog({ beat, isSaving, error, onClose, onSave }: OutlineBeatDialogProps) {
  const [title, setTitle] = useState(beat?.title ?? '')
  const [summary, setSummary] = useState(beat?.summary ?? '')
  const [duration, setDuration] = useState(beat?.estimated_duration_seconds?.toString() ?? '')

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    await onSave({
      title: title.trim(),
      summary: summary.trim(),
      estimated_duration_seconds: duration === '' ? null : Number(duration),
    })
  }

  return (
    <div className="dialog-backdrop">
      <section className="studio-dialog" role="dialog" aria-modal="true" aria-labelledby="beat-dialog-title">
        <div className="dialog-heading">
          <div><p className="dialog-kicker">EPISODE OUTLINE</p><h2 id="beat-dialog-title">{beat ? 'Edit story beat' : 'Add a story beat'}</h2></div>
          <button className="icon-button" type="button" onClick={onClose} aria-label="Close beat dialog">×</button>
        </div>
        <form className="dialog-form" onSubmit={submit}>
          <label>Beat title<input autoFocus required maxLength={200} value={title} onChange={(event) => setTitle(event.target.value)} placeholder="The discovery" /></label>
          <label>What happens?<textarea rows={5} maxLength={20000} value={summary} onChange={(event) => setSummary(event.target.value)} placeholder="Describe this moment in the story" /></label>
          <label>Estimated duration (seconds)<input type="number" min="0" step="1" value={duration} onChange={(event) => setDuration(event.target.value)} placeholder="Optional" /></label>
          {error && <p className="dialog-error" role="alert">{error}</p>}
          <div className="dialog-actions">
            <button className="quiet-button" type="button" onClick={onClose} disabled={isSaving}>Cancel</button>
            <button className="gold-button" type="submit" disabled={isSaving || !title.trim()}>{isSaving ? 'Saving...' : 'Save beat'}</button>
          </div>
        </form>
      </section>
    </div>
  )
}

export default OutlineBeatDialog
