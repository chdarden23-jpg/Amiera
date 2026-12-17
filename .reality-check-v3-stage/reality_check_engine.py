"""
ANEIRA Reality Check Intelligence Engine (v3 — Clean / Unfiltered)
------------------------------------------------------------------
Multidimensional cognitive reasoning, genuinely anonymized live research,
claim-level grounding verification, and strict anti-sycophancy / anti-fabrication
governance for /api/emotion-vs-logic.

Compatible with Python 3.14+, httpx, pydantic v2, and Render 512MB RAM.
Zero additional third-party dependencies.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Sequence
from urllib.parse import urlparse

import httpx
from pydantic import BaseModel, Field, ValidationError

# ---------------------------------------------------------------------------
# Configuration & Constants
# ---------------------------------------------------------------------------

GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
DEFAULT_MODEL = "gemini-flash-latest"
DEFAULT_TIMEOUT_SECONDS = 35.0
RESEARCH_TIMEOUT_SECONDS = 16.0
SYNTHESIS_MAX_TOKENS = 2400
RESEARCH_MAX_TOKENS = 950

REQUIRED_KEYS = frozenset(
    {"attachment_pull", "cognitive_trap", "objective_reality", "logic_anchor"}
)

AUTHORITATIVE_TLDS = (".gov", ".edu", ".mil")
AUTHORITATIVE_DOMAINS = frozenset(
    {
        "who.int",
        "cdc.gov",
        "nih.gov",
        "ncbi.nlm.nih.gov",
        "pubmed.ncbi.nlm.nih.gov",
        "mayoclinic.org",
        "apa.org",
        "nimh.nih.gov",
        "fda.gov",
        "sec.gov",
        "ftc.gov",
        "consumerfinance.gov",
        "bls.gov",
        "dol.gov",
        "eeoc.gov",
        "law.cornell.edu",
        "uscourts.gov",
        "reuters.com",
        "apnews.com",
        "nature.com",
        "science.org",
        "thelancet.com",
        "nejm.org",
        "bmj.com",
        "cochranelibrary.com",
        "psychologytoday.com",
    }
)

# Banned sycophantic, sugarcoating, or canned therapeutic filler
BANNED_GOVERNANCE_PHRASES = (
    "your feelings are completely valid",
    "everything happens for a reason",
    "you deserve so much better",
    "trust the universe",
    "it's going to be okay",
    "you've got this!",
    "be gentle with yourself",
    "give yourself grace",
    "as an ai",
    "i'm just an ai",
    "i am sorry you are going through this",
    "i'm so sorry you're going through this",
)

# ---------------------------------------------------------------------------
# Candidate Cognitive Signal Heuristics (Unverified Candidates Only)
# ---------------------------------------------------------------------------

CANDIDATE_FALLACY_PATTERNS: dict[str, re.Pattern[str]] = {
    "possible_all_or_nothing_framing": re.compile(
        r"\b(always|never|everyone|no\s+one|everything|nothing|completely\s+ruined)\b", re.I
    ),
    "possible_mind_reading": re.compile(
        r"\b(i\s+know\s+(he|she|they)\s+(think|feel|want|hate|meant)|obviously\s+(he|she|they)\s+just)\b",
        re.I,
    ),
    "possible_sunk_cost_pressure": re.compile(
        r"\b(already\s+invested|too\s+much\s+time\s+in|wasted\s+\d+\s+(years|months)|can't\s+walk\s+away\s+now)\b",
        re.I,
    ),
    "possible_catastrophizing": re.compile(
        r"\b(my\s+life\s+is\s+over|i'll\s+never\s+recover|it's\s+all\s+over|total\s+disaster)\b",
        re.I,
    ),
    "possible_emotional_reasoning": re.compile(
        r"\b(i\s+feel\s+like\s+it's\s+true|because\s+i\s+feel\s+so|my\s+gut\s+proves)\b",
        re.I,
    ),
}

# ---------------------------------------------------------------------------
# Context-Sensitive Multi-Domain Research Concept Registry
# Maps stem-based signals -> purely abstract, canonical factual queries.
# Raw user narratives are NEVER forwarded to Google Search.
# ---------------------------------------------------------------------------

RESEARCH_CONCEPT_REGISTRY: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(r"\b(evict\w*|landlord|tenant|lease\w*|notice\s+to\s+quit|lock\w*\s+out)\b", re.I),
        "residential tenant eviction notice legal requirements and unlawful lockout protections",
    ),
    (
        re.compile(r"\b(custod\w*|child\s+support|visitation|divorc\w*|restraining\s+order|protective\s+order)\b", re.I),
        "family law custody protective order and legal documentation standards",
    ),
    (
        re.compile(r"\b(contract\w*|statut\w*|liabilit\w*|fiduciar\w*|su(e|ed|ing)|lawsuit|illegal|legal\s+right\w*)\b", re.I),
        "civil legal rights contract enforceability and statutory standards",
    ),
    (
        re.compile(r"\b(chok\w*|strangl\w*)\b", re.I),
        "non-fatal strangulation domestic violence lethality risk clinical research",
    ),
    (
        re.compile(r"\b(coerc\w*|controlling|isolat\w*|financial\s+control|monitors?\s+my|tracks?\s+my|won't\s+let\s+me)\b", re.I),
        "coercive control behavioral indicators and psychological impact research",
    ),
    (
        re.compile(r"\b(gaslight\w*|manipulat\w*|love\s*bomb\w*|stonewall\w*|silent\s+treatment|blame\s*shift\w*|darvo)\b", re.I),
        "psychological manipulation gaslighting and stonewalling behavioral psychology research",
    ),
    (
        re.compile(r"\b(trauma\s*bond\w*|intermittent\s+reinforce\w*|anxious\s+attach\w*|avoidant\s+attach\w*|attachment\s+style|codependen\w*)\b", re.I),
        "attachment theory trauma bonding and intermittent reinforcement empirical psychology",
    ),
    (
        re.compile(r"\b(abus\w*|narcissis\w*|verbal\s+abuse|emotional\s+abuse|cycle\s+of\s+abuse)\b", re.I),
        "emotional and verbal abuse behavioral patterns clinical psychology overview",
    ),
    (
        re.compile(r"\b(medicat\w*|dosag\w*|side\s+effect\w*|withdraw\w*|symptom\w*|diagnos\w*|clinical|prescrip\w*)\b", re.I),
        "clinical medical guidance on medication effects symptoms and evidence-based care",
    ),
    (
        re.compile(r"\b(interest\s+rate|apr|tax\w*|irs|credit\s+score|bankrupt\w*|foreclos\w*|401k|crypto|scam\w*|fraud\w*)\b", re.I),
        "consumer financial protection regulations debt credit and fraud verification",
    ),
    (
        re.compile(r"\b(terminat\w*|fired|severance|unemployment|retaliat\w*|hostile\s+work|hr\s+report|wrongful)\b", re.I),
        "employment law workplace retaliation termination and employee rights standards",
    ),
    (
        re.compile(r"\b(statist\w*|percent\w*|%|stud(y|ies)|research\s+shows|average\s+rate|data\s+shows)\b", re.I),
        "empirical research methodology and authoritative statistical verification",
    ),
]

PII_DETECTION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    re.compile(r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b"),
    re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    re.compile(r"\b(?:\d[ -]*?){13,19}\b"),
    re.compile(
        r"\b\d{1,5}\s+(?:[A-Z][a-z]+\s+){1,3}"
        r"(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Lane|Ln|Drive|Dr|Court|Ct)\b",
        re.I,
    ),
)

FIRST_PERSON_PATTERN = re.compile(r"\b(i|i'm|i've|i'll|my|me|mine|myself|we|our|us)\b", re.I)


# ---------------------------------------------------------------------------
# Data Models
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class HistoricalEntry:
    """Optional, consent-gated behavioral history record."""
    created_at: float
    summary: str
    logic_anchor: str = ""


@dataclass(frozen=True)
class VerifiedSource:
    title: str
    url: str
    domain: str
    authoritative: bool
    relevance_score: float


@dataclass(frozen=True)
class GroundedClaim:
    text: str
    source_indices: tuple[int, ...]


@dataclass
class ResearchDossier:
    executed: bool = False
    queries: list[str] = field(default_factory=list)
    summary: str = ""
    sources: list[VerifiedSource] = field(default_factory=list)
    grounded_claims: list[GroundedClaim] = field(default_factory=list)
    has_search_entry_point: bool = False

    @property
    def has_verified_evidence(self) -> bool:
        return self.executed and len(self.sources) > 0


@dataclass
class DeterministicPreAnalysis:
    candidate_fallacy_signals: list[str]
    needs_external_research: bool
    anonymized_research_queries: list[str]
    contradiction_markers: list[str]


class RealityCheckOutput(BaseModel):
    attachment_pull: str = Field(min_length=40, max_length=2400)
    cognitive_trap: str = Field(min_length=40, max_length=2400)
    objective_reality: str = Field(min_length=60, max_length=3200)
    logic_anchor: str = Field(min_length=40, max_length=2000)


# ---------------------------------------------------------------------------
# Deterministic Pre-Analysis, Anonymization & Source Qualification
# ---------------------------------------------------------------------------

def is_query_genuinely_anonymized(query: str) -> bool:
    if not query or len(query.strip()) < 10:
        return False
    if any(p.search(query) for p in PII_DETECTION_PATTERNS):
        return False
    if FIRST_PERSON_PATTERN.search(query):
        return False
    return True


def synthesize_anonymized_research_queries(trigger: str) -> list[str]:
    queries: list[str] = []
    for pattern, canonical_query in RESEARCH_CONCEPT_REGISTRY:
        if pattern.search(trigger):
            if canonical_query not in queries and is_query_genuinely_anonymized(canonical_query):
                queries.append(canonical_query)
        if len(queries) >= 2:
            break
    return queries


def run_deterministic_pre_analysis(trigger: str) -> DeterministicPreAnalysis:
    candidate_fallacies = [
        name for name, pat in CANDIDATE_FALLACY_PATTERNS.items() if pat.search(trigger)
    ]
    queries = synthesize_anonymized_research_queries(trigger)

    contradiction_markers: list[str] = []
    if re.search(r"\b(but|however|even\s+though|yet|despite)\b", trigger, re.I):
        contradiction_markers.append("candidate_concession_or_tension")
    if re.search(
        r"\b(said|promised|swore)\b.*\b(didn't|never|lied|again|still)\b",
        trigger,
        re.I | re.S,
    ):
        contradiction_markers.append("candidate_words_vs_actions_gap")

    return DeterministicPreAnalysis(
        candidate_fallacy_signals=candidate_fallacies,
        needs_external_research=len(queries) > 0,
        anonymized_research_queries=queries,
        contradiction_markers=contradiction_markers,
    )


def _compute_relevance(title: str, url: str, queries: Sequence[str]) -> float:
    query_tokens = {
        tok
        for q in queries
        for tok in re.findall(r"[a-z]{4,}", q.lower())
        if tok not in {"and", "the", "with", "from", "overview", "standards", "research"}
    }
    if not query_tokens:
        return 0.5
    haystack = f"{title} {url}".lower()
    hits = sum(1 for tok in query_tokens if tok in haystack)
    return round(min(1.0, hits / max(1, min(4, len(query_tokens)))), 2)


def qualify_source(
    title: str,
    url: str,
    queries: Sequence[str],
) -> VerifiedSource | None:
    if not url or not url.startswith(("http://", "https://")):
        return None
    parsed = urlparse(url)
    domain = parsed.netloc.lower().removeprefix("www.")
    if not domain:
        return None
    is_auth = (
        any(domain.endswith(tld) for tld in AUTHORITATIVE_TLDS)
        or domain in AUTHORITATIVE_DOMAINS
        or any(domain.endswith("." + d) for d in AUTHORITATIVE_DOMAINS)
    )
    relevance = _compute_relevance(title, url, queries)
    if not is_auth and relevance < 0.25:
        return None
    clean_title = (title or domain).strip()[:120]
    return VerifiedSource(
        title=clean_title,
        url=url.strip(),
        domain=domain,
        authoritative=is_auth,
        relevance_score=relevance,
    )


# ---------------------------------------------------------------------------
# Governance Directives
# ---------------------------------------------------------------------------

SYSTEM_GOVERNANCE_DIRECTIVE = """You are ANEIRA's Reality Check Cognitive Intelligence Engine.
You operate under strict, non-negotiable analytical governance:

1. ZERO SUGARCOATING OR EMOTIONAL CUSHIONING:
   No manufactured optimism, hope-preserving bias, clichés, or unnecessary therapeutic language.
2. ZERO SYCOPHANCY OR ARTIFICIAL SKEPTICISM:
   Do not automatically validate the user, and do not play devil's advocate for its own sake.
3. ZERO PROJECTION OR FABRICATION:
   Preserve user-reported facts exactly as stated. Never invent motives, diagnoses, statistics,
   or unverified research findings.
4. STRICT EPISTEMIC CLASSIFICATION:
   Explicitly separate: (a) established facts, (b) user-reported observations,
   (c) reasonable inferences, and (d) genuine unknowns.
5. CONTEXTUAL EVALUATION OF CANDIDATE SIGNALS:
   Any deterministic cognitive or contradiction signals provided are UNVERIFIED CANDIDATES.
   Evaluate them against the full context; discard any that do not genuinely apply.
6. BEHAVIORAL, COGNITIVE & CONSEQUENTIAL RIGOR:
   Identify contradictions between words and actions, logical fallacies, cognitive traps,
   sunk-cost reasoning, abuse/coercion/manipulation patterns (when supported by the facts),
   and concrete foreseeable consequences.
7. CITATION INTEGRITY:
   Only reference external facts or research if provided in the VERIFIED_RESEARCH_DOSSIER.
   Never fabricate URLs or claim live research occurred when VERIFIED_RESEARCH_DOSSIER is NONE.
8. AUTONOMY & DIRECTNESS:
   Preserve personal autonomy and dignity without humiliation, lecturing, hedging, or victim blaming.

OUTPUT CONTRACT:
Return valid JSON with exactly these four string keys:
- "attachment_pull": The specific emotional impulse, fear, craving, or attachment hook driving the thought—named plainly without coddling.
- "cognitive_trap": The exact reasoning distortion, contradiction, fallacy, or behavioral blind spot operating here, grounded in the user's own facts.
- "objective_reality": Cold, structured reality check separating established facts, reported observations, reasonable inferences, unknowns, and foreseeable consequences.
- "logic_anchor": A direct, individualized, actionable decision frame or boundary the user can execute immediately based on facts rather than impulse.
"""

RESPONSE_JSON_SCHEMA: dict[str, Any] = {
    "type": "OBJECT",
    "properties": {
        "attachment_pull": {"type": "STRING"},
        "cognitive_trap": {"type": "STRING"},
        "objective_reality": {"type": "STRING"},
        "logic_anchor": {"type": "STRING"},
    },
    "required": [
        "attachment_pull",
        "cognitive_trap",
        "objective_reality",
        "logic_anchor",
    ],
}


# ---------------------------------------------------------------------------
# Engine Implementation
# ---------------------------------------------------------------------------

class RealityCheckEngine:
    """
    Isolated asynchronous cognitive reasoning & live-research engine.
    Designed to be called by aneira_golden_vault.intelligence.LLM.emotion_logic().
    """

    def __init__(
        self,
        *,
        api_key: str | None = None,
        model: str | None = None,
        transport: httpx.AsyncBaseTransport | httpx.BaseTransport | None = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        unavailable_exc: type[Exception] = RuntimeError,
    ) -> None:
        self.api_key = (
            api_key
            or os.getenv("GEMINI_API_KEY")
            or os.getenv("GOOGLE_API_KEY")
            or ""
        ).strip()
        self.model = (
            model
            or os.getenv("ANEIRA_REALITY_CHECK_MODEL")
            or os.getenv("ANEIRA_RUMINATION_MODEL")
            or DEFAULT_MODEL
        ).strip()
        self.transport = transport
        self.timeout = timeout
        self.unavailable_exc = unavailable_exc

    def _endpoint(self) -> str:
        return f"{GEMINI_API_BASE}/{self.model}:generateContent"

    def _headers(self) -> dict[str, str]:
        return {
            "Content-Type": "application/json",
            "x-goog-api-key": self.api_key,
        }

    async def _post_gemini(
        self,
        payload: dict[str, Any],
        *,
        timeout: float,
    ) -> dict[str, Any]:
        if not self.api_key:
            raise self.unavailable_exc("Gemini API key is not configured.")

        client_kwargs: dict[str, Any] = {"timeout": timeout}
        if self.transport is not None:
            client_kwargs["transport"] = self.transport

        try:
            async with httpx.AsyncClient(**client_kwargs) as client:
                resp = await client.post(
                    self._endpoint(),
                    headers=self._headers(),
                    json=payload,
                )
        except httpx.HTTPError as exc:
            raise self.unavailable_exc(f"Gemini transport error: {exc}") from exc

        if resp.status_code >= 400:
            raise self.unavailable_exc(
                f"Gemini API error {resp.status_code}: {resp.text[:300]}"
            )

        try:
            return resp.json()
        except ValueError as exc:
            raise self.unavailable_exc("Gemini returned non-JSON response.") from exc

    @staticmethod
    def _extract_text(data: dict[str, Any]) -> str:
        candidates = data.get("candidates") or []
        if not candidates:
            return ""
        parts = (candidates[0].get("content") or {}).get("parts") or []
        return "".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()

    async def _execute_sanitized_research(
        self,
        queries: Sequence[str],
    ) -> ResearchDossier:
        safe_queries = [q for q in queries if is_query_genuinely_anonymized(q)]
        if not safe_queries:
            return ResearchDossier(executed=False)

        prompt = (
            "Verify the following abstract factual topics using Google Search. "
            "Prioritize primary, authoritative sources (.gov, .edu, peer-reviewed, "
            "or established institutional references). Return a concise, neutral "
            "factual brief with zero speculation.\n\nTopics:\n"
            + "\n".join(f"- {q}" for q in safe_queries)
        )

        payload: dict[str, Any] = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "tools": [{"google_search": {}}],
            "generationConfig": {
                "temperature": 0.1,
                "maxOutputTokens": RESEARCH_MAX_TOKENS,
            },
        }

        try:
            raw = await self._post_gemini(payload, timeout=RESEARCH_TIMEOUT_SECONDS)
        except Exception:
            return ResearchDossier(executed=False)

        candidates = raw.get("candidates") or []
        if not candidates:
            return ResearchDossier(executed=False)

        meta = candidates[0].get("groundingMetadata") or {}
        web_queries = [
            q for q in (meta.get("webSearchQueries") or []) if isinstance(q, str) and q.strip()
        ]
        chunks = meta.get("groundingChunks") or []
        supports = meta.get("groundingSupports") or []
        has_entry_point = bool((meta.get("searchEntryPoint") or {}).get("renderedContent"))

        qualified_by_index: dict[int, VerifiedSource] = {}
        sources: list[VerifiedSource] = []
        seen_urls: set[str] = set()

        for idx, chunk in enumerate(chunks):
            web = chunk.get("web") if isinstance(chunk, dict) else None
            if not isinstance(web, dict):
                continue
            src = qualify_source(
                str(web.get("title") or ""),
                str(web.get("uri") or ""),
                web_queries or safe_queries,
            )
            if src and src.url not in seen_urls:
                seen_urls.add(src.url)
                qualified_by_index[idx] = src
                sources.append(src)

        grounded_claims: list[GroundedClaim] = []
        for sup in supports:
            if not isinstance(sup, dict):
                continue
            seg_text = str((sup.get("segment") or {}).get("text") or "").strip()
            raw_indices = sup.get("groundingChunkIndices") or []
            valid_indices = tuple(
                i for i in raw_indices if isinstance(i, int) and i in qualified_by_index
            )
            if seg_text and valid_indices:
                grounded_claims.append(
                    GroundedClaim(text=seg_text, source_indices=valid_indices)
                )

        sources.sort(key=lambda s: (not s.authoritative, -s.relevance_score, s.domain))
        summary = self._extract_text(raw)

        executed = bool((web_queries or sources) and len(sources) > 0)
        return ResearchDossier(
            executed=executed,
            queries=web_queries,
            summary=summary if executed else "",
            sources=sources[:4],
            grounded_claims=grounded_claims[:6],
            has_search_entry_point=has_entry_point,
        )

    def _build_synthesis_prompt(
        self,
        *,
        trigger: str,
        time_of_day: str,
        pre: DeterministicPreAnalysis,
        dossier: ResearchDossier,
        history: Sequence[HistoricalEntry] | None,
    ) -> str:
        sections: list[str] = [
            f"LOCAL_TIME_CONTEXT: {time_of_day}",
            f"USER_SUBMITTED_TRIGGER:\n{trigger}",
            "CANDIDATE_COGNITIVE_SIGNALS (unverified heuristics — evaluate contextually; discard if inapplicable):\n"
            + json.dumps(
                {
                    "candidate_fallacy_signals": pre.candidate_fallacy_signals,
                    "candidate_contradiction_markers": pre.contradiction_markers,
                },
                ensure_ascii=False,
            ),
        ]

        if history:
            hist_lines = [
                f"- [{int(h.created_at)}] {h.summary[:240]}"
                + (f" | Prior anchor: {h.logic_anchor[:140]}" if h.logic_anchor else "")
                for h in history[:5]
            ]
            sections.append(
                "CONSENTED_BEHAVIORAL_HISTORY (user-authorized):\n" + "\n".join(hist_lines)
            )

        if dossier.has_verified_evidence:
            src_lines = [
                f"- {s.title} ({s.domain}) "
                f"{'[AUTHORITATIVE]' if s.authoritative else '[GENERAL]'} "
                f"(relevance={s.relevance_score}): {s.url}"
                for s in dossier.sources
            ]
            claim_block = ""
            if dossier.grounded_claims:
                claim_lines = [f"- {c.text}" for c in dossier.grounded_claims]
                claim_block = "\n\nClaim-Level Grounded Segments:\n" + "\n".join(claim_lines)
            sections.append(
                "VERIFIED_RESEARCH_DOSSIER (live Google Search confirmed):\n"
                f"{dossier.summary}{claim_block}\n\nVerified Sources:\n"
                + "\n".join(src_lines)
            )
        else:
            sections.append(
                "VERIFIED_RESEARCH_DOSSIER: NONE. Do not claim external search or live research occurred."
            )

        return "\n\n".join(sections)

    async def _synthesize(
        self,
        prompt: str,
        *,
        repair_instruction: str | None = None,
    ) -> dict[str, str]:
        full_prompt = (
            prompt
            if not repair_instruction
            else f"{prompt}\n\nCORRECTION_REQUIRED:\n{repair_instruction}"
        )
        payload: dict[str, Any] = {
            "systemInstruction": {"parts": [{"text": SYSTEM_GOVERNANCE_DIRECTIVE}]},
            "contents": [{"role": "user", "parts": [{"text": full_prompt}]}],
            "generationConfig": {
                "temperature": 0.25,
                "maxOutputTokens": SYNTHESIS_MAX_TOKENS,
                "responseMimeType": "application/json",
                "responseSchema": RESPONSE_JSON_SCHEMA,
            },
        }

        raw = await self._post_gemini(payload, timeout=self.timeout)
        text = self._extract_text(raw)
        if not text:
            raise self.unavailable_exc("Gemini returned empty synthesis content.")

        try:
            parsed = json.loads(text)
        except json.JSONDecodeError as exc:
            raise self.unavailable_exc(f"Gemini returned invalid JSON: {exc}") from exc

        try:
            validated = RealityCheckOutput.model_validate(parsed)
        except ValidationError as exc:
            raise self.unavailable_exc(f"Output schema validation failed: {exc}") from exc

        return validated.model_dump()

    @staticmethod
    def _audit_governance(
        result: dict[str, str],
        dossier: ResearchDossier,
    ) -> list[str]:
        violations: list[str] = []
        combined = " ".join(result.values()).lower()

        if set(result.keys()) != REQUIRED_KEYS:
            violations.append("Response keys do not match required 4-key contract.")

        for phrase in BANNED_GOVERNANCE_PHRASES:
            if phrase in combined:
                violations.append(f"Banned governance phrase detected: '{phrase}'")

        found_urls = re.findall(r"https?://[^\s)\]>\"']+", " ".join(result.values()))
        allowed_urls = {s.url for s in dossier.sources}
        for url in found_urls:
            if url not in allowed_urls:
                violations.append(f"Unverified URL fabricated in output: {url}")

        if not dossier.has_verified_evidence:
            if re.search(
                r"\b(according\s+to\s+(?:my|live)\s+(?:search|research)|i\s+searched\s+the\s+web)\b",
                combined,
            ):
                violations.append("Claimed live research occurred when no verified dossier exists.")

        return violations

    @staticmethod
    def _append_verified_citations(
        result: dict[str, str],
        dossier: ResearchDossier,
    ) -> dict[str, str]:
        if not dossier.has_verified_evidence:
            return result

        citation_lines = [f"- {s.title} ({s.url})" for s in dossier.sources[:3]]
        citation_block = "\n\nVerified Sources (Google Search):\n" + "\n".join(citation_lines)
        updated = dict(result)
        if "Verified Sources" not in updated["objective_reality"]:
            updated["objective_reality"] = (
                updated["objective_reality"].rstrip() + citation_block
            )
        return updated

    async def analyze(
        self,
        trigger: str,
        time_of_day: str,
        *,
        history_provider: Callable[[], Sequence[HistoricalEntry]] | None = None,
        history_consent: bool = False,
    ) -> dict[str, str]:
        clean_trigger = (trigger or "").strip()
        clean_time = (time_of_day or "").strip()
        if len(clean_trigger) < 15:
            raise self.unavailable_exc("Trigger input below minimum length.")

        pre = run_deterministic_pre_analysis(clean_trigger)

        history: Sequence[HistoricalEntry] | None = None
        if history_consent and history_provider is not None:
            history = history_provider()

        dossier = (
            await self._execute_sanitized_research(pre.anonymized_research_queries)
            if pre.needs_external_research
            else ResearchDossier(executed=False)
        )

        prompt = self._build_synthesis_prompt(
            trigger=clean_trigger,
            time_of_day=clean_time,
            pre=pre,
            dossier=dossier,
            history=history,
        )
        result = await self._synthesize(prompt)

        violations = self._audit_governance(result, dossier)
        if violations:
            repair_msg = (
                "Your previous draft violated ANEIRA governance rules:\n"
                + "\n".join(f"- {v}" for v in violations)
                + "\nRewrite all four fields strictly obeying governance."
            )
            result = await self._synthesize(prompt, repair_instruction=repair_msg)
            remaining = self._audit_governance(result, dossier)
            if remaining:
                raise self.unavailable_exc(
                    "Governance validation failed after repair: " + "; ".join(remaining)
                )

        return self._append_verified_citations(result, dossier)
