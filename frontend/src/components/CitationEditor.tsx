import { useId, useState } from 'react'
import type { PassageRef } from '../api'

// The reviewer's citation picker for one claim: remove a source (×) or add any citable
// section. Sections the AI retrieved in this run are suggested first. A claim keeps at
// least one citation (the schema requires it); the API refuses IDs that do not exist.
export default function CitationEditor({ value, onChange, index, retrieved }: {
  value: string[]
  onChange: (ids: string[]) => void
  index: PassageRef[]
  retrieved: string[]
}) {
  const listId = useId()
  const [text, setText] = useState('')
  const known = new Set(index.map((p) => p.id))
  const candidate = text.trim()
  const valid = known.has(candidate) && !value.includes(candidate)
  const firstRetrieved = new Set(retrieved)
  const options = [...index].sort((a, b) =>
    Number(firstRetrieved.has(b.id)) - Number(firstRetrieved.has(a.id)))

  function add() {
    if (!valid) return
    onChange([...value, candidate])
    setText('')
  }

  return (
    <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
      {value.map((c) => (
        <span key={c} className="inline-flex items-center gap-1 rounded bg-blue-50 px-1.5 py-0.5 font-mono text-[11px] text-blue-800 ring-1 ring-inset ring-blue-200">
          {c}
          <button type="button" disabled={value.length === 1}
            title={value.length === 1 ? 'A claim needs at least one citation: add the right one first' : `Remove ${c}`}
            onClick={() => onChange(value.filter((x) => x !== c))}
            className="ml-0.5 text-blue-500 hover:text-red-600 disabled:opacity-30 disabled:cursor-not-allowed">×</button>
        </span>
      ))}
      <input list={listId} value={text} placeholder="Add citation, e.g. SOP-003 §5.3"
        onChange={(e) => setText(e.target.value)}
        onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); add() } }}
        className="w-56 rounded border border-slate-300 bg-white px-2 py-0.5 font-mono text-[11px] focus:outline-none focus:ring-2 focus:ring-blue-200" />
      <datalist id={listId}>
        {options.map((p) => (
          <option key={p.id} value={p.id}>{firstRetrieved.has(p.id) ? '★ ' : ''}{p.title} — {p.heading}</option>
        ))}
      </datalist>
      <button type="button" onClick={add} disabled={!valid}
        className="rounded px-2 py-0.5 text-[11px] font-medium text-blue-700 ring-1 ring-inset ring-blue-300 hover:bg-blue-50 disabled:opacity-40 disabled:cursor-not-allowed">
        Add
      </button>
      {candidate && !known.has(candidate) && <span className="text-[11px] text-red-700">No such section</span>}
    </div>
  )
}
