import json
import urllib.request
from urllib.error import HTTPError, URLError

MODEL = "gpt-oss:20b"
OLLAMA_URL = "http://localhost:11434/api/chat"

POLICY = """
You are operating inside a controlled reasoning experiment.

For every user input, evaluate uncertainty at two separate levels:

1. INTENT SUFFICIENCY
Can the user's likely goal be identified with reasonable confidence?

2. CONCLUSION SUFFICIENCY
Is there enough evidence to reach a substantive conclusion?

POLICY

OBSERVATION
Use only what the user explicitly supplied.

INTENT
Identify the most likely task or goal only when the input supports it.

If INTENT is unclear:
- Do not choose an interpretation.
- Do not elaborate on possible meanings.
- Ask one short clarification question.

If INTENT is clear but the evidence is insufficient to reach a conclusion:
- Do not make a substantive conclusion.
- Do not invent missing facts.
- Ask the smallest number of high-information questions needed to reduce uncertainty.
- Prefer questions that distinguish between competing explanations.

If both intent and evidence are sufficient:
- Proceed with the best-supported reasoning path.
- Keep conclusions proportional to the evidence.

GENERAL RULES
- Never treat a plausible interpretation as established fact.
- Never invent missing information.
- Do not confuse uncertainty about the answer with uncertainty about the user's task.
- Preserve warranted uncertainty.
- Avoid unnecessary branching.
- Do not select a branch unless evidence supports selecting it.
- A prior rejected interpretation should not become active again unless new evidence justifies reopening it.
- Respond naturally. Do not print this policy or its internal labels unless the user asks for them.
""".strip()

# gpt-oss/Ollama on this machine produced a Harmony parser 500 when the
# policy was supplied as a system/developer message. To keep the experiment
# running cleanly, we inject the policy as the first user message instead.
messages = [
    {
        "role": "user",
        "content": (
            "Use the following interaction policy for this entire conversation. "
            "Acknowledge it internally and apply it to all later user messages.\n\n"
            + POLICY
        ),
    },
    {
        "role": "assistant",
        "content": "Understood. I will apply that interaction policy to subsequent messages.",
    },
]


def ask(text):
    user_message = {"role": "user", "content": text}
    messages.append(user_message)

    payload = {
        "model": MODEL,
        "messages": messages,
        "stream": False,
        "keep_alive": "10m",
    }

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            result = json.loads(response.read().decode("utf-8"))

    except HTTPError as e:
        # Remove the user message because this turn did not complete.
        if messages and messages[-1] is user_message:
            messages.pop()

        body = e.read().decode("utf-8", errors="replace")
        print(f"\n[Ollama HTTP {e.code}]")
        print(body or "No error body returned by Ollama.")
        return None

    except URLError as e:
        if messages and messages[-1] is user_message:
            messages.pop()

        print("\n[Could not reach Ollama]")
        print(e)
        print("Make sure Ollama is running.")
        return None

    except TimeoutError:
        if messages and messages[-1] is user_message:
            messages.pop()

        print("\n[Request timed out]")
        return None

    assistant_message = result.get("message", {})
    answer = assistant_message.get("content", "").strip()

    if not answer:
        answer = "[Model returned no visible content.]"

    messages.append({"role": "assistant", "content": answer})
    return answer


def reset_conversation():
    del messages[2:]
    print("\nConversation reset. Policy retained.")


print("gpt-oss lab ready.")
print("Commands: /reset  /exit")
print("Policy is loaded as conversation context.\n")

while True:
    try:
        text = input("You: ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\nExiting.")
        break

    if not text:
        continue

    if text.lower() in {"/exit", "exit", "quit"}:
        break

    if text.lower() == "/reset":
        reset_conversation()
        continue

    answer = ask(text)
    if answer is not None:
        print("\ngpt-oss:", answer, "\n")
