import { useEffect, useState } from 'react'
import {
  api,
  type CharacterResponse,
  type SceneResponse,
  type ScreenplayEntryResponse,
  type ScreenplayEntryUpdate,
} from '../../services/api'
import ScreenplayEntryDialog from './ScreenplayEntryDialog'

interface ScreenplayPanelProps {
  projectId: number
  chapterId: number
  scene: SceneResponse
  characters: CharacterResponse[]
  onBack: () => void
}

const typeLabels: Record<ScreenplayEntryResponse['entry_type'], string> = {
  scene_description: 'Scene description',
  action: 'Action',
  dialogue: 'Dialogue',
  narration: 'Narration',
  transition: 'Transition',
}

function messageFor(error: unknown): string {
  return error instanceof Error ? error.message : 'Something went wrong. Please try again.'
}

function ScreenplayPanel({ projectId, chapterId, scene, characters, onBack }: ScreenplayPanelProps) {
  const [entries, setEntries] = useState<ScreenplayEntryResponse[]>([])
  const [loadState, setLoadState] = useState<{ key: string; error?: string } | null>(null)
  const [actionError, setActionError] = useState('')
  const [reloadKey, setReloadKey] = useState(0)
  const [editing, setEditing] = useState<ScreenplayEntryResponse | undefined>()
  const [isDialogOpen, setIsDialogOpen] = useState(false)
  const [dialogError, setDialogError] = useState('')
  const [isSaving, setIsSaving] = useState(false)
  const [savingOrder, setSavingOrder] = useState(false)
  const [deletingId, setDeletingId] = useState<number | null>(null)
  const [notice, setNotice] = useState('')
  const loadKey = `${projectId}:${chapterId}:${scene.id}:${reloadKey}`
  const isLoading = loadState?.key !== loadKey
  const loadError = loadState?.key === loadKey ? loadState.error ?? '' : ''
  const error = loadError || actionError

  useEffect(() => {
    let current = true
    api.getScreenplayEntries(projectId, chapterId, scene.id)
      .then((result) => {
        if (!current) return
        setEntries(result)
        setLoadState({ key: loadKey })
      })
      .catch((cause: unknown) => {
        if (current) setLoadState({ key: loadKey, error: messageFor(cause) })
      })
    return () => { current = false }
  }, [projectId, chapterId, scene.id, reloadKey, loadKey])

  async function saveEntry(payload: ScreenplayEntryUpdate) {
    setIsSaving(true)
    setDialogError('')
    try {
      const saved = editing
        ? await api.updateScreenplayEntry(projectId, chapterId, scene.id, editing.id, payload)
        : await api.createScreenplayEntry(projectId, chapterId, scene.id, payload)
      setEntries((current) => editing
        ? current.map((entry) => entry.id === saved.id ? saved : entry)
        : [...current, saved].sort((a, b) => a.position - b.position))
      setIsDialogOpen(false)
      setEditing(undefined)
      setNotice(editing ? 'Screenplay entry saved.' : 'Screenplay entry added.')
    } catch (cause: unknown) {
      setDialogError(messageFor(cause))
    } finally {
      setIsSaving(false)
    }
  }

  async function moveEntry(index: number, offset: number) {
    const target = index + offset
    if (target < 0 || target >= entries.length || savingOrder) return
    const reordered = [...entries]
    const moving = reordered[index]
    reordered[index] = reordered[target]
    reordered[target] = moving
    setSavingOrder(true)
    setActionError('')
    setNotice('')
    try {
      const saved = await api.reorderScreenplayEntries(
        projectId,
        chapterId,
        scene.id,
        reordered.map((entry) => entry.id),
      )
      setEntries(saved)
      setNotice('Screenplay order saved.')
    } catch (cause: unknown) {
      setActionError(messageFor(cause))
      setReloadKey((key) => key + 1)
    } finally {
      setSavingOrder(false)
    }
  }

  async function removeEntry(entry: ScreenplayEntryResponse) {
    if (!window.confirm('Delete this screenplay entry?')) return
    setDeletingId(entry.id)
    setActionError('')
    setNotice('')
    try {
      await api.deleteScreenplayEntry(projectId, chapterId, scene.id, entry.id)
      setEntries((current) => current.filter((item) => item.id !== entry.id))
      setNotice('Screenplay entry deleted.')
    } catch (cause: unknown) {
      setActionError(messageFor(cause))
    } finally {
      setDeletingId(null)
    }
  }

  const characterById = new Map(characters.map((character) => [character.id, character]))

  return (
    <section className="studio-feature screenplay-workspace" aria-labelledby="screenplay-title">
      <button className="back-link" type="button" onClick={onBack}><span aria-hidden="true">←</span> Scenes</button>
      <div className="feature-heading screenplay-heading">
        <div>
          <p className="workspace-kicker">MULTILINGUAL SCREENPLAY</p>
          <h2 id="screenplay-title">{scene.title}<span className="screenplay-entry-count">{entries.length.toString().padStart(2, '0')}</span></h2>
          <p className="feature-description">Write dialogue and stage directions in Telugu, Hindi, English or a mix. Your text is saved as entered.</p>
        </div>
        <button className="gold-button" type="button" onClick={() => { setEditing(undefined); setDialogError(''); setNotice(''); setIsDialogOpen(true) }}>+ Add entry</button>
      </div>

      {notice && <p className="workspace-success" role="status">{notice}</p>}
      {savingOrder && <p className="workspace-state" role="status">Saving screenplay order...</p>}
      {error && <div className="feature-error" role="alert"><p>{error}</p><button className="quiet-button" type="button" onClick={() => { setActionError(''); setReloadKey((key) => key + 1) }}>Try again</button></div>}
      {isLoading && <p className="workspace-state" role="status">Loading screenplay...</p>}
      {!isLoading && !error && entries.length === 0 && (
        <div className="feature-empty"><h3>This scene has no screenplay entries yet.</h3><p>Add a description, action, dialogue, narration or transition.</p></div>
      )}
      {!isLoading && !loadError && entries.length > 0 && (
        <ol className="screenplay-entry-list">
          {entries.map((entry, index) => {
            const character = entry.character_id == null ? undefined : characterById.get(entry.character_id)
            return (
              <li className="screenplay-entry" key={entry.id}>
                <div className="screenplay-entry__topline">
                  <span className="story-item__number">{entry.position.toString().padStart(2, '0')}</span>
                  <span className="screenplay-entry__type">{typeLabels[entry.entry_type]}</span>
                  <span className="screenplay-entry__language">{entry.language_code}</span>
                  {character && <span className="screenplay-entry__character">{character.name}</span>}
                </div>
                <p className="screenplay-entry__content">{entry.content || <span className="screenplay-entry__empty">(Empty entry)</span>}</p>
                <div className="story-item__actions screenplay-entry__actions">
                  <button className="order-button" type="button" aria-label={`Move entry ${entry.position} up`} onClick={() => void moveEntry(index, -1)} disabled={index === 0 || savingOrder}>↑</button>
                  <button className="order-button" type="button" aria-label={`Move entry ${entry.position} down`} onClick={() => void moveEntry(index, 1)} disabled={index === entries.length - 1 || savingOrder}>↓</button>
                  <button className="quiet-button" type="button" onClick={() => { setEditing(entry); setDialogError(''); setIsDialogOpen(true) }}>Edit</button>
                  <button className="danger-button" type="button" onClick={() => void removeEntry(entry)} disabled={deletingId === entry.id}>{deletingId === entry.id ? 'Deleting...' : 'Delete'}</button>
                </div>
              </li>
            )
          })}
        </ol>
      )}

      {isDialogOpen && (
        <ScreenplayEntryDialog
          key={editing?.id ?? 'new-screenplay-entry'}
          entry={editing}
          characters={characters}
          isSaving={isSaving}
          error={dialogError}
          onClose={() => { setIsDialogOpen(false); setEditing(undefined) }}
          onSave={saveEntry}
        />
      )}
    </section>
  )
}

export default ScreenplayPanel
