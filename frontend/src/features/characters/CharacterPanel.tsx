import { useEffect, useState } from 'react'
import { api, type CharacterResponse, type CharacterUpdate } from '../../services/api'
import CharacterDialog from './CharacterDialog'

interface CharacterPanelProps {
  projectId: number
}

function messageFor(error: unknown): string {
  return error instanceof Error ? error.message : 'Something went wrong. Please try again.'
}

function CharacterPanel({ projectId }: CharacterPanelProps) {
  const [characters, setCharacters] = useState<CharacterResponse[]>([])
  const [loadState, setLoadState] = useState<{ key: string; error?: string } | null>(null)
  const [actionError, setActionError] = useState('')
  const [reloadKey, setReloadKey] = useState(0)
  const [editing, setEditing] = useState<CharacterResponse | undefined>()
  const [isDialogOpen, setIsDialogOpen] = useState(false)
  const [dialogError, setDialogError] = useState('')
  const [isSaving, setIsSaving] = useState(false)
  const [deletingId, setDeletingId] = useState<number | null>(null)
  const [notice, setNotice] = useState('')
  const loadKey = `${projectId}:${reloadKey}`
  const isLoading = loadState?.key !== loadKey
  const loadError = loadState?.key === loadKey ? loadState.error ?? '' : ''

  useEffect(() => {
    let current = true
    api.getCharacters(projectId)
      .then((result) => {
        if (!current) return
        setCharacters(result)
        setLoadState({ key: loadKey })
      })
      .catch((error: unknown) => {
        if (current) setLoadState({ key: loadKey, error: messageFor(error) })
      })
    return () => { current = false }
  }, [projectId, reloadKey, loadKey])

  function startCreate() {
    setEditing(undefined)
    setDialogError('')
    setNotice('')
    setIsDialogOpen(true)
  }

  async function saveCharacter(payload: CharacterUpdate) {
    setIsSaving(true)
    setDialogError('')
    try {
      const saved = editing
        ? await api.updateCharacter(projectId, editing.id, payload)
        : await api.createCharacter(projectId, payload)
      setCharacters((current) => editing
        ? current.map((item) => item.id === saved.id ? saved : item)
        : [...current, saved].sort((a, b) => a.name.localeCompare(b.name)))
      setEditing(undefined)
      setIsDialogOpen(false)
      setNotice(editing ? 'Character saved.' : 'Character added.')
    } catch (error: unknown) {
      setDialogError(messageFor(error))
    } finally {
      setIsSaving(false)
    }
  }

  async function removeCharacter(character: CharacterResponse) {
    if (!window.confirm(`Delete ${character.name}? The backend will protect characters still used in scenes.`)) return
    setDeletingId(character.id)
    setNotice('')
    setActionError('')
    try {
      await api.deleteCharacter(projectId, character.id)
      setCharacters((current) => current.filter((item) => item.id !== character.id))
      setNotice('Character deleted.')
    } catch (error: unknown) {
      setActionError(messageFor(error))
    } finally {
      setDeletingId(null)
    }
  }

  return (
    <section className="studio-feature" aria-labelledby="characters-title">
      <div className="feature-heading">
        <div>
          <p className="workspace-kicker">PROJECT LIBRARY</p>
          <h2 id="characters-title">Characters <span>{characters.length.toString().padStart(2, '0')}</span></h2>
          <p className="feature-description">Character profiles are reusable across every episode in this project.</p>
        </div>
        <button className="gold-button" type="button" onClick={startCreate}>+ Add character</button>
      </div>

      {notice && <p className="workspace-success" role="status">{notice}</p>}
      {(loadError || actionError) && <div className="feature-error" role="alert"><p>{loadError || actionError}</p><button className="quiet-button" type="button" onClick={() => { setActionError(''); setReloadKey((key) => key + 1) }}>Try again</button></div>}
      {isLoading && <p className="workspace-state" role="status">Loading characters...</p>}
      {!isLoading && !loadError && characters.length === 0 && (
        <div className="feature-empty"><h3>No character profiles yet.</h3><p>Add a character once, then use them in scenes across this project.</p></div>
      )}
      {!isLoading && !loadError && characters.length > 0 && (
        <ul className="asset-list">
          {characters.map((character) => (
            <li className="asset-card" key={character.id}>
              <div className="asset-card__copy">
                <div className="asset-card__title"><h3>{character.name}</h3>{character.role && <span>{character.role}</span>}</div>
                {character.visual_description && <p><strong>Look</strong> {character.visual_description}</p>}
                {character.personality && <p><strong>Personality</strong> {character.personality}</p>}
                {character.notes && <p><strong>Notes</strong> {character.notes}</p>}
              </div>
              <div className="asset-actions">
                <button className="quiet-button" type="button" onClick={() => { setEditing(character); setDialogError(''); setIsDialogOpen(true) }}>Edit</button>
                <button className="danger-button" type="button" onClick={() => void removeCharacter(character)} disabled={deletingId === character.id}>
                  {deletingId === character.id ? 'Deleting...' : 'Delete'}
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}

      {isDialogOpen && (
        <CharacterDialog
          key={editing?.id ?? 'new-character'}
          character={editing}
          isSaving={isSaving}
          error={dialogError}
          onClose={() => { setEditing(undefined); setDialogError(''); setIsDialogOpen(false) }}
          onSave={saveCharacter}
        />
      )}
    </section>
  )
}

export default CharacterPanel
