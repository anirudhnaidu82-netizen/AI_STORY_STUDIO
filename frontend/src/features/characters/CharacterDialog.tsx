import { useState, type FormEvent } from 'react'
import type { CharacterResponse, CharacterUpdate } from '../../services/api'

interface CharacterDialogProps {
  character?: CharacterResponse
  isSaving: boolean
  error: string
  onClose: () => void
  onSave: (character: CharacterUpdate) => Promise<void>
}

function CharacterDialog({ character, isSaving, error, onClose, onSave }: CharacterDialogProps) {
  const [name, setName] = useState(character?.name ?? '')
  const [role, setRole] = useState(character?.role ?? '')
  const [visualDescription, setVisualDescription] = useState(character?.visual_description ?? '')
  const [personality, setPersonality] = useState(character?.personality ?? '')
  const [notes, setNotes] = useState(character?.notes ?? '')

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    await onSave({
      name: name.trim(),
      role: role.trim() || null,
      visual_description: visualDescription.trim(),
      personality: personality.trim(),
      notes: notes.trim(),
    })
  }

  return (
    <div className="dialog-backdrop">
      <section className="studio-dialog" role="dialog" aria-modal="true" aria-labelledby="character-dialog-title">
        <div className="dialog-heading">
          <div>
            <p className="dialog-kicker">REUSABLE STORY ASSET</p>
            <h2 id="character-dialog-title">{character ? 'Edit character' : 'Add a character'}</h2>
          </div>
          <button className="icon-button" type="button" onClick={onClose} aria-label="Close character dialog">×</button>
        </div>
        <form className="dialog-form" onSubmit={handleSubmit}>
          <label>
            Character name
            <input autoFocus value={name} onChange={(event) => setName(event.target.value)} maxLength={200} required />
          </label>
          <label>
            Story role
            <input value={role} onChange={(event) => setRole(event.target.value)} maxLength={100} placeholder="Hero, mentor, antagonist..." />
          </label>
          <label>
            Visual description
            <textarea value={visualDescription} onChange={(event) => setVisualDescription(event.target.value)} maxLength={10000} rows={3} placeholder="Appearance and visual details to keep consistent" />
          </label>
          <label>
            Personality
            <textarea value={personality} onChange={(event) => setPersonality(event.target.value)} maxLength={10000} rows={3} />
          </label>
          <label>
            Notes
            <textarea value={notes} onChange={(event) => setNotes(event.target.value)} maxLength={10000} rows={2} />
          </label>
          {error && <p className="dialog-error" role="alert">{error}</p>}
          <div className="dialog-actions">
            <button className="quiet-button" type="button" onClick={onClose} disabled={isSaving}>Cancel</button>
            <button className="gold-button" type="submit" disabled={isSaving || !name.trim()}>
              {isSaving ? 'Saving...' : character ? 'Save character' : 'Add character'}
            </button>
          </div>
        </form>
      </section>
    </div>
  )
}

export default CharacterDialog
