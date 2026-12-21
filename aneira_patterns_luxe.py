"""ANEIRA My Check-In Patterns — owner-approved six-section luxury report.

This installer runs AFTER the sealed application archive has been extracted.
It changes the report's presentation only, retaining the original API endpoints,
all existing dashboard ids, export handlers and account-scoped data services.
"""
from __future__ import annotations

from pathlib import Path

HTML_START = '<div class="cards">'
HTML_END = '</div><p id="message" role="status"></p>'
STABLE_IDS = (
    "streak", "count", "energy", "stress", "clarity", "physical",
    "energy-bars", "stress-bars", "clarity-bars", "physical-bars",
    "feelings", "focus", "reflections-recorded", "active-goals",
    "completed-goals", "routine-steps", "ai-calibrations",
    "ai-midday-states", "ai-top-needs", "grief-chapters", "grief-summary",
    "am-print-patterns", "am-download-patterns", "message",
)

REPORT = """<div class="pattern-sections">
<section class="report-section report-overview" aria-labelledby="overview-title">
  <div class="section-ribbon">01 — OVERVIEW</div>
  <div class="overview-grid">
    <div class="overview-intro"><div class="section-lotus" aria-hidden="true">✿</div>
      <div><h2 id="overview-title">My Check-In Patterns</h2><p>A snapshot of your recorded check-ins for the selected period.</p></div></div>
    <div class="overview-facts">
      <div class="fact"><span>Reporting Period</span><strong id="report-period">Your recorded dates</strong></div>
      <div class="fact"><span>Recorded Days</span><strong id="count">—</strong></div>
      <div class="fact"><span>Check-In Streak</span><strong id="streak">—</strong></div>
    </div>
  </div>
</section>
<section class="report-section report-wellness" aria-labelledby="wellness-title">
  <div class="section-ribbon">02 — WELLNESS TRENDS</div>
  <h2 id="wellness-title">How You've Been Doing</h2>
  <p class="section-subtitle">Your average ratings and trends over time.</p>
  <div class="metric-grid">
    <div class="metric-box"><h3>Energy</h3><div class="metric" id="energy">—</div><div class="bars" id="energy-bars" aria-label="Energy trend"></div></div>
    <div class="metric-box"><h3>Stress</h3><div class="metric" id="stress">—</div><div class="bars" id="stress-bars" aria-label="Stress trend"></div></div>
    <div class="metric-box"><h3>Mental Clarity</h3><div class="metric" id="clarity">—</div><div class="bars" id="clarity-bars" aria-label="Mental clarity trend"></div></div>
    <div class="metric-box"><h3>Physical Well-Being</h3><div class="metric" id="physical">—</div><div class="bars" id="physical-bars" aria-label="Physical well-being trend"></div></div>
  </div>
  <div class="sleep-line"><h3>Sleep Patterns</h3><div><span>Avg. Sleep</span><strong id="sleep-mean">—</strong></div>
    <div><span>Sleep Quality</span><strong id="sleep-quality-trend">—</strong></div>
    <div class="bars" id="sleep-trend" aria-label="Recorded hours of sleep over time"></div></div>
</section>
<section class="report-section report-emotions" aria-labelledby="emotion-title">
  <div class="section-ribbon">03 — EMOTIONAL PATTERNS</div>
  <h2 id="emotion-title">How You've Been Feeling</h2>
  <p class="section-subtitle">Your most frequent feelings and how they relate to your daily ratings.</p>
  <div class="analysis-grid">
    <div class="analysis-card"><h3>Most Selected Feelings</h3><div id="feelings"></div></div>
    <div class="analysis-card insights"><h3>What This Shows</h3><div id="insight-feelings" class="insight-copy">Your patterns will appear as you record check-ins.</div></div>
  </div>
</section>
<section class="report-section report-priorities" aria-labelledby="focus-title">
  <div class="section-ribbon">04 — DAILY PRIORITIES</div>
  <h2 id="focus-title">Where Your Focus Has Been</h2>
  <p class="section-subtitle">The areas you've prioritized most during this period.</p>
  <div class="analysis-grid">
    <div class="analysis-card"><div id="focus"></div></div>
    <div class="analysis-card insights"><h3>Focus Insight</h3><div id="insight-focus" class="insight-copy">Your focus patterns will appear here.</div></div>
  </div>
</section>
<section class="report-section report-findings" aria-labelledby="findings-title">
  <div class="section-ribbon">05 — KEY FINDINGS</div>
  <h2 id="findings-title">Patterns Worth Noticing</h2>
  <p class="section-subtitle">Key takeaways from your recorded data.</p>
  <div id="insight-key" class="finding-lines" aria-live="polite">Your findings will appear as you record daily check-ins.</div>
</section>
<div class="report-page-break" aria-hidden="true"><span>✿</span></div>
<section class="report-section report-additional" aria-labelledby="additional-title">
  <div class="section-ribbon">06 — ADDITIONAL ACTIVITY</div>
  <h2 id="additional-title">Additional Activity</h2>
  <p class="section-subtitle">Your Daily Tools activity for this period.</p>
  <div class="activity-rows">
    <div class="activity-row"><span class="activity-mark" aria-hidden="true">❦</span><div><h3>Daily Reflections</h3><p>Your recorded personal reflections.</p></div><strong class="activity-count" id="reflections-recorded">—</strong></div>
    <div class="activity-row"><span class="activity-mark" aria-hidden="true">◎</span><div><h3>Active Goals</h3><p>Goals you're currently working on.</p></div><strong class="activity-count" id="active-goals">—</strong></div>
    <div class="activity-row"><span class="activity-mark" aria-hidden="true">◉</span><div><h3>Completed Goals</h3><p>Goals you've finished.</p></div><strong class="activity-count" id="completed-goals">—</strong></div>
    <div class="activity-row"><span class="activity-mark" aria-hidden="true">◇</span><div><h3>Routine Steps Completed</h3><p>Your completed daily routine steps.</p></div><strong class="activity-count" id="routine-steps">—</strong></div>
  </div>
</section>
</div>
<div hidden aria-hidden="true" class="legacy-pattern-data-contract">
  <span id="ai-calibrations"></span><div id="ai-midday-states"></div><div id="ai-top-needs"></div>
  <span id="grief-chapters"></span><span id="grief-summary"></span>
</div>"""


# Decorative artwork cropped solely from the member-approved reference image.
_ART = {"footer":"UklGRmAFAABXRUJQVlA4IFQFAABwKwCdASo2AUYAPyWCuFWuKDI2rDQ7GtAkiWIG+OdZvpUk+P5yfd6VJCN/GiyyE1WcA00dKQRDWUgesSALb3cGi2wPDGO7OiGsHe0F+VrjJF0nv27YmSK/53ycRsrz5AATylu6KlY3/njNzHTcSEwpBCbg1EfLIrP9e6m67X98PUrPLwlzgYx/cUYuxF/ZY/7k+1BLog94PKX3JbSGcpBP70W5zv+zBBGH45Apxf3mbQ14BM30M1sSXzy/+9dZPeZfYAuKyPOBBkfxlBzvSasiaeeH0ouew8OdLxJefDIjy+ZSmmyZWSD4ZbYSbA3KPLzP9rcoDFf6aUZh/Winc6idx6bVgqpZPGz+ZuPJCDcwxP6nFqEtQOLjIaPRK4zRq7huId7gDEFO/wbaFalcgNsopcJS53ClI7nwioRPnbr1d1RimSpwFfzGOyD9b6pSnVP9ZYjdpU6uQEGKFzdWI0L4RKVsAAD+5xggXukMiRqlLB16H/JwaAiMMm846hcxjxDbcjAM0Is+BSwgwJrdLCJLuYe2kAYkHnAR6uO+QrJBHIywQSY9yn4o1XyS1xrdhYJmg/OTDHMd+44vcrtx+w6xbOoRhisxCxluBGz2R3vgJY5OblqaANCd7XDO6SXQyv+/9FEXQYbWAg5/9ymjnc+SRxGyGJOxB9gjNdCXrtfv4ky0b0bcBEUCq4YFZO0D/mMcJvrK7PuANt8+/8T045O5gCQ2uQzVhYb4weFIbKSn+9W0yHDyQgrVzkb0JcNoQwwykDNNUedqOjCdhL2EOD/fFTC5its+5T+AcOaX49/wxr5BrsXJ4mgrPrnUXIYbtTVUuhm7YmrqsDB65MOPwsAubru5wUjMVbhB7k2+atneHOKtYaxqcmK5johAqqeROzm/cDSRJd7r82Rqf9fB7B44bPKHIQa0m1TGjaGVdR4AFuGB3400ZT3l0ASnuzY+ywEnr4lSvcA3CDwV0wg+dXVhIEcdCzX93Zc1C0OGpCdOCtw99elWQ1FUkviSkqwxgI14OaLuJhrsSP+EqDARhrDzVhYZbeApvM8GsG7WCJVir8Eo/OM4L+ZFmX1bt5CbWHveWN+FlGydnMt5Kum7XtTRpUaG28h2XDTz/q/E2buFW56qknIBnXEj001SFzH2ANRVmWcnaiqkvrGkrCLOTC/p5qi935zFItdrUZfI2aboyEEM29E5x2cn5bzuuEfAv7CVqAJI1RYl+gK+4uZ/j3NsdASLZR4dctFdleCaEhxxi4Q4gD+//gZ0IfhUxsjp/VRNh4hgf+VAuagnMLgjRI+IWVVLKB9B2ChxkPt7llgAGB3a4d0vmmVx8Mt22uErOd6OCgsf0/7UYRlBeWvDcgKuoQ3sGddElO7LmraJ551R6tObE6L6lmec1Q2qsLLGQzeQoasNQMwbRhL6JPYpb67jooPii771Behpbx3I4cQKDNZJLfTvTXnxsv2b7IM+HHujkopLU5GUei97Mvcv2h7WdpMPj2LtR3pmoaS7Bk5idizLtemBd7LGs31ny8HZFt8t5Vmv+r3scFfQUceZ3MZu9a5f8fmRsWLfMpTgatnFw3pWKubEUEWY/gNLXVvhZc9q/lK4qjlbXdV3PnLdDKiQEaRYkdnCZOG22q7kdfwMEJGmrDvHIPJTBiyPm0L1lUjEBERvatVpxmTGASCSpl4EPx9814Kcr5qjzt5ArI7QZE1kcyFTnC+702BLi3KfQeD46PSNqSpExFdWWRzbG9wNB2ZmnVNGAMnfzgFvihM8jQks4ORNy0XKn3UA/O/vM109C/DhZVKcdI8SqLSaI3zabQAAAA==","top_left":"UklGRr4BAABXRUJQVlA4ILIBAABwDACdASqCACkAPwFysFKrJq8vqZIMofAgCUAYv45R7iTpHEXLhalGZ3Bolc2b//x7xA3RaVEbzlWZzJ87BpNrdmvaIcBtpNNb0TrL+71mp5Xopjx+FTwdod//futeC6ZzmvHZucItvac6s4AA/u/ZO54LQOdOPPPhz+T9oWBnAASGbppiDhJV0QBV4as0kbhO3P5uLMVsSHi9WeCsgNCKbBNPViy/sgJg1+KWMq781EUxPdO90KLAj5HdXpDc4zACCIdpLVeZrva0pOPHCp964VNf9JMwk3yvucMAhh3hp1zVJj6uESrH4AWtvxPI8eKjq0tocYKJ7qbb0epNB2rIaWwta5a/RLt7Ay7XGV4TOqeeso1CR/v54PndcScPjmvLjwY0giWs/QqayUCWmI2s/o4ryf9JLWPEHgXccoYURpYJm/kElDAbmz2h9wI8yxxtPBzc5bWeF7GY+aN2zSRz7WUbj73kSNkwI9Lps7BVqNYzS3Da8MgPAEJlhgLpMN2N13pnp7jcV4lybUF/hBoq8k7Ajcm6xL47c8JGGhIX3RmkB9ml6HiUCz3tBSRcCAAAAA==","top_right":"UklGRqABAABXRUJQVlA4IJQBAADwDACdASqCACkAPwF0s1QrJqSsqZIKGZAgCUAZewfKdgNQHOeFksWMh+xU1O7OMdLNtFkR2vS6MuZ+QPT4ue3p5/NF3PtuRLHhMmIEry8oJqdWcnGR2lR9Y8CIIO4reZ0KdgdBPH8Bk8ARpG7yoHpIAP7tPs/C8WgGgJYPhNIsSs+RxGfXgb+NqZ+x8/1uqXFVcTWA7KQ4w19vkhkUeSxAmqHGPRVgHm7HG8E5WqeIcKFz+K+PCLzAEdvoriboiGjNA8WPAID+5BMK03dVw6pBo76BZWzFjrJ1uibxSHyoC1EC4itTL+JOl1X83j+p2ov8kjNZyq3CVppq5Jl16WQmzn8Gem3WbBOWBpuj+bUHH47kBq5a7kRGRhW1APvHN9JCtTfd4E5r8u2Eus7coW/+e6ZOvlfLKfhfFCVrnMflG+NI85B5UWB5MsuM7OYC1c/SftdsffpWNrnVJL9d1OTtOi/KVkruKSu7pPWugx2rCluL9P+AJwVCGmyiM89cez27wkSaY9Gr28KnZN9A4s+dy+ZAAA==","lotus":"UklGRkoBAABXRUJQVlA4ID4BAADwCQCdASo4ADYAPzmUvVkvKiYlKBQMAeAnCWQAxnQdSyq/pkElTnxElnC/jyNhm+ElYuw+JMCXVBTM/tzG4hvwJZ0sUSRa/f0KtFi72oMmyC25wc4QGxsAAP7zcJRStVlm7S7odkLBLMwSBvpTOmejav276HEOPzrxwnMvM4icYF6oRl69Gu0lioN6QJaqmKEWmbe0x23fC6tHTGFlsDCWI1D6F0b0uyMdOZ1puwI+VDfuRGytEgRMk3cXhJNyoOe6XE5a6dWgXAnxNk9PvrwA4jDRJoUeZzo4+9CD4Lg3pLKWIBAzw5tG3qZpwKraD+sVNmixBNqvCVGX6XJj85wQI3JgEQS4DSVN3FYoa/SD3N25dboCH6/OH2rmABV62cxaOPBUTL98EKtJENSH9USXODNrqrKwxZRKxNHHgAA="}

STYLE = r"""
/* Owner-approved ANEIRA Light Champagne, Rose-Gold and Plum Patterns Report.
   Isolated to body.pattern-luxe; generated data stays dynamic. */
*{box-sizing:border-box}
body.pattern-luxe{
  margin:0;color:#53183c;font-family:Georgia,"Times New Roman",serif;
  background:
  radial-gradient(ellipse 65% 8% at 0% 0%,rgba(233,106,128,.32),transparent 85%),
  radial-gradient(ellipse 70% 9% at 100% 0%,rgba(218,132,117,.29),transparent 85%),
  linear-gradient(180deg,#fff8f0 0%,#fff3e9 35%,#ffece0 72%,#fae0de 100%);
}
.pattern-luxe main{width:min(100%,920px);max-width:920px;padding:10px clamp(8px,2.3vw,20px) 20px;margin:auto}
.pattern-luxe main:before{
 content:"";display:block;height:19px;margin:-6px -7px 1px;
 background:linear-gradient(165deg,transparent 18%,rgba(190,81,104,.25) 28%,#fff4d6 35%,rgba(209,128,80,.55) 39%,transparent 51%),
 linear-gradient(195deg,transparent 36%,rgba(215,104,119,.25) 45%,rgba(240,184,102,.5) 51%,transparent 65%);
 border-radius:50%;pointer-events:none;
}
.pattern-luxe .top{display:flex;justify-content:space-between;align-items:center;border:0;padding:0 4px}
.pattern-luxe .top a{font:500 clamp(10px,1.7vw,13px) Georgia,serif;color:#793d58;text-decoration:underline;text-decoration-color:#ddb681;text-underline-offset:3px}
.pattern-luxe .top .brand{
 font:500 clamp(27px,5vw,40px)/1 Georgia,serif;color:#541738;letter-spacing:.13em;
 text-shadow:0 1px #fff,0 0 11px #fff4ec;
}
.pattern-luxe h1{
 margin:5px 0 1px;text-align:center;
 font:italic 600 clamp(24px,5.3vw,39px)/1.1 Georgia,serif;color:#6d1947;
}
.pattern-luxe h1+p{margin:0;text-align:center;font:400 clamp(10px,1.9vw,14px)/1.3 Georgia,serif;color:#531e3d}
.pattern-luxe .am-export-actions{margin:5px 0 9px;justify-content:center;gap:10px}
.pattern-luxe .am-export-actions button{
 min-width:90px;padding:5px 12px;border-radius:999px;
 font:600 11px Georgia,serif;color:#fff4f3;
 border:1px solid #d29a5a;
 background:linear-gradient(180deg,#d87899,#9d365f 52%,#6c173c);
 box-shadow:inset 0 1px #ffe6d6,0 2px 4px rgba(106,28,48,.19);
}
.pattern-luxe .pattern-sections{display:grid;gap:14px}
.pattern-luxe .report-section{
 position:relative;margin:4px 0 0;padding:18px 11px 12px;
 min-width:0;border:1px solid #d5a25e;border-radius:20px;
 background:
 radial-gradient(ellipse 70% 40% at 12% 4%,rgba(255,255,255,.82),transparent 84%),
 linear-gradient(155deg,rgba(255,252,244,.96),rgba(255,237,224,.94) 79%,rgba(255,225,206,.89));
 box-shadow:0 4px 9px rgba(156,86,63,.12),inset 0 1px #fffefb,0 0 0 2px rgba(243,206,155,.28);
 break-inside:avoid;
}
.pattern-luxe .report-section:after{content:"";position:absolute;inset:4px;border:1px solid rgba(193,126,67,.12);border-radius:16px;pointer-events:none}
.pattern-luxe .section-ribbon{
 position:absolute;top:-11px;left:11px;z-index:2;max-width:calc(100% - 22px);
 padding:4px 13px 3px;border-radius:999px;
 color:#fff6ec;font:700 clamp(10px,1.9vw,14px)/1 Georgia,serif;white-space:nowrap;
 border:1px solid #d5a563;
 background:linear-gradient(180deg,#ef9eac 0%,#ae466e 45%,#7b214e 100%);
 box-shadow:inset 0 1px #ffe9db,0 2px 4px rgba(122,37,59,.22);
}
.pattern-luxe .report-section>h2{
 font:italic 600 clamp(21px,3.8vw,30px)/1.1 Georgia,serif;
 text-align:center;color:#721b49;margin:0;letter-spacing:-.035em;
}
.pattern-luxe .section-subtitle{margin:2px 0 7px;text-align:center;font:400 clamp(10px,1.7vw,13px)/1.25 Georgia,serif;color:#54203d}
.pattern-luxe .overview-grid{display:grid;grid-template-columns:1.1fr 1fr;gap:8px;align-items:center}
.pattern-luxe .overview-intro{display:flex;align-items:center;gap:9px;border-right:1px solid #d7aa7a;padding-right:7px}
.pattern-luxe .section-lotus{font:41px/1 Georgia,serif;color:#cf688a;text-shadow:0 0 6px #f6b28b,0 1px #fff6d4}
.pattern-luxe .overview-intro h2{font:italic 600 clamp(17px,3.1vw,24px)/1.05 Georgia,serif;color:#762249;margin:0 0 4px}
.pattern-luxe .overview-intro p{margin:0;font:400 clamp(10px,1.8vw,13px)/1.25 Georgia,serif}
.pattern-luxe .overview-facts{display:grid;gap:4px;padding-left:5px}
.pattern-luxe .fact{display:flex;justify-content:space-between;align-items:baseline;gap:6px;border-bottom:1px solid #ebcfb4;padding-bottom:2px}
.pattern-luxe .fact span{font:600 clamp(10px,1.75vw,13px) Georgia,serif}
.pattern-luxe .fact strong{font:700 clamp(11px,2vw,15px) Georgia,serif;color:#761f48;white-space:nowrap}
.pattern-luxe #report-period{white-space:normal;text-align:right}
.pattern-luxe .metric-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:7px;margin-top:8px}
.pattern-luxe .metric-box{
 min-width:0;padding:7px 3px 5px;border:1px solid #ddb283;border-radius:13px;
 background:linear-gradient(150deg,#fffdfa,#ffe7d7);
 box-shadow:0 2px 4px #b1795940,inset 0 1px #fff;
 text-align:center;
}
.pattern-luxe .metric-box h3{min-height:26px;margin:0 0 3px;font:600 clamp(10px,1.75vw,14px)/1.05 Georgia,serif}
.pattern-luxe .metric{font:500 clamp(18px,3.5vw,29px)/1.15 Georgia,serif;color:#99562e;font-variant-numeric:tabular-nums}
.pattern-luxe .bars{margin-top:3px;height:33px;min-width:0;display:flex;align-items:end;gap:3px}
.pattern-luxe .bar{background:linear-gradient(#f5b4b5,#b33d7d);border-radius:2px 2px 0 0;min-width:3px;flex:1}
.pattern-luxe svg.spark{display:block;width:100%;height:100%;overflow:visible}
.pattern-luxe .sleep-line{
 display:grid;grid-template-columns:1.04fr .7fr .85fr 1.1fr;gap:5px;align-items:center;
 border:1px solid #e0b589;border-radius:12px;padding:6px 8px;margin-top:8px;
 background:linear-gradient(145deg,#fffcf5,#ffeadf);
}
.pattern-luxe .sleep-line h3{margin:0;font:italic 600 clamp(12px,2.2vw,17px)/1 Georgia,serif;color:#7c2c4e}
.pattern-luxe .sleep-line>div:not(.bars){border-left:1px solid #d8a77e;padding-left:7px}
.pattern-luxe .sleep-line span{display:block;font:500 clamp(9px,1.5vw,12px) Georgia,serif;color:#60324a}
.pattern-luxe .sleep-line strong{font:600 clamp(12px,2.1vw,17px) Georgia,serif;color:#99552e}
.pattern-luxe .sleep-line .bars{margin-top:0;height:33px}
.pattern-luxe .analysis-grid{display:grid;grid-template-columns:1.35fr 1fr;gap:8px}
.pattern-luxe .analysis-card{min-width:0;border:1px solid #deb382;border-radius:14px;padding:7px 9px;background:linear-gradient(155deg,#fffdf7,#ffe5d6);box-shadow:0 2px 4px #d8a68e4d}
.pattern-luxe .analysis-card h3{font:italic 600 clamp(13px,2.15vw,18px)/1.15 Georgia,serif;margin:0 0 5px;color:#7a2450}
.pattern-luxe .row{display:grid;grid-template-columns:minmax(0,.85fr) minmax(24px,1fr) auto;align-items:center;gap:6px;min-height:20px;padding:2px 0;border-bottom:1px solid #ecd5c8;font:500 clamp(10px,1.55vw,13px)/1.2 Georgia,serif;position:relative}
.pattern-luxe .row:before{content:"";grid-column:2;grid-row:1;align-self:center;width:var(--barpct,0%);height:9px;border-radius:99px;background:linear-gradient(90deg,#b62f6b,#f3bec3)}
.pattern-luxe .row span{grid-column:1;grid-row:1}
.pattern-luxe .row strong{grid-column:3;grid-row:1;white-space:nowrap;font:600 clamp(9px,1.48vw,12px) Georgia,serif;color:#5c2545}
.pattern-luxe .analysis-card.insights{padding:8px 9px}
.pattern-luxe .insight-copy{font:400 clamp(10px,1.75vw,13px)/1.3 Georgia,serif;color:#4e2340;overflow-wrap:anywhere}
.pattern-luxe .insight-copy p{margin:0 0 7px;padding-left:13px;position:relative}
.pattern-luxe .insight-copy p:before{content:"✓";position:absolute;left:0;color:#a95e3a;font-weight:700}
.pattern-luxe .insight-copy p:last-child{margin-bottom:0}
.pattern-luxe .finding-lines{margin-top:8px;border:1px solid #e3ba96;border-radius:12px;padding:6px 12px;background:linear-gradient(145deg,#fffef8,#ffe9df)}
.pattern-luxe .finding-lines p{margin:0;padding:4px 0 4px 18px;position:relative;border-bottom:1px solid #ecd0bc;font:500 clamp(10px,1.75vw,13px)/1.28 Georgia,serif}
.pattern-luxe .finding-lines p:last-child{border-bottom:0}
.pattern-luxe .finding-lines p:before{content:"✓";color:#b12d65;position:absolute;left:1px;font-size:14px;font-weight:700}
.pattern-luxe .report-page-break{margin:10px 0 14px;border:0;display:flex;align-items:center;gap:12px;justify-content:center;color:#cf6d8f}
.pattern-luxe .report-page-break:before,.pattern-luxe .report-page-break:after{content:"";width:38%;height:13px;border-top:2px solid #e1a470;border-radius:50%;background:linear-gradient(90deg,transparent,#f5c2c0,transparent)}
.pattern-luxe .report-page-break span{font:32px Georgia,serif;text-shadow:0 1px 7px #ef9bae}
.pattern-luxe .report-additional{margin-top:3px;padding-bottom:19px}
.pattern-luxe .activity-rows{display:grid;gap:9px;margin-top:10px}
.pattern-luxe .activity-row{
 display:grid;grid-template-columns:42px minmax(0,1fr) 55px;gap:10px;
 align-items:center;min-height:58px;padding:8px 10px;border:1px solid #d9a572;border-radius:13px;
 background:linear-gradient(130deg,#fffdf3 7%,#ffecde 82%);
 box-shadow:0 2px 6px rgba(151,69,62,.2),inset 0 2px #fff;
}
.pattern-luxe .activity-mark{border-right:1px solid #d6a17e;text-align:center;font:29px/1 Georgia,serif;color:#ba7236}
.pattern-luxe .activity-row h3{font:italic 600 clamp(15px,2.8vw,20px)/1.1 Georgia,serif;margin:0;color:#7f2850}
.pattern-luxe .activity-row p{font:400 clamp(10px,1.8vw,13px)/1.22 Georgia,serif;margin:3px 0 0;color:#4e2340}
.pattern-luxe .activity-count{
 text-align:center;border:1px solid #e2b98c;border-radius:13px;padding:4px 1px;
 background:linear-gradient(140deg,#fffdfa,#ffeddd);
 color:#9b572b;font:500 27px Georgia,serif;
 box-shadow:0 2px 4px #c2875e52;
}
.pattern-luxe .legacy-pattern-data-contract{display:none!important}
.pattern-luxe #message{font:12px/1.4 Georgia,serif;color:#70405a;margin:10px 0}
.pattern-luxe main:after{
 content:"✿";display:block;margin:8px -10px -15px;text-align:center;
 font:50px/1.2 Georgia,serif;color:#d87290;text-shadow:0 0 9px #f2a87b;
 border-bottom:10px solid rgba(226,125,153,.20);border-radius:0 0 50% 50%;
}
@media(min-width:660px){
 .pattern-luxe main{padding-left:22px;padding-right:22px}
 .pattern-luxe .pattern-sections{gap:24px}
 .pattern-luxe .report-section{padding:27px 22px 20px}
 .pattern-luxe .analysis-card{padding:13px 18px}
 .pattern-luxe .activity-row{min-height:75px;grid-template-columns:60px minmax(0,1fr) 80px}
 .pattern-luxe .metric-box{padding:16px 8px}
 .pattern-luxe .metric-grid{gap:14px}
}
@media(max-width:380px){
 .pattern-luxe .report-section{padding:17px 7px 10px}
 .pattern-luxe .analysis-grid{grid-template-columns:1.2fr 1fr;gap:5px}
 .pattern-luxe .analysis-card{padding:5px}
 .pattern-luxe .row{gap:3px;font-size:9px}
 .pattern-luxe .overview-intro{gap:4px}
 .pattern-luxe .section-lotus{font-size:28px}
 .pattern-luxe .activity-row{grid-template-columns:33px minmax(0,1fr) 49px;gap:6px}
 .pattern-luxe .metric-grid{gap:4px}
 .pattern-luxe .metric-box{padding-left:2px;padding-right:2px}
}
@media print{
 body.pattern-luxe{background:#fff!important}
 .pattern-luxe .top,.pattern-luxe .am-export-actions{display:none!important}
 .pattern-luxe main{max-width:none;padding:0}
 .pattern-luxe .pattern-sections{gap:12px}
 .pattern-luxe .report-section{box-shadow:none;break-inside:avoid}
 .pattern-luxe .report-page-break{break-before:page}
 .pattern-luxe .report-additional{break-inside:avoid}
}
"""


ART_STYLE = r"""
.pattern-luxe main:before{
 height:40px;
 background-image:url("data:image/webp;base64,UklGRr4BAABXRUJQVlA4ILIBAABwDACdASqCACkAPwFysFKrJq8vqZIMofAgCUAYv45R7iTpHEXLhalGZ3Bolc2b//x7xA3RaVEbzlWZzJ87BpNrdmvaIcBtpNNb0TrL+71mp5Xopjx+FTwdod//futeC6ZzmvHZucItvac6s4AA/u/ZO54LQOdOPPPhz+T9oWBnAASGbppiDhJV0QBV4as0kbhO3P5uLMVsSHi9WeCsgNCKbBNPViy/sgJg1+KWMq781EUxPdO90KLAj5HdXpDc4zACCIdpLVeZrva0pOPHCp964VNf9JMwk3yvucMAhh3hp1zVJj6uESrH4AWtvxPI8eKjq0tocYKJ7qbb0epNB2rIaWwta5a/RLt7Ay7XGV4TOqeeso1CR/v54PndcScPjmvLjwY0giWs/QqayUCWmI2s/o4ryf9JLWPEHgXccoYURpYJm/kElDAbmz2h9wI8yxxtPBzc5bWeF7GY+aN2zSRz7WUbj73kSNkwI9Lps7BVqNYzS3Da8MgPAEJlhgLpMN2N13pnp7jcV4lybUF/hBoq8k7Ajcm6xL47c8JGGhIX3RmkB9ml6HiUCz3tBSRcCAAAAA=="),url("data:image/webp;base64,UklGRqABAABXRUJQVlA4IJQBAADwDACdASqCACkAPwF0s1QrJqSsqZIKGZAgCUAZewfKdgNQHOeFksWMh+xU1O7OMdLNtFkR2vS6MuZ+QPT4ue3p5/NF3PtuRLHhMmIEry8oJqdWcnGR2lR9Y8CIIO4reZ0KdgdBPH8Bk8ARpG7yoHpIAP7tPs/C8WgGgJYPhNIsSs+RxGfXgb+NqZ+x8/1uqXFVcTWA7KQ4w19vkhkUeSxAmqHGPRVgHm7HG8E5WqeIcKFz+K+PCLzAEdvoriboiGjNA8WPAID+5BMK03dVw6pBo76BZWzFjrJ1uibxSHyoC1EC4itTL+JOl1X83j+p2ov8kjNZyq3CVppq5Jl16WQmzn8Gem3WbBOWBpuj+bUHH47kBq5a7kRGRhW1APvHN9JCtTfd4E5r8u2Eus7coW/+e6ZOvlfLKfhfFCVrnMflG+NI85B5UWB5MsuM7OYC1c/SftdsffpWNrnVJL9d1OTtOi/KVkruKSu7pPWugx2rCluL9P+AJwVCGmyiM89cez27wkSaY9Gr28KnZN9A4s+dy+ZAAA==");
 background-repeat:no-repeat;
 background-size:36% 100%,36% 100%;
 background-position:left top,right top;
 border-radius:0;
}
.pattern-luxe .section-lotus{
 font-size:0;display:block;flex:none;width:54px;height:52px;
 background:url("data:image/webp;base64,UklGRkoBAABXRUJQVlA4ID4BAADwCQCdASo4ADYAPzmUvVkvKiYlKBQMAeAnCWQAxnQdSyq/pkElTnxElnC/jyNhm+ElYuw+JMCXVBTM/tzG4hvwJZ0sUSRa/f0KtFi72oMmyC25wc4QGxsAAP7zcJRStVlm7S7odkLBLMwSBvpTOmejav276HEOPzrxwnMvM4icYF6oRl69Gu0lioN6QJaqmKEWmbe0x23fC6tHTGFlsDCWI1D6F0b0uyMdOZ1puwI+VDfuRGytEgRMk3cXhJNyoOe6XE5a6dWgXAnxNk9PvrwA4jDRJoUeZzo4+9CD4Lg3pLKWIBAzw5tG3qZpwKraD+sVNmixBNqvCVGX6XJj85wQI3JgEQS4DSVN3FYoa/SD3N25dboCH6/OH2rmABV62cxaOPBUTL98EKtJENSH9USXODNrqrKwxZRKxNHHgAA=") center/contain no-repeat;
 text-shadow:none;
}
.pattern-luxe main:after{
 content:"";display:block;height:76px;margin:12px -10px -15px;
 border:0;border-radius:0;
 background:url("data:image/webp;base64,UklGRmAFAABXRUJQVlA4IFQFAABwKwCdASo2AUYAPyWCuFWuKDI2rDQ7GtAkiWIG+OdZvpUk+P5yfd6VJCN/GiyyE1WcA00dKQRDWUgesSALb3cGi2wPDGO7OiGsHe0F+VrjJF0nv27YmSK/53ycRsrz5AATylu6KlY3/njNzHTcSEwpBCbg1EfLIrP9e6m67X98PUrPLwlzgYx/cUYuxF/ZY/7k+1BLog94PKX3JbSGcpBP70W5zv+zBBGH45Apxf3mbQ14BM30M1sSXzy/+9dZPeZfYAuKyPOBBkfxlBzvSasiaeeH0ouew8OdLxJefDIjy+ZSmmyZWSD4ZbYSbA3KPLzP9rcoDFf6aUZh/Winc6idx6bVgqpZPGz+ZuPJCDcwxP6nFqEtQOLjIaPRK4zRq7huId7gDEFO/wbaFalcgNsopcJS53ClI7nwioRPnbr1d1RimSpwFfzGOyD9b6pSnVP9ZYjdpU6uQEGKFzdWI0L4RKVsAAD+5xggXukMiRqlLB16H/JwaAiMMm846hcxjxDbcjAM0Is+BSwgwJrdLCJLuYe2kAYkHnAR6uO+QrJBHIywQSY9yn4o1XyS1xrdhYJmg/OTDHMd+44vcrtx+w6xbOoRhisxCxluBGz2R3vgJY5OblqaANCd7XDO6SXQyv+/9FEXQYbWAg5/9ymjnc+SRxGyGJOxB9gjNdCXrtfv4ky0b0bcBEUCq4YFZO0D/mMcJvrK7PuANt8+/8T045O5gCQ2uQzVhYb4weFIbKSn+9W0yHDyQgrVzkb0JcNoQwwykDNNUedqOjCdhL2EOD/fFTC5its+5T+AcOaX49/wxr5BrsXJ4mgrPrnUXIYbtTVUuhm7YmrqsDB65MOPwsAubru5wUjMVbhB7k2+atneHOKtYaxqcmK5johAqqeROzm/cDSRJd7r82Rqf9fB7B44bPKHIQa0m1TGjaGVdR4AFuGB3400ZT3l0ASnuzY+ywEnr4lSvcA3CDwV0wg+dXVhIEcdCzX93Zc1C0OGpCdOCtw99elWQ1FUkviSkqwxgI14OaLuJhrsSP+EqDARhrDzVhYZbeApvM8GsG7WCJVir8Eo/OM4L+ZFmX1bt5CbWHveWN+FlGydnMt5Kum7XtTRpUaG28h2XDTz/q/E2buFW56qknIBnXEj001SFzH2ANRVmWcnaiqkvrGkrCLOTC/p5qi935zFItdrUZfI2aboyEEM29E5x2cn5bzuuEfAv7CVqAJI1RYl+gK+4uZ/j3NsdASLZR4dctFdleCaEhxxi4Q4gD+//gZ0IfhUxsjp/VRNh4hgf+VAuagnMLgjRI+IWVVLKB9B2ChxkPt7llgAGB3a4d0vmmVx8Mt22uErOd6OCgsf0/7UYRlBeWvDcgKuoQ3sGddElO7LmraJ551R6tObE6L6lmec1Q2qsLLGQzeQoasNQMwbRhL6JPYpb67jooPii771Behpbx3I4cQKDNZJLfTvTXnxsv2b7IM+HHujkopLU5GUei97Mvcv2h7WdpMPj2LtR3pmoaS7Bk5idizLtemBd7LGs31ny8HZFt8t5Vmv+r3scFfQUceZ3MZu9a5f8fmRsWLfMpTgatnFw3pWKubEUEWY/gNLXVvhZc9q/lK4qjlbXdV3PnLdDKiQEaRYkdnCZOG22q7kdfwMEJGmrDvHIPJTBiyPm0L1lUjEBERvatVpxmTGASCSpl4EPx9814Kcr5qjzt5ArI7QZE1kcyFTnC+702BLi3KfQeD46PSNqSpExFdWWRzbG9wNB2ZmnVNGAMnfzgFvihM8jQks4ORNy0XKn3UA/O/vM109C/DhZVKcdI8SqLSaI3zabQAAAA==") center/100% 100% no-repeat;
}
.pattern-luxe .report-page-break span{
 font-size:0;display:block;width:120px;height:54px;
 background:url("data:image/webp;base64,UklGRmAFAABXRUJQVlA4IFQFAABwKwCdASo2AUYAPyWCuFWuKDI2rDQ7GtAkiWIG+OdZvpUk+P5yfd6VJCN/GiyyE1WcA00dKQRDWUgesSALb3cGi2wPDGO7OiGsHe0F+VrjJF0nv27YmSK/53ycRsrz5AATylu6KlY3/njNzHTcSEwpBCbg1EfLIrP9e6m67X98PUrPLwlzgYx/cUYuxF/ZY/7k+1BLog94PKX3JbSGcpBP70W5zv+zBBGH45Apxf3mbQ14BM30M1sSXzy/+9dZPeZfYAuKyPOBBkfxlBzvSasiaeeH0ouew8OdLxJefDIjy+ZSmmyZWSD4ZbYSbA3KPLzP9rcoDFf6aUZh/Winc6idx6bVgqpZPGz+ZuPJCDcwxP6nFqEtQOLjIaPRK4zRq7huId7gDEFO/wbaFalcgNsopcJS53ClI7nwioRPnbr1d1RimSpwFfzGOyD9b6pSnVP9ZYjdpU6uQEGKFzdWI0L4RKVsAAD+5xggXukMiRqlLB16H/JwaAiMMm846hcxjxDbcjAM0Is+BSwgwJrdLCJLuYe2kAYkHnAR6uO+QrJBHIywQSY9yn4o1XyS1xrdhYJmg/OTDHMd+44vcrtx+w6xbOoRhisxCxluBGz2R3vgJY5OblqaANCd7XDO6SXQyv+/9FEXQYbWAg5/9ymjnc+SRxGyGJOxB9gjNdCXrtfv4ky0b0bcBEUCq4YFZO0D/mMcJvrK7PuANt8+/8T045O5gCQ2uQzVhYb4weFIbKSn+9W0yHDyQgrVzkb0JcNoQwwykDNNUedqOjCdhL2EOD/fFTC5its+5T+AcOaX49/wxr5BrsXJ4mgrPrnUXIYbtTVUuhm7YmrqsDB65MOPwsAubru5wUjMVbhB7k2+atneHOKtYaxqcmK5johAqqeROzm/cDSRJd7r82Rqf9fB7B44bPKHIQa0m1TGjaGVdR4AFuGB3400ZT3l0ASnuzY+ywEnr4lSvcA3CDwV0wg+dXVhIEcdCzX93Zc1C0OGpCdOCtw99elWQ1FUkviSkqwxgI14OaLuJhrsSP+EqDARhrDzVhYZbeApvM8GsG7WCJVir8Eo/OM4L+ZFmX1bt5CbWHveWN+FlGydnMt5Kum7XtTRpUaG28h2XDTz/q/E2buFW56qknIBnXEj001SFzH2ANRVmWcnaiqkvrGkrCLOTC/p5qi935zFItdrUZfI2aboyEEM29E5x2cn5bzuuEfAv7CVqAJI1RYl+gK+4uZ/j3NsdASLZR4dctFdleCaEhxxi4Q4gD+//gZ0IfhUxsjp/VRNh4hgf+VAuagnMLgjRI+IWVVLKB9B2ChxkPt7llgAGB3a4d0vmmVx8Mt22uErOd6OCgsf0/7UYRlBeWvDcgKuoQ3sGddElO7LmraJ551R6tObE6L6lmec1Q2qsLLGQzeQoasNQMwbRhL6JPYpb67jooPii771Behpbx3I4cQKDNZJLfTvTXnxsv2b7IM+HHujkopLU5GUei97Mvcv2h7WdpMPj2LtR3pmoaS7Bk5idizLtemBd7LGs31ny8HZFt8t5Vmv+r3scFfQUceZ3MZu9a5f8fmRsWLfMpTgatnFw3pWKubEUEWY/gNLXVvhZc9q/lK4qjlbXdV3PnLdDKiQEaRYkdnCZOG22q7kdfwMEJGmrDvHIPJTBiyPm0L1lUjEBERvatVpxmTGASCSpl4EPx9814Kcr5qjzt5ArI7QZE1kcyFTnC+702BLi3KfQeD46PSNqSpExFdWWRzbG9wNB2ZmnVNGAMnfzgFvihM8jQks4ORNy0XKn3UA/O/vM109C/DhZVKcdI8SqLSaI3zabQAAAA==") center/cover no-repeat;
}


.pattern-luxe main:before {
 background-image:
 url("data:image/webp;base64,UklGRr4BAABXRUJQVlA4ILIBAABwDACdASqCACkAPwFysFKrJq8vqZIMofAgCUAYv45R7iTpHEXLhalGZ3Bolc2b//x7xA3RaVEbzlWZzJ87BpNrdmvaIcBtpNNb0TrL+71mp5Xopjx+FTwdod//futeC6ZzmvHZucItvac6s4AA/u/ZO54LQOdOPPPhz+T9oWBnAASGbppiDhJV0QBV4as0kbhO3P5uLMVsSHi9WeCsgNCKbBNPViy/sgJg1+KWMq781EUxPdO90KLAj5HdXpDc4zACCIdpLVeZrva0pOPHCp964VNf9JMwk3yvucMAhh3hp1zVJj6uESrH4AWtvxPI8eKjq0tocYKJ7qbb0epNB2rIaWwta5a/RLt7Ay7XGV4TOqeeso1CR/v54PndcScPjmvLjwY0giWs/QqayUCWmI2s/o4ryf9JLWPEHgXccoYURpYJm/kElDAbmz2h9wI8yxxtPBzc5bWeF7GY+aN2zSRz7WUbj73kSNkwI9Lps7BVqNYzS3Da8MgPAEJlhgLpMN2N13pnp7jcV4lybUF/hBoq8k7Ajcm6xL47c8JGGhIX3RmkB9ml6HiUCz3tBSRcCAAAAA=="),
 url("data:image/webp;base64,UklGRqABAABXRUJQVlA4IJQBAADwDACdASqCACkAPwF0s1QrJqSsqZIKGZAgCUAZewfKdgNQHOeFksWMh+xU1O7OMdLNtFkR2vS6MuZ+QPT4ue3p5/NF3PtuRLHhMmIEry8oJqdWcnGR2lR9Y8CIIO4reZ0KdgdBPH8Bk8ARpG7yoHpIAP7tPs/C8WgGgJYPhNIsSs+RxGfXgb+NqZ+x8/1uqXFVcTWA7KQ4w19vkhkUeSxAmqHGPRVgHm7HG8E5WqeIcKFz+K+PCLzAEdvoriboiGjNA8WPAID+5BMK03dVw6pBo76BZWzFjrJ1uibxSHyoC1EC4itTL+JOl1X83j+p2ov8kjNZyq3CVppq5Jl16WQmzn8Gem3WbBOWBpuj+bUHH47kBq5a7kRGRhW1APvHN9JCtTfd4E5r8u2Eus7coW/+e6ZOvlfLKfhfFCVrnMflG+NI85B5UWB5MsuM7OYC1c/SftdsffpWNrnVJL9d1OTtOi/KVkruKSu7pPWugx2rCluL9P+AJwVCGmyiM89cez27wkSaY9Gr28KnZN9A4s+dy+ZAAA=="),
 url("data:image/webp;base64,UklGRkoBAABXRUJQVlA4ID4BAADwCQCdASo4ADYAPzmUvVkvKiYlKBQMAeAnCWQAxnQdSyq/pkElTnxElnC/jyNhm+ElYuw+JMCXVBTM/tzG4hvwJZ0sUSRa/f0KtFi72oMmyC25wc4QGxsAAP7zcJRStVlm7S7odkLBLMwSBvpTOmejav276HEOPzrxwnMvM4icYF6oRl69Gu0lioN6QJaqmKEWmbe0x23fC6tHTGFlsDCWI1D6F0b0uyMdOZ1puwI+VDfuRGytEgRMk3cXhJNyoOe6XE5a6dWgXAnxNk9PvrwA4jDRJoUeZzo4+9CD4Lg3pLKWIBAzw5tG3qZpwKraD+sVNmixBNqvCVGX6XJj85wQI3JgEQS4DSVN3FYoa/SD3N25dboCH6/OH2rmABV62cxaOPBUTL98EKtJENSH9USXODNrqrKwxZRKxNHHgAA=");
 background-repeat:no-repeat,no-repeat,no-repeat;
 background-size:36% 100%,36% 100%,38px 33px;
 background-position:left top,right top,center 3px;
}
.pattern-luxe .section-lotus{
 width:56px;height:56px;
 -webkit-mask-image:radial-gradient(ellipse at center,black 55%,transparent 92%);
 mask-image:radial-gradient(ellipse at center,black 55%,transparent 92%);
}
.pattern-luxe .report-page-break span{
 -webkit-mask-image:radial-gradient(ellipse at center,black 45%,transparent 95%);
 mask-image:radial-gradient(ellipse at center,black 45%,transparent 95%);
}
.pattern-luxe main:after{
 -webkit-mask-image:radial-gradient(ellipse 85% 95% at center,black 77%,transparent 100%);
 mask-image:radial-gradient(ellipse 85% 95% at center,black 77%,transparent 100%);
}
"""

DENSITY_STYLE = r"""
/* ANEIRA phone-size density correction: preserve original visual identity and data. */
@media (max-width: 600px) {
 .pattern-luxe main{padding:2px 7px 8px}
 .pattern-luxe main:before{height:23px;background-size:31% 100%,31% 100%,24px 22px}
 .pattern-luxe .top{padding:0 3px;min-height:25px}
 .pattern-luxe .top .brand{font-size:24px;letter-spacing:.12em;line-height:1}
 .pattern-luxe .top a{font-size:10px}
 .pattern-luxe header.top{
  display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:3px;
 }
 .pattern-luxe header.top .brand{font-size:clamp(16px,5vw,24px);text-align:center}
 .pattern-luxe header.top>a{
  min-height:44px;display:flex;align-items:center;justify-content:center;text-align:center;
 }
 .pattern-luxe h1{font-size:clamp(21px,5.7vw,26px);line-height:1.05;margin:2px 0 1px}
 .pattern-luxe h1+p{font-size:10px;line-height:1.15}
 .pattern-luxe .am-export-actions{margin:4px 0 7px;gap:8px}
 .pattern-luxe .am-export-actions button{font-size:10px;padding:4px 10px;min-width:90px}
 .pattern-luxe .pattern-sections{gap:10px}
 .pattern-luxe .report-section{padding:13px 8px 7px;margin:2px 0 0;border-radius:14px;box-shadow:0 2px 5px #9c563f21,inset 0 1px #fffefb,0 0 0 1px #f3ce9b47}
 .pattern-luxe .report-section:after{inset:3px;border-radius:11px}
 .pattern-luxe .section-ribbon{top:-9px;left:9px;font-size:10px;line-height:1;padding:3px 10px}
 .pattern-luxe .report-section>h2{font-size:clamp(17px,4.55vw,21px);line-height:1.08;margin:0}
 .pattern-luxe .section-subtitle{font-size:9.5px;line-height:1.15;margin:1px 0 5px}
 .pattern-luxe .overview-grid{grid-template-columns:1fr 1.13fr;gap:5px}
 .pattern-luxe .overview-intro{gap:5px;padding-right:4px}
 .pattern-luxe .section-lotus{width:34px;height:37px}
 .pattern-luxe .overview-intro h2{font-size:clamp(12px,3.25vw,15px);line-height:1.03;margin:0 0 2px}
 .pattern-luxe .overview-intro p{font-size:9px;line-height:1.16}
 .pattern-luxe .overview-facts{gap:1px;padding-left:3px}
 .pattern-luxe .fact{gap:3px;padding-bottom:1px}
 .pattern-luxe .fact span{font-size:9px;line-height:1.1}
 .pattern-luxe .fact strong{font-size:9px;line-height:1.1}
 .pattern-luxe .metric-grid{gap:4px;margin-top:5px}
 .pattern-luxe .metric-box{padding:4px 2px 3px;border-radius:9px;box-shadow:0 1px 3px #b1795930,inset 0 1px #fff}
 .pattern-luxe .metric-box h3{font-size:9px;line-height:1.05;min-height:20px;margin:0 0 2px}
 .pattern-luxe .metric{font-size:clamp(14px,3.5vw,18px);line-height:1.05}
 .pattern-luxe .bars{height:20px;margin-top:2px}
 .pattern-luxe .sleep-line{margin-top:5px;gap:3px;padding:4px 5px;border-radius:9px;grid-template-columns:1fr .7fr .85fr 1fr}
 .pattern-luxe .sleep-line h3{font-size:11px;line-height:1.03}
 .pattern-luxe .sleep-line>div:not(.bars){padding-left:4px}
 .pattern-luxe .sleep-line span{font-size:8px;line-height:1.1}
 .pattern-luxe .sleep-line strong{font-size:11px;line-height:1.1}
 .pattern-luxe .sleep-line .bars{height:22px}
 .pattern-luxe .analysis-grid{gap:5px;grid-template-columns:1.24fr 1fr}
 .pattern-luxe .analysis-card{padding:5px 6px;border-radius:9px;box-shadow:0 1px 3px #d8a68e40}
 .pattern-luxe .analysis-card h3{font-size:clamp(10px,2.8vw,12px);line-height:1.1;margin:0 0 3px}
 .pattern-luxe .row{min-height:15px;padding:1px 0;gap:3px;font-size:9px;line-height:1.08}
 .pattern-luxe .row strong{font-size:8px;line-height:1.08}
 .pattern-luxe .row:before{height:6px}
 .pattern-luxe .analysis-card.insights{padding:5px 6px}
 .pattern-luxe .insight-copy{font-size:9px;line-height:1.2}
 .pattern-luxe .insight-copy p{padding-left:10px;margin-bottom:4px}
 .pattern-luxe .finding-lines{margin-top:5px;padding:3px 7px;border-radius:9px}
 .pattern-luxe .finding-lines p{font-size:9px;line-height:1.18;padding:3px 0 3px 12px}
 .pattern-luxe .finding-lines p:before{font-size:11px}
 .pattern-luxe .report-page-break{margin:2px 0 4px;gap:5px}
 .pattern-luxe .report-page-break span{height:26px;width:72px}
 .pattern-luxe .report-page-break:before,.pattern-luxe .report-page-break:after{height:6px}
 .pattern-luxe .report-additional{padding-bottom:8px}
 .pattern-luxe .activity-rows{gap:5px;margin-top:5px}
 .pattern-luxe .activity-row{min-height:38px;padding:4px 6px;gap:6px;grid-template-columns:26px minmax(0,1fr) 38px;border-radius:9px;box-shadow:0 1px 3px #97453e25,inset 0 1px #fff}
 .pattern-luxe .activity-mark{font-size:19px}
 .pattern-luxe .activity-row h3{font-size:clamp(11px,3vw,14px);line-height:1.05}
 .pattern-luxe .activity-row p{font-size:9px;line-height:1.08;margin:1px 0 0}
 .pattern-luxe .activity-count{font-size:18px;padding:3px 0;border-radius:8px}
 .pattern-luxe main:after{height:32px;margin:4px -5px -7px}
}
"""

INSIGHTS = r"""
function _luxeAvg(nums){return nums.length?nums.reduce((a,b)=>a+b,0)/nums.length:null;}
function _luxeNumber(v){const n=Number(v);return v===null||v===undefined||v===''||!Number.isFinite(n)?null:n;}
function _luxeDays(){return (checkinData?.days||[]).slice(0,14).reverse().filter(x=>x&&typeof x==='object');}
function _luxeLabelDate(iso){
 const d=new Date(String(iso)+'T12:00:00');
 return Number.isFinite(d.getTime())?d.toLocaleDateString('en-US',{month:'short',day:'numeric',year:'numeric'}):'—';
}
function _luxeNodeParagraph(target,words){
 const el=document.createElement('p');el.textContent=words;target.appendChild(el);
}
function _luxeSpark(id,rows,key,scale=10){
 const target=$(id);
 if(!target)return;
 const vals=rows.map(r=>_luxeNumber(r[key])).filter(v=>v!==null);
 target.replaceChildren();
 if(!vals.length){target.textContent='—';return;}
 const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
 svg.setAttribute('viewBox','0 0 120 42');svg.setAttribute('class','spark');
 svg.setAttribute('role','img');svg.setAttribute('aria-label',key+' recent trend');
 const pts=vals.map((v,i)=>[(vals.length===1?60:i*116/(vals.length-1)+2),40- Math.min(scale,Math.max(0,v))/scale*35]);
 const poly=document.createElementNS(svg.namespaceURI,'polyline');
 poly.setAttribute('points',pts.map(p=>p.join(',')).join(' '));poly.setAttribute('stroke','#b62c69');
 poly.setAttribute('stroke-width','2.1');poly.setAttribute('fill','none');poly.setAttribute('stroke-linejoin','round');svg.append(poly);
 pts.forEach(([x,y])=>{const circle=document.createElementNS(svg.namespaceURI,'circle');circle.setAttribute('cx',String(x));circle.setAttribute('cy',String(y));circle.setAttribute('r','2.3');circle.setAttribute('fill','#c34876');circle.setAttribute('stroke','#f9e3e0');circle.setAttribute('stroke-width','.8');svg.append(circle);});
 target.append(svg);
}
function _luxeJoin(rows,key){
 const counts=new Map();
 for(const r of rows)for(const item of (Array.isArray(r[key])?r[key]:[])){
  const name=String(item).trim();if(name)counts.set(name,(counts.get(name)||0)+1);
 }
 return [...counts].sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]));
}
function _luxeAssociations(rows,feel,metric){
 const selected=[],other=[];
 for(const row of rows){
  const value=_luxeNumber(row[metric]);if(value===null)continue;
  const match=(Array.isArray(row.feelings)?row.feelings:[]).some(x=>String(x).trim().toLowerCase()===feel.toLowerCase());
  (match?selected:other).push(value);
 }
 if(selected.length<2||other.length<2)return null;
 return {selected:_luxeAvg(selected),other:_luxeAvg(other)};
}
function _luxeRowsBar(id){
 const root=$(id);if(!root)return;
 const rows=[...root.querySelectorAll('.row')];
 const max=Math.max(1,...rows.map(r=>parseInt(r.querySelector('strong')?.textContent,10)||0));
 for(const row of rows){const count=parseInt(row.querySelector('strong')?.textContent,10)||0;row.style.setProperty('--barpct',(count/max*100)+'%');}
}
function renderInsights(){
 const rows=_luxeDays();
 const period=$('report-period'),sleep=$('sleep-mean'),quality=$('sleep-quality-trend'),emotions=$('insight-feelings'),focus=$('insight-focus'),findings=$('insight-key');
 if(!checkinData){period.textContent='Not available';sleep.textContent='—';quality.textContent='—';return;}
 const dates=rows.map(r=>r.date).filter(Boolean).sort();
 period.textContent=dates.length?(_luxeLabelDate(dates[0])+' – '+_luxeLabelDate(dates[dates.length-1])):'No dates recorded';
 for(const key of ['energy','stress','clarity','physical'])_luxeSpark(key+'-bars',rows,key);
 _luxeRowsBar('feelings');_luxeRowsBar('focus');
 const sleepRows=rows.filter(r=>_luxeNumber(r.sleep_hours)!==null);
 const avgSleep=_luxeAvg(sleepRows.map(r=>Number(r.sleep_hours)));
 sleep.textContent=avgSleep===null?'—':avgSleep.toFixed(1)+' hours';
 const qualityCounts=new Map();
 for(const r of rows){const q=String(r.sleep_quality||'').trim();if(q)qualityCounts.set(q,(qualityCounts.get(q)||0)+1);}
 const topQuality=[...qualityCounts].sort((a,b)=>b[1]-a[1])[0];
 quality.textContent=topQuality?topQuality[0]:'—';
 _luxeSpark('sleep-trend',rows,'sleep_hours',12);
 const feelings=_luxeJoin(rows,'feelings'), focuses=_luxeJoin(rows,'focus');
 emotions.replaceChildren();focus.replaceChildren();findings.replaceChildren();
 if(!rows.length){
  _luxeNodeParagraph(emotions,'Complete check-ins to reveal repeated feelings and connections to your ratings.');
  _luxeNodeParagraph(focus,'Your most frequent daily priorities will appear here.');
  _luxeNodeParagraph(findings,'Your findings will appear as you record daily check-ins.');
  return;
 }
 if(feelings.length){
  const [name,count]=feelings[0];_luxeNodeParagraph(emotions,name+' appeared on '+count+' recorded '+(count===1?'day':'days')+'.');
  const candidates=[['Exhausted','energy','energy'],['Optimistic','clarity','mental clarity'],['Uncertain','stress','stress']];
  const assoc=candidates.map(([f,m,label])=>({f,label,result:_luxeAssociations(rows,f,m)})).find(x=>x.result&&Math.abs(x.result.selected-x.result.other)>=.4);
  if(assoc){
   _luxeNodeParagraph(emotions,'On days you selected '+assoc.f+', average '+assoc.label+' was '+assoc.result.selected.toFixed(1)+'/10, compared with '+assoc.result.other.toFixed(1)+'/10 on other recorded days.');
  }
 }else _luxeNodeParagraph(emotions,'No feelings recorded for this period.');
 if(focuses.length){
  const [name,count]=focuses[0];_luxeNodeParagraph(focus,name+' was selected on '+count+' recorded '+(count===1?'day':'days')+'.');
  const selected=rows.filter(r=>Array.isArray(r.focus)&&r.focus.some(v=>String(v).trim().toLowerCase()===name.toLowerCase()));
  const nonselected=rows.filter(r=>!selected.includes(r));
  const a=selected.map(r=>_luxeNumber(r.clarity)).filter(v=>v!==null),b=nonselected.map(r=>_luxeNumber(r.clarity)).filter(v=>v!==null);
  if(a.length>=2&&b.length>=2)_luxeNodeParagraph(focus,'Mental clarity averaged '+_luxeAvg(a).toFixed(1)+'/10 on these days, versus '+_luxeAvg(b).toFixed(1)+'/10 on other recorded days.');
 }else _luxeNodeParagraph(focus,'No focus areas recorded for this period.');
 const metricNames={energy:'Energy',stress:'Stress',clarity:'Mental Clarity',physical:'Physical Well-Being'};
 const metrics=Object.entries(metricNames).map(([k,name])=>({key:k,name,val:_luxeAvg(rows.map(r=>_luxeNumber(r[k])).filter(v=>v!==null))})).filter(x=>x.val!==null);
 if(metrics.length){
  const ranked=[...metrics].sort((a,b)=>b.val-a.val);
  _luxeNodeParagraph(findings,ranked[0].name+' was the highest average rating at '+ranked[0].val.toFixed(1)+'/10.');
  if(ranked.length>1)_luxeNodeParagraph(findings,ranked[ranked.length-1].name+' was the lowest average rating at '+ranked[ranked.length-1].val.toFixed(1)+'/10.');
 }
 if(sleepRows.length)_luxeNodeParagraph(findings,'You recorded an average of '+avgSleep.toFixed(1)+' hours of sleep across '+sleepRows.length+' check-ins.');
 if(rows.length>=6){
  const vals=rows.map(r=>_luxeNumber(r.energy)).filter(v=>v!==null);
  if(vals.length>=6){const start=_luxeAvg(vals.slice(0,3)),end=_luxeAvg(vals.slice(-3)),delta=end-start;if(Math.abs(delta)>=.5)_luxeNodeParagraph(findings,'Energy averaged '+Math.abs(delta).toFixed(1)+' points '+(delta>0?'higher':'lower')+' across your most recent three ratings than your earliest three in this period.');}
 }
 _luxeNodeParagraph(findings,'Your current check-in streak is '+Number(checkinData.streak||0)+' days across '+Number(checkinData.count||0)+' recorded days.');
}
"""

def install_patterns_luxe(root: Path) -> None:
    dashboard = Path(root) / "dashboard"
    html_path = dashboard / "checkin_patterns.html"
    js_path = dashboard / "checkin_patterns.js"
    original_html = html_path.read_text(encoding="utf-8")
    original_js = js_path.read_text(encoding="utf-8")
    if original_html.count(HTML_START) != 1 or original_html.count(HTML_END) != 1:
        raise RuntimeError("Patterns styling aborted: original report boundaries changed")
    if original_js.count("\n load();\n})();") != 1:
        raise RuntimeError("Patterns styling aborted: analytics loading anchor changed")
    for item in STABLE_IDS:
        if original_html.count('id="' + item + '"') != 1:
            raise RuntimeError("Patterns styling aborted: original UI contract changed: " + item)
    if "json('universal-checkin-patterns')" not in original_js or "json('toolbox-patterns')" not in original_js:
        raise RuntimeError("Patterns styling aborted: private analytics sources changed")
    a = original_html.index(HTML_START)
    b = original_html.index(HTML_END, a) + len("</div>")
    updated = original_html[:a] + REPORT + original_html[b:]
    home = '<a href="/dashboard/">Member Home</a></header>'
    if updated.count(home) != 1:
        raise RuntimeError("Patterns navigation: original Home anchor changed")
    updated = updated.replace(home, home.replace('</header>', '<a href="/my-account">My Account</a></header>'), 1)
    updated = updated.replace("<body>", '<body class="pattern-luxe">', 1)
    updated = updated.replace("</style></head>", "</style><style>" + STYLE + ART_STYLE + DENSITY_STYLE + "</style></head>", 1)
    for item in STABLE_IDS:
        if updated.count('id="' + item + '"') != 1:
            raise RuntimeError("Patterns styling aborted: report identifier mismatch: " + item)
    enhanced_js = original_js.replace("\n load();\n})();", "\n" + INSIGHTS + "\n load().then(renderInsights).catch(error=>{document.getElementById('message').textContent=error.message;});\n})();", 1)
    if "load().then(renderInsights)" not in enhanced_js:
        raise RuntimeError("Patterns styling aborted: insight integration failed")
    html_path.write_text(updated, encoding="utf-8")
    js_path.write_text(enhanced_js, encoding="utf-8")

    # Material sourced from the approved Daily Check-In instead of repainting the report.
    artwork = Path(__file__).with_name("static") / "patterns-checkin"
    publish = Path(root) / "static" / "patterns-checkin"
    publish.mkdir(parents=True, exist_ok=True)
    for name in ("top", "bottom", "left", "right", "glass", "gold", "radiance"):
        file = name + ".webp"
        (publish / file).write_bytes((artwork / file).read_bytes())
    (publish / "finish.css").write_bytes((artwork / "finish.css").read_bytes())
    update = html_path.read_text(encoding="utf-8")
    if update.count("</head>") != 1:
        raise RuntimeError("Patterns presentation: expected exactly one head")
    html_path.write_text(update.replace("</head>",
        '<link rel="stylesheet" href="/static/patterns-checkin/finish.css?v=20261216-depth"></head>', 1), encoding="utf-8")
