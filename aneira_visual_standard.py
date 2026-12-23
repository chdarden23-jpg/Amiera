#!/usr/bin/env python3
"""Owner-approved palette and dimension data; no stylesheet or layout generation."""

THEMES = {
    'amethyst': dict(reserved='#36163D', environment='#36163D #45174C #52155C #76368A'.split(), core='#200D21 #2D1133 #36163D #45174C #52155C #76368A #B463D0 #F3B4CF'.split(), ink='#36112F', muted='#5A364D', edge='#76368A', accent='#45174C #36163D #2D1133 #36163D #45174C'.split(), action='#76368A #52155C #45174C #36163D #2D1133 #200D21'.split()),
    'botanical': dict(reserved='#153D2E', environment='#153D2E #1C503C #21674F #328568'.split(), core='#081F18 #102D23 #153D2E #1C503C #21674F #328568 #65B79A #B8D7C7'.split(), ink='#153D2E', muted='#405A4C', edge='#328568', accent='#1C503C #153D2E #102D23 #153D2E #1C503C'.split(), action='#328568 #21674F #1C503C #153D2E #102D23 #081F18'.split()),
    'burgundy': dict(reserved='#780B27', environment='#780B27 #880E30 #9B1537 #A71B3D'.split(), core='#380410 #490615 #710B27 #880E30 #9B1537 #780B27 #B82548 #EFB8B4'.split(), ink='#651024', muted='#793C45', edge='#A71B3D', accent='#A71B3D #720921 #470415'.split(), action='#A81B40 #790923 #4B0416'.split(), additional='#8B1030 #67071E #3B0312'.split()),
    'charcoal': dict(reserved='#343438', environment='#343438 #414145 #515157 #646369'.split(), core='#141416 #242427 #343438 #414145 #515157 #696970 #3D3D42 #D3CECA'.split(), ink='#29282A', muted='#565254', edge='#646369', accent='#646369 #38383C #1C1C1F'.split(), action='#64646A #3B3B40 #202023'.split(), additional='#555459 #333337 #171719'.split()),
}
METAL = '#68401D #B68A48 #FFF4D2 #D8B16A #91612E #FFE6B0 #B68A48 #FFF4D2 #91612E'.split()
NEUTRAL = '#FCEBE4 #FAECDF #F5E2CF #F5F3EE'.split()
GOLD = '#FFF4D2 #FFE6B0 #D8B16A #B68A48 #EEC5A0'.split()
EXTRA_METAL = ['#B18A6F', '#EEC5A0']
# Owner-approved geometry is retained as data for future layout engineering, not CSS.
DIM = {'header':44,'margin':8,'gutter':6,'gap':8,'padding':10,'cartouche':24,'radius':10,'border':2,'action':44,'display':20,'page_title':20,'component_title':16,'body':14,'input':16}

