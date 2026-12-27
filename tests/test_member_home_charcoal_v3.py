"""Owner-approved Charcoal artwork and precisely scoped live controls."""
from hashlib import sha256
from html.parser import HTMLParser
from aneira_member_home_approved import SOURCE,DIGESTS,HOME,home_board,tools_board,validated_widgets

class Board(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links=[]
        self.selects=[]
        self.images=[]
        self.widgets=0
        self.changes=0
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag=='a':
            self.links.append(attrs.get('href'))
            self.widgets+=int('data-merchant-widget' in attrs)
            self.changes+=int('data-merchant-change' in attrs)
        elif tag=='select':self.selects.append(attrs)
        elif tag=='img':self.images.append(attrs)

def test_exact_new_home_and_existing_assets():
    assert DIGESTS['charcoal-home-v3.jpg']=='9600fabd3ef471b201379cecf8eb951a0aae67259a09e9d73ac90f1de90186ad'
    for name,digest in DIGESTS.items():
        assert sha256((SOURCE/name).read_bytes()).hexdigest()==digest
    board=Board();board.feed(home_board('charcoal'))
    assert board.images[0]['src'].endswith('/charcoal-home-v3.jpg')
    assert (board.images[0]['width'],board.images[0]['height'])==('861','1536')
    assert not board.selects
    assert board.links.count('/all-tools')==1
    assert board.links.count('/dashboard/daily-check-in')==1
    assert board.links.count('/daily-routines')==1
    assert board.links.count('/my-account')==1
    assert '/achievement-center' not in board.links
    assert board.widgets==board.changes==4
    assert '/interactive-journaling?mode=freestyle' in board.links
    tools=Board();tools.feed(tools_board('charcoal'))
    assert '/achievement-center' in tools.links
    amethyst=Board();amethyst.feed(home_board('amethyst'))
    assert amethyst.images[0]['src'].endswith('/amethyst.jpg')

def test_only_unsaved_widget_defaults_follow_approved_theme():
    assert validated_widgets(None,'charcoal')==['freestyle','sleep','guided','breathing']
    assert validated_widgets(None,'amethyst')==['future','sleep','guided','breathing']
    saved=['future','affirmations','sleep','hypnosis']
    assert validated_widgets(saved,'charcoal')==saved
    assert validated_widgets(saved,'amethyst')==saved
    for name,rect in HOME['charcoal'].items():
        for x,y,x2,y2 in (rect if name in ('nav','tiles','change') else [rect]):
            assert 0<=x<x2<=861 and 0<=y<y2<=1536
