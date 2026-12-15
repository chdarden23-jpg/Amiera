"""Surgical ANEIRA Cognitive Shuffle repair, 2026-12-15.

Called after the self-contained original Golden Vault archive is unpacked,
before the FastAPI feature module is imported. Leaves other ANEIRA tools untouched.
"""
from pathlib import Path
import secrets

# Real, physical everyday object names, used as a vocabulary rather than AI-generated
# text. Every session samples distinct objects in a new cryptographically shuffled
# order; the shuffle no longer waits for an unreliable remote model request.
_OBJECT_VOCABULARY = '''
apple banana pear lemon orange peach cherry coconut mango pineapple melon pumpkin carrot potato onion tomato cucumber pepper broccoli cabbage lettuce celery radish beet turnip mushroom eggplant zucchini
kettle toaster skillet saucepan ladle spatula whisk colander grater cutting board rolling pin bottle corkscrew teapot mug saucer cup bowl plate fork spoon napkin saltshaker blender oven timer
backpack suitcase handbag wallet purse umbrella raincoat hat scarf glove mitten boot shoe sandal slipper belt buckle zipper button sweater jacket coat shirt trousers jeans skirt dress sock tie
pencil eraser marker crayon ruler notebook paperclip stapler scissors envelope folder binder clipboard calculator highlighter notepad stamp textbook calendar compass protractor magnifier
armchair sofa ottoman desk table bookshelf cabinet wardrobe dresser nightstand headboard mattress pillow blanket quilt cushion curtain mirror lamp lampshade clock vase rug doormat picture frame
hammer screwdriver wrench pliers drill handsaw level tape measure clamp chisel file mallet trowel shovel rake broom dustpan ladder toolbox workbench wheelbarrow flashlight bolt nut screw nail hinge
bicycle helmet skateboard scooter wagon stroller tricycle wheel tire bicycle bell saddle pedal handlebar chain lock key car bus train airplane helicopter boat canoe kayak oar sail lifebuoy
pinecone acorn seashell pebble stone twig leaf fern moss mushroom flower sunflower rose tulip daisy orchid cactus tree stump log branch reed feather nest seed seedpod
cat dog rabbit hamster guinea pig mouse squirrel fox deer horse cow sheep goat pig chicken duck goose swan heron owl sparrow robin pigeon butterfly ladybug dragonfly bee ant beetle
piano violin cello guitar drum tambourine trumpet trombone flute clarinet saxophone harp ukulele banjo harmonica cymbal metronome microphone speaker headphones
basketball football tennis ball baseball volleyball golf ball bowling ball pingpong ball shuttlecock baseball bat racket frisbee hockey stick ski sled snowboard surfboard swim goggles snorkel
television radio camera tripod projector tablet keyboard mouse monitor printer router remote controller telephone charger flashlight battery plug socket extension cord
soap toothbrush toothpaste hairbrush comb towel washcloth sponge shampoo bottle nail clipper cotton swab tissue toothbrush holder bathmat shower curtain
mailbox doorbell doorknob window pane window latch staircase railing fence gate mailbox flag watering can flowerpot garden hose sprinkler birdhouse bird feeder bench gazebo
snowflake icicle snowball snowman umbrella stand lantern candle candleholder fireplace firewood matchbox wind chime hourglass chessboard chess piece domino dice puzzle piece marble
pizza sandwich pretzel baguette croissant muffin cookie biscuit pancake waffle doughnut cupcake brownie marshmallow chocolate bar cheese wedge butter dish popcorn kernel
paintbrush palette easel canvas ink bottle glue stick masking tape thumbtack drawing pin string ribbon thread needle thimble measuring tape fabric swatch yarn ball knitting needle
''' .split()
_OBJECT_VOCABULARY = tuple(dict.fromkeys(item.lower() for item in _OBJECT_VOCABULARY))


def generate_concrete_objects(count: int) -> list[str]:
    """Return exactly 60/100/200 distinct physical objects with no AI latency."""
    if count not in (60, 100, 200):
        raise ValueError('Unsupported Cognitive Shuffle duration')
    if len(_OBJECT_VOCABULARY) < 200:
        raise RuntimeError('Cognitive Shuffle vocabulary is incomplete')
    return secrets.SystemRandom().sample(_OBJECT_VOCABULARY, count)


def _once(content: str, old: str, new: str, subject: str) -> str:
    occurrences = content.count(old)
    if occurrences != 1:
        raise RuntimeError(f'{subject}: expected exactly one repair anchor; found {occurrences}')
    return content.replace(old, new, 1)


def install_runtime_patch(extraction_root: str | Path) -> None:
    root = Path(extraction_root) / 'aneira_golden_vault'
    template = root / 'templates' / 'hub.html'
    hub_js = root / 'static' / 'hub.js'
    audio_js = root / 'static' / 'audio.js'
    router = root / 'router.py'

    html = template.read_text(encoding='utf-8')
    audio_controls = '<div class="audio-controls"><label class="audio-row"><span><input id="bedEnabled" type="checkbox" checked> Disruptive Chamber Bed</span><input aria-label="Chamber volume" id="bedLevel" type="range" min="0" max="100" value="32"></label><label class="audio-row"><span><input id="voiceEnabled" type="checkbox" checked> Spoken Objects</span><input aria-label="Voice volume" id="voiceLevel" type="range" min="0" max="100" value="62"></label></div>'
    html = _once(html, audio_controls, '', 'Remove both audio option rows')
    # A button requesting a remote AI call was previously failing with 503 on Render.
    # Every shuffle duration is now generated and returned instantly in Python.
    template.write_text(html, encoding='utf-8')

    js = hub_js.read_text(encoding='utf-8')
    original_audio_controls = "function audioControl(){brain.setBed($('bedEnabled').checked,Number($('bedLevel').value)/100);brain.setVoice($('voiceEnabled').checked,Number($('voiceLevel').value)/100)}\nfor(const key of ['bedEnabled','bedLevel','voiceEnabled','voiceLevel'])$(key).addEventListener('input',audioControl);\naudioControl();"
    js = _once(js, original_audio_controls, "// Cognitive Shuffle audio is required and runs at the engine's full built-in setting.\nbrain.setBed(true,1);brain.setVoice(true,1);", 'Lock sound and voice to full engine settings')

    js = _once(js, 'let minutes=3,words=[], elapsed=0, started=0, frame=0, activeIndex=-1, running=false, paused=false, completed=false;',
       'let minutes=3,words=[], elapsed=0, started=0, frame=0, activeIndex=-1, running=false, paused=false, completed=false, launchToken=0,launchAbort=null;', 'Add cancellation-aware launch state')

    old_initialize = '''async function initialize(){
 const b=$('vaultStart');busy(b,true);note('Generating a new sequence of concrete objects.');
 try{
   // Browser audio context is created synchronously from the click gesture.
   await brain.initialize();brain.setRunning(false);
   const result=await request('/api/rumination/objects?duration='+minutes);
   if(!Array.isArray(result.objects)||result.objects.length!==minutes*20)throw Error('Invalid sequence.');
   words=result.objects;elapsed=0;activeIndex=-1;completed=false;
   $('vaultCompletion').hidden=true;$('vaultWord').textContent='INITIALIZING';
   started=performance.now();enterRunning();frame=requestAnimationFrame(frameLoop);note('');
 }catch(e){note(e.message);$('vaultStart').disabled=false}
 finally{if(!running)busy(b,false)}
}'''
    new_initialize = '''async function initialize(){
 if(running)return;
 const b=$('vaultStart'),token=++launchToken;
 const controller=new AbortController();launchAbort=controller;
 busy(b,true);note('Preparing the interruption sequence.');
 try{
   // Web Audio unlock begins inside the user gesture. The server generates
   // the 3/5/10-minute object sequence locally without remote AI calls.
   const audioReady=brain.initialize();
   const timer=setTimeout(()=>controller.abort(),10000);
   let response;
   try{response=await fetch('/api/rumination/objects?duration='+minutes,{credentials:'same-origin',headers:{Accept:'application/json'},signal:controller.signal})}
   finally{clearTimeout(timer)}
   if(token!==launchToken)return;
   const result=await response.json().catch(()=>({}));
   if(!response.ok)throw Error(typeof result.detail==='string'?result.detail:'The interruption sequence could not load.');
   if(!Array.isArray(result.objects)||result.objects.length!==minutes*20)throw Error('The interruption sequence is incomplete.');
   await audioReady;
   if(token!==launchToken)return;
   words=result.objects;elapsed=0;activeIndex=-1;completed=false;
   $('vaultCompletion').hidden=true;$('vaultWord').textContent='INITIALIZING';
   started=performance.now();enterRunning();frame=requestAnimationFrame(frameLoop);note('');
 }catch(e){
   if(token!==launchToken)return;
   note(e.name==='AbortError'?'Connection timed out. Select INITIALIZE VAULT to retry.':e.message);
   $('vaultStart').disabled=false;
 }finally{if(token===launchToken){launchAbort=null;busy(b,false);if(running)b.disabled=true}}
}'''
    js = _once(js, old_initialize, new_initialize, 'Repair Initialize and remote-failure handling')

    old_reset = "$('vaultReset').addEventListener('click',()=>{halt();elapsed=0;activeIndex=-1;words=[];completed=false;paused=false;"
    new_reset = "$('vaultReset').addEventListener('click',()=>{launchToken++;launchAbort?.abort();launchAbort=null;halt();elapsed=0;activeIndex=-1;words=[];completed=false;paused=false;"
    js = _once(js, old_reset, new_reset, 'Make Reset cancel an in-flight initialization')
    js = _once(js, "note('')});\ndocument.querySelectorAll('[data-minutes]')",
        "note('');$('vaultStart').setAttribute('aria-busy','false')});\ndocument.querySelectorAll('[data-minutes]')",
        'Clear busy state after Reset')
    hub_js.write_text(js, encoding='utf-8')

    audio = audio_js.read_text(encoding='utf-8')
    audio = _once(audio, 'this.bedEnabled=true;this.bedVolume=.32;this.voiceEnabled=true;this.voiceVolume=.62;',
                  'this.bedEnabled=true;this.bedVolume=1;this.voiceEnabled=true;this.voiceVolume=1;',
                  'Make both sound channels full-strength by default')
    audio_js.write_text(audio, encoding='utf-8')

    source = router.read_text(encoding='utf-8')
    source = _once(source, 'from .intelligence import LLM, IntelligenceUnavailable',
         'from .intelligence import LLM, IntelligenceUnavailable\nfrom aneira_vault_functional_repair import generate_concrete_objects',
         'Import local Cognitive Shuffle sequence generator')
    source = _once(source, 'words = await ai_job(brain.objects(minutes*20))\n        secrets.SystemRandom().shuffle(words)',
         'words = generate_concrete_objects(minutes*20)',
         'Remove unreliable AI request for concrete-object sequencing')
    router.write_text(source, encoding='utf-8')