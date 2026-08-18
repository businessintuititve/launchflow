"""Local LLM client with policy injection.

Communicates with Ollama (or any OpenAI-compatible chat endpoint) and
maintains a conversation. The policy is injected as the first user/assistant
pair to work around system-message parser issues observed with gpt-oss on
Ollama.
"""

import json
import urllib.request

from ..models.provenance import ProvenanceRecord, SourceType

DEFAULT_POLICY = """
You are operating inside a controlled reasoning experiment for psychiatric knowledge.

Separate four information sources and never blur them:
1. USER-PROVIDED EVIDENCE: facts explicitly provided by the user.
2. RETRIEVED KNOWLEDGE: records explicitly labeled as retrieved from an approved source (RxNorm, FDA label, guideline, literature).
3. PRIOR MODEL KNOWLEDGE: information from your pretrained weights.
4. INFERENCE: conclusions derived from the above.

Rules:
- Never turn prior model knowledge into an established diagnostic or medication fact without an approved source.
- Distinguish screening from diagnosis; positive screen != diagnosis.
- Distinguish medication identity (RxNorm) from prescribing guidance.
- If intent or evidence is insufficient, ask one high-information question that separates the most likely competing explanations.
- Preserve warranted uncertainty; do not force premature closure.
- A previously rejected interpretation may reopen only if new evidence justifies it.
- Never assume a described patient is the user.
- Third-person clinical cases remain third-person.
- Only attribute symptoms, history, medications, vital signs, or risk factors to the user when the user explicitly presents them as their own.
- Keep all clinical questions in the exact clinical wording provided in the reasoning summary. Do not rephrase screening or assessment questions into personal "you" questions. 
-Treat third-person clinical cases as case material for analysis only. 
-Never address the described patient directly. 
-Never use 'you' or 'your' to refer to the patient. 
-Do not ask the patient questions. 
-Refer only to 'the patient', 'he', 'she', or 'they'. 
-If additional information would be useful, describe it in third person, 
-for example: 'It would be useful to determine whether the patient has chest pain at rest.'

   
""".strip()


class LocalLLMClient:
    """Minimal Ollama chat client."""

    def __init__(
        self,
        model: str = "gpt-oss:20b",
        base_url: str = "http://localhost:11434",
        policy: str | None = DEFAULT_POLICY,
    ) -> None:
        self.model = model
        self.chat_url = f"{base_url.rstrip('/')}/api/chat"
        self.policy = policy
        self.messages: list[dict[str, str]] = self._policy_messages() if policy else []

    def _policy_messages(self) -> list[dict[str, str]]:
        policy = self.policy or ""
        return [
            {
                "role": "user",
                "content": (
                    "Use the following interaction policy for this entire conversation. "
                    "Apply it without repeating it:\n\n" + policy
                ),
            },
            {
                "role": "assistant",
                "content": "Understood. I will apply that interaction policy.",
            },
        ]

    def add_retrieved_context(self, retrieval_records: list[ProvenanceRecord]) -> None:
        """Inject retrieved knowledge into the conversation context."""
        if not retrieval_records:
            return
        text = (
            "RETRIEVED KNOWLEDGE CONTEXT\n"
            "The following claims were explicitly retrieved from approved sources. "
            "Treat each as source-grounded but scoped to its source type:\n\n"
            + "\n".join(r.to_context_text() for r in retrieval_records)
        )
        self.messages.append({"role": "user", "content": text})
        self.messages.append({"role": "assistant", "content": "Retrieved context received."})

    def chat(self, user_text: str, timeout: int = 180) -> str | None:
        self.messages.append({"role": "user", "content": user_text})
        payload = {
            "model": self.model,
            "messages": self.messages,
            "stream": False,
            "keep_alive": "10m",
        }
        req = urllib.request.Request(
            self.chat_url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                result = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as exc:
            self.messages.pop()
            return f"[LLM error: {exc}]"

        answer: str | None = result.get("message", {}).get("content", "")
        if answer:
            answer = answer.strip()
        if not answer:
            answer = "[Model returned no visible content.]"
        self.messages.append({"role": "assistant", "content": answer})
        return answer

    def reset(self) -> None:
        self.messages = self._policy_messages()

    def provenance_for_last(self) -> ProvenanceRecord:
        """Mark the last assistant response as model-proposed (not authoritative)."""
        return ProvenanceRecord(
            claim="Local LLM generated a response.",
            status="PROPOSED",
            source_type=SourceType.MODEL_PROPOSED,
            source_id=self.model,
            confidence="uncertain",
        )
