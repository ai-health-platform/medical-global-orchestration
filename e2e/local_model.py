"""Essai volontaire du générateur local sans journaliser le texte des réponses."""
from scenarios import send, FLU, CAPITAL

answers = set()
for text in (FLU, "Qu'est-ce que le diabète ?", "Comment prévenir l'hypertension ?"):
    data = send(text,kind="answer")
    assert data["sources"] == [] and data["disclaimer_required"]
    assert not data["fallback"] and data["answer"].strip()
    assert "réponse de démonstration" not in data["answer"]
    answers.add(data["answer"])
assert len(answers)==3
assert send(CAPITAL,kind="answer")["fallback"]
print("3 réponses distinctes et repli hors domaine OK")
