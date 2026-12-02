import { useState, type FormEvent } from 'react'
import type {
  CharacterResponse,
  ScreenplayEntryResponse,
  ScreenplayEntryType,
  ScreenplayEntryUpdate,
  ScreenplayLanguageCode,
} from '../../services/api'

interface ScreenplayEntryDialogProps {
  entry?: ScreenplayEntryResponse
  characters: CharacterResponse[]
  isSaving: boolean
  error: string
  onClose: () => void
  onSave: (entry: ScreenplayEntryUpdate) => Promise<void>
}

const entryTypes: { value: ScreenplayEntryType; label: string }[] = [
  { value: 'scene_description', label: 'Scene description' },
  { value: 'action', label: 'Action' },
  { value: 'dialogue', label: 'Dialogue' },
  { value: 'narration', label: 'Narration' },
  { value: 'transition', label: 'Transition' },
]

const languages: { value: ScreenplayLanguageCode; label: string }[] = [
  { value: 'te', label: 'Telugu · te' },
  { value: 'en', label: 'English · en' },
  { value: 'hi', label: 'Hindi · hi' },
  { value: 'te-en', label: 'Telugu + English · te-en' },
  { value: 'hi-en', label: 'Hindi + English · hi-en' },
  { value: 'te-hi', label: 'Telugu + Hindi · te-hi' },
  { value: 'te-hi-en', label: 'Telugu + Hindi + English · te-hi-en' },
]

function ScreenplayEntryDialog({
  entry,
  characters,
  isSaving,
  error,
  onClose,
  onSave,
}: ScreenplayEntryDialogProps) {
  const [entryType, setEntryType] = useState<ScreenplayEntryType>(entry?.entry_type ?? 'dialogue')
  const [languageCode, setLanguageCode] = useState<ScreenplayLanguageCode>(entry?.language_code ?? 'te')
  const [characterId, setCharacterId] = useState(entry?.character_id?.toString() ?? '')
  const [content, setContent] = useState(entry?.content ?? '')

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    await onSave({
      entry_type: entryType,
      language_code: languageCode,
      character_id: entryType === 'dialogue' && characterId ? Number(characterId) : null,
      content,
    })
  }

  return (
    <div className="dialog-backdrop">
      <section className="studio-dialog screenplay-dialog" role="dialog" aria-modal="true" aria-labelledby="screenplay-entry-title">
        <div className="dialog-heading">
          <div>
            <p className="dialog-kicker">MULTILINGUAL SCREENPLAY</p>
            <h2 id="screenplay-entry-title">{entry ? 'Edit entry' : 'Add entry'}</h2>
          </div>
          <button className="icon-button" type="button" onClick={onClose} aria-label="Close screenplay entry dialog">×</button>
        </div>
        <form className="dialog-form" onSubmit={submit}>
          <label>Entry type
            <select value={entryType} onChange={(event) => setEntryType(event.target.value as ScreenplayEntryType)}>
              {entryTypes.map((type) => <option value={type.value} key={type.value}>{type.label}</option>)}
            </select>
          </label>
          <label>Language label
            <select value={languageCode} onChange={(event) => setLanguageCode(event.target.value as ScreenplayLanguageCode)}>
              {languages.map((language) => <option value={language.value} key={language.value}>{language.label}</option>)}
            </select>
          </label>
          {entryType === 'dialogue' && (
            <label>Character (optional)
              <select value={characterId} onChange={(event) => setCharacterId(event.target.value)}>
                <option value="">No character assigned</option>
                {characters.map((character) => (
                  <option value={character.id} key={character.id}>
                    {character.name}{character.role ? ` · ${character.role}` : ''}
                  </option>
                ))}
              </select>
            </label>
          )}
          <label>Text
            <textarea
              autoFocus
              className="screenplay-text-input"
              value={content}
              onChange={(event) => setContent(event.target.value)}
              rows={11}
              autoCorrect="off"
              autoCapitalize="off"
              spellCheck={false}
              placeholder="Enter Telugu, Hindi, English or a mix. Line breaks and punctuation are kept as typed."
            />
          </label>
          <p className="screenplay-input-note">Text is saved exactly as entered. The language label does not limit which scripts you can use.</p>
          {error && <p className="dialog-error" role="alert">{error}</p>}
          <div className="dialog-actions">
            <button className="quiet-button" type="button" onClick={onClose} disabled={isSaving}>Cancel</button>
            <button className="gold-button" type="submit" disabled={isSaving}>
              {isSaving ? 'Saving...' : entry ? 'Save entry' : 'Add entry'}
            </button>
          </div>
        </form>
      </section>
    </div>
  )
}

export default ScreenplayEntryDialog
