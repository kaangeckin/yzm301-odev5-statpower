"""System-1 fast clinical test-family classifier (TR & EN).

Strictly restricted to the 7 allowed labels:
  t2-indep, t-paired, anova-oneway, chi2-contingency, multireg-r2, ambiguous, unsupported

IMPORTANT: This module NEVER produces numbers (N, power, or effect size).
When confidence < 0.75 or label is ambiguous/unsupported, the agent asks
the researcher for clarification instead of guessing.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

ALLOWED_LABELS = (
    "t2-indep",
    "t-paired",
    "anova-oneway",
    "chi2-contingency",
    "multireg-r2",
    "ambiguous",
    "unsupported",
)

CONFIDENCE_THRESHOLD = 0.75


@dataclass(frozen=True)
class ClassificationResult:
    label: str
    confidence: float
    needs_clarification: bool
    rationale: str


_PATTERNS: Dict[str, List[Tuple[str, float]]] = {
    "t2-indep": [
        (r"\b(iki\s+bağımsız|bağımsız\s+iki|independent\s+means|two\s+independent|two\s+groups|iki\s+grup)\b", 0.65),
        (r"\b(ilaç\s+ve\s+plasebo|ilaç\s+ve\s+kontrol|plasebo|placebo|kontrol\s+grubu|control\s+group|tedavi\s+grubu|treatment\s+group)\b", 0.35),
        (r"\b(ortalama|ortalamalar|mean|means|fark|difference|cohen|d\s*=)\b", 0.20),
        (r"\b(t[\s-]?test\w*|t2-indep)\b", 0.25),
    ],
    "t-paired": [
        (r"\b(eşleştirilmiş|bağımlı\s+örneklem|paired|before\s+and\s+after|önce\s+ve\s+sonra|tedavi\s+öncesi.*sonrası|aynı\s+hastalar|same\s+patients)\b", 0.85),
        (r"\b(pre[\s-]?post|tekrarlı\s+ölçüm\s+iki)\b", 0.55),
    ],
    "anova-oneway": [
        (r"\b(anova|tek\s+yönlü\s+anova|one[\s-]?way\s+anova|üç\s+tedavi|üç\s+grup|dört\s+grup|three\s+groups|four\s+groups|3\s+tedavi|3\s+grup|birden\s+fazla\s+grup|multiple\s+groups)\b", 0.88),
        (r"\b(f\s*=\s*0\.\d+|f\s+test)\b", 0.25),
    ],
    "chi2-contingency": [
        (r"\b(ki[\s-]?kare|chi[\s-]?square|χ²|olumsallık|contingency|yanıt\s+oran|response\s+rate|oranlar|proportions|kategorik|categorical|2x2|çapraz\s+tablo)\b", 0.88),
    ],
    "multireg-r2": [
        (r"\b(çoklu\s+regresyon|multiple\s+regression|r²|r2|r\^2|risk\s+faktör|predictors|yordayıcı)\b", 0.88),
    ],
    "unsupported": [
        (r"\b(sağkalım|survival|kaplan[\s-]?meier|cox\s+regression|log[\s-]?rank|mann[\s-]?whitney|wilcoxon|roc\s+eğrisi|meta[\s-]?analiz|meta[\s-]?analysis)\b", 0.90),
    ],
}


def classify_question(text: str) -> ClassificationResult:
    """Classify a clinical question (Turkish or English) into one of the 7 labels."""
    q = text.replace("İ", "i").replace("I", "ı").lower().strip()
    if len(q) < 12:
        return ClassificationResult(
            label="ambiguous",
            confidence=0.30,
            needs_clarification=True,
            rationale="Soru çok kısa; çalışma tasarımı ve karşılaştırma türü belirsiz.",
        )

    scores: Dict[str, float] = {k: 0.0 for k in _PATTERNS}
    for label, rules in _PATTERNS.items():
        for pattern, weight in rules:
            if re.search(pattern, q):
                scores[label] += weight

    # Cap individual scores at 0.96 for realistic calibration
    capped = {k: min(0.96, v) for k, v in scores.items()}
    ranked = sorted(capped.items(), key=lambda kv: kv[1], reverse=True)
    best_label, best_score = ranked[0]
    second_label, second_score = ranked[1]

    # If no signal at all -> ambiguous
    if best_score < 0.35:
        return ClassificationResult(
            label="ambiguous",
            confidence=round(0.45 + best_score * 0.5, 2),
            needs_clarification=True,
            rationale="Çalışma tasarımı (grup sayısı, bağımlılık veya değişken tipi) metinden net çıkarılamadı.",
        )

    # If top two competing families are both strong -> ambiguous
    if second_score >= 0.55 and (best_score - second_score) < 0.25:
        return ClassificationResult(
            label="ambiguous",
            confidence=0.58,
            needs_clarification=True,
            rationale=f"'{best_label}' ve '{second_label}' arasında çakışan ipuçları var; doğrulama gerekli.",
        )

    confidence = round(best_score, 2)
    needs_clarification = (
        confidence < CONFIDENCE_THRESHOLD or best_label in ("ambiguous", "unsupported")
    )
    rationale = f"En yüksek eşleşme '{best_label}' (güven={confidence:.2f})."
    return ClassificationResult(
        label=best_label,
        confidence=confidence,
        needs_clarification=needs_clarification,
        rationale=rationale,
    )
