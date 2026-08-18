import { useEffect, useMemo, useState } from 'react'
import {
  Loader2, Database, Wifi, RefreshCw, AlertTriangle, GitBranch,
  Palette, User, Activity, Power,
} from 'lucide-react'
import { api, getClinicianSession } from '../../api'
import RelationalChart from '../research/ehr/RelationalChart'
import BahmniChart from './BahmniChart'
import CdsCards from './CdsCards'
import { CLINICAL, MIDNIGHT, VIBRANT, type RelationalTheme } from '../research/themes'

interface SourceState {
  kind: 'internal' | 'org'
  id: number
  label: string
}

// CareOS palette first — this is the launchflow.tech relational look.
const THEMES: { theme: RelationalTheme; label: string }[] = [
  { theme: VIBRANT, label: 'CareOS' },
  { theme: MIDNIGHT, label: 'Midnight' },
  { theme: CLINICAL, label: 'Clinical' },
]

export default function RelationalRecords() {
  const [internalPatients, setInternalPatients] = useState<any[]>([])
  const [connections, setConnections] = useState<any[]>([])
  const [source, setSource] = useState<SourceState | null>(null)
  const [livePatients, setLivePatients] = useState<any[]>([])
  const [livePatientId, setLivePatientId] = useState('')
  const [loadingPatients, setLoadingPatients] = useState(false)
  const [chart, setChart] = useState<any | null>(null)
  const [loadingChart, setLoadingChart] = useState(false)
  const [error, setError] = useState('')
  const [themeIdx, setThemeIdx] = useState(0)
  const [cdsCards, setCdsCards] = useState<any[]>([])
  const [cdsLoading, setCdsLoading] = useState(false)
  // CareOS integration switch — off = Bahmni standard view, on = relational view.
  const [careosEnabled, setCareosEnabled] = useState(false)
  const [toggling, setToggling] = useState(false)
  const [toggleHint, setToggleHint] = useState('')
  const [orgsById, setOrgsById] = useState<Record<number, any>>({})
  const [openmrsOrgId, setOpenmrsOrgId] = useState<number | null>(null)

  useEffect(() => {
    Promise.all([
      api.relationalSources(),
      api.getOrganizations().catch(() => [] as any[]),
    ]).then(([res, orgs]) => {
      setInternalPatients(res.internal_patients || [])
      setConnections(res.connections || [])
      const map: Record<number, any> = {}
      ;(orgs as any[]).forEach((o) => { map[o.id] = o })
      setOrgsById(map)
      const omOrg = (orgs as any[]).find((o) => o.ehr_vendor === 'openmrs')
      if (omOrg) {
        setOpenmrsOrgId(omOrg.id)
        setCareosEnabled(!!omOrg.careos_enabled)
      }
      // Default to the live OpenMRS connection; fall back to the first internal patient.
      const omConn = (res.connections || []).find((c: any) => c.ehr_vendor === 'openmrs')
      if (omConn) {
        setSource({ kind: 'org', id: omConn.org_id, label: omConn.name })
      } else {
        const first = (res.internal_patients || [])[0]
        if (first) setSource({ kind: 'internal', id: first.patient_id, label: first.name })
      }
    }).catch((e) => setError(e.message))
  }, [])

  // Load live patients when an org source is selected, then auto-open the first.
  useEffect(() => {
    if (source?.kind !== 'org') return
    const orgId = source.id
    const o = orgsById[orgId]
    if (o) setCareosEnabled(!!o.careos_enabled)
    setLoadingPatients(true)
    setLivePatients([])
    setLivePatientId('')
    setChart(null)
    api.relationalLivePatients(orgId, 20)
      .then((res) => {
        const ps = res.patients || []
        setLivePatients(ps)
        if (ps[0]) {
          setLivePatientId(ps[0].id)
          setLoadingChart(true)
          api.relationalLiveChart(orgId, ps[0].id)
            .then((data) => setChart(data))
            .catch((e) => setError(e.message || 'Failed to load chart'))
            .finally(() => setLoadingChart(false))
        }
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoadingPatients(false))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [source])

  const loadCds = async () => {
    if (!source) return
    if (source.kind === 'org' && !livePatientId) return
    setCdsLoading(true)
    setCdsCards([])
    try {
      const ctx: Record<string, any> = {
        userId: getClinicianSession()?.clinician?.actor_name,
      }
      if (source.kind === 'internal') {
        ctx.patientId = String(source.id)
      } else {
        ctx.patientId = livePatientId
        ctx.careos_org_id = source.id
      }
      const res = await api.cdsInvoke('careos-patient-summary', ctx, 'patient-view')
      setCdsCards(res.cards || [])
    } catch (e) {
      // CDS is advisory — never block the chart on a CDS error.
      console.error('CDS invoke failed:', e)
    }
    setCdsLoading(false)
  }

  const acknowledgeFeedback = async (feedbackId: number) => {
    try {
      await api.updateFeedback(feedbackId, { status: 'acknowledged' })
      loadCds()
    } catch (e) {
      console.error('Acknowledge failed:', e)
    }
  }

  const loadChart = async (pid?: string) => {
    if (!source) return
    const patientId = pid ?? livePatientId
    if (source.kind === 'org' && !patientId) return
    setLoadingChart(true)
    setError('')
    setChart(null)
    try {
      const data = source.kind === 'internal'
        ? await api.relationalInternalChart(source.id)
        : await api.relationalLiveChart(source.id, patientId)
      setChart(data)
    } catch (e: any) {
      setError(e.message || 'Failed to load chart')
    }
    setLoadingChart(false)
  }

  // Auto-load internal charts on selection (live auto-opens its first patient).
  useEffect(() => {
    if (source?.kind === 'internal') loadChart()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [source])

  // Decision-support cards belong to the relational (CareOS-on) view only.
  useEffect(() => {
    if (careosEnabled && chart) loadCds()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [careosEnabled, chart])

  const toggleCareos = async () => {
    const next = !careosEnabled
    setCareosEnabled(next)          // instant view swap
    setToggleHint('')
    const orgId = source?.kind === 'org' ? source.id : openmrsOrgId
    if (!orgId) return              // internal-only demo patient — nothing to persist
    setToggling(true)
    try {
      await api.setCareosEnabled(orgId, next)
      setOrgsById((m) => ({ ...m, [orgId]: { ...(m[orgId] || {}), careos_enabled: next } }))
    } catch {
      setToggleHint('View switched locally — sign in as a clinician to save this for the connection.')
    } finally {
      setToggling(false)
    }
  }

  const linkStats = useMemo(() => {
    if (!chart) return null
    const meds = chart.medications || []
    const conflicts = meds.filter((m: any) => m.allergy_conflict).length
    const treatLinks = meds.filter((m: any) => m.treats).length
    const labLinks = (chart.labs || []).filter((l: any) => l.encounter_id).length
    return {
      problems: (chart.problems || []).length,
      meds: meds.length,
      allergies: (chart.allergies || []).length,
      labs: (chart.labs || []).length,
      encounters: (chart.encounters || []).length,
      conflicts, treatLinks, labLinks,
      total: conflicts + treatLinks + labLinks,
    }
  }, [chart])

  const theme = THEMES[themeIdx].theme

  return (
    <div className="max-w-6xl animate-fade-in">
      {/* Header */}
      <div className="flex items-start justify-between mb-6 gap-4 flex-wrap">
        <div>
          <h1 className="text-[28px] font-semibold tracking-tight text-white mb-1">Clinician View</h1>
          <p className="text-[15px] text-white/40 font-light">
            Live OpenMRS record — toggle <span className="text-emerald-400">CareOS</span> to switch from the standard EHR view to the relational view.
          </p>
        </div>
        {/* CareOS integration toggle — drives the view (off = standard, on = relational) */}
        <div className={`flex items-center gap-3 rounded-2xl border px-4 py-3 ${careosEnabled ? 'bg-emerald-500/[0.08] border-emerald-500/30' : 'bg-white/[0.04] border-white/[0.08]'}`}>
          <div className={`w-9 h-9 rounded-xl flex items-center justify-center ${careosEnabled ? 'bg-emerald-500/15' : 'bg-white/[0.06]'}`}>
            <Power className={`w-5 h-5 ${careosEnabled ? 'text-emerald-400' : 'text-white/40'}`} />
          </div>
          <div className="pr-1">
            <p className="text-[13px] font-semibold text-white leading-tight">CareOS {careosEnabled ? 'on' : 'off'}</p>
            <p className="text-[11px] leading-tight" style={{ color: careosEnabled ? 'rgba(110,231,183,0.9)' : 'rgba(255,255,255,0.4)' }}>
              {careosEnabled ? 'Relational view' : 'Standard EHR view'}
            </p>
          </div>
          <button
            onClick={toggleCareos}
            disabled={toggling}
            role="switch"
            aria-checked={careosEnabled}
            className={`relative w-14 h-8 rounded-full transition-all shrink-0 disabled:opacity-50 ${careosEnabled ? 'bg-emerald-500' : 'bg-white/[0.15]'}`}
          >
            <span className={`absolute top-1 left-1 w-6 h-6 rounded-full bg-white transition-all flex items-center justify-center ${careosEnabled ? 'translate-x-6' : ''}`}>
              {toggling && <Loader2 className="w-3.5 h-3.5 text-emerald-700 animate-spin" />}
            </span>
          </button>
        </div>
      </div>
      {toggleHint && (
        <div className="mb-6 flex items-center gap-2 px-4 py-2.5 rounded-xl border bg-amber-500/10 border-amber-500/20 text-amber-300 text-[12.5px]">
          <AlertTriangle className="w-4 h-4 shrink-0" /> {toggleHint}
        </div>
      )}

      {/* Source selector */}
      <div className="bg-white/[0.03] border border-white/[0.08] rounded-2xl p-5 mb-6">
        <div className="grid md:grid-cols-2 gap-5">
          {/* Internal demo patients */}
          <div>
            <div className="flex items-center gap-2 mb-3">
              <Database className="w-4 h-4" style={{ color: 'rgba(196,255,77,0.6)' }} />
              <h3 className="text-[12px] font-semibold text-white/70 uppercase tracking-wider">Internal store</h3>
            </div>
            <div className="flex flex-wrap gap-2">
              {internalPatients.map((p) => {
                const active = source?.kind === 'internal' && source.id === p.patient_id
                return (
                  <button
                    key={p.patient_id}
                    onClick={() => setSource({ kind: 'internal', id: p.patient_id, label: p.name })}
                    className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-[12px] font-medium border transition-all"
                    style={active
                      ? { backgroundColor: 'rgba(196,255,77,0.12)', borderColor: 'rgba(196,255,77,0.3)', color: '#ffffff' }
                      : { backgroundColor: 'rgba(255,255,255,0.04)', borderColor: 'rgba(255,255,255,0.08)', color: 'rgba(255,255,255,0.5)' }
                    }
                  >
                    <User className="w-3.5 h-3.5" /> {p.name}
                  </button>
                )
              })}
              {internalPatients.length === 0 && <span className="text-[12px] text-white/30">No internal patients.</span>}
            </div>
          </div>

          {/* EHR connections */}
          <div>
            <div className="flex items-center gap-2 mb-3">
              <Wifi className="w-4 h-4 text-emerald-400" />
              <h3 className="text-[12px] font-semibold text-white/70 uppercase tracking-wider">Live EHR connections</h3>
            </div>
            <div className="flex flex-wrap gap-2">
              {connections.map((c) => {
                const active = source?.kind === 'org' && source.id === c.org_id
                return (
                  <button
                    key={c.org_id}
                    onClick={() => setSource({ kind: 'org', id: c.org_id, label: c.name })}
                    className={`inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-[12px] font-medium border transition-all ${
                      active
                        ? 'bg-emerald-500/20 border-emerald-500/30 text-emerald-200'
                        : 'bg-white/[0.04] border-white/[0.08] text-white/50 hover:text-white'
                    }`}
                  >
                    <span className={`w-1.5 h-1.5 rounded-full ${c.connected ? 'bg-emerald-400' : 'bg-white/30'}`} />
                    {c.name}
                  </button>
                )
              })}
              {connections.length === 0 && <span className="text-[12px] text-white/30">No connections yet.</span>}
            </div>
          </div>
        </div>

        {/* Live patient picker */}
        {source?.kind === 'org' && (
          <div className="mt-5 pt-5 border-t border-white/[0.06]">
            <div className="flex items-center gap-3 flex-wrap">
              <span className="text-[12px] text-white/40">Patient on <span className="text-white/70">{source.label}</span>:</span>
              {loadingPatients ? (
                <span className="inline-flex items-center gap-2 text-[12px] text-white/40"><Loader2 className="w-4 h-4 animate-spin" /> loading patients…</span>
              ) : (
                <>
                  <select
                    value={livePatientId}
                    onChange={(e) => setLivePatientId(e.target.value)}
                    className="bg-black/30 border border-white/[0.08] rounded-lg px-3 py-2 text-[13px] text-white focus:border-emerald-500/40 outline-none min-w-[260px]"
                  >
                    <option value="" className="bg-black">Select a patient…</option>
                    {livePatients.map((p) => (
                      <option key={p.id} value={p.id} className="bg-black">
                        {p.name}{p.birthDate ? ` · ${p.birthDate}` : ''} ({p.id})
                      </option>
                    ))}
                  </select>
                  <input
                    value={livePatientId}
                    onChange={(e) => setLivePatientId(e.target.value)}
                    placeholder="or paste a patient id"
                    className="bg-black/30 border border-white/[0.08] rounded-lg px-3 py-2 text-[13px] text-white placeholder-white/20 font-mono focus:border-emerald-500/40 outline-none"
                  />
                  <button
                    onClick={() => loadChart()}
                    disabled={!livePatientId || loadingChart}
                    className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-[13px] font-bold transition-all disabled:opacity-40"
                    style={{ backgroundColor: '#c4ff4d', color: '#111111' }}
                  >
                    {loadingChart ? <Loader2 className="w-4 h-4 animate-spin" /> : <RefreshCw className="w-4 h-4" />}
                    Load chart
                  </button>
                </>
              )}
            </div>
          </div>
        )}
      </div>

      {error && (
        <div className="mb-6 flex items-center gap-2 px-4 py-3 rounded-xl border bg-red-500/10 border-red-500/20 text-red-300 text-[13px]">
          <AlertTriangle className="w-4 h-4" /> {error}
        </div>
      )}

      {/* Derived-links summary */}
      {careosEnabled && chart && linkStats && (
        <div className="mb-6 flex items-center gap-3 flex-wrap">
          <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-[12px] font-semibold bg-emerald-500/10 border border-emerald-500/20 text-emerald-300">
            <GitBranch className="w-3.5 h-3.5" /> {linkStats.total} relational links derived
          </span>
          {linkStats.conflicts > 0 && (
            <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-[12px] font-semibold bg-red-500/10 border border-red-500/20 text-red-300">
              <AlertTriangle className="w-3.5 h-3.5" /> {linkStats.conflicts} allergy conflict{linkStats.conflicts > 1 ? 's' : ''}
            </span>
          )}
          <span className="text-[12px] text-white/40">
            {linkStats.problems} problems · {linkStats.meds} meds · {linkStats.allergies} allergies · {linkStats.labs} labs · {linkStats.encounters} encounters
          </span>
          {chart._source && (
            <span className="text-[11px] text-white/30 font-mono ml-auto">source: {chart._source}</span>
          )}
        </div>
      )}

      {chart?._warning && (
        <div className="mb-6 flex items-center gap-2 px-4 py-3 rounded-xl border bg-amber-500/10 border-amber-500/20 text-amber-300 text-[13px]">
          <AlertTriangle className="w-4 h-4" /> {chart._warning}
        </div>
      )}

      {/* Theme switch (relational view only) */}
      {careosEnabled && chart && (
        <div className="mb-3 flex items-center gap-2">
          <Palette className="w-3.5 h-3.5 text-white/30" />
          {THEMES.map((t, i) => (
            <button
              key={t.label}
              onClick={() => setThemeIdx(i)}
              className={`px-2.5 py-1 rounded-lg text-[11px] font-medium transition-all ${
                i === themeIdx ? 'bg-white/[0.12] text-white' : 'text-white/40 hover:text-white/70'
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>
      )}

      {/* Decision support (CDS Hooks) — relational cards incl. patient voice */}
      {careosEnabled && chart && (
        <div className="mb-6">
          <div className="flex items-center gap-2 mb-3">
            <Activity className="w-4 h-4 text-emerald-400" />
            <h3 className="text-[13px] font-semibold text-white/80 uppercase tracking-wider">Decision Support</h3>
            <span className="text-[11px] text-white/30">CDS Hooks · patient-view · deterministic</span>
            {cdsLoading && <Loader2 className="w-3.5 h-3.5 text-white/30 animate-spin" />}
          </div>
          <CdsCards cards={cdsCards} onAcknowledge={acknowledgeFeedback} />
        </div>
      )}

      {/* Chart */}
      {loadingChart && (
        <div className="flex items-center justify-center py-20">
          <Loader2 className="w-6 h-6 text-emerald-400 animate-spin" />
        </div>
      )}

      {!loadingChart && chart && (
        <div>
          {careosEnabled
            ? (
              <div className="rounded-2xl bg-[#0e0e0e] border border-white/[0.06] p-3 sm:p-4">
                <RelationalChart patient={chart} theme={theme} />
              </div>
            )
            : <BahmniChart patient={chart} hospital={source?.label} />}
        </div>
      )}

      {!loadingChart && !chart && !error && (
        <div className="text-center py-20 text-white/30 text-[14px]">
          Select a data source to view the chart.
        </div>
      )}
    </div>
  )
}
