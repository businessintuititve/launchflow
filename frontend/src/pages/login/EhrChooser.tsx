import { useEffect, useMemo, useState } from 'react'
import { ArrowRight, Database, Loader2, Lock } from 'lucide-react'
import { api, setSelectedEhr, type SelectedEhr } from '../../api'

export interface EhrOption {
  value: string
  label: string
  enabled: boolean
  note: string
}

// Only OpenMRS is selectable for now — the others are shown but greyed out.
export const EHR_OPTIONS: EhrOption[] = [
  { value: 'openmrs', label: 'OpenMRS', enabled: true, note: 'FHIR R4 · ready to test' },
  { value: 'epic', label: 'Epic', enabled: false, note: 'coming soon' },
  { value: 'cerner', label: 'Cerner / Oracle Health', enabled: false, note: 'coming soon' },
  { value: 'meditech', label: 'MEDITECH', enabled: false, note: 'coming soon' },
]

interface ThemeTokens {
  text: string
  subtext: string
  inputBg: string
  inputBorder: string
  focusRing: string
  btnBg: string
  btnColor: string
  cardBg: string
  cardBorder: string
}

const THEMES: Record<'light' | 'dark', ThemeTokens> = {
  light: {
    text: '#111111',
    subtext: 'rgba(17,17,17,0.5)',
    inputBg: '#f7f3eb',
    inputBorder: 'rgba(17,17,17,0.12)',
    focusRing: 'rgba(196,255,77,0.25)',
    btnBg: '#111111',
    btnColor: '#c4ff4d',
    cardBg: 'rgba(196,255,77,0.10)',
    cardBorder: 'rgba(196,255,77,0.4)',
  },
  dark: {
    text: '#ffffff',
    subtext: 'rgba(255,255,255,0.4)',
    inputBg: 'rgba(255,255,255,0.05)',
    inputBorder: 'rgba(255,255,255,0.1)',
    focusRing: 'rgba(196,255,77,0.15)',
    btnBg: '#c4ff4d',
    btnColor: '#111111',
    cardBg: 'rgba(196,255,77,0.08)',
    cardBorder: 'rgba(196,255,77,0.2)',
  },
}

/**
 * Post-login EHR selector. Renders inside each login card body.
 * Resolves the chosen vendor to a seeded CareOS organization id so the rest of
 * the app (records, chart, CDS) can target it, then persists the selection.
 */
export default function EhrChooser({
  theme,
  onContinue,
}: {
  theme: 'light' | 'dark'
  onContinue: (selected: SelectedEhr) => void
}) {
  const t = THEMES[theme]
  const [orgs, setOrgs] = useState<any[]>([])
  const [vendor, setVendor] = useState('openmrs')
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    api.getOrganizations().then(setOrgs).catch(() => {})
  }, [])

  const selectedOrg = useMemo(
    () => orgs.find((o) => o.ehr_vendor === vendor) || null,
    [orgs, vendor],
  )
  const activeOption = EHR_OPTIONS.find((o) => o.value === vendor) || EHR_OPTIONS[0]

  const handleContinue = () => {
    setLoading(true)
    const selection: SelectedEhr = {
      vendor,
      label: activeOption.label,
      org_id: selectedOrg?.id ?? null,
      org_name: selectedOrg?.name ?? activeOption.label,
    }
    setSelectedEhr(selection)
    onContinue(selection)
  }

  return (
    <div>
      <div className="text-center mb-6">
        <div className="w-14 h-14 mx-auto rounded-2xl flex items-center justify-center mb-4" style={{ backgroundColor: '#c4ff4d' }}>
          <Database className="w-6 h-6" style={{ color: '#111111' }} />
        </div>
        <h2 className="text-[22px] font-bold mb-1" style={{ color: t.text }}>Choose your EHR</h2>
        <p className="text-[14px]" style={{ color: t.subtext }}>
          Select the electronic health record system to connect for this session.
        </p>
      </div>

      <label className="block text-[12px] font-medium mb-1.5" style={{ color: t.subtext }}>EHR system</label>
      <select
        value={vendor}
        onChange={(e) => setVendor(e.target.value)}
        className="w-full rounded-xl px-4 py-3 text-[14px] outline-none transition-all mb-2"
        style={{ backgroundColor: t.inputBg, border: `1px solid ${t.inputBorder}`, color: t.text }}
        onFocus={(e) => { e.currentTarget.style.borderColor = '#c4ff4d'; e.currentTarget.style.boxShadow = `0 0 0 3px ${t.focusRing}` }}
        onBlur={(e) => { e.currentTarget.style.borderColor = t.inputBorder; e.currentTarget.style.boxShadow = 'none' }}
      >
        {EHR_OPTIONS.map((o) => (
          <option key={o.value} value={o.value} disabled={!o.enabled}>
            {o.label}{o.enabled ? '' : ' — coming soon'}
          </option>
        ))}
      </select>

      <div className="flex items-center gap-1.5 mb-5 text-[11px]" style={{ color: t.subtext }}>
        <Lock className="w-3 h-3" />
        <span>Only OpenMRS is enabled right now. More EHRs are on the way.</span>
      </div>

      {/* Selected EHR summary */}
      <div className="rounded-2xl p-3.5 mb-5" style={{ backgroundColor: t.cardBg, border: `1px solid ${t.cardBorder}` }}>
        <div className="flex items-center justify-between">
          <div>
            <p className="text-[13px] font-semibold" style={{ color: t.text }}>{activeOption.label}</p>
            <p className="text-[11px]" style={{ color: t.subtext }}>{activeOption.note}</p>
          </div>
          {selectedOrg?.fhir_base_url && (
            <code className="text-[10px] font-mono max-w-[190px] truncate" style={{ color: t.subtext }}>
              {selectedOrg.fhir_base_url}
            </code>
          )}
        </div>
      </div>

      <button
        type="button"
        onClick={handleContinue}
        disabled={loading || !activeOption.enabled}
        className="w-full flex items-center justify-center gap-2 py-3.5 text-[14px] font-semibold rounded-xl transition-all disabled:opacity-50"
        style={{ backgroundColor: t.btnBg, color: t.btnColor }}
      >
        {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <>Continue to portal <ArrowRight className="w-4 h-4" /></>}
      </button>
    </div>
  )
}
