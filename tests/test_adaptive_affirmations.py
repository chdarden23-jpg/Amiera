"""ANEIRA Adaptive affirmation intelligence regression probes.

No real member data and no Gemini calls. Provider tests must be reported
separately as provider-connected evidence.
"""
import json
import pytest

from aneira_adaptive_semantics import (
    classify, concepts, domains, semantic_repetition,
    validate_personal_declaration, relevant_domains, preference_instruction,
)
from aneira_unified_affirmations import build_card_plan, enforce_shaping_rules


@pytest.mark.parametrize(("text","positive","negative"),[
    ("I am angry and hopeful.","pressure_or_fear","low_energy"),
    ("I am not anxious but proud of what I achieved.","existing_strength","pressure_or_fear"),
    ("Not ready, but exhausted.","low_energy","existing_strength"),
    ("I am excited to launch a business.","existing_strength","loss_or_distance"),
    ("I feel furious about being ignored.","hurt_or_mistrust","existing_strength"),
    ("I am worried about my finances.","pressure_or_fear","existing_strength"),
    ("I am scared of failing my exam.","pressure_or_fear","existing_strength"),
    ("I am anxious, but I am no longer betrayed.","pressure_or_fear","hurt_or_mistrust"),
])
def test_clause_and_negation(text,positive,negative):
    result=classify("feelings",[],text)
    assert positive in result,(text,result)
    assert negative not in result,(text,result)


def test_ambitious_goal_domain_is_preserved():
    inputs={
        "feelings":[],"feeling_text":"Excited to launch a healthcare software business",
        "needs":[],"need_text":"I need direction and specific progress in entrepreneurship",
        "desired":[],"desired_text":"I want to become a trillionaire by 2045",
    }
    plan=build_card_plan(inputs)
    assert "entrepreneurship" in plan["bridges"]["stated_domains"]
    assert "finances" in plan["bridges"]["stated_domains"]
    assert "entrepreneurship" in plan["cards"][1]["focus"]
    assert "finances" in plan["cards"][2]["focus"]
    assert "existing_strength" in plan["reported_feeling_signals"]


def test_grammatical_similarity_is_not_meaning():
    a="I am committed to creating a financially independent future through saving."
    b="I am committed to learning fluent Spanish through daily speaking."
    assert not semantic_repetition(a,b,lambda *_:.8,lambda *_:.8)


def test_identical_meaning_recognized_and_preserves_reinforcement():
    a="I am capable of honoring boundaries and setting limits with confidence."
    b="I am capable of choosing my boundaries and protecting my personal limits."
    assert semantic_repetition(a,b)
    assert semantic_repetition(a,a)


def test_relevant_domain():
    inputs={"desired_text":"I want to build a profitable software business and launch my product"}
    cards=[
      {"type":"reality","text":"I am worthy of dignity and recognition."},
      {"type":"mantra","text":"I am capable of learning from my business customers."},
      {"type":"standard","text":"I am committed to developing my company with integrity."},
    ]
    assert relevant_domains(cards,inputs)
    cards[1]["text"]="I am capable of making steady choices that reflect who I am."
    cards[2]["text"]="I am committed to honoring my own personal values with care."
    assert not relevant_domains(cards,inputs)


@pytest.mark.parametrize("text",[
 "I am worthy of a promotion that will arrive next week.",
 "I am worthy of respect from a partner who will return tomorrow.",
 "I am capable of receiving the job that will definitely arrive tomorrow.",
 "I am worthy of respect because I remain miserable.",
 "I am worthy of respect from Alice Smith.",
 "I am worthy of comfort at test@example.com.",
 "I am worthy of calling 202-555-0199 for encouragement.",
])
def test_personal_and_future_claims_are_rejected(text):
    with pytest.raises(ValueError):
        validate_personal_declaration(text,"reality",{"feeling_text":"Alice Smith was there."})


def test_legitimate_identity_without_revealing_private_data():
    inputs={"feeling_text":"My supervisor Alice Smith questioned me about my career."}
    assert validate_personal_declaration(
      "I am worthy of dignity and respect as I advance in my profession.",
      "reality",inputs)


def test_feedback_is_python_only():
    changed=preference_instruction("too_weak",{"preferred_style":"elegant"})
    assert changed["strength"]=="assertive"
    assert changed["preferred_style"]=="elegant"
    assert preference_instruction("too_strong")["strength"]=="foundational"


def test_existing_shaping_contract_for_single_card_without_type():
    inputs={"feelings":["Exhausted"],"needs":["Rest"],"desired":["Secure"]}
    with pytest.raises(ValueError,match="conditional"):
        enforce_shaping_rules([{"text":
            "I am entitled to rest only after I finish every responsibility."}],
            inputs,build_card_plan(inputs))


def test_specific_declared_aspiration_is_not_assumed_fulfilled():
    data={"feeling_text":"Hopeful about the exam",
          "need_text":"I need practice and preparation",
          "desired_text":"I want to graduate with honors"}
    plan=build_card_plan(data)
    assert "education" in plan["bridges"]["stated_domains"]
    assert "desired" not in plan or plan["cards"][1]["anchor"]=="I am capable of"
