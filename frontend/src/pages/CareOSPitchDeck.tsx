import { Link } from 'react-router-dom'
import {
  ArrowUpRight, Network, GitBranch, Activity, Lock,
  ClipboardList, Microscope, Pill as PillIcon, CheckCircle2,
  Building2, FlaskConical, BrainCircuit, ShieldCheck,
  BarChart3, Users, Layers, ArrowRight,
} from 'lucide-react'

const BILLION_MIRACLES = `@font-face {
  font-family: 'Billion Miracles';
  src: url('https://db.onlinewebfonts.com/t/495562e2bd3c774f692a9eb5be3417d6.woff2') format('woff2'),
       url('https://db.onlinewebfonts.com/t/495562e2bd3c774f692a9eb5be3417d6.woff') format('woff'),
       url('https://db.onlinewebfonts.com/t/495562e2bd3c774f692a9eb5be3417d6.ttf') format('truetype');
  font-weight: normal;
  font-style: normal;
}`

// ── Helpers ──────────────────────────────────────────────────────────────────

const dim  = 'rgba(255,255,255,.45)'
const dim2 = 'rgba(255,255,255,.28)'
const rule = 'rgba(255,255,255,.08)'
const lime = '#c4ff4d'
const blue = '#4d6fff'
const ink  = '#0b0b0b'

// ── Shared primitives ────────────────────────────────────────────────────────

function NavStrip({ center }: { center: string }) {
  return (
    <div style={{
      display: 'flex', alignItems: 'center', justifyContent: 'space-between',
      padding: '22px 48px 0',
      fontSize: 10, fontWeight: 700, letterSpacing: '.16em', textTransform: 'uppercase' as const,
      color: '#4d6fff', flexShrink: 0,
    }}>
      <span>CAREOS</span>
      <span style={{ color: '#4d6fff', opacity: .7 }}>{center}</span>
      <span style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
        launchflow.tech
        <Link to="/researchpitch" style={{
          color: '#22a09b', textDecoration: 'none',
          fontSize: 10, fontWeight: 700, letterSpacing: '.14em', textTransform: 'uppercase',
          border: '1px solid rgba(34,160,155,.4)', borderRadius: 100,
          padding: '3px 10px',
        }}>Research Deck →</Link>
      </span>
    </div>
  )
}

function Rule() {
  return <div style={{ width: '100%', height: 1, background: 'rgba(255,255,255,.08)', flexShrink: 0, marginTop: 16 }} />
}

function SlideNum({ n, total = 12 }: { n: number; total?: number }) {
  return (
    <div style={{
      position: 'absolute', bottom: 22, right: 48,
      fontSize: 10, fontWeight: 700, letterSpacing: '.14em',
      color: 'rgba(255,255,255,.18)',
    }}>{String(n).padStart(2,'0')} / {total}</div>
  )
}

function Eyebrow({ children, isLime }: { children: React.ReactNode; isLime?: boolean }) {
  return (
    <div style={{
      fontSize: 10, fontWeight: 700, letterSpacing: '.18em', textTransform: 'uppercase' as const,
      color: isLime ? lime : blue, marginBottom: 14,
    }}>{children}</div>
  )
}

// ── Small atoms ──────────────────────────────────────────────────────────────

function Chip({ children, isLime, isBlue }: { children: React.ReactNode; isLime?: boolean; isBlue?: boolean }) {
  return (
    <span style={{
      display: 'inline-flex', alignItems: 'center', gap: 5,
      background: isLime ? 'rgba(196,255,77,.08)' : isBlue ? 'rgba(77,111,255,.08)' : 'rgba(255,255,255,.06)',
      border: `1px solid ${isLime ? 'rgba(196,255,77,.25)' : isBlue ? 'rgba(77,111,255,.25)' : 'rgba(255,255,255,.1)'}`,
      borderRadius: 8, padding: '5px 11px',
      fontSize: 11, fontWeight: 600,
      color: isLime ? lime : isBlue ? '#8da8ff' : 'rgba(255,255,255,.75)',
      whiteSpace: 'nowrap' as const,
    }}>{children}</span>
  )
}

function TagPill({ children }: { children: React.ReactNode }) {
  return (
    <span style={{
      display: 'inline-flex', alignItems: 'center', gap: 6,
      background: 'rgba(196,255,77,.08)', border: '1px solid rgba(196,255,77,.2)',
      borderRadius: 100, padding: '5px 12px',
      fontSize: 11, fontWeight: 600, color: lime,
    }}>
      <span style={{ width: 5, height: 5, borderRadius: '50%', background: lime, display: 'inline-block' }} />
      {children}
    </span>
  )
}

function Check({ color = lime }: { color?: string }) {
  return <CheckCircle2 size={13} color={color} strokeWidth={2.5} style={{ flexShrink: 0, marginTop: 1 }} />
}

function LiveBadge() {
  return (
    <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5, background: 'rgba(34,160,107,.12)', border: '1px solid rgba(34,160,107,.3)', borderRadius: 100, padding: '3px 10px', fontSize: 9, fontWeight: 700, letterSpacing: '.12em', textTransform: 'uppercase' as const, color: '#22a06b' }}>
      <span style={{ width: 5, height: 5, borderRadius: '50%', background: '#22a06b', display: 'inline-block' }} />
      Live
    </span>
  )
}

// ── Slide wrapper ────────────────────────────────────────────────────────────

function Slide({ id, bg = ink, children }: { id: string; bg?: string; children: React.ReactNode }) {
  return (
    <div id={id} style={{
      width: 1120, height: 630, position: 'relative', overflow: 'hidden',
      display: 'flex', flexDirection: 'column',
      background: bg, color: '#fff',
      fontFamily: "'Space Grotesk', 'Inter', system-ui, sans-serif",
      pageBreakAfter: 'always', breakAfter: 'page',
      flexShrink: 0,
    }}>
      {children}
    </div>
  )
}

// ════════════════════════════════════════════════════════════════════════════
// 12-SLIDE NARRATIVE DECK
// ════════════════════════════════════════════════════════════════════════════

// ── S1 Cover ─────────────────────────────────────────────────────────────────
function S1Cover() {
  return (
    <Slide id="s1">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '22px 48px 0', fontSize: 10, fontWeight: 700, letterSpacing: '.16em', textTransform: 'uppercase', color: blue }}>
        <span>CAREOS</span>
        <span style={{ opacity: .6 }}>ONE COMPLETE PATIENT RECORD.</span>
        <span style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
          launchflow.tech
          <Link to="/researchpitch" style={{ color: '#22a09b', textDecoration: 'none', fontSize: 10, fontWeight: 700, letterSpacing: '.14em', textTransform: 'uppercase', border: '1px solid rgba(34,160,155,.4)', borderRadius: 100, padding: '3px 10px' }}>Research Deck →</Link>
        </span>
      </div>
      <div style={{ position: 'absolute', bottom: 120, left: 48 }}>
        <div style={{ fontSize: 104, fontWeight: 700, lineHeight: .9, letterSpacing: '-.02em', color: blue }}>CARE<br />OS</div>
      </div>
      <div style={{ position: 'absolute', bottom: 66, left: 48, fontSize: 15, color: dim, fontWeight: 500, lineHeight: 1.5 }}>
        One complete patient record.<br />
        <span style={{ color: dim2 }}>Clinical work that works itself.</span>
      </div>
      <div style={{ position: 'absolute', bottom: 32, right: 48, textAlign: 'right' }}>
        <div style={{ fontSize: 13, color: dim2, marginBottom: 3 }}>by</div>
        <div style={{ fontFamily: "'Billion Miracles', cursive", fontSize: 38, color: lime, borderBottom: `2px solid ${lime}`, paddingBottom: 3, lineHeight: 1.1 }}>LaunchFlow</div>
      </div>
    </Slide>
  )
}


// ── S2 Problem ───────────────────────────────────────────────────────────────
function S2Problem() {
  return (
    <Slide id="s2">
      <NavStrip center="THE PROBLEM" />
      <Rule />
      <div style={{ flex: 1, display: 'grid', gridTemplateColumns: '1fr 1fr', padding: '34px 48px 40px', gap: 0 }}>
        <div style={{ paddingRight: 48, borderRight: `1px solid ${rule}`, display: 'flex', flexDirection: 'column', justifyContent: 'center' }}>
          <Eyebrow>The 7:45 AM Problem</Eyebrow>
          <div style={{ fontSize: 40, fontWeight: 700, lineHeight: 1, letterSpacing: '-.02em', marginBottom: 16 }}>
            Maria re-enters data<br />that already exists.
          </div>
          <p style={{ fontSize: 14, lineHeight: 1.65, color: dim, marginBottom: 12 }}>
            Every morning, a front-desk coordinator manually re-enters demographics, insurance, medications, and allergies across three EHR portals. It takes 4 hours — for data that is already in those systems.
          </p>
          <p style={{ fontSize: 12, lineHeight: 1.65, color: dim2 }}>
            This plays out at every outpatient clinic in the US. Every morning.
          </p>
        </div>
        <div style={{ paddingLeft: 48, display: 'flex', flexDirection: 'column', gap: 12, justifyContent: 'center' }}>
          {([
            { n: '30,000',    label: 'discrete admin actions per 4,000-visit clinic / year',             color: blue },
            { n: '5,280 hrs', label: 'structural staff shortfall — capacity vs. demand, annually',       color: lime },
            { n: '34.2%',     label: 'of all U.S. healthcare spend is administrative (JAMA 2019)',       color: '#ff6b5b' },
            { n: '50%+',      label: 'physician burnout — driven by documentation overhead (AMA 2023)', color: dim },
          ] as const).map(s => (
            <div key={s.n} style={{ background: 'rgba(255,255,255,.04)', border: `1px solid ${rule}`, borderRadius: 14, padding: '14px 18px' }}>
              <div style={{ fontSize: 32, fontWeight: 700, letterSpacing: '-.02em', lineHeight: 1, color: s.color, marginBottom: 3 }}>{s.n}</div>
              <div style={{ fontSize: 11, color: dim2 }}>{s.label}</div>
            </div>
          ))}
        </div>
      </div>
      <SlideNum n={2} />
    </Slide>
  )
}

// ── S3 Why It Matters ────────────────────────────────────────────────────────
function S3WhyItMatters() {
  const impacts = [
    { icon: ClipboardList, color: '#ff6b5b', title: 'Admin burden',       body: '~30,000 actions per clinic per year that should be automated. Instead they fall on coordinators and spill onto clinicians.' },
    { icon: BrainCircuit,  color: '#ffd23f', title: 'Cognitive overload', body: 'Clinicians context-switch across disconnected tabs and portals. Critical information is buried. Errors accumulate.' },
    { icon: Users,         color: blue,      title: 'Patient confusion',  body: 'Patients have no visibility into where their care stands. They call. Staff answer. Neither should have to.' },
    { icon: BarChart3,     color: lime,      title: 'Duplicate work',     body: '~5,280 hours per year of clerical overflow spills onto clinical staff — physician time spent on paperwork, not patients.' },
  ]
  return (
    <Slide id="s3">
      <NavStrip center="WHY IT MATTERS" />
      <Rule />
      <div style={{ flex: 1, padding: '32px 48px 40px', display: 'flex', flexDirection: 'column', gap: 16 }}>
        <Eyebrow isLime>Four compounding failures</Eyebrow>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 14, flex: 1 }}>
          {impacts.map(i => {
            const Icon = i.icon
            return (
              <div key={i.title} style={{ borderRadius: 16, padding: '22px 24px', border: `1px solid ${rule}`, background: 'rgba(255,255,255,.03)', display: 'flex', gap: 16 }}>
                <div style={{ width: 40, height: 40, borderRadius: 12, background: `${i.color}18`, border: `1px solid ${i.color}30`, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0, marginTop: 2 }}>
                  <Icon size={18} color={i.color} />
                </div>
                <div>
                  <div style={{ fontSize: 15, fontWeight: 700, marginBottom: 6 }}>{i.title}</div>
                  <div style={{ fontSize: 12, color: dim, lineHeight: 1.6 }}>{i.body}</div>
                </div>
              </div>
            )
          })}
        </div>
      </div>
      <SlideNum n={3} />
    </Slide>
  )
}

// ── S4 The Insight ───────────────────────────────────────────────────────────
function S4Insight() {
  return (
    <Slide id="s4" bg="#0d0d0d">
      <NavStrip center="THE INSIGHT" />
      <Rule />
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', padding: '32px 100px', textAlign: 'center', gap: 22 }}>
        <Eyebrow>Root cause</Eyebrow>
        <div style={{ fontSize: 46, fontWeight: 700, lineHeight: 1.06, letterSpacing: '-.025em' }}>
          The problem is not staffing.<br />
          <span style={{ color: lime }}>It is fragmented information</span><br />
          <span style={{ color: dim }}>and workflow opacity.</span>
        </div>
        <p style={{ fontSize: 15, color: dim, maxWidth: 620, lineHeight: 1.7 }}>
          The data exists in every EHR. The standards to share it — FHIR R4, SMART on FHIR, HL7 v2 — already exist. What has been missing is a relay that speaks all of them, assembles one complete record, and makes every workflow step visible to everyone who needs to see it.
        </p>
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', justifyContent: 'center', marginTop: 4 }}>
          {['FHIR R4', 'SMART on FHIR', 'HL7 v2 MLLP', 'CDS Hooks', 'USCDI v3'].map(t => (
            <TagPill key={t}>{t}</TagPill>
          ))}
        </div>
      </div>
      <SlideNum n={4} />
    </Slide>
  )
}

// ── S5 The Solution ──────────────────────────────────────────────────────────
function S5Solution() {
  const features = [
    { icon: Layers,       bg: lime,                  fg: '#111',    title: 'Universal EHR relay',             desc: 'HL7 v2, FHIR R4, SMART Backend Services — every on-ramp normalises into one canonical patient record.' },
    { icon: ShieldCheck,  bg: blue,                  fg: '#fff',    title: 'HIPAA-grade security',            desc: 'AES-256-GCM encryption. SHA-256 hash-chained audit log — tamper-evident, live-verifiable.' },
    { icon: GitBranch,    bg: 'rgba(255,255,255,.1)', fg: '#fff',   title: 'Deterministic workflow agents',   desc: 'IntakeAgent, LabLoopAgent, RxLoopAgent — rule-based, auditable. No LLM in the clinical path.' },
    { icon: FlaskConical, bg: 'rgba(255,210,63,.15)', fg: '#ffd23f',title: 'Research & evaluation platform', desc: 'IRB-ready. Built-in A/B interface evaluation framework — relational vs. tab, Fishbowl™ vs. portal.' },
  ]
  return (
    <Slide id="s5">
      <NavStrip center="THE SOLUTION" />
      <Rule />
      <div style={{ flex: 1, display: 'grid', gridTemplateColumns: '1.05fr 1fr', padding: '32px 48px 40px', gap: 0 }}>
        <div style={{ paddingRight: 48, display: 'flex', flexDirection: 'column', justifyContent: 'center' }}>
          <Eyebrow isLime>CareOS</Eyebrow>
          <div style={{ fontSize: 42, fontWeight: 700, lineHeight: .98, letterSpacing: '-.02em', marginBottom: 16 }}>
            One relay.<br />Every EHR.<br />One record.
          </div>
          <p style={{ fontSize: 14, lineHeight: 1.65, color: dim }}>
            CareOS is a patient-mediated clinical operating system. It sits between existing EHRs and the patient — absorbing administrative overflow and assembling one complete, tamper-audited record before a clinician sees the chart.
          </p>
          <p style={{ fontSize: 12, lineHeight: 1.65, color: dim2, marginTop: 10 }}>
            The patient is the permission layer. FHIR Consent resources gate every data movement.
          </p>
        </div>
        <div style={{ paddingLeft: 48, borderLeft: `1px solid ${rule}`, display: 'flex', flexDirection: 'column', gap: 11, justifyContent: 'center' }}>
          {features.map(f => {
            const Icon = f.icon
            return (
              <div key={f.title} style={{ display: 'flex', alignItems: 'flex-start', gap: 12, padding: '12px 14px', background: 'rgba(255,255,255,.03)', border: `1px solid ${rule}`, borderRadius: 13 }}>
                <div style={{ width: 34, height: 34, borderRadius: 9, background: f.bg, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
                  <Icon size={15} color={f.fg} />
                </div>
                <div>
                  <div style={{ fontSize: 12, fontWeight: 700, marginBottom: 2 }}>{f.title}</div>
                  <div style={{ fontSize: 11, color: dim, lineHeight: 1.55 }}>{f.desc}</div>
                </div>
              </div>
            )
          })}
        </div>
      </div>
      <SlideNum n={5} />
    </Slide>
  )
}

// ── S6 Architecture ──────────────────────────────────────────────────────────
function S6Architecture() {
  const layers = [
    { label: 'Layer 1\nUniversal EHR Relay',   accent: 'rgba(196,255,77,.1)',  border: 'rgba(196,255,77,.25)',  items: ['HL7 v2 / MLLP → FHIR R4 in < 0.2 ms', 'SMART on FHIR Backend Services (Epic / Cerner / VA)', 'FHIR webhook (EHR-pushed bundles)', 'TEFCA / QHIN — roadmap Phase 3'] },
    { label: 'Layer 2\nSecurity & Trust',       accent: 'rgba(77,111,255,.1)', border: 'rgba(77,111,255,.25)',  items: ['AES-256-GCM encryption at rest', 'SHA-256 hash-chained audit log — HIPAA §164.312(b)', 'JWT / PKCE auth · FHIR Consent gating', 'Live proof: GET /api/relay/audit/verify'] },
    { label: 'Layer 3\nWorkflow Agents & CDS', accent: 'rgba(255,255,255,.05)', border: 'rgba(255,255,255,.12)', items: ['IntakeAgent · LabLoopAgent · RxLoopAgent', 'CDS Hooks: patient-view, order-select, order-sign', 'Relational CDS console (cross-domain conflict detection)', 'Deterministic only — no LLM touches the clinical record'] },
  ]
  return (
    <Slide id="s6">
      <NavStrip center="ARCHITECTURE" />
      <Rule />
      <div style={{ flex: 1, padding: '28px 48px 32px', display: 'flex', flexDirection: 'column', gap: 10 }}>
        <Eyebrow isLime>Three-layer architecture</Eyebrow>
        {layers.map(layer => (
          <div key={layer.label} style={{ display: 'flex', alignItems: 'stretch', border: `1px solid ${rule}`, borderRadius: 13, overflow: 'hidden', flex: 1 }}>
            <div style={{ width: 190, flexShrink: 0, background: layer.accent, borderRight: `1px solid ${layer.border}`, display: 'flex', alignItems: 'center', padding: '14px 18px', fontSize: 11, fontWeight: 700, color: 'rgba(255,255,255,.7)', lineHeight: 1.5, whiteSpace: 'pre-line' as const }}>
              {layer.label}
            </div>
            <div style={{ flex: 1, display: 'flex', flexWrap: 'wrap', alignContent: 'center', gap: '5px 20px', padding: '12px 20px' }}>
              {layer.items.map(item => (
                <div key={item} style={{ display: 'flex', alignItems: 'center', gap: 7, fontSize: 12, color: dim, minWidth: '45%' }}>
                  <ArrowRight size={10} color={dim2} style={{ flexShrink: 0 }} />
                  {item}
                </div>
              ))}
            </div>
          </div>
        ))}
        <div style={{ fontSize: 10, color: dim2, paddingTop: 2 }}>
          Stack: <span style={{ color: 'rgba(255,255,255,.6)', fontWeight: 600 }}>FastAPI · Python 3.11 · PostgreSQL 15 · React 18 · TypeScript · Docker Compose · Cloudflare Tunnel</span>
          <span style={{ color: dim2, marginLeft: 14, opacity: .7 }}>— Full details in appendix</span>
        </div>
      </div>
      <SlideNum n={6} />
    </Slide>
  )
}

// ── S7 Research Novelty ──────────────────────────────────────────────────────
function S7ResearchNovelty() {
  const comparisons = [
    { icon: Network,       a: 'Traditional EHR tabs',             b: 'Relational clinical view' },
    { icon: Activity,      a: 'Standard patient portal',          b: 'Patient Fishbowl™' },
    { icon: ClipboardList, a: 'Manual intake & reconciliation',   b: 'Deterministic workflow agents' },
  ]
  return (
    <Slide id="s7" bg="#0d0d0d">
      <NavStrip center="RESEARCH NOVELTY" />
      <Rule />
      <div style={{ flex: 1, display: 'grid', gridTemplateColumns: '1fr 1fr', padding: '32px 48px 40px', gap: 0 }}>
        <div style={{ paddingRight: 48, borderRight: `1px solid ${rule}`, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 16 }}>
          <div style={{ display: 'inline-flex', alignItems: 'center', gap: 6, background: 'rgba(196,255,77,.1)', border: '1px solid rgba(196,255,77,.25)', borderRadius: 100, padding: '4px 12px', fontSize: 9, fontWeight: 700, letterSpacing: '.14em', textTransform: 'uppercase' as const, color: lime, width: 'fit-content' }}>
            Most important shift
          </div>
          <div style={{ fontSize: 34, fontWeight: 700, lineHeight: 1.05, letterSpacing: '-.02em' }}>
            CareOS is not just<br />a FHIR app.
          </div>
          <div style={{ fontSize: 19, fontWeight: 700, color: lime, lineHeight: 1.3 }}>
            It is an evaluation platform.
          </div>
          <p style={{ fontSize: 13, color: dim, lineHeight: 1.65 }}>
            Every interface in CareOS enables a controlled comparison between the current clinical standard and a next-generation alternative — same relay, same data, same patients.
          </p>
        </div>
        <div style={{ paddingLeft: 48, display: 'flex', flexDirection: 'column', gap: 14, justifyContent: 'center' }}>
          <div style={{ fontSize: 11, fontWeight: 700, letterSpacing: '.14em', textTransform: 'uppercase' as const, color: dim2, marginBottom: 4 }}>Enables testing:</div>
          {comparisons.map(c => {
            const Icon = c.icon
            return (
              <div key={c.a} style={{ borderRadius: 13, padding: '14px 16px', border: `1px solid ${rule}`, background: 'rgba(255,255,255,.03)', display: 'flex', alignItems: 'center', gap: 12 }}>
                <div style={{ width: 34, height: 34, borderRadius: 9, background: `${blue}18`, border: `1px solid ${blue}30`, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
                  <Icon size={15} color={blue} />
                </div>
                <div style={{ flex: 1 }}>
                  <div style={{ fontSize: 11, color: dim2, marginBottom: 2, textDecoration: 'line-through', opacity: .5 }}>{c.a}</div>
                  <div style={{ fontSize: 13, fontWeight: 700, color: lime }}>{c.b}</div>
                </div>
              </div>
            )
          })}
        </div>
      </div>
      <SlideNum n={7} />
    </Slide>
  )
}

// ── S8 Relational Clinical View ──────────────────────────────────────────────
function S8RelationalView() {
  const nodes = [
    { label: 'Patient',      x: 50, y: 50, r: 24, col: blue },
    { label: 'Medications',  x: 20, y: 22, r: 18, col: lime },
    { label: 'Allergies',    x: 78, y: 20, r: 18, col: '#ff6b5b' },
    { label: 'Labs',         x: 80, y: 76, r: 18, col: '#ffd23f' },
    { label: 'Problems',     x: 22, y: 78, r: 18, col: '#a78bfa' },
    { label: 'Orders',       x: 50, y: 16, r: 14, col: dim },
  ]
  const edges = [[50,50,20,22],[50,50,78,20],[50,50,80,76],[50,50,22,78],[50,50,50,16],[20,22,78,20],[20,22,22,78]]
  return (
    <Slide id="s8">
      <NavStrip center="RELATIONAL CLINICAL VIEW" />
      <Rule />
      <div style={{ flex: 1, display: 'grid', gridTemplateColumns: '1fr 1fr', padding: '28px 48px 36px', gap: 0 }}>
        <div style={{ paddingRight: 40, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 14 }}>
          <div style={{ display: 'inline-flex', alignItems: 'center', gap: 6, background: `${blue}18`, border: `1px solid ${blue}30`, borderRadius: 100, padding: '4px 12px', fontSize: 9, fontWeight: 700, letterSpacing: '.14em', textTransform: 'uppercase' as const, color: blue, width: 'fit-content' }}>
            Primary scholarly contribution
          </div>
          <div style={{ fontSize: 32, fontWeight: 700, lineHeight: 1.05, letterSpacing: '-.02em' }}>
            Cross-domain links,<br />not tabs.
          </div>
          <div style={{ fontSize: 13, fontWeight: 700, color: lime }}>Research question:</div>
          <p style={{ fontSize: 13, color: dim, lineHeight: 1.65, borderLeft: `3px solid ${blue}`, paddingLeft: 14 }}>
            Does a relational interface reduce clinician cognitive workload compared to the standard EHR tab-per-domain model?
          </p>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            {['Medications → Allergies linked in real time','Labs → Orders — loop open/closed visible','All 22 FHIR R4 resource types traversable','Measured via NASA-TLX in pilot study'].map(t => (
              <div key={t} style={{ display: 'flex', gap: 8, alignItems: 'flex-start', fontSize: 12, color: dim }}>
                <CheckCircle2 size={13} color={lime} strokeWidth={2.5} style={{ flexShrink: 0, marginTop: 1 }} />
                <span>{t}</span>
              </div>
            ))}
          </div>
        </div>
        <div style={{ paddingLeft: 40, borderLeft: `1px solid ${rule}`, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <svg viewBox="0 0 100 100" style={{ width: 280, height: 280 }}>
            {edges.map(([x1,y1,x2,y2], i) => (
              <line key={i} x1={x1} y1={y1} x2={x2} y2={y2} stroke="rgba(255,255,255,.12)" strokeWidth=".8" />
            ))}
            {nodes.map(n => (
              <g key={n.label}>
                <circle cx={n.x} cy={n.y} r={n.r} fill={`${n.col}22`} stroke={n.col} strokeWidth=".8" />
                <text x={n.x} y={n.y} textAnchor="middle" dominantBaseline="middle" fill={n.col} fontSize="4.5" fontWeight="700" fontFamily="Space Grotesk, sans-serif">{n.label}</text>
              </g>
            ))}
          </svg>
        </div>
      </div>
      <SlideNum n={8} />
    </Slide>
  )
}

// ── S9 Patient Fishbowl™ ─────────────────────────────────────────────────────
function S9Fishbowl() {
  const stages = [
    { label: 'Check-in received',               time: '7:45 AM', color: '#22a06b' },
    { label: 'Intake review — 2 flags resolved', time: '8:02 AM', color: '#22a06b' },
    { label: 'Clinician notified',               time: '8:05 AM', color: '#22a06b' },
    { label: 'Lab order sent → awaiting result', time: '9:12 AM', color: '#ffd23f' },
    { label: 'Summary & discharge',              time: '—',       color: '#444'    },
  ]
  return (
    <Slide id="s9">
      <NavStrip center="PATIENT FISHBOWL™" />
      <Rule />
      <div style={{ flex: 1, display: 'grid', gridTemplateColumns: '1fr 1fr', padding: '28px 48px 36px', gap: 0 }}>
        <div style={{ paddingRight: 40, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 12 }}>
          <div style={{ display: 'inline-flex', alignItems: 'center', gap: 6, background: 'rgba(196,255,77,.1)', border: '1px solid rgba(196,255,77,.25)', borderRadius: 100, padding: '4px 12px', fontSize: 9, fontWeight: 700, letterSpacing: '.14em', textTransform: 'uppercase' as const, color: lime, width: 'fit-content' }}>
            Patient-facing novelty
          </div>
          <div style={{ fontSize: 32, fontWeight: 700, lineHeight: 1.05, letterSpacing: '-.02em' }}>
            Where does my care<br />stand right now?
          </div>
          <div style={{ fontSize: 13, fontWeight: 700, color: lime }}>Research question:</div>
          <p style={{ fontSize: 13, color: dim, lineHeight: 1.65, borderLeft: `3px solid ${lime}`, paddingLeft: 14 }}>
            Does workflow transparency improve patient trust, reduce anxiety, and eliminate status calls to the front desk?
          </p>
          <div style={{ fontSize: 10, color: dim2, lineHeight: 1.6 }}>
            Live WebSocket updates · Zero PHI to unauthenticated viewers · Read-only — never writes back to EHR
          </div>
        </div>
        <div style={{ paddingLeft: 40, borderLeft: `1px solid ${rule}`, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 8 }}>
          <div style={{ fontSize: 10, fontWeight: 700, letterSpacing: '.14em', textTransform: 'uppercase' as const, color: dim2, marginBottom: 4 }}>Live care timeline</div>
          {stages.map((s, i) => (
            <div key={s.label} style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '10px 14px', borderRadius: 10, border: `1px solid ${rule}`, background: 'rgba(255,255,255,.03)', opacity: i === stages.length - 1 ? .35 : 1 }}>
              <div style={{ width: 8, height: 8, borderRadius: '50%', background: s.color, flexShrink: 0 }} />
              <div style={{ flex: 1, fontSize: 12, fontWeight: 600 }}>{s.label}</div>
              <div style={{ fontSize: 10, color: dim2 }}>{s.time}</div>
            </div>
          ))}
          <div style={{ marginTop: 6, padding: '10px 14px', borderRadius: 10, border: '1px solid rgba(196,255,77,.15)', background: 'rgba(196,255,77,.04)', fontSize: 11, color: lime }}>
            Patient sees this. No phone call needed.
          </div>
        </div>
      </div>
      <SlideNum n={9} />
    </Slide>
  )
}

// ── S10 Evidence ─────────────────────────────────────────────────────────────
function S10Evidence() {
  const metrics = [
    { n: '0.174 ms', label: 'p50 HL7 v2 → FHIR R4\ntransform overhead\n(200-iteration benchmark)' },
    { n: '59 / 59',  label: 'correctness invariants\npassing — 7 subsystems\nparser → audit chain' },
    { n: '36 / 36',  label: 'audit chain entries\nverified live\nGET /api/relay/audit/verify' },
    { n: '47+ min',  label: 'estimated admin time\nsaved per coordinator\nper shift (modelled)' },
  ]
  return (
    <Slide id="s10">
      <NavStrip center="EVIDENCE & TRACTION" />
      <Rule />
      <div style={{ flex: 1, padding: '28px 48px 36px', display: 'flex', flexDirection: 'column', gap: 14 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 2 }}>
          <Eyebrow isLime>Measured — June 2026</Eyebrow>
          <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5, background: 'rgba(34,160,107,.12)', border: '1px solid rgba(34,160,107,.3)', borderRadius: 100, padding: '3px 10px', fontSize: 9, fontWeight: 700, letterSpacing: '.12em', textTransform: 'uppercase' as const, color: '#22a06b' }}>
            <span style={{ width: 5, height: 5, borderRadius: '50%', background: '#22a06b', display: 'inline-block' }} />Live
          </span>
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4,1fr)', gap: 12 }}>
          {metrics.map(m => (
            <div key={m.n} style={{ borderRadius: 14, padding: '16px 18px', border: `1px solid ${rule}`, background: 'rgba(255,255,255,.03)' }}>
              <div style={{ fontSize: 28, fontWeight: 700, letterSpacing: '-.025em', lineHeight: 1, color: lime, marginBottom: 8 }}>{m.n}</div>
              <div style={{ fontSize: 11, color: dim, lineHeight: 1.5, whiteSpace: 'pre-line' as const }}>{m.label}</div>
            </div>
          ))}
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3,1fr)', gap: 12, flex: 1 }}>
          {([
            { label: 'Live deployment',  value: 'launchflow.tech',                sub: 'Full relay stack — Epic, HL7 v2, FHIR R4, CDS Hooks', isBlue: true  },
            { label: 'IRB research path',value: 'UW-affiliated',                  sub: 'Active June 2026 · participant interactions tracked',  isBlue: false },
            { label: 'Repository',       value: 'IntuitiveSystems-irl/CareOS',    sub: 'Open to review by competition evaluators',             isBlue: true  },
          ] as const).map(t => (
            <div key={t.label} style={{ borderRadius: 13, padding: '14px 18px', border: `1px solid ${rule}`, background: 'rgba(255,255,255,.03)', display: 'flex', flexDirection: 'column', gap: 5 }}>
              <div style={{ fontSize: 10, fontWeight: 700, letterSpacing: '.13em', textTransform: 'uppercase' as const, color: dim2 }}>{t.label}</div>
              <div style={{ fontSize: 14, fontWeight: 700, color: t.isBlue ? blue : '#fff' }}>{t.value}</div>
              <div style={{ fontSize: 11, color: dim2 }}>{t.sub}</div>
            </div>
          ))}
        </div>
      </div>
      <SlideNum n={10} />
    </Slide>
  )
}

// ── S11 Roadmap / Pilot ──────────────────────────────────────────────────────
function S11Roadmap() {
  return (
    <Slide id="s11">
      <NavStrip center="ROADMAP & PILOT STUDY" />
      <Rule />
      <div style={{ flex: 1, display: 'grid', gridTemplateColumns: '1fr 1fr', padding: '28px 48px 36px', gap: 0 }}>
        <div style={{ paddingRight: 40, borderRight: `1px solid ${rule}`, display: 'flex', flexDirection: 'column', gap: 12, justifyContent: 'center' }}>
          <Eyebrow isLime>Pilot clinic study</Eyebrow>
          <div style={{ fontSize: 28, fontWeight: 700, lineHeight: 1.1, letterSpacing: '-.02em', marginBottom: 4 }}>
            Time-motion evaluation<br />at 1–2 outpatient clinics
          </div>
          <p style={{ fontSize: 13, color: dim, lineHeight: 1.65 }}>
            Paired before/after study measuring administrative throughput, lab loop closure time, and Rx reconciliation time — with EHR audit log exports to validate relay accuracy 1:1.
          </p>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8, marginTop: 4 }}>
            {[
              'Baseline vs. CareOS-assisted coordinator workflow',
              'Relational view vs. standard EHR tab navigation',
              'Patient Fishbowl™ vs. no-transparency control',
            ].map(t => (
              <div key={t} style={{ display: 'flex', gap: 8, alignItems: 'flex-start', fontSize: 12, color: dim }}>
                <CheckCircle2 size={13} color={lime} strokeWidth={2.5} style={{ flexShrink: 0, marginTop: 1 }} />
                <span>{t}</span>
              </div>
            ))}
          </div>
        </div>
        <div style={{ paddingLeft: 40, display: 'flex', flexDirection: 'column', gap: 9, justifyContent: 'center' }}>
          <div style={{ fontSize: 11, fontWeight: 700, letterSpacing: '.14em', textTransform: 'uppercase' as const, color: dim2, marginBottom: 2 }}>Evaluation instruments</div>
          {([
            { icon: BrainCircuit,  label: 'NASA-TLX',            desc: 'Clinician cognitive workload — relational view vs. EHR tabs' },
            { icon: BarChart3,     label: 'SUS + Trust Scale',    desc: 'Usability and perceived transparency — Fishbowl™ vs. portal' },
            { icon: ClipboardList, label: 'Task completion time', desc: 'Intake, lab loop, Rx reconciliation — seconds per action' },
            { icon: Users,         label: 'Patient transparency', desc: 'Anxiety, trust, call reduction — pre/post questionnaire' },
            { icon: Activity,      label: 'Time-motion study',    desc: 'Actions per hour, overflow onto clinical staff' },
          ] as const).map(item => {
            const Icon = item.icon
            return (
              <div key={item.label} style={{ display: 'flex', alignItems: 'flex-start', gap: 10, padding: '9px 13px', borderRadius: 11, border: `1px solid ${rule}`, background: 'rgba(255,255,255,.03)' }}>
                <Icon size={13} color={blue} style={{ flexShrink: 0, marginTop: 2 }} />
                <div>
                  <div style={{ fontSize: 12, fontWeight: 700, marginBottom: 1 }}>{item.label}</div>
                  <div style={{ fontSize: 11, color: dim }}>{item.desc}</div>
                </div>
              </div>
            )
          })}
        </div>
      </div>
      <SlideNum n={11} />
    </Slide>
  )
}

// ── S12 Close ────────────────────────────────────────────────────────────────
function S12Close() {
  return (
    <Slide id="s12" bg="#0d0d0d">
      <NavStrip center="" />
      <Rule />
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 20, padding: '28px 90px', textAlign: 'center' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 14, marginBottom: 4 }}>
          <span style={{ fontSize: 28, fontWeight: 700, color: blue, letterSpacing: '-.01em' }}>CAREOS</span>
          <span style={{ width: 1, height: 28, background: rule, display: 'inline-block' }} />
          <span style={{ fontFamily: "'Billion Miracles', cursive", fontSize: 36, color: lime, borderBottom: `2px solid ${lime}`, paddingBottom: 3, lineHeight: 1.1 }}>LaunchFlow</span>
        </div>
        <div style={{ fontSize: 42, fontWeight: 700, letterSpacing: '-.025em', lineHeight: 1.05 }}>
          CareOS gives every patient<br />one complete, portable record —
        </div>
        <div style={{ fontSize: 20, fontWeight: 600, color: lime, lineHeight: 1.45 }}>
          and gives researchers a platform to evaluate<br />the next generation of clinical interfaces.
        </div>
        <p style={{ fontSize: 13, color: dim, maxWidth: 520, lineHeight: 1.7 }}>
          Pilot clinics, IRB research collaborators, and health-IT partners welcome.
        </p>
        <div style={{ display: 'flex', gap: 14, flexWrap: 'wrap', justifyContent: 'center', marginTop: 4 }}>
          {([
            { label: 'Live',       value: 'launchflow.tech',             isBlue: true  },
            { label: 'Repository', value: 'IntuitiveSystems-irl/CareOS', isBlue: true  },
            { label: 'Contact',    value: 'hi@businessintuitive.tech',   isBlue: false },
          ] as const).map(l => (
            <div key={l.label} style={{ borderRadius: 13, border: `1px solid ${rule}`, padding: '12px 20px', textAlign: 'left' as const }}>
              <div style={{ fontSize: 9, fontWeight: 700, letterSpacing: '.15em', textTransform: 'uppercase' as const, color: dim2, marginBottom: 4 }}>{l.label}</div>
              <div style={{ fontSize: 12, fontWeight: 600, color: l.isBlue ? blue : 'rgba(255,255,255,.7)' }}>{l.value}</div>
            </div>
          ))}
        </div>
        <div style={{ fontSize: 10, color: 'rgba(255,255,255,.15)', marginTop: 4 }}>Business Intuitive Inc. (DBA LaunchFlow) · Washington State · June 2026</div>
      </div>
      <SlideNum n={12} />
    </Slide>
  )
}

// ── Appendix: Tech Stack ─────────────────────────────────────────────────────
function SAppendix() {
  const rows = [
    { label: 'Frontend',       val: 'React 18.3 · TypeScript 5.4 · Vite 5.1 · Tailwind CSS 3.4 · Framer Motion · Lucide', status: 'Live' },
    { label: 'Backend',        val: 'FastAPI · Python 3.11 · SQLAlchemy 2 (async) · PostgreSQL 15 · JWT HS256',             status: 'Live' },
    { label: 'Infrastructure', val: 'Docker Compose · Nginx · Cloudflare Tunnel · AES-256-GCM · TLS 1.3',                  status: 'Live' },
    { label: 'FHIR R4',        val: '22 resource types · US Core STU 6 · USCDI v3 · $export · $everything',                status: 'Live' },
    { label: 'SMART on FHIR',  val: 'EHR launch · Standalone · Backend Services (JWT client assertion)',                    status: 'Live' },
    { label: 'CDS Hooks',      val: 'patient-view · order-select · order-sign · Discovery endpoint',                        status: 'Live' },
    { label: 'HL7 v2 / MLLP',  val: 'ADT · ORM · ORU · MDM · SIU — asyncio TCP listener, < 0.2 ms p50',                   status: 'Live' },
    { label: 'TEFCA / QHIN',   val: 'Architecture-ready · QHIN connector is Phase 3',                                       status: 'Phase 3' },
  ]
  return (
    <Slide id="appendix" bg="#080808">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '22px 48px 0', fontSize: 10, fontWeight: 700, letterSpacing: '.16em', textTransform: 'uppercase' as const, color: blue }}>
        <span>CAREOS</span>
        <span style={{ opacity: .5 }}>APPENDIX — TECH STACK & STANDARDS</span>
        <span>launchflow.tech</span>
      </div>
      <div style={{ width: '100%', height: 1, background: rule, flexShrink: 0, marginTop: 16 }} />
      <div style={{ flex: 1, padding: '22px 48px 28px', display: 'flex', flexDirection: 'column', gap: 7 }}>
        {rows.map(r => (
          <div key={r.label} style={{ display: 'flex', alignItems: 'center', padding: '8px 14px', borderRadius: 9, border: `1px solid ${rule}`, background: 'rgba(255,255,255,.02)', gap: 0 }}>
            <div style={{ width: 130, flexShrink: 0, fontSize: 11, fontWeight: 700, color: 'rgba(255,255,255,.6)' }}>{r.label}</div>
            <div style={{ flex: 1, fontSize: 11, color: dim }}>{r.val}</div>
            <span style={{ fontSize: 9, fontWeight: 700, letterSpacing: '.1em', textTransform: 'uppercase' as const, padding: '2px 8px', borderRadius: 100, background: r.status === 'Live' ? 'rgba(34,160,107,.12)' : 'rgba(255,255,255,.05)', color: r.status === 'Live' ? '#22a06b' : dim2, border: `1px solid ${r.status === 'Live' ? 'rgba(34,160,107,.25)' : rule}` }}>{r.status}</span>
          </div>
        ))}
      </div>
    </Slide>
  )
}

// ════════════════════════════════════════════════════════════════════════════
// PAGE
// ════════════════════════════════════════════════════════════════════════════

export default function CareOSPitchDeck() {
  return (
    <div style={{ background: '#141414', minHeight: '100vh', paddingBottom: 48 }}>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;500;600;700&display=swap');
        ${BILLION_MIRACLES}
        @media print {
          @page { size: 1120px 630px; margin: 0; }
          body { background: none !important; }
          #print-bar { display: none !important; }
          #deck > div { page-break-after: always; break-after: page; width: 100vw !important; height: 100vh !important; }
        }
      `}</style>

      <div id="print-bar" style={{ position: 'sticky', top: 0, zIndex: 50, background: ink, borderBottom: `1px solid ${rule}`, padding: '12px 32px', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <span style={{ fontSize: 13, fontWeight: 700, color: blue, letterSpacing: '.06em', fontFamily: "'Space Grotesk', sans-serif" }}>CAREOS</span>
          <span style={{ fontSize: 11, color: dim2 }}>Pitch Deck · 12 slides + appendix</span>
        </div>
        <div style={{ display: 'flex', gap: 10 }}>
          <Link to="/" style={{ display: 'inline-flex', alignItems: 'center', gap: 6, padding: '8px 16px', borderRadius: 100, border: '1px solid rgba(255,255,255,.12)', color: dim, fontSize: 12, fontWeight: 600, textDecoration: 'none', fontFamily: "'Space Grotesk', sans-serif" }}>
            ← Home
          </Link>
          <button onClick={() => window.print()} style={{ display: 'inline-flex', alignItems: 'center', gap: 6, padding: '8px 20px', borderRadius: 100, background: lime, color: '#111', fontSize: 12, fontWeight: 700, border: 'none', cursor: 'pointer', fontFamily: "'Space Grotesk', sans-serif" }}>
            <ArrowUpRight size={13} /> Save as PDF
          </button>
        </div>
      </div>

      <div id="deck" style={{ display: 'flex', flexDirection: 'column', gap: 24, alignItems: 'center', padding: '24px 0' }}>
        <S1Cover />
        <S2Problem />
        <S3WhyItMatters />
        <S4Insight />
        <S5Solution />
        <S6Architecture />
        <S7ResearchNovelty />
        <S8RelationalView />
        <S9Fishbowl />
        <S10Evidence />
        <S11Roadmap />
        <S12Close />
        <div style={{ display: 'flex', alignItems: 'center', gap: 10, color: dim2, fontSize: 10, fontWeight: 700, letterSpacing: '.12em', textTransform: 'uppercase', padding: '8px 0 0' }}>
          <span style={{ width: 32, height: 1, background: rule, display: 'inline-block' }} />
          Appendix
          <span style={{ width: 32, height: 1, background: rule, display: 'inline-block' }} />
        </div>
        <SAppendix />
      </div>
    </div>
  )
}
