import { useEffect, useState } from 'react'
import { api, type CharacterResponse, type OutlineBeatResponse, type SceneResponse, type SceneUpdate } from '../../services/api'
import SceneDialog from './SceneDialog'
import ScreenplayPanel from '../screenplay/ScreenplayPanel'
import RenderEpisodePanel from './RenderEpisodePanel'

interface ScenePanelProps {
  projectId: number
  chapterId: number
}

function messageFor(error: unknown): string {
  return error instanceof Error ? error.message : 'Something went wrong. Please try again.'
}

function formatTime(seconds: number): string {
  const minutes = Math.floor(seconds / 60)
  const remainder = seconds % 60
  return `${minutes}:${remainder.toString().padStart(2, '0')}`
}

function ScenePanel({ projectId, chapterId }: ScenePanelProps) {
  const [scenes, setScenes] = useState<SceneResponse[]>([])
  const [beats, setBeats] = useState<OutlineBeatResponse[]>([])
  const [characters, setCharacters] = useState<CharacterResponse[]>([])
  const [loadState, setLoadState] = useState<{ key: string; error?: string } | null>(null)
  const [actionError, setActionError] = useState('')
  const [reloadKey, setReloadKey] = useState(0)
  const [editing, setEditing] = useState<SceneResponse | undefined>()
  const [isDialogOpen, setIsDialogOpen] = useState(false)
  const [dialogError, setDialogError] = useState('')
  const [isSaving, setIsSaving] = useState(false)
  const [savingOrder, setSavingOrder] = useState(false)
  const [deletingId, setDeletingId] = useState<number | null>(null)
  const [notice, setNotice] = useState('')
  const [screenplayScene, setScreenplayScene] = useState<SceneResponse | null>(null)
  const loadKey = `${projectId}:${chapterId}:${reloadKey}`
  const isLoading = loadState?.key !== loadKey
  const loadError = loadState?.key === loadKey ? loadState.error ?? '' : ''
  const error = loadError || actionError

  useEffect(() => {
    let current = true
    Promise.all([
      api.getScenes(projectId, chapterId),
      api.getOutlineBeats(projectId, chapterId),
      api.getCharacters(projectId),
    ])
      .then(([sceneRows, beatRows, characterRows]) => {
        if (!current) return
        setScenes(sceneRows)
        setBeats(beatRows)
        setCharacters(characterRows)
        setLoadState({ key: loadKey })
      })
      .catch((cause: unknown) => { if (current) setLoadState({ key: loadKey, error: messageFor(cause) }) })
    return () => { current = false }
  }, [projectId, chapterId, reloadKey, loadKey])

  async function saveScene(payload: SceneUpdate) {
    setIsSaving(true)
    setDialogError('')
    try {
      const saved = editing
        ? await api.updateScene(projectId, chapterId, editing.id, payload)
        : await api.createScene(projectId, chapterId, payload)
      setScenes((current) => editing
        ? current.map((item) => item.id === saved.id ? saved : item)
        : [...current, saved].sort((a, b) => a.position - b.position))
      setIsDialogOpen(false)
      setEditing(undefined)
      setNotice(editing ? 'Scene saved.' : 'Scene added.')
    } catch (cause: unknown) {
      setDialogError(messageFor(cause))
    } finally {
      setIsSaving(false)
    }
  }

  async function moveScene(index: number, offset: number) {
    const target = index + offset
    if (target < 0 || target >= scenes.length || savingOrder) return
    const reordered = [...scenes]
    const moving = reordered[index]
    reordered[index] = reordered[target]
    reordered[target] = moving
    setSavingOrder(true)
    setActionError('')
    setNotice('')
    try {
      setScenes(await api.reorderScenes(projectId, chapterId, reordered.map((scene) => scene.id)))
      setNotice('Scene order saved.')
    } catch (cause: unknown) {
      setActionError(messageFor(cause))
      setReloadKey((key) => key + 1)
    } finally {
      setSavingOrder(false)
    }
  }

  async function removeScene(scene: SceneResponse) {
    if (!window.confirm(`Delete “${scene.title}”?`)) return
    setDeletingId(scene.id)
    setActionError('')
    setNotice('')
    try {
      await api.deleteScene(projectId, chapterId, scene.id)
      setScenes((current) => current.filter((item) => item.id !== scene.id))
      setNotice('Scene deleted. Character profiles remain in the project library.')
    } catch (cause: unknown) {
      setActionError(messageFor(cause))
    } finally {
      setDeletingId(null)
    }
  }

  const totalSeconds = scenes.reduce((total, scene) => total + (scene.estimated_duration_seconds ?? 0), 0)
  const characterById = new Map(characters.map((character) => [character.id, character]))

  if (screenplayScene) {
    return <ScreenplayPanel
      projectId={projectId}
      chapterId={chapterId}
      scene={screenplayScene}
      characters={characters}
      onBack={() => setScreenplayScene(null)}
    />
  }

  return (
    <section className="studio-feature" aria-labelledby="scenes-title">
      <div className="feature-heading">
        <div><p className="workspace-kicker">VISUAL BREAKDOWN</p><h2 id="scenes-title">Scenes <span>{scenes.length.toString().padStart(2, '0')}</span></h2><p className="feature-description">Arrange the episode and track estimated runtime toward a five-minute target.</p></div>
        <button className="gold-button" type="button" onClick={() => { setEditing(undefined); setDialogError(''); setNotice(''); setIsDialogOpen(true) }}>+ Add scene</button>
      </div>
      {notice && <p className="workspace-success" role="status">{notice}</p>}
      {!isLoading && !loadError && <RenderEpisodePanel projectId={projectId} chapterId={chapterId} scenes={scenes} />}
      {!isLoading && !loadError && scenes.length > 0 && <p className="runtime-meter">Planned runtime <strong>{formatTime(totalSeconds)}</strong><span> / 5:00</span></p>}
      {error && <div className="feature-error" role="alert"><p>{error}</p><button className="quiet-button" type="button" onClick={() => { setActionError(''); setReloadKey((key) => key + 1) }}>Try again</button></div>}
      {isLoading && <p className="workspace-state" role="status">Loading scenes...</p>}
      {!isLoading && !error && scenes.length === 0 && <div className="feature-empty"><h3>No scenes yet.</h3><p>Turn the outline into a sequence of places, actions and character moments.</p></div>}
      {!isLoading && !loadError && scenes.length > 0 && (
        <ol className="story-item-list">
          {scenes.map((scene, index) => {
            const beat = beats.find((item) => item.id === scene.outline_beat_id)
            const assignedNames = scene.character_ids.map((id) => characterById.get(id)?.name).filter(Boolean)
            return (
              <li className="story-item scene-item" key={scene.id}>
                <span className="story-item__number">{scene.position.toString().padStart(2, '0')}</span>
                <div className="story-item__copy"><h3>{scene.title}</h3><p>{scene.summary || 'No summary yet.'}</p>
                  <div className="scene-meta">{beat && <span>Beat: {beat.title}</span>}{assignedNames.length > 0 && <span>Cast: {assignedNames.join(', ')}</span>}</div>
                </div>
                <span className="story-item__duration">{scene.estimated_duration_seconds == null ? 'No time set' : `${scene.estimated_duration_seconds}s`}</span>
                <div className="story-item__actions">
                  <button className="quiet-button screenplay-open-button" type="button" onClick={() => setScreenplayScene(scene)}>Screenplay</button>
                  <button className="order-button" type="button" aria-label={`Move ${scene.title} up`} onClick={() => void moveScene(index, -1)} disabled={index === 0 || savingOrder}>↑</button>
                  <button className="order-button" type="button" aria-label={`Move ${scene.title} down`} onClick={() => void moveScene(index, 1)} disabled={index === scenes.length - 1 || savingOrder}>↓</button>
                  <button className="quiet-button" type="button" onClick={() => { setEditing(scene); setDialogError(''); setIsDialogOpen(true) }}>Edit</button>
                  <button className="danger-button" type="button" onClick={() => void removeScene(scene)} disabled={deletingId === scene.id}>{deletingId === scene.id ? 'Deleting...' : 'Delete'}</button>
                </div>
              </li>
            )
          })}
        </ol>
      )}
      {isDialogOpen && <SceneDialog key={editing?.id ?? 'new-scene'} scene={editing} beats={beats} characters={characters} isSaving={isSaving} error={dialogError} onClose={() => { setIsDialogOpen(false); setEditing(undefined) }} onSave={saveScene} />}
    </section>
  )
}

export default ScenePanel
