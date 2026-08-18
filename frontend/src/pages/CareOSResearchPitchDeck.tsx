import React from 'react'
import { Link } from 'react-router-dom'
import { CheckCircle2 } from 'lucide-react'

const teal  = '#22a09b'
const lime  = '#c4ff4d'
const blue  = '#4d6fff'
const ink   = '#0b0b0b'
const dim   = 'rgba(255,255,255,.45)'
const dim2  = 'rgba(255,255,255,.28)'
const rule  = 'rgba(255,255,255,.09)'

function Slide({ id, bg = ink, children }: { id: string; bg?: string; children: React.ReactNode }) {
  return (
    <div id={id} style={{
      width: 1120, height: 630, position: 'relative', overflow: 'hidden',
      display: 'flex', flexDirection: 'column',
      background: bg, color: '#fff',
      fontFamily: "'Space Grotesk', 'Inter', system-ui, sans-serif",
      pageBreakAfter: 'always', breakAfter: 'page', flexShrink: 0,
    }}>
      {children}
    </div>
  )
}

function NavStrip({ center }: { center: string }) {
  return (
    <div style={{
      display: 'flex', alignItems: 'center', justifyContent: 'space-between',
      padding: '22px 48px 0',
      fontSize: 10, fontWeight: 700, letterSpacing: '.16em', textTransform: 'uppercase' as const,
      color: teal, flexShrink: 0,
    }}>
      <span>CAREOS</span>
      <span style={{ opacity: .7 }}>{center}</span>
      <span style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
        launchflow.tech
        <Link to="/careospitch" style={{
          color: blue, textDecoration: 'none',
          fontSize: 10, fontWeight: 700, letterSpacing: '.14em', textTransform: 'uppercase',
          border: '1px solid rgba(77,111,255,.4)', borderRadius: 100, padding: '3px 10px',
        }}>Investor Deck →</Link>
      </span>
    </div>
  )
}

function Rule() {
  return <div style={{ width: '100%', height: 1, background: rule, flexShrink: 0, marginTop: 16 }} />
}

function SlideNum({ n }: { n: number }) {
  return (
    <div style={{ position: 'absolute', bottom: 22, right: 48, fontSize: 10, fontWeight: 700, letterSpacing: '.14em', color: 'rgba(255,255,255,.18)' }}>
      {String(n).padStart(2, '0')} / 12
    </div>
  )
}

function Eyebrow({ children, isLime, isTeal }: { children: React.ReactNode; isLime?: boolean; isTeal?: boolean }) {
  return (
    <div style={{ fontSize: 10, fontWeight: 700, letterSpacing: '.18em', textTransform: 'uppercase' as const, color: isLime ? lime : isTeal ? teal : teal, marginBottom: 14 }}>
      {children}
    </div>
  )
}

function RQBanner({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div style={{ background: 'rgba(34,160,155,.08)', border: '1px solid rgba(34,160,155,.22)', borderRadius: 10, padding: '11px 16px' }}>
      <div style={{ fontSize: 9, fontWeight: 700, letterSpacing: '.14em', textTransform: 'uppercase' as const, color: teal, marginBottom: 4 }}>{label}</div>
      <div style={{ fontSize: 11, color: 'rgba(255,255,255,.7)', lineHeight: 1.55 }}>{children}</div>
    </div>
  )
}

// ── S1 Cover ──────────────────────────────────────────────────────────────────
function S1Cover() {
  return (
    <Slide id="rs1" bg="#080f0f">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '22px 48px 0', fontSize: 10, fontWeight: 700, letterSpacing: '.16em', textTransform: 'uppercase', color: teal }}>
        <span>CAREOS</span>
        <span style={{ opacity: .6 }}>RESEARCH PITCH</span>
        <span style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
          LAUNCHFLOW.TECH
          <Link to="/careospitch" style={{ color: blue, textDecoration: 'none', fontSize: 10, fontWeight: 700, letterSpacing: '.14em', textTransform: 'uppercase', border: '1px solid rgba(77,111,255,.4)', borderRadius: 100, padding: '3px 10px' }}>Investor Deck →</Link>
        </span>
      </div>

      <div style={{ position: 'absolute', top: 36, left: 48, display: 'flex', gap: 8 }}>
        {['Clinical Informatics', 'HCI', 'FHIR', 'Patient-Mediated Exchange'].map(t => (
          <span key={t} style={{ fontSize: 9, fontWeight: 700, letterSpacing: '.12em', textTransform: 'uppercase', background: 'rgba(255,255,255,.05)', border: `1px solid ${rule}`, borderRadius: 100, padding: '4px 10px', color: dim }}>{t}</span>
        ))}
      </div>

      <div style={{ position: 'absolute', bottom: 112, left: 48 }}>
        <div style={{ fontSize: 96, fontWeight: 700, lineHeight: .9, letterSpacing: '-.02em', color: teal }}>CARE<br />OS</div>
      </div>
      <div style={{ position: 'absolute', bottom: 54, left: 48, fontSize: 13, color: 'rgba(255,255,255,.35)', fontWeight: 500, letterSpacing: '.06em', textTransform: 'uppercase' }}>
        Evaluating a patient-mediated clinical operating system.
      </div>
      <div style={{ position: 'absolute', bottom: 34, right: 48, textAlign: 'right' }}>
        <div style={{ fontSize: 13, color: dim2, marginBottom: 3 }}>by</div>
        <div style={{ fontFamily: 'Georgia, serif', fontStyle: 'italic', fontSize: 26, color: lime, borderBottom: `2px solid ${lime}`, paddingBottom: 2, lineHeight: 1.1 }}>LaunchFlow</div>
      </div>

      <div style={{ position: 'absolute', top: 80, right: 48, maxWidth: 480, background: 'rgba(34,160,155,.07)', border: '1px solid rgba(34,160,155,.2)', borderRadius: 18, padding: '28px 30px' }}>
        <div style={{ fontSize: 9, fontWeight: 700, letterSpacing: '.2em', textTransform: 'uppercase' as const, color: teal, marginBottom: 12 }}>Hypothesis</div>
        <p style={{ fontSize: 13, lineHeight: 1.7, color: 'rgba(255,255,255,.7)' }}>
          A patient-mediated clinical OS built on interoperable standards and relational workflows reduces cognitive workload, administrative burden, and information fragmentation while improving transparency.
        </p>
      </div>
      <SlideNum n={1} />
    </Slide>
  )
}

// ── S2 Problem ────────────────────────────────────────────────────────────────
function S2Problem() {
  const stats = [
    { n: '30,000+', label: 'discrete admin actions per 4,000-visit clinic / year', color: teal },
    { n: '5,280 hrs', label: 'annual staff capacity shortfall', color: lime },
    { n: '2×', label: 'admin time versus direct patient time', color: blue },
    { n: '50%+', label: 'clinician burnout context — documentation overhead', color: dim },
  ]
  return (
    <Slide id="rs2">
      <NavStrip center="THE PROBLEM" />
      <Rule />
      <div style={{ flex: 1, display: 'grid', gridTemplateColumns: '1fr 1fr', padding: '34px 48px 40px', gap: 0 }}>
        <div style={{ paddingRight: 48, borderRight: `1px solid ${rule}`, display: 'flex', flexDirection: 'column', justifyContent: 'center' }}>
          <Eyebrow>The 7:45 AM Problem</Eyebrow>
          <div style={{ fontSize: 38, fontWeight: 700, lineHeight: 1.05, letterSpacing: '-.02em', marginBottom: 16 }}>Maria re-enters<br />data that already<br />exists.</div>
          <p style={{ fontSize: 14, lineHeight: 1.65, color: dim, marginBottom: 10 }}>At 7:45 AM, a coordinator starts with new intakes from disconnected EHRs. Demographics, insurance, meds, allergies, and diagnoses are typed again by hand.</p>
          <p style={{ fontSize: 12, color: dim2, lineHeight: 1.6 }}>The issue is not only staffing. It is fragmented information and opaque workflow state.</p>
        </div>
        <div style={{ paddingLeft: 48, display: 'flex', flexDirection: 'column', gap: 12, justifyContent: 'center' }}>
          {stats.map(s => (
            <div key={s.n} style={{ background: 'rgba(255,255,255,.04)', border: `1px solid ${rule}`, borderRadius: 14, padding: '14px 18px' }}>
              <div style={{ fontSize: 30, fontWeight: 700, letterSpacing: '-.02em', lineHeight: 1, color: s.color, marginBottom: 3 }}>{s.n}</div>
              <div style={{ fontSize: 11, color: dim2 }}>{s.label}</div>
            </div>
          ))}
        </div>
      </div>
      <SlideNum n={2} />
    </Slide>
  )
}

// ── S3 Research Framing ───────────────────────────────────────────────────────
function S3Framing() {
  const layers = [
    { n: '1', label: 'Universal Clinical Record' },
    { n: '2', label: 'Relational Interface' },
    { n: '3', label: 'Workflow Intelligence' },
    { n: '4', label: 'Patient Fishbowl™' },
    { n: '5', label: 'Research & Evaluation Platform', highlight: true },
  ]
  return (
    <Slide id="rs3" bg="#0b0b10">
      <NavStrip center="RESEARCH FRAMING" />
      <Rule />
      <div style={{ flex: 1, display: 'grid', gridTemplateColumns: '1.1fr 1fr', padding: '34px 48px 40px', gap: 0 }}>
        <div style={{ paddingRight: 48, display: 'flex', flexDirection: 'column', justifyContent: 'center' }}>
          <Eyebrow isLime>CareOS is not just a FHIR app.</Eyebrow>
          <div style={{ fontSize: 38, fontWeight: 700, lineHeight: 1.05, letterSpacing: '-.02em', marginBottom: 16 }}>One system.<br />Five researchable<br />layers.</div>
          <p style={{ fontSize: 14, lineHeight: 1.65, color: dim }}>FHIR, SMART, HL7, workflow agents, QR intake, relational views, and Patient Fishbowl™ are layers of one clinical operating system that can be evaluated.</p>
        </div>
        <div style={{ paddingLeft: 48, borderLeft: `1px solid ${rule}`, display: 'flex', flexDirection: 'column', gap: 10, justifyContent: 'center' }}>
          {layers.map(l => (
            <div key={l.n} style={{ display: 'flex', alignItems: 'center', gap: 12, padding: '12px 16px', background: l.highlight ? 'rgba(196,255,77,.04)' : 'rgba(255,255,255,.03)', border: `1px solid ${l.highlight ? 'rgba(196,255,77,.2)' : rule}`, borderRadius: 12 }}>
              <div style={{ width: 28, height: 28, borderRadius: 8, flexShrink: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 11, fontWeight: 700, background: l.highlight ? 'rgba(196,255,77,.1)' : 'rgba(34,160,155,.15)', color: l.highlight ? lime : teal, border: `1px solid ${l.highlight ? 'rgba(196,255,77,.25)' : 'rgba(34,160,155,.25)'}` }}>{l.n}</div>
              <div style={{ fontSize: 12, fontWeight: 600, color: l.highlight ? lime : '#fff' }}>{l.label}</div>
            </div>
          ))}
        </div>
      </div>
      <SlideNum n={3} />
    </Slide>
  )
}

// ── S4 Conceptual Model ───────────────────────────────────────────────────────
function S4ConceptualModel() {
  const cards = [
    { n: '01', title: 'Universal Clinical Record', desc: 'FHIR + SMART + HL7 become one canonical patient record.' },
    { n: '02', title: 'Relational Interface', desc: 'Clinicians navigate relationships, not disconnected tabs.' },
    { n: '03', title: 'Workflow Agents', desc: 'Deterministic rules remove repetitive coordination work.' },
    { n: '04', title: 'Patient Fishbowl™', desc: 'Patients see workflow state in near real time.' },
    { n: '05', title: 'Research Platform', desc: 'Each layer can be evaluated independently or together.', highlight: true },
  ]
  return (
    <Slide id="rs4">
      <NavStrip center="CONCEPTUAL MODEL" />
      <Rule />
      <div style={{ flex: 1, padding: '28px 48px 40px', display: 'flex', flexDirection: 'column', gap: 14 }}>
        <Eyebrow>One clinical OS. Five researchable layers.</Eyebrow>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: 12, flex: 1 }}>
          {cards.map(c => (
            <div key={c.n} style={{ borderRadius: 16, border: `1px solid ${c.highlight ? 'rgba(34,160,155,.3)' : rule}`, background: c.highlight ? 'rgba(34,160,155,.06)' : 'rgba(255,255,255,.03)', padding: '20px 16px', display: 'flex', flexDirection: 'column', gap: 10 }}>
              <div style={{ fontSize: 28, fontWeight: 700, color: c.highlight ? lime : teal, letterSpacing: '-.02em', lineHeight: 1 }}>{c.n}</div>
              <div style={{ fontSize: 13, fontWeight: 700, lineHeight: 1.2 }}>{c.title}</div>
              <div style={{ fontSize: 11, color: dim, lineHeight: 1.5 }}>{c.desc}</div>
            </div>
          ))}
        </div>
        <div style={{ fontSize: 12, color: dim, textAlign: 'center', padding: '10px', background: 'rgba(255,255,255,.02)', border: `1px solid ${rule}`, borderRadius: 10, fontStyle: 'italic' }}>
          The software is the instrument. The research evaluates the interaction model.
        </div>
      </div>
      <SlideNum n={4} />
    </Slide>
  )
}

// ── S5 Research Aims ──────────────────────────────────────────────────────────
function S5Aims() {
  const aims = [
    { tag: 'Aim 1 · Clinician Cognition', title: 'Does a relational clinical interface reduce cognitive workload?', body: 'Compared with traditional EHR navigation: NASA-TLX, task time, clicks, and errors.' },
    { tag: 'Aim 2 · Workflow Efficiency', title: 'Does deterministic automation reduce administrative burden?', body: 'Coordination latency, loop closure time, admin minutes saved per encounter.' },
    { tag: 'Aim 3 · Patient Transparency', title: 'Does Patient Fishbowl™ improve trust and perceived care visibility?', body: 'Patient understanding, trust, perceived control — compared with standard portal.' },
  ]
  return (
    <Slide id="rs5">
      <NavStrip center="RESEARCH AIMS" />
      <Rule />
      <div style={{ flex: 1, display: 'grid', gridTemplateColumns: '1fr 1fr', padding: '34px 48px 40px', gap: 0 }}>
        <div style={{ paddingRight: 40, borderRight: `1px solid ${rule}`, display: 'flex', flexDirection: 'column', justifyContent: 'center' }}>
          <Eyebrow isLime>Evaluate CareOS.</Eyebrow>
          <div style={{ fontSize: 38, fontWeight: 700, lineHeight: 1.05, letterSpacing: '-.02em', marginBottom: 16 }}>Three aims.<br />One platform.</div>
          <p style={{ fontSize: 14, lineHeight: 1.65, color: dim, marginBottom: 10 }}>The project is not "building CareOS." The scholarly contribution is evaluating whether this interaction model improves clinical work.</p>
          <p style={{ fontSize: 12, color: dim2, lineHeight: 1.6 }}>Each aim targets a distinct layer and can be studied independently or in an integrated convergent mixed-methods design.</p>
        </div>
        <div style={{ paddingLeft: 40, display: 'flex', flexDirection: 'column', gap: 14, justifyContent: 'center' }}>
          {aims.map(a => (
            <div key={a.tag} style={{ borderRadius: 14, padding: '16px 18px', border: `1px solid ${rule}`, background: 'rgba(255,255,255,.03)', display: 'flex', flexDirection: 'column', gap: 6 }}>
              <div style={{ fontSize: 9, fontWeight: 700, letterSpacing: '.16em', textTransform: 'uppercase' as const, color: teal }}>{a.tag}</div>
              <div style={{ fontSize: 13, fontWeight: 700 }}>{a.title}</div>
              <div style={{ fontSize: 11, color: dim, lineHeight: 1.55 }}>{a.body}</div>
            </div>
          ))}
        </div>
      </div>
      <SlideNum n={5} />
    </Slide>
  )
}

// ── S6 Layer 1: Infrastructure ────────────────────────────────────────────────
function S6Infrastructure() {
  return (
    <Slide id="rs6">
      <NavStrip center="LAYER 1 · INFRASTRUCTURE" />
      <Rule />
      <div style={{ flex: 1, display: 'grid', gridTemplateColumns: '1fr 1fr', padding: '34px 48px 40px', gap: 0 }}>
        <div style={{ paddingRight: 40, borderRight: `1px solid ${rule}`, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 14 }}>
          <Eyebrow>Universal Clinical Record</Eyebrow>
          <div style={{ fontSize: 26, fontWeight: 700, lineHeight: 1.15, marginBottom: 10 }}>The foundation that makes<br />the study possible.</div>
          <p style={{ fontSize: 13, lineHeight: 1.65, color: dim }}>This layer is not the main research novelty. It is the foundation: the same underlying patient data can be presented through different interaction models — enabling valid comparisons.</p>
          <div style={{ background: 'rgba(255,255,255,.03)', border: `1px solid ${rule}`, borderRadius: 12, padding: '14px 18px', fontSize: 12, color: dim, lineHeight: 1.6, fontStyle: 'italic' }}>
            The same canonical FHIR record powers both the traditional tabbed view and the relational interface — ensuring the only variable is the interaction model, not the data.
          </div>
        </div>
        <div style={{ paddingLeft: 40, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 12 }}>
          <Eyebrow>Data Flow</Eyebrow>
          <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' as const, alignItems: 'center' }}>
            {['FHIR R4', 'SMART', 'HL7 v2', 'QR Intake'].map((c, i, arr) => (
              <React.Fragment key={c}>
                <span style={{ background: 'rgba(34,160,155,.07)', border: '1px solid rgba(34,160,155,.3)', borderRadius: 8, padding: '7px 13px', fontSize: 11, fontWeight: 600, color: teal }}>{c}</span>
                {i < arr.length - 1 && <span style={{ color: dim, fontSize: 13 }}>→</span>}
              </React.Fragment>
            ))}
          </div>
          <div style={{ fontSize: 20, color: dim }}>↓</div>
          <div style={{ background: 'rgba(255,255,255,.06)', border: `1px solid ${rule}`, borderRadius: 12, padding: '12px 20px', fontSize: 13, fontWeight: 700 }}>Canonical FHIR Record</div>
          <div style={{ fontSize: 20, color: dim }}>↓</div>
          <div style={{ display: 'flex', gap: 10 }}>
            <span style={{ flex: 1, textAlign: 'center', background: 'rgba(255,255,255,.06)', border: `1px solid ${rule}`, borderRadius: 8, padding: '10px', fontSize: 11, fontWeight: 600 }}>Traditional View</span>
            <span style={{ flex: 1, textAlign: 'center', background: 'rgba(34,160,155,.07)', border: '1px solid rgba(34,160,155,.3)', borderRadius: 8, padding: '10px', fontSize: 11, fontWeight: 600, color: teal }}>Relational View</span>
          </div>
          <div style={{ textAlign: 'center', background: 'rgba(196,255,77,.06)', border: '1px solid rgba(196,255,77,.2)', borderRadius: 8, padding: '10px', fontSize: 12, fontWeight: 700, color: lime }}>Evaluation Layer</div>
        </div>
      </div>
      <SlideNum n={6} />
    </Slide>
  )
}

// ── S7 Layer 2: Relational Interface ──────────────────────────────────────────
function S7Relational() {
  return (
    <Slide id="rs7">
      <NavStrip center="LAYER 2 · PRIMARY NOVELTY" />
      <Rule />
      <div style={{ flex: 1, display: 'grid', gridTemplateColumns: '1fr 1fr', padding: '34px 48px 40px', gap: 0 }}>
        <div style={{ paddingRight: 40, borderRight: `1px solid ${rule}`, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 12 }}>
          <Eyebrow isLime>From tabs to relationships.</Eyebrow>
          <div style={{ fontSize: 22, fontWeight: 700, lineHeight: 1.2, marginBottom: 10 }}>CareOS tests whether organizing the record as a network of clinical relationships reduces navigation burden.</div>
          <RQBanner label="Research Question 1">Does a relational interface reduce NASA-TLX workload, clicks, time, and errors versus a conventional tabbed EHR?</RQBanner>
          <p style={{ fontSize: 12, color: dim2, lineHeight: 1.6 }}>Implemented live at launchflow.tech/relational — same synthetic patient, different interaction model. Study EHR prototypes remain matched for internal validity.</p>
        </div>
        <div style={{ paddingLeft: 40, display: 'flex', flexDirection: 'column', gap: 12, justifyContent: 'center' }}>
          {[
            { tag: 'Conventional EHR', items: ['Meds tab', 'Allergies tab', 'Labs tab', 'Problem list', 'Orders — separate screen'], rel: false },
            { tag: 'Relational View', items: ['Medication → Allergy link', 'Lab → Diagnosis link', 'Order → ServiceRequest', 'Cross-domain conflict detection', 'All 22 FHIR types traversable'], rel: true },
          ].map(col => (
            <div key={col.tag} style={{ borderRadius: 14, padding: '16px 18px', border: `1px solid ${col.rel ? 'rgba(34,160,155,.25)' : rule}`, background: col.rel ? 'rgba(34,160,155,.04)' : 'rgba(255,255,255,.03)' }}>
              <div style={{ fontSize: 9, fontWeight: 700, letterSpacing: '.16em', textTransform: 'uppercase' as const, color: col.rel ? teal : dim, marginBottom: 10 }}>{col.tag}</div>
              <div style={{ display: 'flex', flexDirection: 'column' as const, gap: 6 }}>
                {col.items.map(item => (
                  <div key={item} style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 12, color: dim }}>
                    {col.rel ? <CheckCircle2 size={12} color={teal} strokeWidth={2.5} /> : <span style={{ color: 'rgba(255,255,255,.2)', fontSize: 13 }}>–</span>}
                    {item}
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>
      <SlideNum n={7} />
    </Slide>
  )
}

// ── S8 Layer 3: Workflow Agents ───────────────────────────────────────────────
function S8Agents() {
  const agents = [
    { icon: '🗂', title: 'IntakeAgent', desc: 'Flags missing insurance, demographics, conflicts before arrival.', save: '↑ 8–12 min saved / encounter' },
    { icon: '🔬', title: 'LabLoopAgent', desc: 'Links results to orders, surfaces abnormal or unclosed loops.', save: '↑ Loop closure: days → hours' },
    { icon: '💊', title: 'RxLoopAgent', desc: 'Tracks order → dispense reconciliation, surfaces unconfirmed Rx.', save: '↑ Same-day closure' },
  ]
  return (
    <Slide id="rs8">
      <NavStrip center="LAYER 3 · WORKFLOW INTELLIGENCE" />
      <Rule />
      <div style={{ flex: 1, display: 'grid', gridTemplateColumns: '1fr 1fr', padding: '34px 48px 40px', gap: 0 }}>
        <div style={{ paddingRight: 40, borderRight: `1px solid ${rule}`, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 14 }}>
          <Eyebrow>Deterministic agents, not AI magic.</Eyebrow>
          <div style={{ fontSize: 20, fontWeight: 700, lineHeight: 1.3, marginBottom: 10 }}>CareOS measures how much repetitive coordination work can be removed with auditable, rules-based automation — before generative AI is necessary.</div>
          <RQBanner label="Research Question 2">Does deterministic automation reduce administrative burden, loop closure time, and coordination errors?</RQBanner>
          <p style={{ fontSize: 12, color: dim2, lineHeight: 1.6, marginTop: 4 }}>All agents are deterministic rule engines. No LLM touches the clinical record. Auditable, reproducible, measurable.</p>
        </div>
        <div style={{ paddingLeft: 40, display: 'flex', flexDirection: 'column', gap: 12, justifyContent: 'center' }}>
          {agents.map(a => (
            <div key={a.title} style={{ borderRadius: 12, padding: '14px 18px', border: `1px solid ${rule}`, background: 'rgba(255,255,255,.03)' }}>
              <div style={{ fontSize: 13, fontWeight: 700, marginBottom: 4 }}>{a.icon} {a.title}</div>
              <div style={{ fontSize: 11, color: dim, lineHeight: 1.5 }}>{a.desc}</div>
              <div style={{ fontSize: 10, fontWeight: 700, color: teal, marginTop: 6, letterSpacing: '.05em', textTransform: 'uppercase' as const }}>{a.save}</div>
            </div>
          ))}
        </div>
      </div>
      <SlideNum n={8} />
    </Slide>
  )
}

// ── S9 Patient Fishbowl™ ──────────────────────────────────────────────────────
function S9Fishbowl() {
  const stages = [
    { label: 'Referral received', time: '7:45 AM', color: '#22a06b' },
    { label: 'Waiting review', time: '7:52 AM', color: '#22a06b' },
    { label: 'Clinician assigned', time: '8:05 AM', color: '#22a06b' },
    { label: 'Appointment scheduled', time: '8:22 AM', color: '#ffd23f' },
    { label: 'Summary & discharge', time: '—', color: '#555', dim: true },
  ]
  return (
    <Slide id="rs9" bg="#080f0f">
      <NavStrip center="PATIENT FISHBOWL™" />
      <Rule />
      <div style={{ flex: 1, display: 'grid', gridTemplateColumns: '1fr 1fr', padding: '34px 48px 40px', gap: 0 }}>
        <div style={{ paddingRight: 40, borderRight: `1px solid ${rule}`, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 12 }}>
          <Eyebrow isLime>Patients see workflow state.</Eyebrow>
          <div style={{ fontSize: 24, fontWeight: 700, lineHeight: 1.2, marginBottom: 10 }}>This is not another passive portal. It is operational transparency.</div>
          <p style={{ fontSize: 13, color: dim, lineHeight: 1.65 }}>Patients can observe status, progression, and coordination in near real time — without altering the clinical record.</p>
          <RQBanner label="Research Question 3">Does workflow transparency improve patient understanding, trust, and perceived control?</RQBanner>
          <p style={{ fontSize: 11, color: dim2, lineHeight: 1.5, marginTop: 4 }}>Read-only · Zero PHI to unauthenticated viewers · Live WebSocket updates</p>
        </div>
        <div style={{ paddingLeft: 40, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 12 }}>
          <div style={{ fontSize: 10, fontWeight: 700, letterSpacing: '.14em', textTransform: 'uppercase' as const, color: teal, marginBottom: 2 }}>Live Status Timeline</div>
          {stages.map(s => (
            <div key={s.label} style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '11px 14px', borderRadius: 10, border: `1px solid ${rule}`, background: 'rgba(255,255,255,.03)', fontSize: 12, opacity: s.dim ? .4 : 1 }}>
              <div style={{ width: 8, height: 8, borderRadius: '50%', background: s.color, flexShrink: 0 }} />
              <div style={{ fontWeight: 600, flex: 1 }}>{s.label}</div>
              <div style={{ fontSize: 10, color: dim }}>{s.time}</div>
            </div>
          ))}
        </div>
      </div>
      <SlideNum n={9} />
    </Slide>
  )
}

// ── S10 Study Design ──────────────────────────────────────────────────────────
function S10StudyDesign() {
  const cards = [
    { label: 'Participants', title: 'Clinicians, trainees, coordinators & patients', body: 'Using simulated or consented scenarios in a controlled evaluation environment.' },
    { label: 'Tasks', title: 'Five cross-domain clinical tasks', body: 'Intake review, medication/allergy conflict detection, lab loop closure, patient status interpretation.' },
    { label: 'Quantitative Measures', title: 'NASA-TLX · SUS · Task metrics', body: 'Task time, click count, error rate, loop closure time, workload subscales.' },
    { label: 'Qualitative Measures', title: 'Think-aloud + interviews', body: 'Explains why the quantitative differences occurred. Thematic analysis, member-checking.' },
  ]
  return (
    <Slide id="rs10">
      <NavStrip center="STUDY DESIGN" />
      <Rule />
      <div style={{ flex: 1, padding: '28px 48px 40px', display: 'flex', flexDirection: 'column', gap: 16 }}>
        <Eyebrow isLime>Convergent mixed-methods evaluation.</Eyebrow>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4,1fr)', gap: 12 }}>
          {cards.map(c => (
            <div key={c.label} style={{ borderRadius: 14, border: `1px solid ${rule}`, background: 'rgba(255,255,255,.03)', padding: '18px 16px', display: 'flex', flexDirection: 'column', gap: 8 }}>
              <div style={{ fontSize: 9, fontWeight: 700, letterSpacing: '.16em', textTransform: 'uppercase' as const, color: teal }}>{c.label}</div>
              <div style={{ fontSize: 14, fontWeight: 700, lineHeight: 1.2 }}>{c.title}</div>
              <div style={{ fontSize: 11, color: dim, lineHeight: 1.5 }}>{c.body}</div>
            </div>
          ))}
        </div>
        <div style={{ background: 'rgba(34,160,155,.07)', border: '1px solid rgba(34,160,155,.2)', borderRadius: 12, padding: '14px 20px', fontSize: 12, color: 'rgba(255,255,255,.65)', lineHeight: 1.6 }}>
          <span style={{ color: teal, fontWeight: 700 }}>Integration approach:</span> Quantitative performance + subjective workload + qualitative explanations → joint display + meta-inferences. Active study running at launchflow.tech · June 2026.
        </div>
      </div>
      <SlideNum n={10} />
    </Slide>
  )
}

// ── S11 Evaluation Matrix ─────────────────────────────────────────────────────
function S11Matrix() {
  const rows = [
    { a: 'Traditional tabs', b: 'Relational view', measure: 'Cognitive workload, errors, clicks, time' },
    { a: 'Standard portal', b: 'Patient Fishbowl™', measure: 'Trust, understanding, calls avoided' },
    { a: 'Manual intake', b: 'Workflow agents', measure: 'Admin minutes saved, completeness, defects' },
    { a: 'No CDS', b: 'CDS Hooks cards', measure: 'Decision support timing, advisory usefulness' },
  ]
  return (
    <Slide id="rs11">
      <NavStrip center="EVALUATION MATRIX" />
      <Rule />
      <div style={{ flex: 1, padding: '28px 48px 40px', display: 'flex', flexDirection: 'column', gap: 14 }}>
        <Eyebrow>Because CareOS is modular, everything becomes measurable.</Eyebrow>
        <table style={{ width: '100%', borderCollapse: 'collapse' as const }}>
          <thead>
            <tr>
              {['Compare A', 'Compare B', 'Primary Outcomes'].map(h => (
                <th key={h} style={{ fontSize: 9, fontWeight: 700, letterSpacing: '.14em', textTransform: 'uppercase' as const, color: dim, padding: '8px 14px', borderBottom: `1px solid ${rule}`, textAlign: 'left' as const }}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map(r => (
              <tr key={r.a}>
                <td style={{ fontSize: 13, padding: '12px 14px', borderBottom: `1px solid rgba(255,255,255,.04)`, color: dim }}>{r.a}</td>
                <td style={{ fontSize: 13, padding: '12px 14px', borderBottom: `1px solid rgba(255,255,255,.04)`, color: teal, fontWeight: 600 }}>{r.b}</td>
                <td style={{ fontSize: 13, padding: '12px 14px', borderBottom: `1px solid rgba(255,255,255,.04)`, color: 'rgba(255,255,255,.8)' }}>{r.measure}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div style={{ background: 'rgba(255,255,255,.03)', border: `1px solid ${rule}`, borderRadius: 12, padding: '14px 18px', fontSize: 12, color: dim, lineHeight: 1.6, fontStyle: 'italic' }}>
          Research contribution: a reusable platform for comparing next-generation clinical interaction models. Each layer independently evaluable — or in a convergent integrated design.
        </div>
      </div>
      <SlideNum n={11} />
    </Slide>
  )
}

// ── S12 Closing Frame ─────────────────────────────────────────────────────────
function S12Close() {
  const steps = [
    'Finalize research questions and IRB protocol',
    'Define simulated tasks + comparator conditions',
    'Prepare instruments: NASA-TLX, SUS, trust scales',
    'Pilot with clinicians and trainees',
    'Integrate quantitative + qualitative findings',
  ]
  return (
    <Slide id="rs12" bg="#080f0f">
      <NavStrip center="CLOSING FRAME" />
      <Rule />
      <div style={{ flex: 1, display: 'grid', gridTemplateColumns: '1fr 1fr', padding: '34px 48px 40px', gap: 0 }}>
        <div style={{ paddingRight: 40, borderRight: `1px solid ${rule}`, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 14 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 4 }}>
            <span style={{ fontSize: 24, fontWeight: 700, color: teal }}>CAREOS</span>
            <span style={{ width: 1, height: 24, background: rule }} />
            <span style={{ fontFamily: 'Georgia, serif', fontStyle: 'italic', fontSize: 18, color: lime, borderBottom: `1.5px solid ${lime}`, paddingBottom: 2 }}>LaunchFlow</span>
          </div>
          <div style={{ fontSize: 32, fontWeight: 700, lineHeight: 1.15, letterSpacing: '-.02em' }}>
            CareOS is the platform.<br /><span style={{ color: teal }}>The research evaluates whether it works.</span>
          </div>
          <p style={{ fontSize: 13, color: dim, lineHeight: 1.65 }}>The scholarly contribution is evaluating whether a relational, patient-mediated clinical operating system can improve cognitive workload, workflow efficiency, and patient transparency — compared with conventional EHR interaction models.</p>
          <p style={{ fontSize: 12, color: dim2 }}>Every patient deserves one complete, portable health record.</p>
        </div>
        <div style={{ paddingLeft: 40, display: 'flex', flexDirection: 'column', gap: 12, justifyContent: 'center' }}>
          <div style={{ fontSize: 10, fontWeight: 700, letterSpacing: '.16em', textTransform: 'uppercase' as const, color: teal, marginBottom: 4 }}>Next Steps</div>
          {steps.map((s, i) => (
            <div key={s} style={{ display: 'flex', alignItems: 'flex-start', gap: 14 }}>
              <div style={{ width: 32, height: 32, borderRadius: 10, flexShrink: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 13, fontWeight: 700, background: 'rgba(34,160,155,.12)', color: teal, border: '1px solid rgba(34,160,155,.2)' }}>
                {String(i + 1).padStart(2, '0')}
              </div>
              <div style={{ fontSize: 13, color: 'rgba(255,255,255,.75)', lineHeight: 1.5, paddingTop: 6 }}>{s}</div>
            </div>
          ))}
          <div style={{ fontSize: 11, color: 'rgba(255,255,255,.18)', marginTop: 6, paddingTop: 10, borderTop: `1px solid ${rule}` }}>Business Intuitive Inc. (DBA LaunchFlow) · Washington State · June 2026</div>
        </div>
      </div>
      <SlideNum n={12} />
    </Slide>
  )
}

// ── Page ──────────────────────────────────────────────────────────────────────
export default function CareOSResearchPitchDeck() {
  return (
    <div style={{ background: '#161616', minHeight: '100vh', padding: '24px 0 48px' }}>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;500;600;700&display=swap');
        @media print {
          body { background: none !important; }
          .no-print { display: none !important; }
        }
      `}</style>

      <div style={{ display: 'flex', flexDirection: 'column', gap: 24, alignItems: 'center' }}>
        <S1Cover />
        <S2Problem />
        <S3Framing />
        <S4ConceptualModel />
        <S5Aims />
        <S6Infrastructure />
        <S7Relational />
        <S8Agents />
        <S9Fishbowl />
        <S10StudyDesign />
        <S11Matrix />
        <S12Close />
      </div>

      <button
        className="no-print"
        onClick={() => window.print()}
        style={{ position: 'fixed', bottom: 24, right: 24, background: teal, color: '#fff', border: 'none', padding: '12px 22px', borderRadius: 100, fontFamily: 'inherit', fontSize: 13, fontWeight: 700, cursor: 'pointer', boxShadow: '0 4px 24px rgba(0,0,0,.4)' }}
      >
        ⬇ Save as PDF
      </button>
    </div>
  )
}
