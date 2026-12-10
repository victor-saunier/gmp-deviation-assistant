import { useState } from 'react'
import { useNavigate } from 'react-router'
import { api, ApiError } from '../api'
import { Button, Card, ErrorBox, Field, inputCls, PageTitle, Spinner } from '../components/ui'

// Same area codes as the data (past deviations, eval cases)
const AREAS = [
  'incoming_inspection', 'assembly', 'functional_testing', 'packaging', 'line_clearance',
  'environmental_monitoring', 'calibration', 'documentation', 'warehouse',
]

const today = () => new Date().toLocaleDateString('en-CA') // YYYY-MM-DD in local time

export default function NewDeviation() {
  const navigate = useNavigate()
  const [form, setForm] = useState({
    date: today(), area: 'assembly', product: 'HX-Pen 1.0 mL', batch: '', reporter: '',
    description: '', immediate_actions: '',
  })
  const [draftNow, setDraftNow] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const set = (k: keyof typeof form) =>
    (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) =>
      setForm({ ...form, [k]: e.target.value })

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      const dev = await api.createDeviation(form)
      if (draftNow) await api.investigate(dev.id)
      navigate(`/deviations/${dev.id}`)
    } catch (err) {
      setError(err instanceof ApiError ? err.message : String(err))
      setBusy(false)
    }
  }

  return (
    <div className="max-w-3xl">
      <PageTitle title="New deviation"
        sub="Record what happened. Only facts: the AI and the reviewer work from this report." />
      <form onSubmit={submit}>
        <Card>
          <div className="grid grid-cols-2 gap-4">
            <Field label="Date of the event">
              <input type="date" required className={inputCls} value={form.date} onChange={set('date')} />
            </Field>
            <Field label="Area / process">
              <select className={inputCls} value={form.area} onChange={set('area')}>
                {AREAS.map((a) => <option key={a} value={a}>{a.replace(/_/g, ' ')}</option>)}
              </select>
            </Field>
            <Field label="Product">
              <input className={inputCls} value={form.product} onChange={set('product')} />
            </Field>
            <Field label="Batch" hint="Fictional, e.g. HV26B-0371">
              <input className={inputCls} value={form.batch} onChange={set('batch')} />
            </Field>
            <div className="col-span-2">
              <Field label="Reporter" hint="Name or role of the person who found it">
                <input required className={inputCls} value={form.reporter} onChange={set('reporter')} />
              </Field>
            </div>
            <div className="col-span-2">
              <Field label="Description" hint="What was observed, where, when, how many units, which specification">
                <textarea required minLength={10} rows={6} className={inputCls}
                  value={form.description} onChange={set('description')} />
              </Field>
            </div>
            <div className="col-span-2">
              <Field label="Immediate actions">
                <textarea rows={3} className={inputCls} value={form.immediate_actions}
                  onChange={set('immediate_actions')} />
              </Field>
            </div>
          </div>
          <div className="mt-5 flex items-center justify-between border-t border-slate-100 pt-4">
            <label className="flex items-center gap-2 text-sm text-slate-700">
              <input type="checkbox" checked={draftNow} onChange={(e) => setDraftNow(e.target.checked)} />
              Start the AI draft right away (1 to 2 minutes with the local model)
            </label>
            <Button type="submit" disabled={busy}>
              {busy && <Spinner />} {draftNow ? 'Save and draft investigation' : 'Save deviation'}
            </Button>
          </div>
          <div className="mt-3"><ErrorBox>{error}</ErrorBox></div>
        </Card>
      </form>
    </div>
  )
}
