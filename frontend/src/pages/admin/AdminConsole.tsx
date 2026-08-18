import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Shield, Lock, LogOut, Loader2, CheckCircle2, XCircle, Clock,
  Inbox, Server, Plus, Trash2, RefreshCw, ArrowLeft, AlertTriangle, X,
} from 'lucide-react'
import { api, setAdminKey, getAdminKey, clearAdminKey } from '../../api'

const FONT_STYLE = `@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&display=swap');`

const VENDOR_OPTIONS = [
  { value: 'epic', label: 'Epic' },
  { value: 'cerner', label: 'Cerner / Oracle Health' },
  { value: 'meditech', label: 'MEDITECH' },
  { value: 'openmrs', label: 'OpenMRS' },
  { value: 'other', label: 'Other / Generic FHIR R4' },
]

const EMPTY_FORM = {
  name: '', type: 'Hospital / Clinic', ehr_vendor: 'other', fhir_base_url: '',
  client_id: '', client_secret: '', smart_discovery_mode: 'smart_config', fhir_profile: 'r4',
}

const input =
  'w-full bg-white/[0.05] border border-white/10 rounded-xl px-3.5 py-2.5 text-[13px] text-white placeholder-white/25 outline-none focus:border-emerald-400/50 transition-all'
const label = 'block text-[11px] font-semibold uppercase tracking-wider text-white/40 mb-1.5'

function StatusPill({ status }: { status: string }) {
  const map: Record<string, string> = {
    pending: 'bg-amber-500/10 text-amber-300 border-amber-500/20',
    approved: 'bg-emerald-500/10 text-emerald-300 border-emerald-500/20',
    rejected: 'bg-red-500/10 text-red-300 border-red-500/20',
  }
  const Icon = status === 'approved' ? CheckCircle2 : status === 'rejected' ? XCircle : Clock
  return (
    <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-[11px] font-semibold border ${map[status] || map.pending}`}>
      <Icon className="w-3 h-3" /> {status}
    </span>
  )
}

// ── Login gate ────────────────────────────────────────────────────────────────
function LoginGate({ onAuthed }: { onAuthed: () => void }) {
  const [key, setKey] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!key.trim()) return
    setLoading(true); setError('')
    try {
      await api.adminCheckAuth(key.trim())
      setAdminKey(key.trim())
      onAuthed()
    } catch (err: any) {
      setError(err?.message === 'Admin access is not configured'
        ? 'Admin access is not configured on the server (set PLATFORM_ADMIN_PASSCODE).'
        : 'Invalid admin passcode.')
    }
    setLoading(false)
  }

  return (
    <main className="flex-1 flex items-center justify-center px-6 py-16">
      <form onSubmit={submit} className="w-full max-w-[400px] rounded-3xl p-8" style={{ backgroundColor: '#1a1a1a', border: '1px solid rgba(255,255,255,0.08)' }}>
        <div className="w-14 h-14 mx-auto rounded-2xl flex items-center justify-center mb-4" style={{ backgroundColor: '#c4ff4d' }}>
          <Shield className="w-6 h-6" style={{ color: '#111111' }} />
        </div>
        <h2 className="text-[22px] font-bold text-white text-center mb-1">Admin Console</h2>
        <p className="text-[13px] text-white/40 text-center mb-6">Hospital onboarding &amp; EHR connections</p>
        <label className={label}>Admin passcode</label>
        <input type="password" value={key} onChange={(e) => setKey(e.target.value)} placeholder="••••••••" className={input} autoFocus />
        {error && <p className="mt-3 text-[12px] text-red-400 bg-red-500/10 border border-red-500/20 rounded-lg px-3 py-2">{error}</p>}
        <button type="submit" disabled={loading}
          className="w-full flex items-center justify-center gap-2 py-3.5 mt-5 rounded-xl text-[14px] font-bold transition-all disabled:opacity-50"
          style={{ backgroundColor: '#c4ff4d', color: '#111111' }}>
          {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <>Unlock <Lock className="w-4 h-4" /></>}
        </button>
        <div className="flex items-center gap-2 mt-5 text-[11px] text-white/25">
          <Lock className="w-3 h-3" /> <span>Access is passcode-gated and server-side audited.</span>
        </div>
      </form>
    </main>
  )
}

// ── Onboarding queue ──────────────────────────────────────────────────────────
function QueueTab({ notify }: { notify: (kind: 'ok' | 'err', text: string) => void }) {
  const [rows, setRows] = useState<any[]>([])
  const [filter, setFilter] = useState('pending')
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState<number | null>(null)
  const [panel, setPanel] = useState<{ id: number; mode: 'approve' | 'reject' } | null>(null)
  const [reason, setReason] = useState('')
  const [approveType, setApproveType] = useState('Hospital / Clinic')
  const [approveSecret, setApproveSecret] = useState('')
  const [approveCareos, setApproveCareos] = useState(false)

  const load = async () => {
    setLoading(true)
    try {
      setRows(await api.listConnectionRequests(filter === 'all' ? undefined : filter))
    } catch (e: any) { notify('err', e.message || 'Failed to load requests') }
    setLoading(false)
  }
  useEffect(() => { load() }, [filter])

  const openApprove = (r: any) => {
    setPanel({ id: r.id, mode: 'approve' }); setReason('')
    setApproveType('Hospital / Clinic'); setApproveSecret(''); setApproveCareos(false)
  }
  const openReject = (r: any) => { setPanel({ id: r.id, mode: 'reject' }); setReason('') }

  const doApprove = async (r: any) => {
    setBusy(r.id)
    try {
      const body: Record<string, any> = { review_note: reason || undefined, type: approveType, careos_enabled: approveCareos }
      if (!r.has_client_secret && approveSecret) body.client_secret = approveSecret
      const res = await api.approveConnectionRequest(r.id, body)
      notify('ok', `Approved — created connection "${res.organization?.name}" (#${res.organization?.id}).`)
      setPanel(null); load()
    } catch (e: any) { notify('err', e.message || 'Approve failed') }
    setBusy(null)
  }
  const doReject = async (r: any) => {
    setBusy(r.id)
    try {
      await api.rejectConnectionRequest(r.id, { review_note: reason || undefined })
      notify('ok', `Rejected request from "${r.org_name}".`)
      setPanel(null); load()
    } catch (e: any) { notify('err', e.message || 'Reject failed') }
    setBusy(null)
  }

  const counts = rows.length
  return (
    <div>
      <div className="flex items-center justify-between mb-5">
        <div className="flex items-center gap-2">
          {['pending', 'approved', 'rejected', 'all'].map((s) => (
            <button key={s} onClick={() => setFilter(s)}
              className={`px-3 py-1.5 rounded-lg text-[12px] font-semibold capitalize transition-all border ${
                filter === s ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/25' : 'bg-white/[0.03] text-white/50 border-white/[0.08] hover:text-white/80'
              }`}>{s}</button>
          ))}
        </div>
        <button onClick={load} className="flex items-center gap-2 px-3.5 py-2 bg-white/[0.06] border border-white/[0.08] rounded-lg text-[12px] font-semibold text-white/70 hover:text-white transition-all">
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} /> Refresh
        </button>
      </div>

      {loading ? (
        <div className="flex justify-center py-16"><Loader2 className="w-6 h-6 text-white/30 animate-spin" /></div>
      ) : counts === 0 ? (
        <div className="text-center py-16 text-white/30">
          <Inbox className="w-10 h-10 mx-auto mb-3 opacity-40" />
          <p className="text-[14px]">No {filter === 'all' ? '' : filter} requests.</p>
        </div>
      ) : (
        <div className="space-y-4">
          {rows.map((r) => (
            <div key={r.id} className="rounded-2xl bg-white/[0.02] border border-white/[0.08] p-5">
              <div className="flex items-start justify-between gap-4 flex-wrap">
                <div className="min-w-0">
                  <div className="flex items-center gap-2.5 mb-1">
                    <h3 className="text-[15px] font-semibold text-white truncate">{r.org_name}</h3>
                    <span className="text-[10px] font-bold uppercase tracking-wider text-white/40">{r.ehr_vendor || 'other'}</span>
                    <StatusPill status={r.status} />
                  </div>
                  <p className="text-[12px] text-white/40 font-mono break-all">{r.fhir_base_url}</p>
                  <div className="flex flex-wrap gap-x-4 gap-y-1 mt-2 text-[12px] text-white/40">
                    {r.contact_name && <span>Contact: <span className="text-white/60">{r.contact_name}</span></span>}
                    {r.contact_email && <span className="text-white/60">{r.contact_email}</span>}
                    <span>SMART: <span className="text-white/60">{r.smart_discovery_mode}</span></span>
                    <span>Secret on file: <span className="text-white/60">{r.has_client_secret ? 'yes' : 'no'}</span></span>
                    {r.created_at && <span>{new Date(r.created_at).toLocaleString()}</span>}
                  </div>
                  {r.notes && <p className="mt-2 text-[12px] text-white/50 italic bg-white/[0.03] rounded-lg px-3 py-2">“{r.notes}”</p>}
                  {r.review_note && <p className="mt-2 text-[12px] text-white/40">Review note: {r.review_note}</p>}
                  {r.created_org_id && <p className="mt-1 text-[12px] text-emerald-400/80">Created connection #{r.created_org_id}</p>}
                </div>
                {r.status === 'pending' && (
                  <div className="flex items-center gap-2 shrink-0">
                    <button onClick={() => openApprove(r)} className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-emerald-500 text-navy-950 rounded-lg text-[12px] font-bold hover:bg-emerald-400 transition-all">
                      <CheckCircle2 className="w-3.5 h-3.5" /> Approve
                    </button>
                    <button onClick={() => openReject(r)} className="inline-flex items-center gap-1.5 px-3 py-2 bg-red-500/10 border border-red-500/20 rounded-lg text-[12px] font-semibold text-red-300 hover:bg-red-500/20 transition-all">
                      <XCircle className="w-3.5 h-3.5" /> Reject
                    </button>
                  </div>
                )}
              </div>

              {panel && panel.id === r.id && (
                <div className="mt-4 pt-4 border-t border-white/[0.08]">
                  {panel.mode === 'approve' ? (
                    <div className="space-y-3">
                      <p className="text-[12px] text-white/60">Approving creates a live EHR connection from the submitted details. You can adjust these:</p>
                      <div className="grid grid-cols-2 gap-3">
                        <div><label className={label}>Connection type</label>
                          <input value={approveType} onChange={(e) => setApproveType(e.target.value)} className={input} /></div>
                        {!r.has_client_secret && (
                          <div><label className={label}>Client secret / password (optional)</label>
                            <input type="password" value={approveSecret} onChange={(e) => setApproveSecret(e.target.value)} placeholder="none on file" className={input} /></div>
                        )}
                      </div>
                      <label className="flex items-center gap-2 text-[12px] text-white/60">
                        <input type="checkbox" checked={approveCareos} onChange={(e) => setApproveCareos(e.target.checked)} /> Enable CareOS integration immediately
                      </label>
                      <div className="flex items-center gap-2">
                        <button disabled={busy === r.id} onClick={() => doApprove(r)} className="inline-flex items-center gap-1.5 px-4 py-2 bg-emerald-500 text-navy-950 rounded-lg text-[12px] font-bold hover:bg-emerald-400 transition-all disabled:opacity-50">
                          {busy === r.id ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <CheckCircle2 className="w-3.5 h-3.5" />} Confirm approve
                        </button>
                        <button onClick={() => setPanel(null)} className="px-3 py-2 text-[12px] text-white/50 hover:text-white">Cancel</button>
                      </div>
                    </div>
                  ) : (
                    <div className="space-y-3">
                      <div><label className={label}>Rejection reason (optional)</label>
                        <textarea value={reason} onChange={(e) => setReason(e.target.value)} rows={2} className={input} placeholder="Shared internally only" /></div>
                      <div className="flex items-center gap-2">
                        <button disabled={busy === r.id} onClick={() => doReject(r)} className="inline-flex items-center gap-1.5 px-4 py-2 bg-red-500/90 text-white rounded-lg text-[12px] font-bold hover:bg-red-500 transition-all disabled:opacity-50">
                          {busy === r.id ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <XCircle className="w-3.5 h-3.5" />} Confirm reject
                        </button>
                        <button onClick={() => setPanel(null)} className="px-3 py-2 text-[12px] text-white/50 hover:text-white">Cancel</button>
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

// ── Connections management ────────────────────────────────────────────────────
function ConnectionsTab({ notify }: { notify: (kind: 'ok' | 'err', text: string) => void }) {
  const [orgs, setOrgs] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState({ ...EMPTY_FORM })
  const [saving, setSaving] = useState(false)

  const load = async () => {
    setLoading(true)
    try { setOrgs(await api.getOrganizations()) } catch (e: any) { notify('err', e.message) }
    setLoading(false)
  }
  useEffect(() => { load() }, [])

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!form.name.trim() || !form.fhir_base_url.trim()) { notify('err', 'Name and FHIR base URL are required.'); return }
    setSaving(true)
    try {
      await api.createOrganization(form)
      notify('ok', `Connection "${form.name}" created.`)
      setForm({ ...EMPTY_FORM }); setShowForm(false); load()
    } catch (e: any) { notify('err', e.message || 'Create failed') }
    setSaving(false)
  }
  const remove = async (o: any) => {
    if (!window.confirm(`Delete connection "${o.name}"? This cannot be undone.`)) return
    try { await api.deleteOrganization(o.id); notify('ok', 'Connection deleted.'); load() }
    catch (e: any) { notify('err', e.message || 'Delete failed') }
  }
  const toggleCareos = async (o: any) => {
    try { await api.updateOrganization(o.id, { careos_enabled: !o.careos_enabled }); load() }
    catch (e: any) { notify('err', e.message || 'Update failed') }
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-5">
        <p className="text-[13px] text-white/40">{orgs.length} approved connection{orgs.length === 1 ? '' : 's'}</p>
        <button onClick={() => setShowForm((v) => !v)} className="flex items-center gap-2 px-4 py-2 bg-emerald-500/15 border border-emerald-500/25 rounded-xl text-[13px] font-semibold text-emerald-300 hover:bg-emerald-500/25 transition-all">
          {showForm ? <X className="w-4 h-4" /> : <Plus className="w-4 h-4" />} {showForm ? 'Cancel' : 'Add connection'}
        </button>
      </div>

      {showForm && (
        <form onSubmit={submit} className="mb-6 rounded-2xl bg-white/[0.03] border border-white/[0.08] p-6 grid grid-cols-2 gap-4">
          <div><label className={label}>Connection name *</label>
            <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className={input} placeholder="Springfield Health" /></div>
          <div><label className={label}>EHR vendor</label>
            <select value={form.ehr_vendor} onChange={(e) => setForm({ ...form, ehr_vendor: e.target.value })} className={input}>
              {VENDOR_OPTIONS.map((v) => <option key={v.value} value={v.value} className="bg-neutral-900">{v.label}</option>)}
            </select></div>
          <div className="col-span-2"><label className={label}>FHIR base URL *</label>
            <input value={form.fhir_base_url} onChange={(e) => setForm({ ...form, fhir_base_url: e.target.value })} className={`${input} font-mono`} placeholder="https://fhir.example.org/r4" /></div>
          <div><label className={label}>Client ID / username</label>
            <input value={form.client_id} onChange={(e) => setForm({ ...form, client_id: e.target.value })} className={`${input} font-mono`} /></div>
          <div><label className={label}>Client secret / password</label>
            <input type="password" value={form.client_secret} onChange={(e) => setForm({ ...form, client_secret: e.target.value })} className={`${input} font-mono`} placeholder="blank for public + PKCE" /></div>
          <div><label className={label}>SMART discovery</label>
            <select value={form.smart_discovery_mode} onChange={(e) => setForm({ ...form, smart_discovery_mode: e.target.value })} className={input}>
              <option value="smart_config" className="bg-neutral-900">.well-known/smart-configuration</option>
              <option value="capability_statement" className="bg-neutral-900">CapabilityStatement (/metadata)</option>
            </select></div>
          <div><label className={label}>FHIR profile</label>
            <select value={form.fhir_profile} onChange={(e) => setForm({ ...form, fhir_profile: e.target.value })} className={input}>
              <option value="r4" className="bg-neutral-900">R4 (US Core)</option>
              <option value="us_core_stu7" className="bg-neutral-900">US Core STU7</option>
              <option value="dstu2" className="bg-neutral-900">DSTU2 (Argonaut)</option>
            </select></div>
          <div className="col-span-2">
            <button type="submit" disabled={saving} className="flex items-center gap-2 px-5 py-2.5 bg-emerald-500 text-navy-950 rounded-xl text-[13px] font-bold hover:bg-emerald-400 transition-all disabled:opacity-50">
              {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Plus className="w-4 h-4" />} Create connection
            </button>
          </div>
        </form>
      )}

      {loading ? (
        <div className="flex justify-center py-16"><Loader2 className="w-6 h-6 text-white/30 animate-spin" /></div>
      ) : (
        <div className="space-y-3">
          {orgs.map((o) => (
            <div key={o.id} className="flex items-center justify-between gap-4 rounded-2xl bg-white/[0.02] border border-white/[0.08] px-5 py-4">
              <div className="min-w-0">
                <div className="flex items-center gap-2.5 mb-0.5">
                  <h3 className="text-[14px] font-semibold text-white truncate">{o.name}</h3>
                  <span className="text-[10px] font-bold uppercase tracking-wider text-white/40">{o.ehr_vendor || 'other'}</span>
                  {o.careos_enabled && <span className="text-[10px] font-semibold px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-300 border border-emerald-500/20">CareOS</span>}
                </div>
                <p className="text-[12px] text-white/40 font-mono truncate">{o.fhir_base_url}</p>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                <button onClick={() => toggleCareos(o)} className="px-3 py-1.5 rounded-lg text-[12px] font-semibold bg-white/[0.05] border border-white/[0.08] text-white/60 hover:text-white transition-all">
                  {o.careos_enabled ? 'Disable CareOS' : 'Enable CareOS'}
                </button>
                <button onClick={() => remove(o)} title="Delete connection" className="p-2 rounded-lg bg-white/[0.04] border border-white/[0.08] text-white/40 hover:text-red-400 hover:border-red-500/30 transition-all">
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

// ── Page shell ────────────────────────────────────────────────────────────────
export default function AdminConsole() {
  const [authed, setAuthed] = useState(false)
  const [checking, setChecking] = useState(true)
  const [tab, setTab] = useState<'queue' | 'connections'>('queue')
  const [banner, setBanner] = useState<{ kind: 'ok' | 'err'; text: string } | null>(null)

  useEffect(() => {
    const k = getAdminKey()
    if (!k) { setChecking(false); return }
    api.adminCheckAuth(k).then(() => setAuthed(true)).catch(() => clearAdminKey()).finally(() => setChecking(false))
  }, [])

  const notify = (kind: 'ok' | 'err', text: string) => {
    setBanner({ kind, text })
    setTimeout(() => setBanner(null), 5000)
  }

  return (
    <div className="min-h-screen flex flex-col" style={{ backgroundColor: '#0b0f17', fontFamily: "'Space Grotesk', system-ui, sans-serif" }}>
      <style>{FONT_STYLE}</style>
      <header style={{ backgroundColor: 'rgba(11,15,23,0.9)', backdropFilter: 'blur(16px)', borderBottom: '1px solid rgba(255,255,255,0.07)' }}>
        <div className="max-w-5xl mx-auto flex items-center justify-between px-6 py-4">
          <Link to="/" className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl flex items-center justify-center" style={{ backgroundColor: '#c4ff4d' }}>
              <Shield className="w-4 h-4" style={{ color: '#111111' }} />
            </div>
            <div>
              <h1 className="text-[16px] font-semibold tracking-tight text-white">CareOS Admin</h1>
              <p className="text-[10px] font-semibold uppercase tracking-widest text-white/35">Onboarding &amp; Connections</p>
            </div>
          </Link>
          {authed ? (
            <button onClick={() => { clearAdminKey(); setAuthed(false) }} className="flex items-center gap-1.5 px-3 py-2 rounded-xl text-[13px] font-semibold text-white/50 border border-white/[0.08] hover:text-white transition-all">
              <LogOut className="w-4 h-4" /> Lock
            </button>
          ) : (
            <Link to="/" className="flex items-center gap-1.5 text-[13px] font-medium text-white/40 hover:text-white/80 transition-colors">
              <ArrowLeft className="w-4 h-4" /> Back
            </Link>
          )}
        </div>
      </header>

      {checking ? (
        <div className="flex-1 flex items-center justify-center"><Loader2 className="w-6 h-6 text-white/30 animate-spin" /></div>
      ) : !authed ? (
        <LoginGate onAuthed={() => setAuthed(true)} />
      ) : (
        <main className="flex-1 max-w-5xl w-full mx-auto px-6 py-8">
          <div className="mb-6">
            <h2 className="text-[26px] font-semibold tracking-tight text-white mb-1">Hospital onboarding</h2>
            <p className="text-[14px] text-white/40">Review connection requests and manage live EHR connections — no backend edits required.</p>
          </div>

          {banner && (
            <div className={`mb-5 flex items-center justify-between gap-3 px-4 py-3 rounded-xl border text-[13px] ${
              banner.kind === 'ok' ? 'bg-emerald-500/10 border-emerald-500/20 text-emerald-300' : 'bg-red-500/10 border-red-500/20 text-red-300'
            }`}>
              <span className="flex items-center gap-2">
                {banner.kind === 'ok' ? <CheckCircle2 className="w-4 h-4" /> : <AlertTriangle className="w-4 h-4" />} {banner.text}
              </span>
              <button onClick={() => setBanner(null)} className="opacity-60 hover:opacity-100"><X className="w-4 h-4" /></button>
            </div>
          )}

          <div className="flex items-center gap-2 mb-6">
            <button onClick={() => setTab('queue')} className={`flex items-center gap-2 px-4 py-2 rounded-xl text-[13px] font-semibold transition-all border ${
              tab === 'queue' ? 'bg-white/[0.06] text-white border-white/[0.12]' : 'text-white/45 border-transparent hover:text-white/70'
            }`}><Inbox className="w-4 h-4" /> Onboarding queue</button>
            <button onClick={() => setTab('connections')} className={`flex items-center gap-2 px-4 py-2 rounded-xl text-[13px] font-semibold transition-all border ${
              tab === 'connections' ? 'bg-white/[0.06] text-white border-white/[0.12]' : 'text-white/45 border-transparent hover:text-white/70'
            }`}><Server className="w-4 h-4" /> Connections</button>
          </div>

          {tab === 'queue' ? <QueueTab notify={notify} /> : <ConnectionsTab notify={notify} />}
        </main>
      )}
    </div>
  )
}
