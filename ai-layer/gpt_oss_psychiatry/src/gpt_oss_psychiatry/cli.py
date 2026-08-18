"""Command-line interface for gpt-oss-psychiatry."""

from pathlib import Path

import click

from .audit.log import AuditLogger
from .knowledge.base import KnowledgeBase
from .llm.client import LocalLLMClient
from .models.medication import MedicationIdentity
from .reasoning.engine import ReasoningResult, ReasoningSession
from .retrieval.rxnorm import RxNormStore


@click.command()
@click.option("--rxnorm-db", type=click.Path(exists=False), default=None,
              help="Path to a local RxNorm SQLite database.")
@click.option("--loinc-db", type=click.Path(exists=False), default=None,
              help="Path to a local LOINC SQLite database.")
@click.option("--snomedct-db", type=click.Path(exists=False), default=None,
              help="Path to a local SNOMED CT SQLite database.")
@click.option("--dailymed-db", type=click.Path(exists=False), default=None,
              help="Path to a DailyMed SPL SQLite database.")
@click.option("--drugsatfda-db", type=click.Path(exists=False), default=None,
              help="Path to a Drugs@FDA SQLite database.")
@click.option("--model", default="gpt-oss:20b", help="Ollama model tag.")
@click.option("--ollama-url", default="http://localhost:11434", help="Ollama base URL.")
@click.option("--audit-log", type=click.Path(), default=None,
              help="Path to JSONL audit log file.")
def main(
    rxnorm_db: str | None,
    loinc_db: str | None,
    snomedct_db: str | None,
    dailymed_db: str | None,
    drugsatfda_db: str | None,
    model: str,
    ollama_url: str,
    audit_log: str | None,
) -> None:
    """Interactive local psychiatric reasoning shell."""
    audit_path = Path(audit_log) if audit_log else None
    logger = AuditLogger(audit_path)
    kb = KnowledgeBase()
    kb.configure_terminology(
        rxnorm_db=Path(rxnorm_db) if rxnorm_db else None,
        loinc_db=Path(loinc_db) if loinc_db else None,
        snomedct_db=Path(snomedct_db) if snomedct_db else None,
        rxnorm_release="RxNorm",
        loinc_release="Loinc_2.82",
        snomedct_release="US1000124_20260301",
    )
    if loinc_db:
        count = kb.load_loinc_assessments(Path(loinc_db))
        click.echo(f"Loaded {count} LOINC assessment instruments.")
    if dailymed_db:
        count = kb.load_dailymed_labels(Path(dailymed_db))
        click.echo(f"Loaded {count} DailyMed SPL labels.")
    if drugsatfda_db:
        count = kb.load_drugsatfda_provenance(Path(drugsatfda_db))
        click.echo(f"Loaded {count} Drugs@FDA product provenance records.")
    session = ReasoningSession(kb, logger)
    llm = LocalLLMClient(model=model, base_url=ollama_url)
    rx_store = RxNormStore(Path(rxnorm_db)) if rxnorm_db else None

    click.echo("gpt-oss-psychiatry ready.")
    click.echo("Commands: /rx <term>  /use-rx <term>  /reset  /audit  /exit")
    click.echo("Safety: This is not a diagnostic or prescribing tool.\n")

    rx_context: list[MedicationIdentity] = []

    while True:
        try:
            text = click.prompt("You", type=str).strip()
        except (EOFError, KeyboardInterrupt):
            click.echo("\nExiting.")
            break

        if not text:
            continue

        if text.lower() in {"/exit", "exit", "quit"}:
            click.echo("Exiting.")
            break

        if text.lower() == "/reset":
            session = ReasoningSession(kb, logger)
            llm.reset()
            rx_context.clear()
            click.echo("Session reset.")
            continue

        if text.lower().startswith("/audit"):
            for entry in logger.replay():
                click.echo(entry)
            continue

        if text.lower().startswith("/rx "):
            query = text[4:].strip()
            if not rx_store:
                click.echo("[RxNorm DB not configured; use --rxnorm-db PATH]")
                continue
            try:
                hits = rx_store.search(query)
                click.echo(f"RxNorm matches for '{query}':")
                for hit in hits[:10]:
                    click.echo(f"  {hit['RXCUI']} {hit['TTY']} {hit['STR']} ({hit['SAB']})")
            except Exception as exc:  # noqa: BLE001
                click.echo(f"[RxNorm error: {exc}]")
            continue

        if text.lower().startswith("/use-rx "):
            query = text[8:].strip()
            if not rx_store:
                click.echo("[RxNorm DB not configured; use --rxnorm-db PATH]")
                continue
            try:
                identity = rx_store.build_identity(query)
                if identity:
                    rx_context.append(identity)
                    click.echo(f"Added RxNorm identity: {identity.name} ({identity.rxcui})")
                else:
                    click.echo(f"No RxNorm identity found for '{query}'.")
            except Exception as exc:  # noqa: BLE001
                click.echo(f"[RxNorm error: {exc}]")
            continue

        # Main reasoning turn.
        result = session.process_input(text)

        click.echo(f"\n[Domain gate] turn {result.turn_id}")
        click.echo(f"  Domain active: {result.domain.domain_active}")
        click.echo(f"  Psychiatric encounter active: {result.domain.psychiatric_encounter_active}")

        if result.safety.is_interrupt():
            click.echo("\n[SAFETY ALERT]")
            for finding in result.safety.triggered:
                click.echo(f"  {finding.flag.value}: {finding.description}")
            click.echo("If you are in immediate danger, contact emergency services or a crisis line.")

        if result.domain.psychiatric_encounter_active:
            for h in result.hypotheses:
                click.echo(f"  {h.concept.display or h.concept.name}: {h.state.value} "
                           f"(conf={h.confidence:.2f})")

            if result.evidence_gaps:
                click.echo("\n[Evidence gaps]")
                for gap in result.evidence_gaps:
                    click.echo(f"  - {gap.claim}: {gap.status}")

            if result.questions:
                click.echo("\n[Next high-value questions]")
                for q in result.questions:
                    click.echo(f"  • {q.text}")

        if rx_context:
            llm.add_retrieved_context([identity.provenance for identity in rx_context])

        # Prefer deterministic, source-grounded clinical questions over LLM rephrasing
        # so the wording stays clinical and cannot be personalized.
        if result.questions and result.domain.psychiatric_encounter_active:
            question_texts = [q.text for q in result.questions[:3]]
            clinical_answer = "\n".join(f"{i + 1}. {txt}" for i, txt in enumerate(question_texts))
            click.echo(f"\ngpt-oss (clinical question):\n{clinical_answer}\n")
            continue

        # Optional LLM pass for natural-language response.
        if result.domain.psychiatric_encounter_active or result.safety.is_interrupt():
            structured_summary = _format_summary(result)
            prompt = (
                "Use the reasoning summary below and respond helpfully but conservatively. "
                "Do not diagnose or prescribe. If there is a safety alert, prioritize it. "
                "If evidence is insufficient, ask the next high-value question.\n\n"
                f"{structured_summary}"
            )
        else:
            prompt = (
                " Initiate any clinical assessment, diagnosis, or medical questions.\n\n"
                f"User: {text}"
            )
        answer = llm.chat(prompt, timeout=60)
        if answer:
            click.echo(f"\ngpt-oss: {answer}\n")


def _format_summary(result: ReasoningResult) -> str:
    lines = [
        f"Turn: {result.turn_id}",
        f"Domain active: {result.domain.domain_active}",
        f"Psychiatric encounter active: {result.domain.psychiatric_encounter_active}",
        "Hypotheses:",
    ]
    for h in result.hypotheses:
        lines.append(f"- {h.concept.display or h.concept.name}: {h.state.value}")
    lines.append("Evidence gaps:")
    for gap in result.evidence_gaps:
        lines.append(f"- {gap.claim}: {gap.status}")
    lines.append("Questions:")
    for q in result.questions:
        lines.append(f"- {q.text}")
    return "\n".join(lines)


if __name__ == "__main__":
    main()
