import { useEffect, useState } from 'react'
import { api, type OutlineBeatResponse, type OutlineBeatUpdate } from '../../services/api'
import OutlineBeatDialog from './OutlineBeatDialog'

interface OutlinePanelProps {
  projectId: number
  chapterId: number
}

function messageFor(error: unknown): string {
  return error instanceof Error ? error.message : 'Something went wrong. Please try again.'
}

function OutlinePanel({ projectId, chapterId }: OutlinePanelProps) {
  const [beats, setBeats] = useState<OutlineBeatResponse[]>([])
  const [loadState, setLoadState] = useState<{ key: string; error?: string } | null>(null)
  const [actionError, setActionError] = useState('')
  const [reloadKey, setReloadKey] = useState(0)
  const [editing, setEditing] = useState<OutlineBeatResponse | undefined>()
  const [isDialogOpen, setIsDialogOpen] = useState(false)
  const [dialogError, setDialogError] = useState('')
  const [isSaving, setIsSaving] = useState(false)
  const [savingOrder, setSavingOrder] = useState(false)
  const [deletingId, setDeletingId] = useState<number | null>(null)
  const [notice, setNotice] = useState('')
  const loadKey = `${projectId}:${chapterId}:${reloadKey}`
  const isLoading = loadState?.key !== loadKey
  const loadError = loadState?.key === loadKey ? loadState.error ?? '' : ''
  const error = loadError || actionError

  useEffect(() => {
    let current = true
    api.getOutlineBeats(projectId, chapterId)
      .then((result) => { if (current) { setBeats(result); setLoadState({ key: loadKey }) } })
      .catch((cause: unknown) => { if (current) setLoadState({ key: loadKey, error: messageFor(cause) }) })
    return () => { current = false }
  }, [projectId, chapterId, reloadKey, loadKey])

  function openCreate() {
    setEditing(undefined)
    setDialogError('')
    setNotice('')
    setIsDialogOpen(true)
  }

  async function saveBeat(payload: OutlineBeatUpdate) {
    setIsSaving(true)
    setDialogError('')
    try {
      const saved = editing
        ? await api.updateOutlineBeat(projectId, chapterId, editing.id, payload)
        : await api.createOutlineBeat(projectId, chapterId, payload)
      setBeats((current) => editing
        ? current.map((beat) => beat.id === saved.id ? saved : beat)
        : [...current, saved].sort((a, b) => a.position - b.position))
      setEditing(undefined)
      setIsDialogOpen(false)
      setNotice(editing ? 'Story beat saved.' : 'Story beat added.')
    } catch (cause: unknown) {
      setDialogError(messageFor(cause))
    } finally {
      setIsSaving(false)
    }
  }

  async function moveBeat(index: number, offset: number) {
    const target = index + offset
    if (target < 0 || target >= beats.length || savingOrder) return
    const reordered = [...beats]
    ;[reordered[index], reordered[target]] = [reordered[target], reordered[index]]
    setSavingOrder(true)
    setNotice('')
    setActionError('')
    try {
      const saved = await api.reorderOutlineBeats(projectId, chapterId, reordered.map((beat) => beat.id))
      setBeats(saved)
      setNotice('Beat order saved.')
    } catch (cause: unknown) {
      setActionError(messageFor(cause))
      setReloadKey((key) => key + 1)
    } finally {
      setSavingOrder(false)
    }
  }

  async function removeBeat(beat: OutlineBeatResponse) {
    if (!window.confirm(`Delete “${beat.title}”?`)) return
    setDeletingId(beat.id)
    setActionError('')
    setNotice('')
    try {
      await api.deleteOutlineBeat(projectId, chapterId, beat.id)
      setBeats((current) => current.filter((item) => item.id !== beat.id))
      setNotice('Story beat deleted.')
    } catch (cause: unknown) {
      setActionError(messageFor(cause))
    } finally {
      setDeletingId(null)
    }
  }

  return (
    <section className="studio-feature" aria-labelledby="outline-title">
      <div className="feature-heading">
        <div><p className="workspace-kicker">STORY STRUCTURE</p><h2 id="outline-title">Outline beats <span>{beats.length.toString().padStart(2, '0')}</span></h2><p className="feature-description">Shape the episode moment by moment. Durations are estimates toward a five-minute target.</p></div>
        <button className="gold-button" type="button" onClick={openCreate}>+ Add beat</button>
      </div>
      {notice && <p className="workspace-success" role="status">{notice}</p>}
      {error && <div className="feature-error" role="alert"><p>{error}</p><button className="quiet-button" type="button" onClick={() => { setActionError(''); setReloadKey((key) => key + 1) }}>Try again</button></div>}
      {isLoading && <p className="workspace-state" role="status">Loading outline...</p>}
      {!isLoading && !error && beats.length === 0 && <div className="feature-empty"><h3>The outline is ready to begin.</h3><p>Add a story beat to map the episode before breaking it into scenes.</p></div>}
      {!isLoading && !loadError && beats.length > 0 && (
        <ol className="story-item-list">
          {beats.map((beat, index) => (
            <li className="story-item" key={beat.id}>
              <span className="story-item__number">{beat.position.toString().padStart(2, '0')}</span>
              <div className="story-item__copy"><h3>{beat.title}</h3><p>{beat.summary || 'No summary yet.'}</p></div>
              <span className="story-item__duration">{beat.estimated_duration_seconds == null ? 'No time set' : `${beat.estimated_duration_seconds}s`}</span>
              <div className="story-item__actions">
                <button className="order-button" type="button" aria-label={`Move ${beat.title} up`} title="Move up" onClick={() => void moveBeat(index, -1)} disabled={index === 0 || savingOrder}>↑</button>
                <button className="order-button" type="button" aria-label={`Move ${beat.title} down`} title="Move down" onClick={() => void moveBeat(index, 1)} disabled={index === beats.length - 1 || savingOrder}>↓</button>
                <button className="quiet-button" type="button" onClick={() => { setEditing(beat); setDialogError(''); setIsDialogOpen(true) }}>Edit</button>
                <button className="danger-button" type="button" onClick={() => void removeBeat(beat)} disabled={deletingId === beat.id}>{deletingId === beat.id ? 'Deleting...' : 'Delete'}</button>
              </div>
            </li>
          ))}
        </ol>
      )}
      {isDialogOpen && <OutlineBeatDialog key={editing?.id ?? 'new-beat'} beat={editing} isSaving={isSaving} error={dialogError} onClose={() => { setIsDialogOpen(false); setEditing(undefined) }} onSave={saveBeat} />}
    </section>
  )
}

export default OutlinePanel
