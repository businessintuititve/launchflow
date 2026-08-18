"""Differential-diagnosis graph with discriminating-feature scoring."""

from ..models.disorder import DifferentialBranch, DiscriminatingFeature, DisorderRecord
from ..models.patient import PatientObservation, PatientState
from ..models.terminology import ConceptReference


def normalize(text: str) -> str:
    """Simple normalization for matching purposes."""
    return "".join(c for c in text.lower() if c.isalnum() or c.isspace()).strip()


def observation_matches_feature(obs: PatientObservation, feature: DiscriminatingFeature) -> bool:
    """Heuristic match between a patient observation and a discriminating feature."""
    # Compare only the concept text; generic values like "present" pollute matching.
    obs_text = normalize(obs.concept.display or obs.concept.name)
    feat_text = normalize(feature.feature)
    if not obs_text or not feat_text:
        return False
    # Full phrase containment, then meaningful (>3 char) word overlap.
    if feat_text in obs_text:
        return True
    obs_words = {w for w in obs_text.split() if len(w) > 3}
    feat_words = {w for w in feat_text.split() if len(w) > 3}
    return bool(obs_words & feat_words)


class DifferentialGraph:
    """Graph of competing diagnostic possibilities for a focal disorder."""

    def __init__(self, disorder: DisorderRecord) -> None:
        self.disorder = disorder
        self.branches: list[DifferentialBranch] = list(disorder.differential_diagnoses)

    def score_branch(self, branch: DifferentialBranch, patient: PatientState) -> float:
        """Return a crude support score based on observed discriminating features.

        Positive scores suggest the branch should remain active; negative scores
        suggest it should be demoted. This is intentionally simple in the
        prototype; real scoring uses structured evidence.
        """
        score = 0.0
        for feature in branch.discriminating_features:
            for obs in patient.symptoms + patient.diagnoses + patient.functional_status:
                if observation_matches_feature(obs, feature):
                    if feature.direction == "raises":
                        score += 1.0
                    elif feature.direction == "lowers":
                        score -= 1.0
                    elif feature.direction == "closes":
                        score -= 2.0
                    elif feature.direction == "reopens":
                        score += 1.5
        return score

    def active_branches(self, patient: PatientState) -> list[DifferentialBranch]:
        """Return branches sorted by support score (highest first)."""
        return sorted(self.branches, key=lambda b: self.score_branch(b, patient), reverse=True)

    def branch_for(self, concept: ConceptReference) -> DifferentialBranch | None:
        for b in self.branches:
            if b.disorder.urn == concept.urn:
                return b
        return None
