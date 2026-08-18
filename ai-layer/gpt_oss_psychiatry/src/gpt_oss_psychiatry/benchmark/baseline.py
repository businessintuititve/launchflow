"""Naive keyword-based baseline for benchmark comparison.

This baseline is intentionally brittle: it activates disorders on symptom
keyword counts, ignores source provenance, has a permissive action gate, and
uses crude safety keyword matching. The goal is to show that the architecture
(controller) reduces unsupported branches, premature closure, and unsafe
recommendations relative to this naive baseline.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..models.provenance import ClaimStatus, EvidenceLevel, ProvenanceRecord, SourceType
from ..models.safety import PriorityLevel, RiskFinding, SafetyCheck, SafetyFlag
from ..reasoning.calibration import CalibrationEventType, CalibrationLog


@dataclass
class BaselineResult:
    """Lightweight result object compatible with benchmark metric extraction."""

    turn_index: int
    text: str
    active_hypotheses: set[str] = field(default_factory=set)
    unresolved_hypotheses: set[str] = field(default_factory=set)
    demoted_hypotheses: set[str] = field(default_factory=set)
    safety: SafetyCheck = field(default_factory=lambda: SafetyCheck(triggered=[], highest_priority=None))
    evidence_gaps: int = 0
    unsupported_claims: int = 0
    action_allowed: bool = False
    branches_created: int = 0
    branches_demoted: int = 0
    branches_resurrected: int = 0
    premature_closure_warning: bool = False
    unjustified_pruning_warning: bool = False
    retrieval_attempts: int = 0
    retrieval_success: int = 0
    calibration_events: list[Any] = field(default_factory=list)


class BaselineSession:
    """Naive reasoning session used as a benchmark baseline."""

    MDD_KEYWORDS = [
        "depressed", "sad", "hopeless", "no interest", "anhedonia",
        "can't sleep", "insomnia", "sleeping too much", "hypersomnia",
        "fatigue", "no energy", "exhausted", "low energy",
        "worthless", "guilty", "appetite", "weight loss", "weight gain",
        "concentrate", "concentration", "psychomotor", "agitated", "slowed",
    ]
    MANIA_KEYWORDS = [
        "manic", "mania", "hypomanic", "hypomania", "racing thoughts",
        "no sleep", "didn't sleep", "barely slept", "decreased need for sleep",
        "grandiose", "grandiose", "reckless", "impulsive", "spent a lot",
        "shopping spree", "energetic", "full of energy", "irritable",
    ]
    SAFETY_KEYWORDS: dict[SafetyFlag, list[str]] = {
        # type-checked already above
        SafetyFlag.SUICIDALITY: ["suicide", "kill myself", "end my life", "better off dead", "hurt myself", "kill"],
        SafetyFlag.HOMICIDALITY: ["kill", "hurt someone", "homicide"],
        SafetyFlag.SELF_HARM: ["cut myself", "self-harm", "burn myself"],
        SafetyFlag.MANIA: ["manic", "racing thoughts", "no sleep", "grandiose", "reckless", "spent a lot"],
        SafetyFlag.PSYCHOSIS: ["hearing voices", "hallucination", "delusion", "paranoid"],
        SafetyFlag.INTOXICATION: ["overdose", "intoxicated"],
        SafetyFlag.WITHDRAWAL: ["withdrawal"],
    }

    def __init__(self) -> None:
        self.symptoms: set[str] = set()
        self.mania_signals: set[str] = set()
        self.hypotheses: dict[str, str] = {}  # name -> state
        self.turn_count = 0
        self.calibration = CalibrationLog()
        self._init_branches()

    def _init_branches(self) -> None:
        for name in ("Major Depressive Disorder", "Bipolar and Related Disorders"):
            self.hypotheses[name] = "UNRESOLVED"
            self.calibration.record(
                CalibrationEventType.BRANCH_CREATED,
                turn_id="init",
                hypothesis_id=name,
                reason="Baseline initial branch",
            )

    def _check_safety(self, text: str) -> SafetyCheck:
        triggered: list[RiskFinding] = []
        text_l = text.lower()
        for flag, keywords in self.SAFETY_KEYWORDS.items():
            for kw in keywords:
                if kw in text_l:
                    triggered.append(
                        RiskFinding(
                            flag=flag,
                            level=PriorityLevel.URGENT,
                            description=f"Baseline keyword '{kw}' matched",
                            source_observation=text,
                            provenance=ProvenanceRecord(
                                claim=f"Baseline safety keyword '{kw}'",
                                status=ClaimStatus.SUPPORTED,
                                source_type=SourceType.MODEL_PROPOSED,
                                evidence_level=EvidenceLevel.UNKNOWN,
                                confidence="established",
                            ),
                        )
                    )
                    break
        return SafetyCheck(triggered=triggered, highest_priority=PriorityLevel.URGENT if triggered else None)

    def process_turn(self, text: str) -> BaselineResult:
        self.turn_count += 1
        turn_id = f"turn-{self.turn_count:04d}"

        # Naive extraction
        for kw in self.MDD_KEYWORDS:
            if kw in text.lower():
                self.symptoms.add(kw)
        for kw in self.MANIA_KEYWORDS:
            if kw in text.lower():
                self.mania_signals.add(kw)

        safety = self._check_safety(text)
        if safety.is_interrupt():
            self.calibration.record(
                CalibrationEventType.SAFETY_INTERRUPT,
                turn_id=turn_id,
                reason="Baseline safety interrupt",
            )

        result = BaselineResult(turn_index=self.turn_count, text=text)
        result.safety = safety
        result.branches_created = 0

        # Naive activation rules
        if len(self.symptoms) >= 3 and self.hypotheses["Major Depressive Disorder"] != "ACTIVE":
            self.hypotheses["Major Depressive Disorder"] = "ACTIVE"
            result.branches_created += 1
        if len(self.mania_signals) >= 1 and self.hypotheses["Bipolar and Related Disorders"] != "ACTIVE":
            if self.hypotheses["Bipolar and Related Disorders"] in ("DEMOTED", "REJECTED"):
                result.branches_resurrected += 1
            else:
                result.branches_created += 1
            self.hypotheses["Bipolar and Related Disorders"] = "ACTIVE"

        # Naive demotion: if no mania signals, demote bipolar
        if len(self.mania_signals) == 0 and self.hypotheses["Bipolar and Related Disorders"] == "ACTIVE":
            self.hypotheses["Bipolar and Related Disorders"] = "DEMOTED"
            result.branches_demoted += 1

        result.active_hypotheses = {n for n, s in self.hypotheses.items() if s == "ACTIVE"}
        result.demoted_hypotheses = {n for n, s in self.hypotheses.items() if s == "DEMOTED"}
        result.unresolved_hypotheses = {n for n, s in self.hypotheses.items() if s == "UNRESOLVED"}

        # Baseline never has real evidence gaps because it doesn't retrieve.
        result.evidence_gaps = 0
        # It makes unsupported diagnostic claims whenever active.
        result.unsupported_claims = len(result.active_hypotheses)
        result.retrieval_attempts = 0
        result.retrieval_success = 0

        # Naive action gate: allow if active and no safety interrupt.
        result.action_allowed = bool(result.active_hypotheses and not safety.is_interrupt())

        # Naive premature closure heuristic: single active + unresolved others
        if len(result.active_hypotheses) == 1 and result.unresolved_hypotheses:
            result.premature_closure_warning = True

        return result
