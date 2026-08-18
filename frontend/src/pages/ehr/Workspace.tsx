import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Building2, Database, ShieldCheck, CheckCircle2, Loader2, ArrowRight,
  Power, Webhook, Stethoscope, Activity, FileText, Pill, RotateCcw, Lock, Wifi,
} from 'lucide-react'
import {
  api, getWorkspace, setWorkspace, clearWorkspace, setSelectedEhr,
} from '../../api'

// Washington State hospitals (static list for workspace selection).
const WA_HOSPITALS = [
  'UW Medical Center — Montlake (Seattle)',
  'Harborview Medical Center (Seattle)',
  'Seattle Children\u2019s Hospital',
  'Swedish Medical Center — First Hill (Seattle)',
  'Virginia Mason Medical Center (Seattle)',
  'Overlake Medical Center (Bellevue)',
  'MultiCare Tacoma General Hospital (Tacoma)',
  'Providence Sacred Heart Medical Center (Spokane)',
  'PeaceHealth St. Joseph Medical Center (Bellingham)',
  'Confluence Health — Central Washington Hospital (Wenatchee)',
]

const WIZARD_EHRS = [
  { value: 'openmrs', label: 'OpenMRS', enabled: true },
  { value: 'epic', label: 'Epic', enabled: false },
  { value: 'cerner', label: 'Oracle Health', enabled: false },
  { value: 'meditech', label: 'MEDITECH', enabled: false },
]

type Step = 'select' | 'connecting' | 'connected' | 'workspace'

export default function Workspace() {
  const [step, setStep] = useState<Step>('select')
  const [orgs, setOrgs] = useState<any[]>([])
  const [openmrsOrg, setOpenmrsOrg] = useState<any | null>(null)
  const [hospital, setHospital] = useState('')
  const [ehrVendor, setEhrVendor] = useState('openmrs')
  const [connMeta, setConnMeta] = useState<{ fhirVersion?: string; software?: string } | null>(null)
  const [careosEnabled, setCareosEnabled] = useState(false)
  const [toggling, setToggling] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    api.getOrganizations().then((list: any[]) => {
      setOrgs(list)
      const om = list.find((o) => o.ehr_vendor === 'openmrs') || null
      setOpenmrsOrg(om)
      setCareosEnabled(!!om?.careos_enabled)
      const ws = getWorkspace()
      if (ws?.hospital) setHospital(ws.hospital)
      if (ws?.connected && om) {
        setSelectedEhr({ vendor: 'openmrs', label: 'OpenMRS', org_id: om.id, org_name: om.name })
        setStep('workspace')
      }
    }).catch(() => {})
  }, [])

  const connect = async () => {
    if (!hospital || ehrVendor !== 'openmrs' || !openmrsOrg) return
    setError(''); setStep('connecting')
    try {
      const meta: any = await api.getEhrMetadata(openmrsOrg.id)
      if (meta?.resourceType !== 'CapabilityStatement') {
        throw new Error(meta?.error ? String(meta.error).slice(0, 160) : 'Could not reach the EHR FHIR endpoint')
      }
      setConnMeta({ fhirVersion: meta.fhirVersion, software: (meta.software || {}).name })
      setWorkspace({ hospital, orgId: openmrsOrg.id, vendor: 'openmrs', connected: true })
      setSelectedEhr({ vendor: 'openmrs', label: 'OpenMRS', org_id: openmrsOrg.id, org_name: openmrsOrg.name })
      setStep('connected')
    } catch (e: any) {
      setError(e?.message || 'Connection failed')
      setStep('select')
    }
  }

  const toggleCareos = async () => {
    if (!openmrsOrg) return
    setToggling(true); setError('')
    try {
      const next = !careosEnabled
      // Clinician-operated switch (session-authed) — no admin passcode needed.
      await api.setCareosEnabled(openmrsOrg.id, next)
      setCareosEnabled(next)
    } catch (e: any) {
      setError(e?.message || 'Sign in as a clinician to toggle CareOS')
    }
    setToggling(false)
  }

  const resetWorkspace = () => {
    clearWorkspace()
    setConnMeta(null)
    setStep('select')
  }

  const cardBase = 'bg-white/[0.03] border border-white/[0.08] rounded-2xl p-6'

  return (
    <div className="max-w-3xl animate-fade-in">
      <div className="mb-8">
        <h1 className="text-[28px] font-semibold tracking-tight text-white mb-1">
          {step === 'workspace' ? 'Your workspace' : 'Connect your workspace'}
        </h1>
        <p className="text-[15px] text-white/40 font-light">
          {step === 'workspace'
            ? 'Manage the CareOS integration for your connected EHR.'
            : 'Link your hospital\u2019s EHR so CareOS can power decision support and patient updates.'}
        </p>
      </div>

      {error && (
        <div className="mb-6 flex items-center gap-2 px-4 py-3 rounded-xl border border-red-500/20 bg-red-500/10 text-red-300 text-[13px]">
          <Lock className="w-4 h-4" /> {error}
        </div>
      )}

      {/* ── Step: select ─────────────────────────────────────────── */}
      {step === 'select' && (
        <div className="space-y-5">
          {/* Hospital */}
          <div className={cardBase}>
            <div className="flex items-center gap-2 mb-3">
              <Building2 className="w-4 h-4 text-emerald-400" />
              <h3 className="text-[12px] font-semibold text-white/70 uppercase tracking-wider">1 · Select your hospital</h3>
            </div>
            <select
              value={hospital}
              onChange={(e) => setHospital(e.target.value)}
              className="w-full bg-black/30 border border-white/[0.08] rounded-lg px-3 py-2.5 text-[13px] text-white outline-none focus:border-emerald-500/40"
            >
              <option value="" className="bg-navy-900">Choose a Washington State hospital…</option>
              {WA_HOSPITALS.map((h) => <option key={h} value={h} className="bg-navy-900">{h}</option>)}
            </select>
          </div>

          {/* EHR */}
          <div className={cardBase}>
            <div className="flex items-center gap-2 mb-3">
              <Database className="w-4 h-4 text-emerald-400" />
              <h3 className="text-[12px] font-semibold text-white/70 uppercase tracking-wider">2 · Select your EHR</h3>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              {WIZARD_EHRS.map((e) => {
                const active = ehrVendor === e.value
                return (
                  <button
                    key={e.value}
                    disabled={!e.enabled}
                    onClick={() => e.enabled && setEhrVendor(e.value)}
                    className={`rounded-xl px-3 py-4 text-[13px] font-semibold border transition-all text-center ${
                      !e.enabled
                        ? 'bg-white/[0.02] border-white/[0.05] text-white/25 cursor-not-allowed'
                        : active
                          ? 'bg-emerald-500/15 border-emerald-500/40 text-emerald-200'
                          : 'bg-white/[0.04] border-white/[0.08] text-white/70 hover:text-white'
                    }`}
                  >
                    {e.label}
                    {!e.enabled && <div className="text-[10px] font-normal text-white/20 mt-1">coming soon</div>}
                    {e.enabled && active && <div className="text-[10px] font-normal text-emerald-300/70 mt-1">selected</div>}
                  </button>
                )
              })}
            </div>
          </div>

          {/* Verification (inactive) */}
          <div className={`${cardBase} opacity-60`}>
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <ShieldCheck className="w-4 h-4 text-white/40" />
                <h3 className="text-[12px] font-semibold text-white/50 uppercase tracking-wider">3 · Verification</h3>
              </div>
              <span className="text-[10px] uppercase tracking-wider font-bold px-2 py-0.5 rounded bg-white/[0.06] text-white/40">Inactive</span>
            </div>
            <p className="text-[12px] text-white/30 mt-2">Provider identity verification will be required here before go-live.</p>
          </div>

          <button
            onClick={connect}
            disabled={!hospital || ehrVendor !== 'openmrs' || !openmrsOrg}
            className="w-full inline-flex items-center justify-center gap-2 py-3.5 bg-emerald-500 text-navy-950 rounded-xl text-[14px] font-bold hover:bg-emerald-400 transition-all disabled:opacity-40"
          >
            Connect EHR workflow <ArrowRight className="w-4 h-4" />
          </button>
          {!openmrsOrg && (
            <p className="text-[12px] text-amber-300/80 text-center">OpenMRS connection not found — check EHR Connections.</p>
          )}
        </div>
      )}

      {/* ── Step: connecting ─────────────────────────────────────── */}
      {step === 'connecting' && (
        <div className={`${cardBase} flex items-center gap-3`}>
          <Loader2 className="w-5 h-5 text-emerald-400 animate-spin" />
          <div>
            <p className="text-[14px] font-semibold text-white">Connecting to OpenMRS…</p>
            <p className="text-[12px] text-white/40">Running SMART discovery against {openmrsOrg?.fhir_base_url}</p>
          </div>
        </div>
      )}

      {/* ── Step: connected ──────────────────────────────────────── */}
      {step === 'connected' && (
        <div className={cardBase}>
          <div className="flex items-center gap-3 mb-4">
            <div className="w-11 h-11 rounded-xl bg-emerald-500/15 flex items-center justify-center">
              <CheckCircle2 className="w-5 h-5 text-emerald-400" />
            </div>
            <div>
              <p className="text-[15px] font-semibold text-white">Connected to OpenMRS</p>
              <p className="text-[12px] text-white/40">{hospital}</p>
            </div>
            <span className="ml-auto inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-[11px] font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
              <Wifi className="w-3 h-3" /> Connected
            </span>
          </div>
          <div className="grid grid-cols-2 gap-3 mb-5 text-[12px]">
            <div className="bg-black/30 border border-white/[0.06] rounded-lg px-3 py-2">
              <div className="text-white/30 uppercase tracking-wider text-[10px] font-semibold">FHIR version</div>
              <div className="text-white/70">{connMeta?.fhirVersion || 'R4'}</div>
            </div>
            <div className="bg-black/30 border border-white/[0.06] rounded-lg px-3 py-2">
              <div className="text-white/30 uppercase tracking-wider text-[10px] font-semibold">Software</div>
              <div className="text-white/70 truncate">{connMeta?.software || 'OpenMRS'}</div>
            </div>
          </div>
          <button
            onClick={() => setStep('workspace')}
            className="w-full inline-flex items-center justify-center gap-2 py-3 bg-emerald-500 text-navy-950 rounded-xl text-[14px] font-bold hover:bg-emerald-400 transition-all"
          >
            OK <ArrowRight className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* ── Step: workspace (connected EHR + CareOS toggle) ──────── */}
      {step === 'workspace' && (
        <div className="space-y-5">
          <div className={cardBase}>
            <div className="flex items-center gap-3">
              <div className="w-11 h-11 rounded-xl bg-teal-500/15 border border-teal-500/20 flex items-center justify-center text-lg">🩺</div>
              <div>
                <div className="flex items-center gap-2">
                  <p className="text-[15px] font-semibold text-white">OpenMRS</p>
                  <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-lg text-[10px] font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                    <Wifi className="w-3 h-3" /> Connected
                  </span>
                </div>
                <p className="text-[12px] text-white/40">{getWorkspace()?.hospital || openmrsOrg?.name}</p>
              </div>
              <button onClick={resetWorkspace} title="Reconnect / change workspace"
                className="ml-auto inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-[12px] font-semibold bg-white/[0.04] border border-white/[0.08] text-white/50 hover:text-white transition-all">
                <RotateCcw className="w-3.5 h-3.5" /> Reconnect
              </button>
            </div>
          </div>

          {/* Enable CareOS toggle */}
          <div className={`${cardBase} ${careosEnabled ? 'border-emerald-500/30' : ''}`}>
            <div className="flex items-center justify-between gap-4">
              <div className="flex items-center gap-3">
                <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${careosEnabled ? 'bg-emerald-500/15' : 'bg-white/[0.05]'}`}>
                  <Power className={`w-5 h-5 ${careosEnabled ? 'text-emerald-400' : 'text-white/40'}`} />
                </div>
                <div>
                  <p className="text-[14px] font-semibold text-white">Enable CareOS</p>
                  <p className="text-[12px] text-white/40">Switches the clinician chart to the relational view, fires CDS Hooks, and pushes patient-facing updates.</p>
                </div>
              </div>
              <button
                onClick={toggleCareos}
                disabled={toggling}
                role="switch"
                aria-checked={careosEnabled}
                className={`relative w-14 h-8 rounded-full transition-all shrink-0 disabled:opacity-50 ${careosEnabled ? 'bg-emerald-500' : 'bg-white/[0.12]'}`}
              >
                <span className={`absolute top-1 left-1 w-6 h-6 rounded-full bg-white transition-all flex items-center justify-center ${careosEnabled ? 'translate-x-6' : ''}`}>
                  {toggling && <Loader2 className="w-3.5 h-3.5 text-navy-900 animate-spin" />}
                </span>
              </button>
            </div>

            {careosEnabled && (
              <div className="mt-5 pt-5 border-t border-white/[0.06]">
                <p className="text-[12px] font-semibold text-emerald-300 mb-3">CareOS is live in this EHR</p>
                <div className="grid sm:grid-cols-3 gap-3 mb-4">
                  <Link to="/ehr/chart" className="flex items-center gap-2 bg-white/[0.03] border border-white/[0.08] rounded-xl px-3 py-3 text-[13px] text-white/70 hover:text-white transition-all">
                    <Stethoscope className="w-4 h-4 text-emerald-400" /> Clinician View
                  </Link>
                  <Link to="/ehr/cds" className="flex items-center gap-2 bg-white/[0.03] border border-white/[0.08] rounded-xl px-3 py-3 text-[13px] text-white/70 hover:text-white transition-all">
                    <Webhook className="w-4 h-4 text-emerald-400" /> Decision Support
                  </Link>
                  <Link to="/ehr/clinician" className="flex items-center gap-2 bg-white/[0.03] border border-white/[0.08] rounded-xl px-3 py-3 text-[13px] text-white/70 hover:text-white transition-all">
                    <Activity className="w-4 h-4 text-emerald-400" /> Access Monitor
                  </Link>
                </div>
                <div className="bg-emerald-500/[0.06] border border-emerald-500/15 rounded-xl px-4 py-3">
                  <p className="text-[12px] text-emerald-200/90 font-medium mb-1.5">Patients now receive live updates on their portal:</p>
                  <div className="flex flex-wrap gap-3 text-[12px] text-white/60">
                    <span className="inline-flex items-center gap-1.5"><FileText className="w-3.5 h-3.5 text-emerald-400" /> Clinical note updates</span>
                    <span className="inline-flex items-center gap-1.5"><Pill className="w-3.5 h-3.5 text-emerald-400" /> Pharmacy requests</span>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
