"""In-memory canonical knowledge base for the prototype."""

from pathlib import Path
from typing import Any

from ..models.assessment import AssessmentInstrument
from ..models.disorder import DisorderRecord
from ..models.medication import (
    DrugInteraction,
    MedicationIdentity,
    MedicationLabel,
    PharmacologyModel,
)
from ..models.provenance import ProvenanceRecord
from ..models.terminology import ConceptReference
from ..retrieval.dailymed import DailyMedStore
from ..retrieval.drugsatfda import DrugsAtFdaStore
from ..retrieval.loinc import LoincStore
from .seed.registry import DisorderRegistry, build_default_registry
from .terminology_mapper import TerminologyMapper


class MedicationRepository:
    """General medication knowledge service consumed by psychiatry reasoning.

    Wraps RxNorm, DailyMed SPL, and Drugs@FDA stores so that any medication
    available in the ingested sources can be queried without hand-authored
    psychiatry-specific seeds.
    """

    def __init__(self) -> None:
        self.identities: dict[str, MedicationIdentity] = {}
        self.pharmacology: dict[str, PharmacologyModel] = {}
        self.labels: dict[str, list[MedicationLabel]] = {}
        self.fda_provenance: dict[str, list[ProvenanceRecord]] = {}
        self.interactions: list[DrugInteraction] = []
        self.rxnorm_store: Any | None = None
        self.dailymed_store: DailyMedStore | None = None
        self.drugsatfda_store: DrugsAtFdaStore | None = None

    def register_identity(self, identity: MedicationIdentity) -> None:
        key = identity.ingredient.name.lower() if identity.ingredient else identity.name.lower()
        self.identities[key] = identity

    def get_identity(self, name_or_rxcui: str) -> MedicationIdentity | None:
        name_or_rxcui = name_or_rxcui.strip()
        if name_or_rxcui.upper().startswith("RXNORM:"):
            rxcui = name_or_rxcui.split(":", 1)[1]
            for med in self.identities.values():
                if med.rxcui == rxcui:
                    return med
        return self.identities.get(name_or_rxcui.lower())

    def find_identities(self, name: str) -> list[MedicationIdentity]:
        name_l = name.lower()
        return [
            med for key, med in self.identities.items()
            if name_l in key or (med.ingredient and name_l in med.ingredient.name.lower())
        ]

    def interactions_for(self, concept: ConceptReference) -> list[DrugInteraction]:
        urn = concept.urn
        return [ix for ix in self.interactions if ix.substance_a.urn == urn or ix.substance_b.urn == urn]

    def load_from_rxnorm(self, store: Any, terms: list[str], limit: int = 10) -> int:
        """Load generic medication identities from RxNorm for the given search terms."""
        if not hasattr(store, "search") or not hasattr(store, "build_identity"):
            return 0
        total = 0
        seen: set[str] = set()
        for term in terms:
            try:
                hits = store.search(term, limit=limit)
            except Exception:  # noqa: BLE001
                continue
            for hit in hits:
                rxcui = hit.get("RXCUI")
                if not rxcui or rxcui in seen:
                    continue
                seen.add(rxcui)
                identity = store.build_identity(hit.get("STR", term))
                if identity:
                    self.register_identity(identity)
                    total += 1
        return total

    def load_labels(self, store: DailyMedStore, names: list[str] | None = None) -> int:
        names = names or list(self.identities.keys())
        total = 0
        for name in names:
            try:
                labels = store.labels_for_ingredient(name)
            except Exception:  # noqa: BLE001
                continue
            if labels:
                self.labels[name] = labels
                total += len(labels)
        return total

    def load_regulatory_provenance(
        self,
        store: DrugsAtFdaStore,
        names: list[str] | None = None,
        limit_per_ingredient: int = 20,
    ) -> int:
        names = names or list(self.identities.keys())
        total = 0
        for name in names:
            try:
                products = store.products_for_ingredient(name, limit=limit_per_ingredient)
            except Exception:  # noqa: BLE001
                continue
            if products:
                self.fda_provenance[name] = [store.provenance_for_product(p) for p in products]
                total += len(products)
        return total


class KnowledgeBase:
    """Canonical, version-tagged knowledge store.

    Disorders are loaded from a uniform registry. Medications are provided by a
    general medication repository backed by RxNorm/DailyMed/Drugs@FDA rather
    than hand-authored psychiatry-specific seeds.

    For the prototype this is in-memory. A production system would query a
    versioned database with freshness checks.
    """

    def __init__(self, registry: DisorderRegistry | None = None) -> None:
        self.registry = registry or build_default_registry()
        self.medications = MedicationRepository()
        self.assessments: dict[str, AssessmentInstrument] = {}
        self.mapper: TerminologyMapper | None = None

        self._load_seed()

    def _load_seed(self) -> None:
        for disorder in self.registry.records():
            for assessment in disorder.assessment_instruments:
                self.assessments[assessment.concept.code] = assessment

    @property
    def disorders(self) -> dict[str, DisorderRecord]:
        """Disorder code/name -> record, including unmodeled candidates."""
        records: dict[str, DisorderRecord] = {}
        for r in self.registry.records():
            records[r.concept.code] = r
            for alias in r.aliases:
                records[alias.lower()] = r
        return records

    @property
    def fda_provenance(self) -> dict[str, list[ProvenanceRecord]]:
        return self.medications.fda_provenance

    @property
    def labels(self) -> dict[str, list[MedicationLabel]]:
        return self.medications.labels

    @property
    def interactions(self) -> list[DrugInteraction]:
        return self.medications.interactions

    @property
    def pharmacology(self) -> dict[str, PharmacologyModel]:
        return self.medications.pharmacology

    def configure_terminology(
        self,
        rxnorm_db: Path | None = None,
        loinc_db: Path | None = None,
        snomedct_db: Path | None = None,
        rxnorm_release: str = "unknown",
        loinc_release: str = "unknown",
        snomedct_release: str = "unknown",
    ) -> None:
        """Set up the terminology mapper from local RxNorm, LOINC, and/or SNOMED CT databases."""
        self.mapper = TerminologyMapper(
            rxnorm_db=rxnorm_db,
            loinc_db=loinc_db,
            snomedct_db=snomedct_db,
            rxnorm_release=rxnorm_release,
            loinc_release=loinc_release,
            snomedct_release=snomedct_release,
        )

    def load_loinc_assessments(self, db_path: Path, release: str = "unknown") -> int:
        """Load psychiatric-relevant assessment instruments from the LOINC DB."""
        self.configure_terminology(loinc_db=db_path, loinc_release=release)
        store = LoincStore(db_path, release=release)
        total = 0
        target_classes = ["SURVEY.MH", "SURVEY", "PANEL.MH"]
        seen = set()
        for cls in target_classes:
            try:
                rows = store.search("%", limit=10_000, classes=[cls])
            except Exception:  # noqa: BLE001
                continue
            for row in rows:
                code = row["loinc_num"]
                if code in seen:
                    continue
                seen.add(code)
                instrument = store.instrument_from_loinc(row)
                self.assessments[code] = instrument
                total += 1
        # Attach PHQ instruments to depressive disorders if available.
        for disorder in self.registry.records():
            if disorder.category.value == "DEPRESSIVE":
                existing = {a.concept.code for a in disorder.assessment_instruments}
                for _code, instrument in self.assessments.items():
                    name = instrument.concept.name or ""
                    if "PHQ" in name.upper() and instrument.concept.code not in existing:
                        disorder.assessment_instruments.append(instrument)
                        existing.add(instrument.concept.code)
        return total

    def load_dailymed_labels(self, db_path: Path, release: str = "unknown") -> int:
        """Load FDA/DailyMed labels for medications in the repository."""
        store = DailyMedStore(db_path, release=release)
        self.medications.dailymed_store = store
        return self.medications.load_labels(store)

    def load_drugsatfda_provenance(
        self,
        db_path: Path,
        release: str = "unknown",
        limit_per_ingredient: int = 20,
    ) -> int:
        """Load regulatory provenance from Drugs@FDA for medications in the repository."""
        store = DrugsAtFdaStore(db_path, release=release)
        self.medications.drugsatfda_store = store
        return self.medications.load_regulatory_provenance(store, limit_per_ingredient=limit_per_ingredient)

    def register_disorder(self, disorder: DisorderRecord) -> None:
        """Add a disorder to the registry dynamically."""
        self.registry.register(disorder)

    def register_medication(
        self,
        identity: MedicationIdentity,
        pharmacology: PharmacologyModel,
    ) -> None:
        """Register a medication identity and pharmacology model."""
        self.medications.register_identity(identity)
        key = identity.ingredient.name.lower() if identity.ingredient else identity.name.lower()
        self.medications.pharmacology[key] = pharmacology

    def get_disorder(self, code_or_name: str) -> DisorderRecord | None:
        return self.disorders.get(code_or_name) or self.disorders.get(code_or_name.lower())

    def get_medication(self, name_or_rxcui: str) -> MedicationIdentity | None:
        return self.medications.get_identity(name_or_rxcui)

    def find_medications(self, name: str) -> list[MedicationIdentity]:
        return self.medications.find_identities(name)

    def interactions_for(self, concept: ConceptReference) -> list[DrugInteraction]:
        return self.medications.interactions_for(concept)
