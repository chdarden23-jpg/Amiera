"""Golden Lotus and heavenly white ring breathe together, over independent scenery."""
import re
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CSS=(ROOT/'breathing_focus.css').read_text()
def find(selector):
    return re.search(re.escape(selector)+r'\{([^{}]+)\}',CSS).group(1)

def test_lotus_and_ring_share_one_breathing_transform():
    art=find('.lotus-cinematic')
    assert 'mask-image:url(' in art and 'mask-size:100% 100%' in art
    assert 'transform:translate(-50%,-50%)' in art
    assert 'scale(' not in art and '--breath' not in art
    sphere=find('.bb-visual-lotus .lotus-breath-sphere')
    assert 'transform:translate(-50%,-50%)' in sphere
    assert 'width:calc(var(--lotus-width)*1.06)' in sphere
    assert 'scale(' not in sphere
    wrapper=find('.bb-visual-lotus .bb-home-lotus')
    assert 'scale(calc(.72 + var(--breath,.15)*.28))' in wrapper
    active=find('.bb-shell[data-bb-view="session"] .bb-visual-lotus .lotus-breath-sphere')
    assert 'rgba(255,255,255' in active and 'var(--breath' in active
    assert 'radial-gradient' in find('.bb-visual-lotus .lotus-breath-sphere::before')
    assert 'scale(calc(.77 + var(--breath,.15)*.36))' in find('.bb-home-lotus--moonlight .lotus-breath-sphere')

def test_original_generated_pool_scene_and_animations():
    assert sha256((ROOT/'breathing_lotus_night_background.jpg').read_bytes()).hexdigest()=='3caef440a7aa3b9fcaa745bd72846067a38810a04b83d8e799fb70393c1c3b85'
    scenery=(ROOT/'breathing_lotus_scenery.html').read_text()
    assert 'viewBox="0 0 941 1672"' in scenery
    assert 'class="bb-lotus-night-backdrop"' in scenery
    assert 'bb-night-sky-glints' in scenery and 'bb-night-water-ripples' in scenery
    assert 'bb-night-tree-drift' in scenery
    assert 'bb-night-twinkle' in CSS and 'bb-night-water-flow' in CSS
