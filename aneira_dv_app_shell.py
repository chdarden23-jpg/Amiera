"""Extend only the DV index with its mobile workspace controls."""
from hashlib import sha256
import re

ORIGINAL_CONTROLLER = "a3d24c0f038b34f1b3c4f951e78b3192c68e9631f6a6975f3ae8410f2e6be892"


def install_dv_app_shell(root, target):
    page = root / "dv-hub" / "index.html"
    if not page.is_file():
        return
    html = page.read_text(encoding="utf-8")
    if 'class="dv-app-footer"' in html:
        return

    intro = re.search(r'<section class="intro">(.*?)</section>', html, re.S)
    orientation = re.search(r'(<section class="orientation"[^>]*>.*?</section>)', html, re.S)
    script = re.search(r'<script>(.*?)</script>', html, re.S)
    if not (intro and orientation and script):
        return
    source = script.group(1).encode()
    if sha256(source).hexdigest() != ORIGINAL_CONTROLLER:
        return
    title_end = intro.group(1).find("</h1>") + len("</h1>")
    if title_end < len("</h1>"):
        return

    # Main hub content and routes remain unmodified on desktop. On phones
    # the original secondary content is still available in explicit detail views.
    about = ('<dialog class="info-modal dv-app-about" id="info-hub" aria-labelledby="title-hub">'
             '<div class="modal-content"><button class="modal-x" type="button" data-close aria-label="Close">×</button>'
             '<h2 id="title-hub">About the Domestic Violence Hub</h2><div class="modal-rule"></div>'
             + intro.group(1)[title_end:] + orientation.group(1) +
             '<div class="modal-actions"><button class="secondary-cta" type="button" data-close>Close</button></div>'
             '</div></dialog>')
    footer = ('<nav class="dv-app-footer" aria-label="Hub shortcuts">'
              '<a href="/dashboard/">Home</a><button type="button" data-info="hub">About this hub</button>'
              '<a href="/dv-hub/goals">My Goals &amp; Progress</a></nav>')
    html = html.replace("</main>", "</main>" + footer, 1)
    for card in re.finditer(r'<article class="tool-card\b[^"]*">.*?</article>', html, re.S):
        section = card.group(0)
        key = re.search(r'data-info="([a-z]+)"', section)
        copy = re.search(r'(<p>.*?</p>)', section, re.S)
        if key and copy:
            anchor = f'id="title-{key.group(1)}"'
            dialog = re.compile(r'(<h2 ' + re.escape(anchor) + r'>.*?</h2><div class="modal-rule"></div>)', re.S)
            html = dialog.sub(lambda m: m.group(1) + copy.group(1).replace("<p>", '<p class="dv-app-card-copy">', 1), html, count=1)
    # Correct the original controller's final unmatched parenthesis; the
    # original click behavior can then run under the unchanged 'self' CSP.
    (target / "dv-hub-info.js").write_bytes(source[:-4] + b"});")
    html = re.sub(r'<script>.*?</script>', lambda _: about +
                  '<script src="/static/luxury/dv-hub-info.js" defer></script>', html, count=1, flags=re.S)
    page.write_text(html, encoding="utf-8")
