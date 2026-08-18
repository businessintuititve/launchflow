import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Building2, ArrowLeft, ArrowRight, Loader2, CheckCircle2, ShieldCheck } from 'lucide-react'
import { api } from '../../api'

const FONT_STYLE = `@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&display=swap');`

const VENDOR_OPTIONS = [
  { value: '', label: 'Select vendor…' },
  { value: 'epic', label: 'Epic' },
  { value: 'cerner', label: 'Cerner / Oracle Health' },
  { value: 'meditech', label: 'MEDITECH' },
  { value: 'openmrs', label: 'OpenMRS / Bahmni' },
  { value: 'other', label: 'Other / Generic FHIR R4' },
]

const EMPTY = {
  org_name: '', contact_name: '', contact_email: '', ehr_vendor: '', ehr_system_name: '',
  fhir_base_url: '', client_id: '', client_secret: '', smart_discovery_mode: 'smart_config', notes: '',
}

const input =
  'w-full bg-white/[0.05] border border-white/10 rounded-xl px-3.5 py-2.5 text-[13px] text-white placeholder-white/25 outline-none focus:border-[#c4ff4d]/50 transition-all'
const label = 'block text-[11px] font-semibold uppercase tracking-wider text-white/40 mb-1.5'

export default function ConnectHospital() {
  const [form, setForm] = useState({ ...EMPTY })
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [done, setDone] = useState<{ id: number; org_name: string } | null>(null)

  const set = (k: string, v: string) => setForm({ ...form, [k]: v })

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    if (!form.org_name.trim()) { setError('Please enter your hospital / organization name.'); return }
    if (!/^https?:\/\//i.test(form.fhir_base_url.trim())) { setError('Please enter a valid FHIR base URL (starting with http:// or https://).'); return }
    setSaving(true)
    try {
      const res = await api.submitConnectionRequest(form)
      setDone({ id: res.id, org_name: res.org_name })
    } catch (err: any) {
      setError(err.message || 'Could not submit your request. Please try again.')
    }
    setSaving(false)
  }

  return (
    <div className="min-h-screen flex flex-col" style={{ backgroundColor: '#0b0f17', fontFamily: "'Space Grotesk', system-ui, sans-serif" }}>
      <style>{FONT_STYLE}</style>
      <header style={{ backgroundColor: 'rgba(11,15,23,0.9)', backdropFilter: 'blur(16px)', borderBottom: '1px solid rgba(255,255,255,0.07)' }}>
        <div className="max-w-3xl mx-auto flex items-center justify-between px-6 py-4">
          <Link to="/" className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl flex items-center justify-center" style={{ backgroundColor: '#c4ff4d' }}>
              <Building2 className="w-4 h-4" style={{ color: '#111111' }} />
            </div>
            <div>
              <h1 className="text-[16px] font-semibold tracking-tight text-white">CareOS</h1>
              <p className="text-[10px] font-semibold uppercase tracking-widest text-white/35">Connect your hospital</p>
            </div>
          </Link>
          <Link to="/" className="flex items-center gap-1.5 text-[13px] font-medium text-white/40 hover:text-white/80 transition-colors">
            <ArrowLeft className="w-4 h-4" /> Back
          </Link>
        </div>
      </header>

      <main className="flex-1 max-w-3xl w-full mx-auto px-6 py-10">
        {done ? (
          <div className="rounded-3xl p-8 text-center" style={{ backgroundColor: '#1a1a1a', border: '1px solid rgba(255,255,255,0.08)' }}>
            <div className="w-14 h-14 mx-auto rounded-2xl bg-emerald-500/15 border border-emerald-500/25 flex items-center justify-center mb-4">
              <CheckCircle2 className="w-7 h-7 text-emerald-400" />
            </div>
            <h2 className="text-[22px] font-bold text-white mb-2">Request received</h2>
            <p className="text-[14px] text-white/50 max-w-md mx-auto">
              Thanks — your connection request for <span className="text-white font-semibold">{done.org_name}</span> is in our review queue.
              Our team will verify the endpoint and enable the connection. Your reference is
              <span className="font-mono text-[#c4ff4d]"> #{done.id}</span>.
            </p>
            <div className="flex items-center justify-center gap-3 mt-6">
              <button onClick={() => { setForm({ ...EMPTY }); setDone(null) }} className="px-4 py-2.5 rounded-xl text-[13px] font-semibold bg-white/[0.06] border border-white/[0.08] text-white/70 hover:text-white transition-all">
                Submit another
              </button>
              <Link to="/" className="px-4 py-2.5 rounded-xl text-[13px] font-bold" style={{ backgroundColor: '#c4ff4d', color: '#111111' }}>
                Done
              </Link>
            </div>
          </div>
        ) : (
          <>
            <div className="mb-6">
              <h2 className="text-[28px] font-semibold tracking-tight text-white mb-2">Connect your EHR to CareOS</h2>
              <p className="text-[14px] text-white/45 leading-relaxed">
                Tell us where your FHIR endpoint lives and we'll review the request. Nothing connects automatically —
                a CareOS admin verifies every endpoint before it goes live.
              </p>
            </div>

            <form onSubmit={submit} className="rounded-3xl p-6 sm:p-8 grid grid-cols-2 gap-4" style={{ backgroundColor: '#1a1a1a', border: '1px solid rgba(255,255,255,0.08)' }}>
              <div className="col-span-2 flex items-center gap-2 text-white/70">
                <Building2 className="w-4 h-4 text-[#c4ff4d]" />
                <h3 className="text-[14px] font-semibold">Organization &amp; contact</h3>
              </div>
              <div className="col-span-2 sm:col-span-1"><label className={label}>Hospital / organization *</label>
                <input value={form.org_name} onChange={(e) => set('org_name', e.target.value)} className={input} placeholder="Seattle General Hospital" /></div>
              <div className="col-span-2 sm:col-span-1"><label className={label}>Contact name</label>
                <input value={form.contact_name} onChange={(e) => set('contact_name', e.target.value)} className={input} placeholder="Jane Doe, IT Director" /></div>
              <div className="col-span-2 sm:col-span-1"><label className={label}>Contact email</label>
                <input type="email" value={form.contact_email} onChange={(e) => set('contact_email', e.target.value)} className={input} placeholder="it@hospital.org" /></div>
              <div className="col-span-2 sm:col-span-1"><label className={label}>EHR vendor</label>
                <select value={form.ehr_vendor} onChange={(e) => set('ehr_vendor', e.target.value)} className={input}>
                  {VENDOR_OPTIONS.map((v) => <option key={v.value} value={v.value} className="bg-neutral-900">{v.label}</option>)}
                </select></div>

              <div className="col-span-2 flex items-center gap-2 text-white/70 mt-2 pt-2 border-t border-white/[0.06]">
                <ShieldCheck className="w-4 h-4 text-[#c4ff4d]" />
                <h3 className="text-[14px] font-semibold">FHIR endpoint</h3>
              </div>
              <div className="col-span-2"><label className={label}>FHIR base URL *</label>
                <input value={form.fhir_base_url} onChange={(e) => set('fhir_base_url', e.target.value)} className={`${input} font-mono`} placeholder="https://fhir.hospital.org/R4" /></div>
              <div className="col-span-2 sm:col-span-1"><label className={label}>SMART discovery</label>
                <select value={form.smart_discovery_mode} onChange={(e) => set('smart_discovery_mode', e.target.value)} className={input}>
                  <option value="smart_config" className="bg-neutral-900">.well-known/smart-configuration</option>
                  <option value="capability_statement" className="bg-neutral-900">CapabilityStatement (/metadata)</option>
                </select></div>
              <div className="col-span-2 sm:col-span-1"><label className={label}>EHR software name (optional)</label>
                <input value={form.ehr_system_name} onChange={(e) => set('ehr_system_name', e.target.value)} className={input} placeholder="Epic 2024, Bahmni…" /></div>
              <div className="col-span-2 sm:col-span-1"><label className={label}>Client ID / username (optional)</label>
                <input value={form.client_id} onChange={(e) => set('client_id', e.target.value)} className={`${input} font-mono`} /></div>
              <div className="col-span-2 sm:col-span-1"><label className={label}>Client secret / password (optional)</label>
                <input type="password" value={form.client_secret} onChange={(e) => set('client_secret', e.target.value)} className={`${input} font-mono`} placeholder="can be shared securely later" /></div>
              <div className="col-span-2"><label className={label}>Anything else?</label>
                <textarea value={form.notes} onChange={(e) => set('notes', e.target.value)} rows={3} className={input} placeholder="Go-live timeline, security contacts, sandbox vs production…" /></div>

              {error && <p className="col-span-2 text-[12px] text-red-400 bg-red-500/10 border border-red-500/20 rounded-lg px-3 py-2">{error}</p>}

              <div className="col-span-2 flex items-center gap-3 mt-1">
                <button type="submit" disabled={saving} className="flex items-center gap-2 px-6 py-3 rounded-xl text-[14px] font-bold transition-all disabled:opacity-50" style={{ backgroundColor: '#c4ff4d', color: '#111111' }}>
                  {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <>Submit request <ArrowRight className="w-4 h-4" /></>}
                </button>
                <span className="text-[11px] text-white/30">Credentials are stored securely and never shown publicly.</span>
              </div>
            </form>
          </>
        )}
      </main>
    </div>
  )
}
