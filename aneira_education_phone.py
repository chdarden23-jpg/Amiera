"""Phone-only enhancement for the extracted DV Education Center templates."""
from hashlib import sha256
from pathlib import Path
import re

SOURCE = Path(__file__).with_name("education_phone_ui")
TEMPLATES = ("education_hub.html", "reader.html", "reader_module02.html",
             "reader_module03.html", "module03_tool.html")


def install_education_phone(root):
    folder = Path(root) / "static"
    additions = {}
    for ext in ("css", "js"):
        asset = f"dv-education-phone.{ext}"
        data = (SOURCE / asset).read_bytes()
        (folder / asset).write_bytes(data)
        additions[ext] = f"/static/{asset}?v={sha256(data).hexdigest()[:12]}"
    narration = "dv-education-narration.js"
    narration_content = (SOURCE / narration).read_bytes()
    (folder / narration).write_bytes(narration_content)
    narration_url = f"/static/{narration}?v={sha256(narration_content).hexdigest()[:12]}"
    for name in TEMPLATES:
        page = folder / name
        markup = page.read_text(encoding="utf-8")
        if "/static/dv-education-phone.css?" in markup:
            continue
        if markup.count("</head>") != 1:
            raise RuntimeError(f"Education template structure changed: {name}")
        tags = f'<link rel="stylesheet" href="{additions["css"]}">'
        if name.startswith("reader"):
            tags += f'<script defer src="{narration_url}"></script>'
        if name == "education_hub.html":
            # The global CSP rejects the extracted template's legacy inline script.
            # Serve that exact script same-origin, without relaxing the policy.
            pattern = r"<script>([\s\S]*?)</script>"
            matches = list(re.finditer(pattern, markup))
            if len(matches) != 1 or "function selectTab" not in matches[0][1]:
                raise RuntimeError("Education index controls changed")
            logic_source = matches[0][1]
            # Module II's reader/API use local chapter IDs 1–8; the hub's visible
            # curriculum numbers stay 7–14. Use the real native reader routes.
            logic_source = (
                "const educationChapterId=n=>n>=7&&n<=14?n-6:n;\n"
                "const educationChapterUrl=n=>'/education/module0'+"
                "(n<=6?'1':n<=14?'2':'3')+'?chapter='+educationChapterId(n);\n"
                + logic_source.replace("+'/chapters/'+ch[0]+'/state'",
                                       "+'/chapters/'+educationChapterId(ch[0])+'/state'")
                .replace("'/education/reader?chapter='+last.ch[0]+'&resume=1'",
                         "educationChapterUrl(last.ch[0])+'&resume=1'")
                .replace('href="/education/reader?chapter=\'+ch[0]+\'&answers=1', 'href="\'+educationChapterUrl(ch[0])+\'&answers=1')
            )
            logic = logic_source.encode("utf-8")
            markup = re.sub(r'(/education/module02\?chapter=)([7-9]|1[0-4])(?=")',
                            lambda match: match[1] + str(int(match[2]) - 6), markup)
            logic_filename = "dv-education-index-core.js"
            (folder / logic_filename).write_bytes(logic)
            version = sha256(logic).hexdigest()[:12]
            markup = re.sub(pattern,
                f'<script defer src="/static/{logic_filename}?v={version}"></script>',
                markup, count=1)
            tags += f'<script defer src="{additions["js"]}"></script>'
        page.write_text(markup.replace("</head>", tags + "</head>", 1), encoding="utf-8")
