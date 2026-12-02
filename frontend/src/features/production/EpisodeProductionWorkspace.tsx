import { useEffect, useState } from 'react'
import { api, type ProductionWorkspaceResponse } from '../../services/api'

function EpisodeProductionWorkspace({ onBack }: { onBack: () => void }) {
  const [data, setData] = useState<ProductionWorkspaceResponse | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    api.getEpisodeProduction().then((result) => {
      if (active) setData(result)
    }).catch((reason: unknown) => {
      if (active) setError(reason instanceof Error ? reason.message : 'Could not load production workspace.')
    })
    return () => { active = false }
  }, [])

  if (error) return <section className="workspace-load-error"><h1>Episode production</h1><p role="alert">{error}</p><button className="quiet-button" onClick={onBack}>Back</button></section>
  if (!data) return <p className="workspace-state" role="status">Loading production inventory…</p>

  const { metadata } = data.episode
  return (
    <section className="production-workspace">
      <button className="quiet-button" onClick={onBack}>← Back to stories</button>
      <p className="workspace-kicker">EPISODE PRODUCTION</p>
      <h1>{metadata.title}</h1>
      <p>{metadata.series} · Episode {metadata.episode_number} · {metadata.target_duration_seconds}s · 1080 × 1920</p>
      <p className="production-status">Status: {metadata.status}</p>
      <div className="production-grid">
        <section><h2>Character readiness</h2>{data.character_readiness.map((item) => <p key={item.id}>{item.name} <strong>{item.readiness}</strong></p>)}</section>
        <section><h2>Episode locations</h2>{[...new Set(data.scene_readiness.map((scene) => scene.location))].map((location) => <p key={location}>{location}</p>)}</section>
        <section><h2>Scene readiness</h2><p>{data.scene_readiness.length ? `${data.scene_readiness.length} scenes · ${data.scene_readiness.reduce((total, scene) => total + scene.duration_seconds, 0)}s total` : 'No scene breakdown yet'}</p></section>
      </div>
      <section className="production-scenes"><h2>Scenes</h2>
        {data.scene_readiness.map((scene) => <article key={scene.id}>
          <h3>{scene.order}. {scene.title} <span>{scene.duration_seconds}s</span></h3>
          <p><strong>Location:</strong> {scene.location} · <strong>Background:</strong> {scene.readiness}</p>
          <p><strong>Characters:</strong> {scene.characters.length ? scene.characters.join(', ') : 'None'}</p>
          {scene.dialogue.length > 0 && <div className="production-dialogue"><strong>Dialogue</strong>{scene.dialogue.map((line, index) => <p key={`${scene.id}-${index}`}><b>{line.speaker}:</b> “{line.text}”</p>)}</div>}
          {scene.readiness === 'missing' && <p className="production-warning">Missing background asset for {scene.location}.</p>}
        </article>)}
      </section>
      <section className="production-assets"><h2>Asset inventory</h2>
        {data.assets.map((asset) => <article key={asset.id}>
          <strong>{asset.filename || asset.id}</strong><span>{asset.category} · {asset.exists ? asset.readiness : 'missing'}</span>
          {asset.width && asset.height && <span>{asset.width} × {asset.height} · {asset.format} · {asset.has_transparency ? 'transparent' : 'opaque'}</span>}
          {asset.notes && <small>{asset.notes}</small>}
        </article>)}
        {!data.assets.some((asset) => asset.category === 'prop') && <p>Props: no existing assets found.</p>}
        {!data.assets.some((asset) => asset.category === 'audio') && <p>Audio: no existing assets found.</p>}
      </section>
      <section className="production-validation"><h2>Validation</h2><p role="status">{data.validation.valid ? 'Ready to produce' : `Not ready · ${data.validation.errors.length} issue(s) to resolve`}</p>
        {data.validation.errors.map((item) => <p key={item}>• {item}</p>)}
      </section>
    </section>
  )
}

export default EpisodeProductionWorkspace
