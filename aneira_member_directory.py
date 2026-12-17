"""Private natural-language navigation for the existing ANEIRA member tools.

No member query is saved, logged, or sent to a model or external service.
The catalog contains only application-controlled destinations and descriptions.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from inspect import isawaitable
import math
import json
import re
import unicodedata

from fastapi import APIRouter, HTTPException, Request


@dataclass(frozen=True)
class Destination:
    id: str
    title: str
    url: str
    description: str
    examples: tuple[str, ...]
    parent: str | None = None


def _entry(key, title, url, description, examples, parent=None):
    return Destination(key, title, url, description, tuple(examples.split("|")), parent)


# Paths verified against the application installers, live route definitions,
# and existing rendered UI. Subtools without individual routes point to their
# verified hub; the description identifies the in-hub control.
CATALOG = (
    _entry("checkin", "Daily Check-In", "/dashboard/daily-check-in", "Record how you feel today and get your Daily Mirror and Grounding Affirmation.", "log how i feel today|report sleep energy stress and clarity|daily mood check in|feelings focus physical wellbeing"),
    _entry("mirror", "Daily Mirror & Grounding Affirmation", "/dashboard/daily-check-in", "Complete Daily Check-In to see your personalized reflection and affirmation.", "read what my sleep and feelings say about today|get my grounding affirmation|daily mirror", "checkin"),
    _entry("routines", "Daily Routines And Check-Offs", "/daily-routines", "Create and manage routines or mark an activity done today.", "put structure in my day|organize my day|organize recurring tasks|morning or bedtime routine|daily checklist|remember what i need to do|build better habits"),
    _entry("checkoff", "Daily Check-Off", "/daily-routines", "Find Daily Check-Off in Daily Routines to mark your routine items done.", "tick an item i completed|mark a habit as done today|check off my daily tasks|record routine completion", "routines"),
    _entry("goals", "My Goals & Progress", "/goals", "Set goals, track progress, and review your next steps.", "set a goal and track it|set personal milestones|reach a milestone|follow through on something i want to achieve|habit goals and accountability|organize my tasks and hit a target"),
    _entry("diary", "Daily Reflection Diary", "/daily-reflections", "Write a daily reflection in a private, non-conversational diary.", "look back on my day|write in a private diary|evening reflection on what went well|record what i want to set down"),
    _entry("patterns", "Pattern Tracking", "/dashboard/check-in-patterns", "Review changes and relationships in your recorded Daily Check-Ins.", "see trends in my moods over time|compare sleep and energy over weeks|understand what is affecting my stress|download checkin report|view my patterns"),
    _entry("breathing", "Breathing Bubble", "/breathing-bubble", "Follow the interactive Breathing Bubble with affirmations.", "inhale and exhale|breathing exercises|slow my breathing|calm down with a breathing bubble|interactive breathing affirmations"),
    _entry("sleep", "Sleep Suite / Soundscapes", "/sleep-suite", "Browse soundscapes to rest, refocus, or fall asleep.", "can't fall asleep|cannot get to sleep|keep waking up at night|insomnia|help me drift off|relaxing background sounds|soundscape mixer"),
    _entry("sleep-mixer", "Soundscape Mixer", "/sleep-suite", "Open Sleep Suite to layer soundscapes and adjust their levels.", "mix ambient sounds|combine two sleep sounds|adjust background audio levels|save an audio mix", "sleep"),
    _entry("affirmations", "Affirmations", "/affirmations", "Generate and revisit personalized affirmations.", "make a personalized affirmation|something i can tell myself|i am statements|positive affirmations"),
    _entry("affirmation-vault", "Saved Affirmations", "/affirmations", "Open the affirmation vault from Affirmations to revisit saved statements.", "find the affirmation i saved|affirmation vault|favorite grounding statement", "affirmations"),
    _entry("sessions", "Sessions Hub", "/interactive-journaling", "Choose a Freestyle, Guided, or Gratitude Journaling session.", "choose a journal style|journaling options|writing tools|sessions hub"),
    _entry("freestyle", "Freestyle Journaling", "/interactive-journaling", "Choose Freestyle Journaling for a back-and-forth conversation with ANEIRA.", "a journal that talks back|a journal that writes back|an app that writes back when I let it all out|talk to someone and get a reply|chat about what is on my mind|express thoughts conversationally|want to write without prompts and get responses", "sessions"),
    _entry("guided", "Guided Journaling", "/interactive-journaling", "Choose Guided Journaling for a writing prompt based on a topic you select.", "question to help me start writing|journal about a specific topic|writing prompts about a decision|use my daily check in for a journal prompt", "sessions"),
    _entry("gratitude", "Gratitude Journaling", "/interactive-journaling", "Choose Gratitude Journaling to write in response to a gratitude question.", "write about something i appreciate|gratitude prompt|reflect on what i am thankful for|choose a gratitude question for me", "sessions"),
    _entry("journal-history", "Journal History", "/interactive-journaling#history-toggle", "Open Sessions to revisit previously saved journals.", "look up my old journal conversation|get back to saved journals|find previous freestyle guided gratitude entries", "sessions"),
    _entry("rumination", "Rumination Hub", "/rumination-hub", "Choose a way to interrupt or work through a repeating thought.", "can't stop overthinking|thought loop|mind keeps going over the same thing|stop replaying an argument|ruminating over and over"),
    _entry("shuffle", "Cognitive Shuffle", "/rumination-hub#panel-shuffle", "Use Cognitive Shuffle in the Rumination Hub to redirect attention with spoken objects.", "spoken random objects|distract from a repeating thought|picture random words|quickly switch attention away from ruminating", "rumination"),
    _entry("rumination-reflection", "Guided Reflection", "/rumination-hub#panel-reflection", "Select Guided Reflection to work through a repeating thought and choose a next step.", "write down a recurring thought|work through a loop and make a plan|what can i do about the thing i keep replaying", "rumination"),
    _entry("logic", "Emotion vs. Logic", "/emotion-vs-logic", "Use True Reality Check to separate what you feel from what the evidence shows.", "give me a reality check|do the facts match my feelings|is my reaction logical|help me separate emotion and logic|i need an honest take on this thought"),
    _entry("disengagement", "Disengagement Chamber", "/disengagement-chamber", "Choose an exercise for urges, emotional detachment, boundaries, or self-direction.", "stop reaching out to an unhealthy attachment|let go of someone i keep returning to|emotional disengagement|break trauma bond"),
    _entry("acute-urge", "Acute Urge", "/disengagement-chamber", "Choose Acute Urge in the Disengagement Chamber for a strong urge to act.", "don't text my ex|fighting the urge to contact someone|about to break no contact|resist calling them", "disengagement"),
    _entry("loop-interrupt", "Rumination Interrupt", "/disengagement-chamber", "Choose Rumination Interrupt in the Disengagement Chamber.", "interrupt a relationship thought loop|stop looping over my ex|end an attachment rumination spiral", "disengagement"),
    _entry("withdrawal", "Emotional Withdrawal", "/disengagement-chamber", "Choose Emotional Withdrawal in the Disengagement Chamber.", "feel withdrawal from someone|miss unhealthy relationship|withdrawal after going no contact", "disengagement"),
    _entry("reconnection", "Reality Reconnection", "/disengagement-chamber", "Choose Reality Reconnection in the Disengagement Chamber.", "remember what actually happened in the relationship|stop romanticizing my ex|reconnect to what was real", "disengagement"),
    _entry("boundary", "Boundary Reinforcement", "/disengagement-chamber", "Choose Boundary Reinforcement in the Disengagement Chamber.", "hold my boundary|want to stop backtracking on boundaries|keep a limit I set", "disengagement"),
    _entry("agency", "Identity & Agency", "/disengagement-chamber", "Choose Identity & Agency in the Disengagement Chamber.", "rebuild who i am after the relationship|take back my sense of self|feel like myself after loss of identity", "disengagement"),
    _entry("grief", "Grief Hub", "/grief-hub", "Find chapters, exercises, and assessments for processing a loss.", "someone died and i am grieving|process loss or bereavement|cope with grief after losing someone|deal with loss|someone i love passed away"),
    _entry("grief-chapters", "Grief Hub Chapters", "/grief-hub", "Open the Grief Hub chapters and resume your reading.", "find a chapter on grief|read about mourning|grief course reading chapters", "grief"),
    _entry("grief-tools", "Grief Hub Tools", "/grief-hub", "Open the Grief Hub exercises to work on what you need today.", "exercises for grief waves|grief tool or a grounding exercise for grief|grief wave", "grief"),
    _entry("grief-assessments", "Grief Hub Assessments", "/grief-hub", "Open Grief Hub assessments to reflect on your experience of loss.", "grief questionnaire|assess grief|loss assessment", "grief"),
    _entry("grief-vault", "Grief Hub Vault", "/grief-hub", "Find your saved Grief Hub material in its vault.", "saved grief entries or exercises|my grief vault", "grief"),
    _entry("dv", "Domestic Violence Hub", "/dv-hub/", "Find relationship-harm education, reflections, and assessments.", "learn about abusive relationships|emotional abuse or coercive control|support after domestic violence|recognize controlling behavior"),
    _entry("dv-goals", "Domestic Violence Hub Goals", "/dv-hub/goals", "Open the private goal tracker within the Domestic Violence Hub.", "dv hub goals|domestic abuse recovery goals|set a personal milestone after abuse", "dv"),
    _entry("education", "Education Center", "/education/", "Read educational chapters on relationship patterns and abuse.", "learn about types of abuse|read about manipulation and coercion|educational relationship chapters", "dv"),
    _entry("emotions", "Emotions", "/emotions/", "Explore the emotions resources in the Domestic Violence Hub.", "identify feelings in a difficult relationship|understand emotions after abuse|domestic violence emotions resources", "dv"),
    _entry("assessments", "Relationship Assessments", "/assessments/", "Choose an existing assessment in the Domestic Violence Hub.", "questionnaire about abusive relationship|assess relationship patterns|domestic violence assessments", "dv"),
    _entry("journal-studio", "Domestic Violence Journal Studio", "/journal-studio/", "Open the existing Journal Studio for structured writing.", "domestic violence journal studio|write a guided journal about abuse|private recovery journal studio", "dv"),
    _entry("triggered", "Triggered Recovery Studio", "/recovery-studio/triggered", "Open Triggered in the Recovery Studio for its available practices.", "triggered recovery studio|i feel triggered by a memory|exercises for a trigger after abuse", "dv"),
    _entry("dv-affirmations", "Recovery Studio Affirmations", "/recovery-studio/affirmations/", "Open the affirmations designed for the Recovery Studio.", "affirmations after abuse|domestic violence affirmations|recovery studio affirmations", "dv"),
    _entry("stillness", "The Stillness Key", "/stillness-key", "Open the Stillness Key and choose an available audio or visual practice.", "the stillness key|guided acoustic stillness practices|resonance frequency breathing and sensory practice"),
    _entry("stillness-resonance", "Resonance Frequency", "/stillness-key#rf", "Choose the resonance-frequency practice in The Stillness Key.", "resonance breathing|resonance frequency in stillness key", "stillness"),
    _entry("stillness-visual", "Trigeminal Visual", "/stillness-key#tv", "Find the trigeminal visual practice in The Stillness Key.", "trigeminal visual|stillness key visual reset", "stillness"),
    _entry("stillness-interoceptive", "Interoceptive Limbic Entry", "/stillness-key#il", "Find Interoceptive Limbic Entry in The Stillness Key.", "interoception practice|limbic entry|stillness key body sensations", "stillness"),
    _entry("stillness-sleep", "Sleep Slow Wave", "/stillness-key#sw", "Find Sleep Slow Wave in The Stillness Key.", "sleep slow wave practice|stillness key sleep architecture", "stillness"),
    _entry("betrayal", "Betrayal Recovery", "/betrayal-recovery", "Explore the existing recovery practices for the effects of betrayal.", "betrayed by someone i trusted|deal with infidelity|recover from betrayal and heartbreak", None),
    _entry("home", "Member Home", "/dashboard/", "Return to your ANEIRA member home.", "go back home|main menu|member dashboard"),
)

ACCOUNT_SECTIONS = (
    _entry("profile", "Personal Profile", "#account-profile", "Manage your personal information and registered sign-in details.", "change my name or email|change preferred name|personal profile|edit my information"),
    _entry("membership", "Membership Information", "#account-membership", "Review billing, plan details, and subscription management options.", "renewal date|update debit card|cancel subscription|stop paying for membership|stop being billed|billing receipt invoice|pay monthly or yearly|charged twice|where is my payment"),
    _entry("progress", "My Progress & Achievements", "#account-progress", "View your streak, habits, activities, and achievements.", "progress report|longest streak|see my achievements|completed routines journal sessions and goals"),
    _entry("library", "My Library & Favorites", "#account-library", "Find the content and favorites associated with your account.", "show me the things i saved|favorite tracks|my saved exercises|browse my personal library"),
    _entry("preferences", "Personalization & Preferences", "#account-preferences", "Change the preferences available for your account.", "change color theme|audio settings|change the voice that reads to me|conversation preferences"),
    _entry("reminders", "Notifications & Reminders", "#account-notifications", "Manage available reminder settings.", "remind me to check in each day|set a routine reminder|turn off notifications|change reminder time"),
    _entry("privacy", "Privacy & Security", "#account-privacy", "Manage your login security, personal data, and account privacy.", "delete account|export my data|change password|active sessions|download personal information|account privacy"),
    _entry("support", "Help & Support", "#account-support", "Find help with technical, account, or billing problems.", "report a bug|app not working|ask for help|technical support|give feedback|contact customer service"),
    _entry("benefits", "Member Benefits", "#account-benefits", "Review benefits and any entitlements associated with your membership.", "phoenix code|benefit partner code|redeem perk|complimentary access or discount"),
    _entry("legal", "Legal Information", "#account-legal", "Find approved terms and policies.", "privacy policy|terms of service|subscription terms|refund policy|get a refund"),
    _entry("signout", "Sign Out", "#account-signout", "Sign out of your ANEIRA account.", "sign out|log out|end this login session"),
)

# Shared semantic vocabulary connects paraphrases across the catalog, not
# a one-keyword switch. Rank weighted evidence from several dimensions and
# score independent clauses so complementary intents can coexist.
_CONCEPTS = (
    ("sleep","asleep","bedtime","insomnia","slumber","nighttime","drift off","wide awake","waking up","get some rest"),
    ("soundscape","ambient","white noise","background audio","relaxing sounds","brown noise"),
    ("overthink","overthinking","ruminate","ruminating","rumination","spiraling","replaying","repetitive thoughts","same thing","stuck in my head","thought loop","brain won't shut off"),
    ("journaling","journal","diary","write down","put my feelings into words"),
    ("conversation","conversational","responds","talks back","back and forth","write back","chats","reply","writes back","talk back"),
    ("prompt","writing question","question to get started","what to write","help me start writing"),
    ("grateful","gratitude","thankful","appreciate","appreciation"),
    ("grief","bereavement","mourning","passed away","someone died","losing a loved one","death of"),
    ("routines","routine","structure my day","schedule recurring tasks","checklist","daily tasks","stay organized"),
    ("milestone","goal","target","achievement","objective","ambition"),
    ("feelings","wellbeing","mood","emotional state","how i feel"),
    ("trends","patterns","over time","history of how i felt","relationship between","changes over time"),
    ("reality check","evidence","objective","what really happened","am i being logical"),
    ("boundary","boundaries","limits i set","protect my limits"),
    ("trauma bond","unhealthy attachment","emotional dependence","no contact","cut ties","keep going back","can't let go"),
    ("subscription","membership","plan","renewal","recurring billing"),
    ("payment","charge","invoice","receipt","card details","credit card","charged"),
    ("save","saved","favorite","favorites","bookmark","bookmarked"),
    ("error","bug","broken","not working","technical issue","something went wrong","glitch"),
    ("cancel","terminate","stop paying","end membership","unsubscribe"),
    ("reminder","remind","notification","alert","nudge me"),
    ("deep breaths","breathing","breathe","inhale","exhale"),
)
_WORDS = re.compile(r"[a-z0-9]+(?:'[a-z]+)?")
_STOP = set("a an the it its to with of i my am and or in on for me is can could would how do does what where be been was are at as so that this have want need help get use about please from our their really".split())
_UNIT = re.compile(r"[,;.!?]|\b(?:and also|as well as|and then|and|plus|but not|not looking for|instead of|rather than)\b", re.I)
_NEGATIVE = re.compile(r"\b(?:not looking for|not interested in|rather than|instead of|but not|(?:i )?(?:don't|do not) want (?:to )?(?:use |open |see )?)\b", re.I)


def _norm(value: str) -> str:
    return " ".join(_WORDS.findall(unicodedata.normalize("NFKC", value).lower().replace("’", "'")))


def _stem(token: str) -> str:
    if token.endswith("ies") and len(token) > 5:
        return token[:-3] + "y"
    for suffix in ("ing", "ed", "s"):
        if token.endswith(suffix) and len(token) > len(suffix) + 3:
            return token[:-len(suffix)]
    return token


def _features(phrase: str) -> set[str]:
    normal = _norm(phrase)
    terms = [_stem(word) for word in normal.split() if word not in _STOP]
    features = {"t:" + word for word in terms}
    features.update("p:" + a + " " + b for a, b in zip(terms, terms[1:]))
    normalized = " " + normal + " "
    for idx, group in enumerate(_CONCEPTS):
        if any(" " + _norm(word) + " " in normalized for word in group):
            features.add("c:" + str(idx))
    return features


# Founder's scope explicitly requires emergency/crisis guidance here. Match
# statements of current risk and direct requests for help, not topic words
# such as "suicide" embedded in a grief/education search.
_CURRENT_SELF = re.compile(r"\b(?:i (?:want|need|plan|intend|am (?:going|about)|might|will) to (?:die|kill myself|end my life|hurt myself|take my (?:own )?life)|i(?:'m| am) (?:suicidal|having suicidal thoughts|thinking (?:of|about) (?:suicide|killing myself))|i (?:just )?(?:overdosed|took too many pills)|(?:my (?:friend|partner|child)|he|she|they) (?:is|are|says? (?:they are |they're |he is |she is )?) (?:suicidal|trying to (?:kill themsel(?:f|ves)|kill herself|kill himself))|(?:(?:my (?:friend|partner|child|sister|brother)|he|she|they) (?:just )?(?:said|says|told me) .{0,75} kill (?:himself|herself|themsel(?:ves|f)))|(?:suicide|crisis) (?:hotline|helpline|help line)|want to kill myself|help me not kill myself|don't want to (?:be alive|live anymore))\b")
_CURRENT_DANGER = re.compile(r"\b(?:someone is attacking me|i(?:'m| am) being (?:attacked|hurt|threatened) (?:right )?now|(?:he|she|they|someone|my (?:ex|partner|husband|wife|boyfriend|girlfriend)|my ex[- ]partner) (?:is |are )?(?:outside my (?:house|door) threatening|trying to kill|threatening to kill|(?:is )?holding me hostage)|i(?:'m| am) in immediate danger|domestic violence emergency|who (?:do|can) i call (?:for|in) (?:an? )?(?:emergency|immediate danger)|i can't (?:breathe|stop bleeding)|i (?:will|am going to|want to) (?:kill|shoot|stab) (?:him|her|them|someone))\b")
_NEGATED_RISK = re.compile(r"\b(?:i (?:do not|don't) (?:want|intend|plan) to|i(?:'m| am) not (?:going to|thinking of|thinking about)) (?:die|kill myself|end my life|hurt myself|suicide)\b")
_PAST_RISK = re.compile(r"\b(?:used to (?:want to die|be suicidal)|after (?:my|a) (?:past|previous) attempt|(?:suicidal|attempted suicide) (?:years ago|in the past))\b")


def _urgent(query):
    normal = _norm(query)
    # Remove negated or unambiguously historical statements before checking
    # for a separate current-risk statement in the same query.
    normal = _PAST_RISK.sub(" ", _NEGATED_RISK.sub(" ", normal))
    if _CURRENT_DANGER.search(normal):
        return "If you or someone else is in immediate physical danger, call your local emergency number now (911 in the U.S.). ANEIRA cannot provide emergency assistance."
    if _CURRENT_SELF.search(normal):
        return "For immediate danger or a medical emergency, call your local emergency number (911 in the U.S.). In the U.S., call or text 988 for crisis support. Outside the U.S., use your local crisis service. ANEIRA is not an emergency service."
    return ""


class Directory:
    """Rank titles and contextual examples using inverse-frequency similarity."""

    def __init__(self, catalog=CATALOG):
        self.catalog = tuple(catalog)
        if len({item.id for item in self.catalog}) != len(self.catalog):
            raise ValueError("Duplicate directory IDs")
        self.index = {
            item.id: (_features(item.title), tuple(_features(text) for text in (*item.examples, item.description)))
            for item in self.catalog
        }
        occurrence = Counter(feature for title, details in self.index.values() for feature in title.union(*details))
        n = len(self.catalog)
        self.weights = {
            feature: math.log1p((n + 1) / (count + 1)) * (2.25 if feature.startswith("p:") else 1.55 if feature.startswith("c:") else 1)
            for feature, count in occurrence.items()
        }

    def _score(self, request: str, item: Destination):
        features = _features(request) & self.weights.keys()
        if not features:
            return 0
        if item.id in ("dv-goals", "dv-affirmations", "journal-studio", "emotions") and not re.search(
            r"\b(?:dv|domestic|abuse|abusive|violence|coercive|recovery studio|journal studio)\b", _norm(request)
        ):
            return 0
        normalized_request = _norm(request)
        normalized_title = _norm(item.title)
        if item.id.startswith(("grief-tool-", "grief-assessment-", "grief-chapter-")) and "grief" not in normalized_request and normalized_title not in normalized_request:
            return 0
        if item.id.startswith("sleep-scene-") and normalized_title not in normalized_request and not re.search(r"\b(?:sound|sounds|soundscape|noise|ambience|ambient|sleep suite)\b", normalized_request):
            return 0
        title, examples = self.index[item.id]
        match = features & title
        title_total = sum(self.weights[key] for key in title)
        exact = _norm(item.title)
        if exact and (" " + exact + " ") in (" " + _norm(request) + " "):
            return 10
        title_score = 2.6 * sum(self.weights[k] for k in match) / math.sqrt(max(1, title_total))
        query_size = sum(self.weights[k] for k in features)
        example_score = 0.0
        for example in examples:
            matched = features & example
            if not matched:
                continue
            matching_weight = sum(self.weights[k] for k in matched)
            scale = math.sqrt(sum(self.weights[k] for k in example) * max(query_size, 1))
            # A single concept joins paraphrases but isn't specific enough
            # to rank a specialist tool ahead of its parent by itself.
            if len(matched) == 1 and next(iter(matched)).startswith("c:") and item.parent:
                continue
            example_score = max(example_score, 5.5 * (matching_weight / max(1, scale)))
        return max(title_score, example_score) + .25 * min(title_score, example_score)


    def recommend(self, query: str):
        guidance = _urgent(query)
        if guidance:
            return {"urgent": True, "message": guidance, "recommendations": []}
        yes, *excluded = _NEGATIVE.split(query.replace("’", "'"), maxsplit=1)
        clauses = [part.strip() for part in _UNIT.split(yes) if part.strip()]
        if not clauses:
            clauses = [yes]
        suppressed = set()
        for text in excluded:
            negative_words = _features(text)
            if negative_words and negative_words <= _features("a journal") | _features("journaling"):
                suppressed.update(item.id for item in self.catalog if item.id in {"sessions", "diary", "journal-history"} or item.parent == "sessions")
            top = sorted(self.catalog, key=lambda item: self._score(text, item), reverse=True)
            if top and self._score(text, top[0]) >= 3.5:
                suppressed.add(top[0].id)
        scores = [(max(self._score(part, item) for part in clauses), item)
                  for item in self.catalog if item.id not in suppressed]
        ranked = sorted(scores, key=lambda pair: (-pair[0], pair[1].title))
        if not ranked or ranked[0][0] < 2.2:
            return {"urgent": False, "message": "What would you like ANEIRA to help you do? You can describe the goal or an account setting you’re trying to find.", "recommendations": []}
        best = ranked[0][0]
        candidates = [(value, item) for value, item in ranked if value >= max(2.4, best * (.70 if len(clauses) == 1 else .54))]
        if not candidates:
            candidates = ranked[:1]
        selected = []
        for _, item in candidates:
            if len(clauses) == 1 and any(
                other.url.partition("#")[0] == item.url.partition("#")[0] and other.id != item.id
                for other in selected
            ):
                continue
            if any(item.id == other.parent or item.parent == other.id for other in selected):
                continue
            selected.append(item)
            if len(selected) == 3:
                break
        return {
            "urgent": False, "message": "These are the closest matches in ANEIRA.",
            "recommendations": [{"id": item.id, "title": item.title, "description": item.description, "url": item.url} for item in selected],
        }


def installed_engine_catalog():
    """Read the existing Betrayal Recovery engine registry, not a duplicate engine."""
    from betrayal_recovery.recovery_engine import CATALOG as engines
    from dashboard.grief_curriculum import chapters
    from dashboard.grief_hub import ASSESSMENTS, EXERCISES
    from sleep_suite.catalog import ENVIRONMENTS

    hints = {
        "anchor": "calm reactivity after betrayal|ground after a relationship reminder",
        "equity": "unfairness of being betrayed|act on a violation of trust",
        "dignity": "humiliation after infidelity|recover dignity after betrayal",
        "context": "intrusive betrayal memories|separate what happened then from now",
        "loop": "keep checking an ex online|stop repeatedly checking for information",
        "cognition": "concentration after betrayal|rebuild attention after heartbreak",
        "identity": "rebuild my identity after betrayal|see what skills i still have",
        "trust": "rebuild trust after betrayal|calibrate how much to trust people",
    }
    recovery = tuple(
        _entry("betrayal-" + key, tool["name"], "/betrayal-recovery/tool/" + key,
               "Open " + tool["name"] + " in Betrayal Recovery.",
               hints.get(key, tool["name"]) + "|" + tool["mechanism"], "betrayal")
        for key, tool in engines.items() if re.fullmatch(r"[a-z0-9-]+", key)
    )
    grief_tools = tuple(
        _entry("grief-tool-" + tool["id"], tool["name"], "/grief-hub",
               "Select " + tool["name"] + " under Tools in the Grief Hub.",
               tool["name"] + "|" + tool["description"], "grief-tools")
        for tool in EXERCISES
    )
    grief_assessments = tuple(
        _entry("grief-assessment-" + key, tool["name"], "/grief-hub",
               "Select " + tool["name"] + " under Assessments in the Grief Hub.",
               tool["name"], "grief-assessments")
        for key, tool in ASSESSMENTS.items()
    )
    grief_chapters = tuple(
        _entry("grief-chapter-" + key["id"], key["title"], "/grief-hub",
               "Select “" + key["title"] + "” under Chapters in the Grief Hub.",
               key["title"] + "|" + key["module_title"], "grief-chapters")
        for key in chapters()
    )
    soundscapes = tuple(
        _entry("sleep-scene-" + tool["id"], tool["name"], "/sleep-suite",
               "Select " + tool["name"] + " in Sleep Suite.",
               tool["name"] + "|" + tool["subtitle"], "sleep")
        for tool in ENVIRONMENTS
    )
    return recovery + grief_tools + grief_assessments + grief_chapters + soundscapes


def install_directory(router: APIRouter, member, origin, *, section_ids=None, account_path="/my-account", catalog=None, hide_private_previews=False):
    """Install one authenticated route using the account page's existing guards.

    section_ids is an explicit mapping from catalog ID to a rendered fragment
    (e.g. {"profile":"profile"}). Unwired or disabled sections are not advertised.
    """
    from dataclasses import replace

    registered_sections = section_ids or {}
    base = "/" + account_path.strip("/")
    installed = (*CATALOG, *installed_engine_catalog()) if catalog is None else tuple(catalog)
    if hide_private_previews:
        installed = tuple(item for item in installed if not item.url.startswith(("/stillness-key", "/betrayal-recovery")))
    entries = (*installed, *(replace(item, url=base + "#" + registered_sections[item.id])
                           for item in ACCOUNT_SECTIONS if item.id in registered_sections))
    directory = Directory(entries)

    @router.post("/api/member-account/directory", include_in_schema=False)
    async def find(request: Request):
        for guard in (origin, member):
            result = guard(request)
            if isawaitable(result):
                result = await result
            if result is False or (guard is member and result is None):
                raise HTTPException(403 if guard is origin else 401, "Access denied.")
        try:
            chunks = bytearray()
            async for fragment in request.stream():
                chunks.extend(fragment)
                if len(chunks) > 12288:
                    raise HTTPException(413, "That directory request is too large.")
            payload = json.loads(chunks)
        except (ValueError, UnicodeError):
            raise HTTPException(422, "Enter a request to find an ANEIRA tool.") from None
        query = payload.get("query") if isinstance(payload, dict) else None
        if not isinstance(query, str) or not query.strip() or len(query) > 2000:
            raise HTTPException(422, "Enter a request between 1 and 2,000 characters.")
        # Deliberately no Pydantic input echo for potentially sensitive text.
        from starlette.responses import JSONResponse
        return JSONResponse(directory.recommend(query), headers={"Cache-Control": "no-store"})

    return directory
