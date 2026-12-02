import { useState, type FormEvent } from 'react'
import type { CharacterResponse, OutlineBeatResponse, SceneResponse, SceneUpdate } from '../../services/api'

interface SceneDialogProps {
  scene?: SceneResponse
  beats: OutlineBeatResponse[]
  characters: CharacterResponse[]
  isSaving: boolean
  error: string
  onClose: () => void
  onSave: (scene: SceneUpdate) => Promise<void>
}

function SceneDialog({ scene, beats, characters, isSaving, error, onClose, onSave }: SceneDialogProps) {
  const [title, setTitle] = useState(scene?.title ?? '')
  const [summary, setSummary] = useState(scene?.summary ?? '')
  const [beatId, setBeatId] = useState(scene?.outline_beat_id?.toString() ?? '')
  const [duration, setDuration] = useState(scene?.estimated_duration_seconds?.toString() ?? '')
  const [characterIds, setCharacterIds] = useState<number[]>(scene?.character_ids ?? [])

  function toggleCharacter(id: number) {
    setCharacterIds((current) => current.includes(id)
      ? current.filter((characterId) => characterId !== id)
      : [...current, id])
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    await onSave({
      title: title.trim(),
      summary: summary.trim(),
      outline_beat_id: beatId ? Number(beatId) : null,
      estimated_duration_seconds: duration === '' ? null : Number(duration),
      character_ids: characterIds,
    })
  }

  return (
    <div className="dialog-backdrop">
      <section className="studio-dialog" role="dialog" aria-modal="true" aria-labelledby="scene-dialog-title">
        <div className="dialog-heading">
          <div><p className="dialog-kicker">EPISODE BREAKDOWN</p><h2 id="scene-dialog-title">{scene ? 'Edit scene' : 'Add a scene'}</h2></div>
          <button className="icon-button" type="button" onClick={onClose} aria-label="Close scene dialog">×</button>
        </div>
        <form className="dialog-form" onSubmit={submit}>
          <label>Scene title<input autoFocus required maxLength={200} value={title} onChange={(event) => setTitle(event.target.value)} placeholder="The old banyan tree" /></label>
          <label>Scene summary<textarea rows={4} maxLength={20000} value={summary} onChange={(event) => setSummary(event.target.value)} placeholder="What happens in this scene?" /></label>
          <label>Outline beat
            <select value={beatId} onChange={(event) => setBeatId(event.target.value)}>
              <option value="">No linked beat</option>
              {beats.map((beat) => <option value={beat.id} key={beat.id}>{beat.position}. {beat.title}</option>)}
            </select>
          </label>
          <label>Estimated duration (seconds)<input type="number" min="0" step="1" value={duration} onChange={(event) => setDuration(event.target.value)} placeholder="Optional" /></label>
          <fieldset className="character-picker">
            <legend>Characters in this scene</legend>
            {characters.length === 0 ? <p>Add project characters before assigning them to scenes.</p> : characters.map((character) => (
              <label className="character-choice" key={character.id}>
                <input type="checkbox" checked={characterIds.includes(character.id)} onChange={() => toggleCharacter(character.id)} />
                <span>{character.name}{character.role ? <small>{character.role}</small> : null}</span>
              </label>
            ))}
          </fieldset>
          {error && <p className="dialog-error" role="alert">{error}</p>}
          <div className="dialog-actions">
            <button className="quiet-button" type="button" onClick={onClose} disabled={isSaving}>Cancel</button>
            <button className="gold-button" type="submit" disabled={isSaving || !title.trim()}>{isSaving ? 'Saving...' : 'Save scene'}</button>
          </div>
        </form>
      </section>
    </div>
  )
}

export default SceneDialog
