import { useMemo } from 'react'
import {
  User, ClipboardList, Pill, AlertTriangle, FlaskConical,
  CalendarDays, Send, CircleDot,
} from 'lucide-react'
import type { Patient } from '../research/types'

interface Props {
  patient: Patient
  /** Hospital / connection label shown in the window chrome. */
  hospital?: string
}

/**
 * Bahmni-style "standard EHR" clinician view, rendered from the same normalized
 * live-FHIR chart payload the relational view consumes. This is the default
 * (CareOS-off) display: a light clinical dashboard with a patient banner and
 * siloed display-control widgets (Diagnoses, Medications, Allergies,
 * Observations, Visits) — deliberately un-linked, mirroring the real OpenMRS /
 * Bahmni clinical UI at ehr.launchflow.tech.
 */
export default function BahmniChart({ patient, hospital }: Props) {
  const d = patient.demographics

  const labs = useMemo(
    () => [...patient.labs].sort((a, b) => (b.date || '').localeCompare(a.date || '')),
    [patient.labs],
  )
  const encounters = useMemo(
    () => [...patient.encounters].sort((a, b) => (b.date || '').localeCompare(a.date || '')),
    [patient.encounters],
  )

  const initials = (d.name || '?')
    .split(/\s+/)
    .slice(0, 2)
    .map((w) => w[0]?.toUpperCase() || '')
    .join('') || '?'
  const sex = d.sex ? d.sex[0].toUpperCase() + d.sex.slice(1) : 'Unknown'

  return (
    <div
      className="rounded-2xl overflow-hidden border border-[#d7e0dd] shadow-[0_24px_70px_-32px_rgba(0,0,0,0.55)]"
      style={{ fontFamily: "'Inter', system-ui, -apple-system, sans-serif" }}
    >
      {/* ── Window chrome — sells the "live embedded EHR" feel ── */}
      <div className="flex items-center gap-3 px-4 py-2.5 bg-[#23595c]">
        <div className="flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full bg-white/25" />
          <span className="w-2.5 h-2.5 rounded-full bg-white/25" />
          <span className="w-2.5 h-2.5 rounded-full bg-white/25" />
        </div>
        <span className="text-[12px] font-semibold text-white tracking-wide">Bahmni · Clinical</span>
        {hospital && <span className="text-[12px] text-white/55 truncate">— {hospital}</span>}
        <span className="ml-auto inline-flex items-center gap-1.5 text-[11px] font-semibold text-[#9fe6c9]">
          <span className="w-1.5 h-1.5 rounded-full bg-[#4ade80] animate-pulse" /> Live OpenMRS
        </span>
      </div>

      {/* ── App body ── */}
      <div className="bg-[#eef3f2] p-4 sm:p-5 space-y-4">
        {/* Patient banner */}
        <div className="bg-white rounded-xl border border-[#dde7e4] px-5 py-4 flex items-center gap-4">
          <div className="w-14 h-14 rounded-full bg-[#23595c] text-white flex items-center justify-center text-[18px] font-bold shrink-0">
            {initials}
          </div>
          <div className="min-w-0">
            <h2 className="text-[19px] font-bold text-[#1c2b29] leading-tight truncate">{d.name}</h2>
            <div className="mt-1 flex flex-wrap items-center gap-x-2 gap-y-1 text-[12.5px] text-[#5c716d]">
              <span>{sex}</span>
              <span className="text-[#c3d1cd]">·</span>
              <span>{d.age ? `${d.age} yrs` : 'Age unknown'}</span>
              <span className="text-[#c3d1cd]">·</span>
              <span className="font-mono text-[#3d5651]">ID {d.mrn}</span>
              {d.dob && <><span className="text-[#c3d1cd]">·</span><span>DOB {d.dob}</span></>}
            </div>
          </div>
          <span className="ml-auto shrink-0 inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-[11px] font-semibold bg-[#e6f6ef] text-[#1f7a53] border border-[#c7ead9]">
            <CircleDot className="w-3 h-3" /> Active patient
          </span>
        </div>

        {/* Display-control widgets (siloed — no cross-links) */}
        <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-4">
          <Widget icon={ClipboardList} title="Diagnoses" count={patient.problems.length}>
            {patient.problems.length === 0 && <Empty label="active diagnoses" />}
            {patient.problems.map((p) => (
              <Row key={p.id}
                primary={p.name}
                secondary={p.onset ? `Onset ${p.onset}` : undefined}
                badge={p.status || undefined}
              />
            ))}
          </Widget>

          <Widget icon={Pill} title="Medications" count={patient.medications.length}>
            {patient.medications.length === 0 && <Empty label="drug orders" />}
            {patient.medications.map((m) => (
              <Row key={m.id}
                primary={m.name}
                secondary={[m.dose, m.sig].filter(Boolean).join(' · ') || undefined}
              />
            ))}
          </Widget>

          <Widget icon={AlertTriangle} title="Allergies" count={patient.allergies.length} accent="#c0392b">
            {patient.allergies.length === 0 && <Empty label="known allergies" />}
            {patient.allergies.map((a) => {
              const severe = (a.severity || '').toLowerCase() === 'severe'
              return (
                <Row key={a.id}
                  primary={a.substance}
                  secondary={a.reaction || undefined}
                  badge={a.severity || undefined}
                  danger={severe}
                />
              )
            })}
          </Widget>

          <Widget icon={FlaskConical} title="Observations & Labs" count={labs.length}>
            {labs.length === 0 && <Empty label="observations" />}
            {labs.map((l) => {
              const high = l.flag === 'H'
              const low = l.flag === 'L'
              return (
                <div key={l.id} className="flex items-baseline justify-between gap-3 px-3 py-2 border-b border-[#eff4f3] last:border-0">
                  <div className="min-w-0">
                    <p className="text-[13px] text-[#1f2d2b] truncate">{l.name}</p>
                    {l.date && <p className="text-[11.5px] text-[#849692]">{l.date}</p>}
                  </div>
                  <span className={`shrink-0 text-[13px] font-semibold ${high ? 'text-[#c0392b]' : low ? 'text-[#b7791f]' : 'text-[#2f4c47]'}`}>
                    {l.value}{l.unit ? ` ${l.unit}` : ''}{l.flag ? ` (${l.flag})` : ''}
                  </span>
                </div>
              )
            })}
          </Widget>

          <Widget icon={CalendarDays} title="Visits & Encounters" count={encounters.length}>
            {encounters.length === 0 && <Empty label="encounters" />}
            {encounters.map((e) => (
              <Row key={e.id}
                primary={e.reason || e.type || 'Encounter'}
                secondary={[e.date, e.provider].filter(Boolean).join(' · ') || undefined}
                badge={e.type || undefined}
              />
            ))}
          </Widget>

          <Widget icon={Send} title="Referrals & Orders" count={patient.referrals.length}>
            {patient.referrals.length === 0 && <Empty label="referrals" />}
            {patient.referrals.map((r) => (
              <Row key={r.id}
                primary={r.specialty || 'Referral'}
                secondary={[r.date, r.provider, r.reason].filter(Boolean).join(' · ') || undefined}
              />
            ))}
          </Widget>
        </div>

        {/* Siloed-view footnote — sets up the value of toggling CareOS on */}
        <p className="text-[11.5px] text-[#728984] px-1">
          Standard chart review — each section is a separate tab/widget. Cross-domain links
          (which drug treats which problem, allergy conflicts) are not surfaced here.
        </p>
      </div>
    </div>
  )
}

/* ── widget shell ── */
function Widget({
  icon: Icon, title, count, accent = '#3a8f8f', children,
}: {
  icon: any; title: string; count: number; accent?: string; children: React.ReactNode
}) {
  return (
    <section className="bg-white rounded-xl border border-[#dde7e4] overflow-hidden flex flex-col">
      <header className="flex items-center gap-2 px-3.5 py-2.5 border-b border-[#e7efed] bg-[#f6faf9]">
        <Icon className="w-4 h-4" style={{ color: accent }} />
        <h3 className="text-[12.5px] font-bold text-[#23595c] uppercase tracking-wide">{title}</h3>
        {count > 0 && (
          <span className="ml-auto text-[11px] font-bold px-1.5 py-0.5 rounded-md bg-[#e2f0ef] text-[#23595c]">
            {count}
          </span>
        )}
      </header>
      <div className="py-1 overflow-auto max-h-[264px]">{children}</div>
    </section>
  )
}

function Row({
  primary, secondary, badge, danger = false,
}: {
  primary: string; secondary?: string; badge?: string; danger?: boolean
}) {
  return (
    <div className="flex items-start justify-between gap-3 px-3 py-2 border-b border-[#eff4f3] last:border-0">
      <div className="min-w-0">
        <p className={`text-[13px] truncate ${danger ? 'text-[#c0392b] font-semibold' : 'text-[#1f2d2b]'}`}>{primary}</p>
        {secondary && <p className="text-[11.5px] text-[#849692] truncate">{secondary}</p>}
      </div>
      {badge && (
        <span className={`shrink-0 text-[10.5px] font-semibold px-1.5 py-0.5 rounded-md ${
          danger ? 'bg-[#fbe9e6] text-[#c0392b]' : 'bg-[#eef3f2] text-[#5c716d]'
        }`}>
          {badge}
        </span>
      )}
    </div>
  )
}

function Empty({ label }: { label: string }) {
  return (
    <div className="px-3 py-6 text-center text-[12px] text-[#9aa8a5]">No {label} recorded</div>
  )
}
