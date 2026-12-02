import { useEffect, useState } from 'react'
import {
  api,
  type CharacterAnimation,
  type SceneRenderAssignment,
  type SceneResponse,
  type ScreenplayEntryResponse,
} from '../../services/api'

interface RenderEpisodePanelProps {
  projectId: number
  chapterId: number
  scenes: SceneResponse[]
}

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : 'Episode rendering failed. Please try again.'
}

interface AnimationControls {
  source: 'static' | 'sprite_sheet'
  spriteFilename: string
  startX: number
  startY: number
  stopX: number
  stopY: number
  startScale: number
  stopScale: number
  startRotation: number
  stopRotation: number
  opacity: number
  frameWidth: number
  frameHeight: number
  columns: number
  rows: number
  stateRow: number
  state: 'idle' | 'walk' | 'run'
  fps: number
  playbackSpeed: number
  loop: boolean
  facing: 'left' | 'right'
  expressionOverlays: Record<FacialExpression, string>
  expressionKeyframes: { timeSeconds: number; expression: FacialExpression }[]
  mouthOverlays: Record<MouthState, string>
  dialogueTimings: Record<number, { startTime: string; duration: string }>
  mouthSequence: string
  mouthStateDuration: number
}

type FacialExpression = 'neutral' | 'happy' | 'sad' | 'angry' | 'surprised'
type MouthState = 'closed' | 'slightly_open' | 'open' | 'wide_open'

const FACIAL_EXPRESSIONS: FacialExpression[] = ['neutral', 'happy', 'sad', 'angry', 'surprised']
const MOUTH_STATES: MouthState[] = ['closed', 'slightly_open', 'open', 'wide_open']

const DEFAULT_ANIMATION: AnimationControls = {
  source: 'static',
  spriteFilename: '',
  startX: -140,
  startY: 540,
  stopX: 640,
  stopY: 540,
  startScale: 0.65,
  stopScale: 0.65,
  startRotation: 0,
  stopRotation: 0,
  opacity: 1,
  frameWidth: 32,
  frameHeight: 40,
  columns: 4,
  rows: 1,
  stateRow: 0,
  state: 'walk',
  fps: 8,
  playbackSpeed: 1,
  loop: true,
  facing: 'right',
  expressionOverlays: { neutral: '', happy: '', sad: '', angry: '', surprised: '' },
  expressionKeyframes: [],
  mouthOverlays: { closed: '', slightly_open: '', open: '', wide_open: '' },
  dialogueTimings: {},
  mouthSequence: 'slightly_open, open, slightly_open, closed',
  mouthStateDuration: 0.16,
}

function sceneDuration(scene: SceneResponse): number {
  return scene.estimated_duration_seconds && scene.estimated_duration_seconds > 0
    ? scene.estimated_duration_seconds
    : 5
}

function keyframesFor(duration: number, controls: AnimationControls): CharacterAnimation['keyframes'] {
  const enteringAt = duration * 0.15
  const stoppingAt = duration * 0.75
  return [
    {
      time_seconds: 0,
      x: controls.startX,
      y: controls.startY,
      scale: controls.startScale,
      rotation_degrees: controls.startRotation,
      opacity: 0,
    },
    {
      time_seconds: enteringAt,
      x: controls.startX,
      y: controls.startY,
      scale: controls.startScale,
      rotation_degrees: controls.startRotation,
      opacity: controls.opacity,
    },
    {
      time_seconds: stoppingAt,
      x: controls.stopX,
      y: controls.stopY,
      scale: controls.stopScale,
      rotation_degrees: controls.stopRotation,
      opacity: controls.opacity,
    },
    {
      time_seconds: duration,
      x: controls.stopX,
      y: controls.stopY,
      scale: controls.stopScale,
      rotation_degrees: controls.stopRotation,
      opacity: controls.opacity,
    },
  ]
}

function RenderEpisodePanel({ projectId, chapterId, scenes }: RenderEpisodePanelProps) {
  const [filenames, setFilenames] = useState<Record<number, string>>({})
  const [isRendering, setIsRendering] = useState(false)
  const [error, setError] = useState('')
  const [renderedFilename, setRenderedFilename] = useState('')
  const [animationControls, setAnimationControls] = useState<Record<number, AnimationControls>>({})
  const [screenplayEntries, setScreenplayEntries] = useState<Record<number, ScreenplayEntryResponse[]>>({})
  const sceneIdsKey = scenes.map((scene) => scene.id).join(',')
  const screenplayRequestKey = `${projectId}:${chapterId}:${sceneIdsKey}`
  const [loadedScreenplayKey, setLoadedScreenplayKey] = useState('')
  const screenplayLoading = loadedScreenplayKey !== screenplayRequestKey
  const selectedScenes = scenes.filter((scene) => filenames[scene.id]?.trim())

  useEffect(() => {
    let current = true
    const sceneIds = screenplayRequestKey.split(':')[2].split(',').filter(Boolean).map(Number)
    Promise.all(sceneIds.map(async (sceneId) => [
      sceneId,
      await api.getScreenplayEntries(projectId, chapterId, sceneId),
    ] as const))
      .then((rows) => {
        if (!current) return
        const entries = Object.fromEntries(rows) as Record<number, ScreenplayEntryResponse[]>
        setScreenplayEntries(entries)
        setAnimationControls((existing) => {
          const updated = { ...existing }
          for (const [sceneId, sceneEntries] of rows) {
            const controls = { ...DEFAULT_ANIMATION, ...(updated[sceneId] ?? {}) }
            const dialogueTimings = { ...controls.dialogueTimings }
            for (const entry of sceneEntries) {
              if ((entry.entry_type === 'dialogue' || entry.entry_type === 'narration')
                && !dialogueTimings[entry.id]) {
                dialogueTimings[entry.id] = { startTime: '', duration: '' }
              }
            }
            updated[sceneId] = { ...controls, dialogueTimings }
          }
          return updated
        })
      })
      .catch((cause: unknown) => {
        if (current) setError(`Could not load scene dialogue timings. ${errorMessage(cause)}`)
      })
      .finally(() => {
        if (current) setLoadedScreenplayKey(screenplayRequestKey)
      })
    return () => { current = false }
  }, [projectId, chapterId, screenplayRequestKey])

  async function renderEpisode() {
    if (selectedScenes.length === 0 || isRendering) return
    let assignments: SceneRenderAssignment[]
    try {
      assignments = selectedScenes.map((scene) => {
        const controls = { ...DEFAULT_ANIMATION, ...(animationControls[scene.id] ?? {}) }
        const entries = screenplayEntries[scene.id] ?? []
        const dialogueTimings = entries
          .filter((entry) => entry.entry_type === 'dialogue' || entry.entry_type === 'narration')
          .flatMap((entry) => {
            const timing = controls.dialogueTimings[entry.id]
            if (!timing || (!timing.startTime.trim() && !timing.duration.trim())) return []
            if (!timing.startTime.trim() || !timing.duration.trim()) {
              throw new Error(`Enter both a start time and duration for: ${entry.content.slice(0, 50)}`)
            }
            const startTime = Number(timing.startTime)
            const duration = Number(timing.duration)
            if (!Number.isFinite(startTime) || startTime < 0 || !Number.isFinite(duration) || duration <= 0) {
              throw new Error('Dialogue start time must be zero or greater and duration must be positive.')
            }
            return [{ screenplay_entry_id: entry.id, start_time_seconds: startTime, duration_seconds: duration }]
          })
        const expressionOverlays = Object.fromEntries(
          FACIAL_EXPRESSIONS.flatMap((state) => controls.expressionOverlays[state].trim()
            ? [[state, controls.expressionOverlays[state].trim()]]
            : []),
        ) as Partial<Record<FacialExpression, string>>
        const mouthOverlays = Object.fromEntries(
          MOUTH_STATES.flatMap((state) => controls.mouthOverlays[state].trim()
            ? [[state, controls.mouthOverlays[state].trim()]]
            : []),
        ) as Partial<Record<MouthState, string>>
        const mouthSequence = controls.mouthSequence.split(',').map((state) => state.trim()).filter(Boolean)
        const hasFacialSettings = Object.keys(expressionOverlays).length > 0
          || controls.expressionKeyframes.length > 0
          || Object.keys(mouthOverlays).length > 0
          || dialogueTimings.length > 0
        const facial_animation = hasFacialSettings ? {
          expression_overlays: expressionOverlays,
          expression_keyframes: controls.expressionKeyframes.map((cue) => ({
            time_seconds: cue.timeSeconds,
            expression: cue.expression,
          })),
          mouth_overlays: mouthOverlays,
          dialogue_timings: dialogueTimings,
          mouth_sequence: mouthSequence as MouthState[],
          mouth_state_duration_seconds: controls.mouthStateDuration,
        } : undefined
        const animation: CharacterAnimation | undefined = controls.spriteFilename.trim()
          ? {
              sprite_filename: controls.spriteFilename.trim(),
              keyframes: keyframesFor(sceneDuration(scene), controls),
              ...(controls.source === 'sprite_sheet'
                ? {
                    sprite_sheet: {
                      frame_width: controls.frameWidth,
                      frame_height: controls.frameHeight,
                      columns: controls.columns,
                      rows: controls.rows,
                      state_row: controls.stateRow,
                    },
                    animation_state: controls.state,
                    animation_fps: controls.fps,
                    playback_speed: controls.playbackSpeed,
                    loop: controls.loop,
                    facing: controls.facing,
                  }
                : {}),
              ...(facial_animation ? { facial_animation } : {}),
            }
          : undefined
        if (hasFacialSettings && !animation) {
          throw new Error('Add a character sprite before configuring facial animation.')
        }
        return {
          scene_id: scene.id,
          image_filename: filenames[scene.id].trim(),
          duration_seconds: sceneDuration(scene),
          ...(animation ? { character_animation: animation } : {}),
        }
      })
    } catch (cause: unknown) {
      setError(errorMessage(cause))
      return
    }
    setIsRendering(true)
    setError('')
    setRenderedFilename('')
    try {
      const result = await api.renderChapter(projectId, chapterId, assignments)
      setRenderedFilename(result.filename)
    } catch (cause: unknown) {
      setError(errorMessage(cause))
    } finally {
      setIsRendering(false)
    }
  }

  return (
    <section className="episode-render-panel" aria-labelledby="render-episode-title">
      <div className="episode-render-panel__heading">
        <div>
          <p className="workspace-kicker">LOCAL VIDEO EXPORT</p>
          <h3 id="render-episode-title">Render Episode</h3>
          <p className="feature-description">
            Enter a background filename from workspace/assets/images for each scene to include.
            Add a transparent sprite or sprite sheet, then optionally add timed face overlays for expressions and dialogue.
          </p>
        </div>
        <button
          className="gold-button"
          type="button"
          onClick={() => void renderEpisode()}
          disabled={isRendering || selectedScenes.length === 0}
        >
          {isRendering ? 'Rendering episode…' : 'Render Episode'}
        </button>
      </div>

      {scenes.length > 0 && (
        <div className="episode-render-scenes">
          {scenes.map((scene) => (
            <div className="episode-render-scene" key={scene.id}>
              <span><strong>{scene.position.toString().padStart(2, '0')} · {scene.title}</strong>
                <small>Duration: {scene.estimated_duration_seconds && scene.estimated_duration_seconds > 0
                  ? `${scene.estimated_duration_seconds}s`
                  : '5s (default)'}</small>
              </span>
              <label className="episode-render-scene__background">
                Background image filename
                <input
                  type="text"
                  value={filenames[scene.id] ?? ''}
                  onChange={(event) => setFilenames((current) => ({ ...current, [scene.id]: event.target.value }))}
                  placeholder="village_sunset.png"
                  aria-label={`Background image filename for ${scene.title}`}
                />
              </label>
              <details className="character-animation-editor">
                <summary>Animate one character</summary>
                <p>Use one sprite for movement, or a sprite sheet for visible idle, walk or run frames.</p>
                <label>
                  Animation source
                  <select
                    value={animationControls[scene.id]?.source ?? DEFAULT_ANIMATION.source}
                    onChange={(event) => setAnimationControls((current) => ({
                      ...current,
                      [scene.id]: {
                        ...(current[scene.id] ?? DEFAULT_ANIMATION),
                        source: event.target.value as AnimationControls['source'],
                      },
                    }))}
                    aria-label={`Animation source for ${scene.title}`}
                  >
                    <option value="static">Single transparent sprite</option>
                    <option value="sprite_sheet">Frame-based sprite sheet</option>
                  </select>
                </label>
                <label>
                  {animationControls[scene.id]?.source === 'sprite_sheet' ? 'Transparent sprite sheet PNG' : 'Transparent sprite PNG'}
                  <input
                    type="text"
                    value={animationControls[scene.id]?.spriteFilename ?? ''}
                    onChange={(event) => setAnimationControls((current) => ({
                      ...current,
                      [scene.id]: {
                        ...(current[scene.id] ?? DEFAULT_ANIMATION),
                        spriteFilename: event.target.value,
                      },
                    }))}
                    placeholder="hero_sprite.png"
                    aria-label={`Character sprite filename for ${scene.title}`}
                  />
                </label>
                {animationControls[scene.id]?.source === 'sprite_sheet' && (
                  <>
                    <div className="character-animation-editor__grid">
                      {([
                        ['frameWidth', 'Frame width'], ['frameHeight', 'Frame height'],
                        ['columns', 'Columns'], ['rows', 'Rows'], ['stateRow', 'Selected state row'],
                        ['fps', 'Animation FPS'], ['playbackSpeed', 'Playback speed'],
                      ] as const).map(([field, label]) => (
                        <label key={field}>
                          {label}
                          <input
                            type="number"
                            min={field === 'playbackSpeed' ? '0.1' : '1'}
                            max={field === 'fps' ? '60' : field === 'playbackSpeed' ? '4' : undefined}
                            step={field === 'fps' || field === 'playbackSpeed' ? '0.1' : '1'}
                            value={animationControls[scene.id]?.[field] ?? DEFAULT_ANIMATION[field]}
                            onChange={(event) => setAnimationControls((current) => ({
                              ...current,
                              [scene.id]: {
                                ...(current[scene.id] ?? DEFAULT_ANIMATION),
                                [field]: Number(event.target.value),
                              },
                            }))}
                            aria-label={`${label} for ${scene.title}`}
                          />
                        </label>
                      ))}
                      <label>
                        Animation state
                        <select
                          value={animationControls[scene.id]?.state ?? DEFAULT_ANIMATION.state}
                          onChange={(event) => setAnimationControls((current) => ({
                            ...current,
                            [scene.id]: { ...(current[scene.id] ?? DEFAULT_ANIMATION), state: event.target.value as AnimationControls['state'] },
                          }))}
                          aria-label={`Animation state for ${scene.title}`}
                        >
                          <option value="idle">Idle</option>
                          <option value="walk">Walk</option>
                          <option value="run">Run</option>
                        </select>
                      </label>
                      <label>
                        Facing direction
                        <select
                          value={animationControls[scene.id]?.facing ?? DEFAULT_ANIMATION.facing}
                          onChange={(event) => setAnimationControls((current) => ({
                            ...current,
                            [scene.id]: { ...(current[scene.id] ?? DEFAULT_ANIMATION), facing: event.target.value as AnimationControls['facing'] },
                          }))}
                          aria-label={`Facing direction for ${scene.title}`}
                        >
                          <option value="right">Right</option>
                          <option value="left">Left</option>
                        </select>
                      </label>
                      <label>
                        <input
                          type="checkbox"
                          checked={animationControls[scene.id]?.loop ?? DEFAULT_ANIMATION.loop}
                          onChange={(event) => setAnimationControls((current) => ({
                            ...current,
                            [scene.id]: { ...(current[scene.id] ?? DEFAULT_ANIMATION), loop: event.target.checked },
                          }))}
                          aria-label={`Loop animation for ${scene.title}`}
                        />
                        Loop frames
                      </label>
                    </div>
                    <p className="workspace-state" role="note">
                      The sheet must be exactly {animationControls[scene.id]?.columns ?? DEFAULT_ANIMATION.columns} columns × {animationControls[scene.id]?.frameWidth ?? DEFAULT_ANIMATION.frameWidth}px by {animationControls[scene.id]?.rows ?? DEFAULT_ANIMATION.rows} rows × {animationControls[scene.id]?.frameHeight ?? DEFAULT_ANIMATION.frameHeight}px. State row is zero-based.
                    </p>
                  </>
                )}
                <div className="character-animation-editor__grid">
                  {([
                    ['startX', 'Start X'], ['startY', 'Start Y'],
                    ['stopX', 'Stop X'], ['stopY', 'Stop Y'],
                    ['startScale', 'Start scale'], ['stopScale', 'Stop scale'],
                    ['startRotation', 'Start rotation (degrees)'],
                    ['stopRotation', 'Stop rotation (degrees)'],
                    ['opacity', 'Opacity at stop'],
                  ] as const).map(([field, label]) => (
                    <label key={field}>
                      {label}
                      <input
                        type="number"
                        step="any"
                        min={field.toLowerCase().includes('scale') ? '0.01' : field === 'opacity' ? '0' : undefined}
                        max={field.toLowerCase().includes('scale') ? '3' : field === 'opacity' ? '1' : undefined}
                        value={animationControls[scene.id]?.[field] ?? DEFAULT_ANIMATION[field]}
                        onChange={(event) => setAnimationControls((current) => ({
                          ...current,
                          [scene.id]: {
                            ...(current[scene.id] ?? DEFAULT_ANIMATION),
                            [field]: Number(event.target.value),
                          },
                        }))}
                        aria-label={`${label} for ${scene.title}`}
                      />
                    </label>
                  ))}
                </div>
                <section className="facial-animation-editor" aria-label={`Facial animation for ${scene.title}`}>
                  <h4>Expressions and dialogue mouth states</h4>
                  <p>Use matching transparent PNG overlays the same size as one character frame. These timed poses are not phoneme-accurate lip-sync.</p>
                  <h5>Expression overlay images</h5>
                  <div className="character-animation-editor__grid">
                    {FACIAL_EXPRESSIONS.map((state) => (
                      <label key={state}>
                        {state[0].toUpperCase() + state.slice(1)} overlay filename
                        <input
                          type="text"
                          value={animationControls[scene.id]?.expressionOverlays[state] ?? ''}
                          onChange={(event) => setAnimationControls((current) => {
                            const controls = { ...DEFAULT_ANIMATION, ...(current[scene.id] ?? {}) }
                            return { ...current, [scene.id]: {
                              ...controls,
                              expressionOverlays: { ...controls.expressionOverlays, [state]: event.target.value },
                            } }
                          })}
                          placeholder={`${state}_face.png`}
                          aria-label={`${state[0].toUpperCase() + state.slice(1)} expression overlay filename for ${scene.title}`}
                        />
                      </label>
                    ))}
                  </div>
                  <div className="facial-animation-editor__section-heading">
                    <h5>Expression changes</h5>
                    <button
                      type="button"
                      onClick={() => setAnimationControls((current) => {
                        const controls = { ...DEFAULT_ANIMATION, ...(current[scene.id] ?? {}) }
                        const nextTime = controls.expressionKeyframes.length
                          ? controls.expressionKeyframes[controls.expressionKeyframes.length - 1].timeSeconds + 1
                          : 0
                        return { ...current, [scene.id]: {
                          ...controls,
                          expressionKeyframes: [...controls.expressionKeyframes, { timeSeconds: nextTime, expression: 'happy' }],
                        } }
                      })}
                      aria-label={`Add expression change for ${scene.title}`}
                    >+ Add expression change</button>
                  </div>
                  {animationControls[scene.id]?.expressionKeyframes.map((cue, cueIndex) => (
                    <div className="character-animation-editor__grid" key={`${scene.id}-expression-${cueIndex}`}>
                      <label>
                        Change time (seconds)
                        <input
                          type="number" min="0" step="0.1" value={cue.timeSeconds}
                          onChange={(event) => setAnimationControls((current) => {
                            const controls = { ...DEFAULT_ANIMATION, ...(current[scene.id] ?? {}) }
                            const cues = [...controls.expressionKeyframes]
                            cues[cueIndex] = { ...cue, timeSeconds: Number(event.target.value) }
                            return { ...current, [scene.id]: { ...controls, expressionKeyframes: cues } }
                          })}
                          aria-label={`Expression change ${cueIndex + 1} time for ${scene.title}`}
                        />
                      </label>
                      <label>
                        Expression
                        <select
                          value={cue.expression}
                          onChange={(event) => setAnimationControls((current) => {
                            const controls = { ...DEFAULT_ANIMATION, ...(current[scene.id] ?? {}) }
                            const cues = [...controls.expressionKeyframes]
                            cues[cueIndex] = { ...cue, expression: event.target.value as FacialExpression }
                            return { ...current, [scene.id]: { ...controls, expressionKeyframes: cues } }
                          })}
                          aria-label={`Expression change ${cueIndex + 1} state for ${scene.title}`}
                        >
                          {FACIAL_EXPRESSIONS.map((state) => <option key={state} value={state}>{state}</option>)}
                        </select>
                      </label>
                      <button type="button" onClick={() => setAnimationControls((current) => {
                        const controls = { ...DEFAULT_ANIMATION, ...(current[scene.id] ?? {}) }
                        return { ...current, [scene.id]: {
                          ...controls,
                          expressionKeyframes: controls.expressionKeyframes.filter((_, index) => index !== cueIndex),
                        } }
                      })} aria-label={`Remove expression change ${cueIndex + 1} for ${scene.title}`}>Remove</button>
                    </div>
                  ))}
                  <h5>Mouth overlay images</h5>
                  <div className="character-animation-editor__grid">
                    {MOUTH_STATES.map((state) => (
                      <label key={state}>
                        {state.replace('_', ' ')} mouth overlay filename
                        <input
                          type="text"
                          value={animationControls[scene.id]?.mouthOverlays[state] ?? ''}
                          onChange={(event) => setAnimationControls((current) => {
                            const controls = { ...DEFAULT_ANIMATION, ...(current[scene.id] ?? {}) }
                            return { ...current, [scene.id]: {
                              ...controls,
                              mouthOverlays: { ...controls.mouthOverlays, [state]: event.target.value },
                            } }
                          })}
                          placeholder={`${state}_mouth.png`}
                          aria-label={`${state.replace('_', ' ')} mouth overlay filename for ${scene.title}`}
                        />
                      </label>
                    ))}
                  </div>
                  <div className="character-animation-editor__grid">
                    <label>
                      Mouth state sequence (comma-separated)
                      <input
                        type="text"
                        value={animationControls[scene.id]?.mouthSequence ?? DEFAULT_ANIMATION.mouthSequence}
                        onChange={(event) => setAnimationControls((current) => {
                          const controls = { ...DEFAULT_ANIMATION, ...(current[scene.id] ?? {}) }
                          return { ...current, [scene.id]: { ...controls, mouthSequence: event.target.value } }
                        })}
                        aria-label={`Mouth sequence for ${scene.title}`}
                      />
                    </label>
                    <label>
                      Seconds per mouth state
                      <input
                        type="number" min="0.01" max="2" step="0.01"
                        value={animationControls[scene.id]?.mouthStateDuration ?? DEFAULT_ANIMATION.mouthStateDuration}
                        onChange={(event) => setAnimationControls((current) => {
                          const controls = { ...DEFAULT_ANIMATION, ...(current[scene.id] ?? {}) }
                          return { ...current, [scene.id]: { ...controls, mouthStateDuration: Number(event.target.value) } }
                        })}
                        aria-label={`Mouth state interval for ${scene.title}`}
                      />
                    </label>
                  </div>
                  <p className="workspace-state">Mouth movement runs only within the dialogue timings below; no mouth movement is added outside them.</p>
                  {screenplayLoading && <p className="workspace-state" role="status">Loading this scene’s dialogue…</p>}
                  {!screenplayLoading && (screenplayEntries[scene.id] ?? [])
                    .filter((entry) => entry.entry_type === 'dialogue' || entry.entry_type === 'narration').length === 0 && (
                      <p className="workspace-state">Add dialogue or narration in this scene’s Screenplay tab to set timings.</p>
                  )}
                  {(screenplayEntries[scene.id] ?? [])
                    .filter((entry) => entry.entry_type === 'dialogue' || entry.entry_type === 'narration')
                    .map((entry) => {
                      const timing = animationControls[scene.id]?.dialogueTimings[entry.id]
                        ?? { startTime: '', duration: '' }
                      return (
                        <div className="facial-animation-editor__dialogue" key={entry.id}>
                          <p><strong>{entry.entry_type === 'dialogue' ? 'Dialogue' : 'Narration'} · {entry.language_code}</strong></p>
                          <p className="facial-animation-editor__text">{entry.content}</p>
                          <div className="character-animation-editor__grid">
                            <label>
                              Start time (seconds)
                              <input
                                type="number" min="0" step="0.1" value={timing.startTime}
                                onChange={(event) => setAnimationControls((current) => {
                                  const controls = { ...DEFAULT_ANIMATION, ...(current[scene.id] ?? {}) }
                                  return { ...current, [scene.id]: { ...controls, dialogueTimings: {
                                    ...controls.dialogueTimings,
                                    [entry.id]: { ...timing, startTime: event.target.value },
                                  } } }
                                })}
                                aria-label={`Dialogue start time for ${scene.title} entry ${entry.id}`}
                              />
                            </label>
                            <label>
                              Duration (seconds)
                              <input
                                type="number" min="0.01" step="0.1" value={timing.duration}
                                onChange={(event) => setAnimationControls((current) => {
                                  const controls = { ...DEFAULT_ANIMATION, ...(current[scene.id] ?? {}) }
                                  return { ...current, [scene.id]: { ...controls, dialogueTimings: {
                                    ...controls.dialogueTimings,
                                    [entry.id]: { ...timing, duration: event.target.value },
                                  } } }
                                })}
                                aria-label={`Dialogue duration for ${scene.title} entry ${entry.id}`}
                              />
                            </label>
                          </div>
                        </div>
                      )
                    })}
                </section>
              </details>
            </div>
          ))}
        </div>
      )}

      {isRendering && <p className="workspace-state" role="status">Rendering your episode locally. This can take a few minutes…</p>}
      {error && <p className="workspace-error" role="alert">{error}</p>}
      {renderedFilename && (
        <div className="episode-render-result" role="status">
          <p>Episode rendered: <strong>{renderedFilename}</strong></p>
          <video controls preload="metadata" src={api.renderedVideoUrl(renderedFilename)}>
            Your browser does not support in-app video playback.
          </video>
        </div>
      )}
      {scenes.length === 0 && <p className="workspace-state">Add scenes before rendering this episode.</p>}
    </section>
  )
}

export default RenderEpisodePanel
