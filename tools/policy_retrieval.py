from pathlib import Path

POLICY_PATH = Path(__file__).resolve().parent.parent / "data" / "sahulat_policies_faq.md"


def retrieve_policy(query: str) -> str:
    if not POLICY_PATH.exists():
        return "Policy document not found."

    text = POLICY_PATH.read_text(encoding="utf-8")
    sections = [s.strip() for s in text.split("\n## ") if s.strip()]
    keywords = [w.lower() for w in query.split() if len(w) > 3]

    scored: list[tuple[int, str]] = []
    for sec in sections:
        low = sec.lower()
        score = sum(1 for kw in keywords if kw in low)
        if score > 0:
            scored.append((score, sec))

    scored.sort(key=lambda x: x[0], reverse=True)
    if not scored:
        return text[:1500]
    return "\n\n---\n\n".join(sec for _, sec in scored[:2])