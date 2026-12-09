import type { ReactNode } from 'react'

// The corpus is Markdown with a few features only: paragraphs, numbered/bulleted lines,
// **bold** and pipe tables (the SOP-002 rule tables). This renders exactly those, without
// injecting HTML. Table rows whose first cell is a rule ID named in the draft are highlighted,
// so the reviewer sees the one rule line that matters instead of the whole table.

function inline(text: string): ReactNode[] {
  return text.split(/(\*\*[^*]+\*\*)/g).map((part, i) =>
    part.startsWith('**') && part.endsWith('**')
      ? <strong key={i} className="font-semibold text-slate-800">{part.slice(2, -2)}</strong>
      : part)
}

const cells = (line: string) => line.trim().replace(/^\||\|$/g, '').split('|').map((c) => c.trim())

export default function PassageText({ text, highlight }: { text: string; highlight: Set<string> }) {
  const lines = text.split('\n')
  const blocks: ReactNode[] = []
  let i = 0
  while (i < lines.length) {
    const line = lines[i]
    if (line.trim().startsWith('|')) {
      const rows: string[][] = []
      while (i < lines.length && lines[i].trim().startsWith('|')) {
        if (!/^\s*\|[\s\-:|]+\|\s*$/.test(lines[i])) rows.push(cells(lines[i]))  // skip |---|
        i++
      }
      const [head, ...body] = rows
      blocks.push(
        <table key={blocks.length} className="w-full my-2 text-[11px] border-collapse">
          <thead><tr>{head.map((h, j) => <th key={j} className="text-left font-semibold border-b border-slate-300 py-1 pr-2">{inline(h)}</th>)}</tr></thead>
          <tbody>
            {body.map((r, k) => {
              const hit = highlight.has(r[0])
              return (
                <tr key={k} className={hit ? 'bg-yellow-100 outline outline-1 outline-yellow-400' : ''}>
                  {r.map((c, j) => <td key={j} className={`align-top border-b border-slate-100 py-1 pr-2 ${j === 0 ? 'font-mono whitespace-nowrap' : ''} ${hit ? 'text-slate-900' : ''}`}>{inline(c)}</td>)}
                </tr>
              )
            })}
          </tbody>
        </table>,
      )
      continue
    }
    if (line.trim()) blocks.push(<p key={blocks.length} className="my-1">{inline(line)}</p>)
    i++
  }
  return <div className="text-xs text-slate-600 leading-relaxed">{blocks}</div>
}
