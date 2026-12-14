"""ANEIRA Recovery Studio: deterministic, explainable, five-protocol conversational engine.
All paths are user-selected, none infer a diagnosis or require belief.
"""
import json
from pathlib import Path
from typing import Any

CATALOG=json.loads((Path(__file__).parent/'catalog.json').read_text(encoding='utf8'))
TOPICS=CATALOG['topics']
ITEMS=CATALOG['affirmations']
ITEM_BY_ID={item['id']:item for item in ITEMS}
RESPONSES={
 'true':'This feels true to me.',
 'struggling':'I want to believe this, but I’m struggling.',
 'not_yet':'This doesn’t feel true to me yet.',
 'explore':'I’d like to explore why this is difficult.',
 'own_words':'I want to put this into my own words.',
}

def pathway(topic: str, focus: int, feeling: str) -> dict:
 if topic not in TOPICS:raise ValueError('Unknown pathway')
 meta=TOPICS[topic]
 if type(focus) is not int or not 0<=focus<5:raise ValueError('Invalid focus')
 if feeling not in meta['feelings']:raise ValueError('Choose a feeling shown for this pathway')
 candidates=[a for a in ITEMS if a['topic']==topic and a['focus_index']==focus]
 # Rotates entry point by feeling; selection always returns specific 3 of 6 without changing user access to all 30.
 i=meta['feelings'].index(feeling)
 chosen=[candidates[j%6] for j in [i,i+2,i+4]]
 return {'topic':topic,'focus':meta['focus'][focus],'feeling':feeling,'protocol':meta['method'],
         'recommended':chosen,'all_items':[a for a in ITEMS if a['topic']==topic],
         'introduction':introductions(topic,feeling,meta['focus'][focus]),'practices':meta['practice']}

def introductions(topic,feeling,focus):
 return {
  'worth':f'You are feeling {feeling.lower()} while facing {focus.lower()}. We will examine the words behind the self-judgment before proposing any gentler alternative.',
  'calm':f'You are feeling {feeling.lower()} around {focus.lower()}. We will not demand calm; you can choose attention, surroundings, or a pause.',
  'voice':f'You are feeling {feeling.lower()} around {focus.lower()}. We will make room for a choice you can actually make, without forced confrontation.',
  'attachment':f'You are feeling {feeling.lower()} around {focus.lower()}. We will leave room for conflicting feelings and separate them from decisions.',
  'identity':f'You are feeling {feeling.lower()} around {focus.lower()}. We will look for one preference or value you can experiment with in daily life.'
 }[topic]

def respond(topic: str, affirmation_id: str, response: str, focus: int, feeling: str) -> dict:
 path=pathway(topic,focus,feeling)
 item=ITEM_BY_ID.get(affirmation_id)
 if item is None or item['topic']!=topic:raise ValueError('Affirmation does not belong to this pathway')
 if response not in RESPONSES:raise ValueError('Unsupported affirmation response')
 suffix={'true':'hold','struggling':'bridge','not_yet':'permission','explore':'inquiry','own_words':'rewrite'}[response]
 if topic=='worth':
  branches={
   'true':('What makes this worth keeping?', 'Notice a specific moment when the old critical label did not fit. You need not prove your overall worth.', 'What observation supports your kinder interpretation?', 'Keep the statement intact or name the specific part you trust.'),
   'struggling':('The accusation underneath the difficulty', 'A harsh belief learned through repeated criticism can feel familiar without being accurate. We can test one piece, not force a verdict.', 'Whose words or what repeated message does this echo? You may leave this blank.', 'A believable bridge might be: “I am learning to question this harsh judgment.”'),
   'not_yet':('You do not have to agree', 'Set the original statement aside. Your starting point can be only an intention to reduce self-attack.', 'What is one less-hostile statement you might tolerate today?', 'A smaller version: “I do not have to insult myself to understand what happened.”'),
   'explore':('Separating the accusation from the evidence', 'Distinguish what someone called you, what you actually did, and what you would say to another person in the same position.', 'What concrete evidence supports or contradicts the accusation?', 'Try: “My actions can be examined fairly; a cruel label is not an analysis.”'),
   'own_words':('Choose language that sounds like you', 'Your words can be modest, skeptical, tender, or matter-of-fact. The aim is accuracy and less punishment.', 'Rewrite the statement in your own voice, even as a question.', 'For example: “Could it be that their opinion was not the whole truth?”')}
 elif topic=='calm':
  branches={
   'true':('Notice what steadiness is like for you', 'You can use the affirmation as a choice rather than a guarantee of feeling calm.', 'Is a sound, a texture, a color, or a little space most accessible right now?', 'If useful, spend 15 seconds noticing one neutral feature nearby.'),
   'struggling':('Let the body set the pace', 'An activated or disconnected response can make reassuring words hard to receive. Do not force a body scan or a breathing technique.', 'Would external grounding, fewer demands, or stopping the exercise feel more workable?', 'A bridge: “I can look for one neutral detail without requiring my fear to disappear.”'),
   'not_yet':('An orientation, not a promise', 'You do not have to tell yourself you are safe. Present conditions can be checked without deciding how you ought to feel.', 'Would naming today’s date, choosing a quiet space, or simply pausing be easier?', 'A smaller version: “I can check what is happening around me right now.”'),
   'explore':('Different signals, different sources', 'A memory, a body sensation, and an immediate concern are not identical. You can decide whether any present concern needs practical action.', 'Is your difficulty about a current situation, a reminder, or a bodily sensation—or are you unsure?', 'You might say: “I can consider what information I have before responding.”'),
   'own_words':('Make the sentence body-neutral', 'Choose words that do not demand relaxation, slow breathing, or feeling safe.', 'What is one action you could describe honestly in this moment?', 'For example: “I can choose what deserves my attention for the next minute.”')}
 elif topic=='voice':
  branches={
   'true':('A choice you own', 'You can turn this conviction into a small, realistic preference or limit.', 'What low-stakes decision could you make without seeking approval?', 'You might try “I would prefer…” in a setting where you have room to choose.'),
   'struggling':('Separate choice from consequences', 'Fear of someone’s reaction can make a reasonable boundary feel impossible. A smaller choice may be more realistic than direct confrontation.', 'Which part is hard: knowing what you want, saying it, or handling the response?', 'A bridge: “I am allowed to notice my preference even if I am not ready to say it aloud.”'),
   'not_yet':('Private autonomy counts', 'You may keep a boundary private while considering what is feasible. You do not have to confront anyone to practice agency.', 'Is there a preference you could simply write down for yourself?', 'A smaller version: “I can notice what I want without acting on it yet.”'),
   'explore':('Whose judgment has the final say?', 'Recall a specific observation, the interpretation you made, and what someone else claimed. Notice where they differ.', 'What part of this decision comes from your direct experience?', 'You might say: “I can listen to input without giving away my decision.”'),
   'own_words':('Write your own permission', 'Select language that leaves you in charge, without requiring courage or public disclosure.', 'Write a sentence beginning “I may choose to…”', 'For example: “I may decide after I have more information.”')}
 elif topic=='attachment':
  branches={
   'true':('Make room for both sides', 'Remembering tenderness does not require deleting harm. Seeing harm does not require pretending there was no affection.', 'Which two truths are you most aware of together?', 'You might write: “I miss them, and I remember why I needed distance.”'),
   'struggling':('The pull and the boundary', 'Strong attachment can coexist with insight. You do not have to settle the relationship today.', 'Does the difficulty come from longing, a hopeful memory, or fear of letting go?', 'A bridge: “I can miss someone without deciding about contact right now.”'),
   'not_yet':('No forced closure', 'You may be in grief, hope, anger, or confusion. The affirmation can wait without declaring the feelings wrong.', 'What feeling deserves acknowledgment before you consider any next step?', 'A smaller version: “I can admit I feel torn.”'),
   'explore':('Memory, pattern, and decision', 'Explore one positive memory and one pattern that affected you, without making either erase the other.', 'Which memory pulls you closer, and which experience makes you pause?', 'You might say: “My feelings and my observations can both be present.”'),
   'own_words':('A sentence wide enough for ambivalence', 'Try a both/and sentence that does not promise reunion, forgiveness, or separation.', 'Finish: “Part of me feels ____, and I also know ____.”', 'For example: “Part of me grieves what was good, and I also need consistency.”')}
 else:
  branches={
   'true':('Turn a value into a small experiment', 'You may already know the direction that matters. A small action can make the value more tangible.', 'Which part of this statement connects to a preference you want to explore?', 'A next step might take only ten minutes and need not become a commitment.'),
   'struggling':('Lower the size of the goal', 'A disrupted future may make ambition feel threatening or distant. You can choose a reversible experiment.', 'Is the barrier energy, resources, uncertainty, or the fear of wanting something again?', 'A bridge: “I can be curious about one possibility without promising a full restart.”'),
   'not_yet':('Begin before optimism', 'You do not need to believe that everything will work out. You can identify one preference or value with no deadline.', 'What used to matter to you, or what seems interesting for even a moment?', 'A smaller version: “I can notice one thing I might want.”'),
   'explore':('Distinguish inherited goals from chosen goals', 'Consider whether this ambition was yours, someone else’s expectation, or a practical necessity. Multiple answers can be true.', 'What would this goal mean to you if no one praised or criticized it?', 'You might say: “I can choose a direction that reflects what matters to me now.”'),
   'own_words':('Write a next-chapter sentence', 'The wording can emphasize curiosity, freedom, or practicality rather than confidence.', 'Complete “For now, I would like to try…”', 'For example: “For now, I would like to reconnect with one old interest.”')}
 title,interpretation,prompt,bridge=branches[response]
 return {'affirmation_id':item['id'],'affirmation':item['text'],'response':response,
         'response_label':RESPONSES[response],'topic':topic,'focus':path['focus'],'feeling':feeling,
         'protocol':TOPICS[topic]['method'],'branch':suffix,'title':title,
         'interpretation':interpretation,'question':prompt,'believable_alternative':bridge,
         'specific_reflection':item['reflection_prompt'],
         'distinction':TOPICS[topic]['distinction'],
         'practices':TOPICS[topic]['practice']}

def outcome(topic: str, focus:int, feeling:str, entries: list[dict],practice:str='',personal:str='') -> dict:
 p=pathway(topic,focus,feeling)
 if len(entries)>30:raise ValueError('Too many affirmations')
 selections=[]
 for e in entries:
  if not isinstance(e,dict):raise ValueError('Invalid reflection')
  item=ITEM_BY_ID.get(e.get('affirmation_id'))
  if not item or item['topic']!=topic or e.get('response') not in RESPONSES:raise ValueError('Invalid affirmation selection')
  selections.append({'id':item['id'],'affirmation':item['text'],'response':e['response'],
    'difficulty':str(e.get('difficulty',''))[:1200],'own_words':str(e.get('own_words',''))[:1200],
    'reflection':str(e.get('reflection',''))[:1200]})
 if not selections:raise ValueError('Explore at least one affirmation')
 if practice and practice not in TOPICS[topic]['practice']:raise ValueError('Choose an available practice')
 if len(personal)>1200:raise ValueError('Personal wording too long')
 connected=[s['affirmation'] for s in selections if s['response']=='true']
 alternative=[s['own_words'] for s in selections if s['own_words'].strip()]
 difficult=[s['affirmation'] for s in selections if s['response'] in ('struggling','not_yet','explore')]
 ending=(personal.strip() or (alternative[-1] if alternative else (connected[-1] if connected else
  {'worth':'I can question one unkind belief without needing to solve everything.',
   'calm':'I can choose one manageable way to orient to this moment.',
   'voice':'I can notice one preference that belongs to me.',
   'attachment':'I can hold conflicting feelings without making a decision immediately.',
   'identity':'I can stay curious about one small possibility.'}[topic])))
 return {'topic':topic,'topic_title':TOPICS[topic]['title'],'focus':p['focus'],'feeling':feeling,
  'protocol':p['protocol'],'selected':selections,'connected':connected,'examined':difficult,
  'own_words':alternative,'distinction':TOPICS[topic]['distinction'],'practice':practice,
  'personal_affirmation':ending,'intro':f'You explored {p["focus"].lower()} while feeling {feeling.lower()}.',
  'closing':'You were free to agree, disagree, explore, or rewrite each statement. The meaning you chose belongs to you.'}
