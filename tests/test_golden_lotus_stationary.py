"""Golden Lotus and heavenly white ring breathe together, over independent scenery."""
import re
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CSS=(ROOT/'breathing_focus.css').read_text()
def find(selector):
    return re.search(re.escape(selector)+r'\{([^{}]+)\}',CSS).group(1)

def test_locked_lotus_is_stationary():
    art=find('.bb-locked-master')
    assert 'object-fit:contain' in art
    assert all(v not in art for v in ('transform:', 'filter:', 'clip-path:', 'opacity:'))
    assert '.bb-heart-radiant-rim' not in CSS

def test_original_generated_pool_scene_and_animations():
    assert sha256((ROOT/'breathing_lotus_night_background.jpg').read_bytes()).hexdigest()=='3caef440a7aa3b9fcaa745bd72846067a38810a04b83d8e799fb70393c1c3b85'
    scenery=(ROOT/'breathing_lotus_scenery.html').read_text()
    assert 'viewBox="0 0 941 1672"' in scenery
    assert 'class="bb-lotus-night-backdrop"' in scenery
    assert 'bb-night-sky-glints' in scenery and 'bb-night-water-ripples' in scenery
    assert 'bb-night-tree-drift' in scenery
    assert 'bb-night-twinkle' in CSS and 'bb-night-water-flow' in CSS
