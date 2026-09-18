"""Convert BusBoard pitch deck PDF content into a formatted DOCX document."""

import sys
sys.path.insert(0, r'c:\Users\Fulfilled\dev\BusBoard\.venv\Lib\site-packages')

from docx import Document
from docx.shared import Inches, Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

# ── Helpers ──────────────────────────────────────────────────
NAVY = RGBColor(0x0F, 0x25, 0x40)
TEAL = RGBColor(0x1C, 0x72, 0x93)
AMBER = RGBColor(0xF2, 0xA9, 0x3B)
DARK = RGBColor(0x1A, 0x1A, 0x1A)
GRAY = RGBColor(0x5B, 0x64, 0x72)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

def set_cell_shading(cell, color_hex):
    """Set background shading on a table cell."""
    shading = OxmlElement('w:shd')
    shading.set(qn('w:fill'), color_hex)
    shading.set(qn('w:val'), 'clear')
    cell._tc.get_or_add_tcPr().append(shading)

def add_heading_styled(doc, text, level=1):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.color.rgb = NAVY if level == 1 else TEAL
    return h

def add_body(doc, text, bold=False, italic=False, color=None, size=11):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.size = Pt(size)
    run.font.name = 'Calibri'
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = color
    return p

def add_bullet(doc, text, bold_prefix="", color=None):
    p = doc.add_paragraph(style='List Bullet')
    if bold_prefix:
        r = p.add_run(bold_prefix)
        r.bold = True
        r.font.size = Pt(11)
        r.font.name = 'Calibri'
        if color:
            r.font.color.rgb = color
    r2 = p.add_run(text)
    r2.font.size = Pt(11)
    r2.font.name = 'Calibri'
    if color:
        r2.font.color.rgb = color
    return p

def add_separator(doc):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run("─" * 80)
    run.font.size = Pt(6)
    run.font.color.rgb = RGBColor(0xCC, 0xCC, 0xCC)

# ── Build Document ───────────────────────────────────────────
doc = Document()

# Page margins
for section in doc.sections:
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)

# Default font
style = doc.styles['Normal']
font = style.font
font.name = 'Calibri'
font.size = Pt(11)
font.color.rgb = DARK

# ════════════════════════════════════════════════════════════════
# TITLE PAGE
# ════════════════════════════════════════════════════════════════
for _ in range(6):
    doc.add_paragraph()

title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = title.add_run("BUSBOARD")
run.font.size = Pt(42)
run.font.name = 'Cambria'
run.bold = True
run.font.color.rgb = NAVY

sub = doc.add_paragraph()
sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = sub.add_run("WhatsApp-based bus arrival times for Lagos BRT commuters")
run.font.size = Pt(16)
run.font.color.rgb = TEAL
run.italic = True

doc.add_paragraph()

info = doc.add_paragraph()
info.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = info.add_run("Pitch Deck  |  August 2026  |  Pre-Seed")
run.font.size = Pt(12)
run.font.color.rgb = GRAY

doc.add_paragraph()

founder = doc.add_paragraph()
founder.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = founder.add_run("Raphael Fulfilled  |  Founder & CEO, EIGHTY-SIX")
run.font.size = Pt(13)
run.font.color.rgb = NAVY
run.bold = True

contact = doc.add_paragraph()
contact.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = contact.add_run("raphaelfulfilled@gmail.com  |  trybusboard.raphaelfulfilled.tech")
run.font.size = Pt(11)
run.font.color.rgb = GRAY

doc.add_page_break()

# ════════════════════════════════════════════════════════════════
# 1. THE PROBLEM
# ════════════════════════════════════════════════════════════════
add_heading_styled(doc, "1. The Problem", level=1)

add_body(doc, "There's no way to know when the next bus is coming.", bold=True, size=14, color=DARK)

add_body(doc, "Lagos BRT corridors carry over 200,000 passengers a day. There are no departure boards at stops, no tracking apps that work, and schedules are unreliable. People just stand there and wait.", color=GRAY)

doc.add_paragraph()

problems = [
    ("20–45 minute blind waits — ", "A commuter at Ojota heading to CMS has no idea whether the next bus is 3 minutes out or 30. There's nothing to check — no screen, no app, no number to call."),
    ("GPS tracking hasn't scaled — ", "LAMATA and TAP Technologies have tap-card infrastructure on some buses, but real-time passenger-facing tracking hasn't launched. Hardware rollout is slow and expensive."),
    ("Transit apps don't fit here — ", "Google Maps shows scheduled times that don't match reality. Dedicated transit apps require downloads, data, and storage most daily commuters won't spend on another app."),
]
for bold_part, desc in problems:
    add_bullet(doc, desc, bold_prefix=bold_part)

doc.add_paragraph()

# Key stats table
table = doc.add_table(rows=1, cols=2)
table.alignment = WD_TABLE_ALIGNMENT.CENTER
table.style = 'Table Grid'

cell0 = table.rows[0].cells[0]
set_cell_shading(cell0, "0F2540")
p = cell0.paragraphs[0]
r = p.add_run("200,000+")
r.font.size = Pt(22)
r.font.color.rgb = AMBER
r.bold = True
r.font.name = 'Cambria'
p2 = cell0.add_paragraph()
r2 = p2.add_run("daily riders across Lagos BRT corridors (LAMATA, 2023)")
r2.font.size = Pt(10)
r2.font.color.rgb = WHITE

cell1 = table.rows[0].cells[1]
set_cell_shading(cell1, "0F2540")
p = cell1.paragraphs[0]
r = p.add_run("0")
r.font.size = Pt(22)
r.font.color.rgb = WHITE
r.bold = True
r.font.name = 'Cambria'
p2 = cell1.add_paragraph()
r2 = p2.add_run("real-time arrival tools available to those riders today")
r2.font.size = Pt(10)
r2.font.color.rgb = RGBColor(0x93, 0xA6, 0xC2)

add_separator(doc)

# ════════════════════════════════════════════════════════════════
# 2. THE SOLUTION
# ════════════════════════════════════════════════════════════════
add_heading_styled(doc, "2. The Solution", level=1)

add_body(doc, "Passengers already on buses report their location. Passengers at stops get the ETA.", bold=True, size=14, color=DARK)

add_body(doc, 'BusBoard runs entirely inside WhatsApp. A rider boarding at Ketu texts "boarded ketu ikorodu" — that single message logs the bus, and BusBoard calculates arrival estimates for every stop ahead on the route. When someone at Mile 12 texts "mile 12 ikorodu", they instantly see how far away the nearest bus is.', color=GRAY)

add_body(doc, "No app to download. No account to create. No GPS hardware needed on the bus.", bold=True, color=DARK)

doc.add_paragraph()
add_body(doc, "Key advantages:", bold=True, size=12)
advantages = [
    "Uses WhatsApp — already on 95% of Nigerian smartphones, doesn't cost extra data",
    "Zero hardware — works today, on any BRT route, without operator cooperation",
    "Self-improving — accuracy increases with each rider who reports. More riders = better ETAs",
    "15-minute freshness window — stale reports auto-expire so estimates stay current",
]
for a in advantages:
    add_bullet(doc, a)

doc.add_paragraph()
add_body(doc, "Example WhatsApp conversation:", bold=True, size=12, color=NAVY)
doc.add_paragraph()

# WhatsApp conversation mockup as a table
chat_table = doc.add_table(rows=4, cols=2)
chat_table.style = 'Table Grid'
chat_data = [
    ("Rider:", "boarded ketu ikorodu"),
    ("BusBoard:", "Got it. Recorded a bus at Ketu heading to Ikorodu.\n🚏 Next stop: Ojota (~6 min away)\n🏁 Total travel time to Ikorodu: ~22 mins\nThanks for reporting!"),
    ("Rider:", "mile 12 ikorodu"),
    ("BusBoard:", "🚌 Next bus to Ikorodu: ~10 minute(s) away from Mile 12 (boarded at Ketu)."),
]
for i, (speaker, msg) in enumerate(chat_data):
    cell_a = chat_table.rows[i].cells[0]
    p = cell_a.paragraphs[0]
    r = p.add_run(speaker)
    r.bold = True
    r.font.size = Pt(10)
    r.font.color.rgb = NAVY if "Rider" in speaker else TEAL

    cell_b = chat_table.rows[i].cells[1]
    p = cell_b.paragraphs[0]
    r = p.add_run(msg)
    r.font.size = Pt(10)
    r.font.name = 'Calibri'

add_separator(doc)

# ════════════════════════════════════════════════════════════════
# 3. HOW IT WORKS
# ════════════════════════════════════════════════════════════════
add_heading_styled(doc, "3. How It Works", level=1)

add_body(doc, "One message in, live ETAs out.", bold=True, size=14, color=DARK)

steps = [
    ("Step 1: Rider boards & texts", 'Commuter gets on a bus and sends: "boarded ikeja ikorodu"\n\nBusBoard identifies the route (Ikeja → Ketu → Ojota → Mile 12 → Ikorodu), logs the boarding stop and timestamp, and calls OpenRouteService for the real-time driving duration.'),
    ("Step 2: System calculates ETAs", "BusBoard stores the report in SQLite with the route, stop index, and ORS travel time. It then replies with the next stop ETA and total trip time.\n\nReports older than 15 minutes are automatically excluded from all queries."),
    ("Step 3: Waiting rider queries", "Someone at a downstream stop texts their stop and destination.\n\nBusBoard finds all active reports on that route, calculates how far each bus has traveled since its report, and returns the nearest bus ETA. If two buses are active, it shows both."),
]
for title_text, desc in steps:
    add_body(doc, title_text, bold=True, size=12, color=NAVY)
    add_body(doc, desc, color=GRAY)
    doc.add_paragraph()

add_separator(doc)

# ════════════════════════════════════════════════════════════════
# 4. WHAT'S BUILT TODAY
# ════════════════════════════════════════════════════════════════
add_heading_styled(doc, "4. What's Built Today", level=1)

add_body(doc, "This is a working product, not a mockup.", bold=True, size=14, color=DARK)

add_body(doc, "BusBoard is live and functional end-to-end. The WhatsApp bot processes messages, calculates ETAs from real OpenRouteService data, and returns responses in under 10 seconds.", color=GRAY)

doc.add_paragraph()
add_body(doc, "Technical Stack", bold=True, size=12, color=NAVY)

stack_table = doc.add_table(rows=6, cols=2)
stack_table.style = 'Table Grid'
stack_data = [
    ("Backend", "Python + Flask, running on Gunicorn"),
    ("Bot Logic", "WhatsApp Cloud API (Meta Graph v18.0)"),
    ("Routing", "OpenRouteService driving-car directions API"),
    ("Database", "SQLite — zero-config, single-file DB"),
    ("Tunneling", "ngrok for webhook exposure (dev)"),
    ("Frontend", "Landing page + admin dashboard (vanilla HTML/CSS/JS)"),
]
for i, (label, desc) in enumerate(stack_data):
    cell_a = stack_table.rows[i].cells[0]
    set_cell_shading(cell_a, "F7F6F2")
    p = cell_a.paragraphs[0]
    r = p.add_run(label)
    r.bold = True
    r.font.size = Pt(10)
    r.font.color.rgb = NAVY
    cell_b = stack_table.rows[i].cells[1]
    p = cell_b.paragraphs[0]
    r = p.add_run(desc)
    r.font.size = Pt(10)

doc.add_paragraph()
add_body(doc, "Live Routes (8 total, bi-directional)", bold=True, size=12, color=NAVY)

routes_table = doc.add_table(rows=5, cols=2)
routes_table.style = 'Table Grid'
routes_data = [
    ("IKORODU", "Ikeja → Ketu → Ojota → Mile 12 → Ikorodu"),
    ("CMS", "Ikeja → Oshodi → Mushin → Yaba → Ojuelegba → Nat'l Theatre → CMS"),
    ("AYOBO", "Ikeja → Agege → Ayobo"),
    ("ABULE EGBA", "Ikeja → Agege → Abule Egba"),
    ("+ 4 RETURN", "Ikorodu→Ikeja, CMS→Ikeja, Ayobo→Ikeja, Abule Egba→Ikeja"),
]
for i, (route, stops) in enumerate(routes_data):
    cell_a = routes_table.rows[i].cells[0]
    set_cell_shading(cell_a, "0F2540")
    p = cell_a.paragraphs[0]
    r = p.add_run(route)
    r.bold = True
    r.font.size = Pt(10)
    r.font.color.rgb = AMBER
    cell_b = routes_table.rows[i].cells[1]
    p = cell_b.paragraphs[0]
    r = p.add_run(stops)
    r.font.size = Pt(10)

doc.add_paragraph()
add_body(doc, "Also shipped:", bold=True, size=11)
shipped = [
    "Fuzzy stop-name matching (handles typos)",
    "Admin dashboard with live report feed",
    "Waitlist landing page with form + CSV export",
    "HTTP Basic Auth on admin routes",
]
for item in shipped:
    add_bullet(doc, item)

add_separator(doc)

# ════════════════════════════════════════════════════════════════
# 5. MARKET
# ════════════════════════════════════════════════════════════════
add_heading_styled(doc, "5. Market", level=1)

add_body(doc, "Lagos has 22 million people and almost none of them know when their bus is coming.", bold=True, size=14, color=DARK)

doc.add_paragraph()

stats_table = doc.add_table(rows=1, cols=4)
stats_table.style = 'Table Grid'
stats_data = [
    ("22.5M", "Lagos metro population (NBS)"),
    ("71%", "of daily trips by public transport"),
    ("200K+", "daily BRT corridor riders"),
    ("95%", "of NG internet users already on WhatsApp"),
]
for i, (big, label) in enumerate(stats_data):
    cell = stats_table.rows[0].cells[i]
    set_cell_shading(cell, "16324F")
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(big)
    r.font.size = Pt(18)
    r.font.color.rgb = AMBER
    r.bold = True
    r.font.name = 'Cambria'
    p2 = cell.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r2 = p2.add_run(label)
    r2.font.size = Pt(9)
    r2.font.color.rgb = WHITE

doc.add_paragraph()
add_body(doc, "Market Sizing", bold=True, size=12, color=NAVY)

sizing = [
    ("TAM: ", "All Lagos public-transport users — ~16M daily trips across bus, BRT, rail, and ferry"),
    ("SAM: ", "BRT corridor riders reachable via WhatsApp — 200K+ daily, concentrated on 4 main corridors"),
    ("SOM: ", "Riders on BusBoard's initial 4 launch corridors within 18 months of pilot — targeting 5,000+ daily active users"),
]
for bold_part, desc in sizing:
    add_bullet(doc, desc, bold_prefix=bold_part, color=DARK)

add_separator(doc)

# ════════════════════════════════════════════════════════════════
# 6. BUSINESS MODEL
# ════════════════════════════════════════════════════════════════
add_heading_styled(doc, "6. Business Model", level=1)

add_body(doc, "Riders use it for free. The value is in what the data tells operators.", bold=True, size=14, color=DARK)

add_body(doc, "BusBoard is free for commuters — that's non-negotiable, because adoption is what produces the data. Revenue comes from the parties who can act on that data: transit operators, agencies, and integration partners.", color=GRAY)

doc.add_paragraph()

biz_table = doc.add_table(rows=4, cols=3)
biz_table.style = 'Table Grid'

# Header
for i, header in enumerate(["Revenue Stream", "Type", "Description"]):
    cell = biz_table.rows[0].cells[i]
    set_cell_shading(cell, "0F2540")
    p = cell.paragraphs[0]
    r = p.add_run(header)
    r.bold = True
    r.font.size = Pt(10)
    r.font.color.rgb = WHITE

biz_data = [
    ("Transit data licensing", "Primary", "Aggregated, anonymized arrival demand data sold to LAMATA and private operators for route planning, frequency optimization, and performance benchmarking. They currently have no real-time passenger demand signal."),
    ("API access for partners (e.g. TAP)", "Primary", "Fee-based API for partners like TAP Technologies to combine their Cowry NFC tap data with BusBoard's crowdsourced bus-position layer — giving them arrival estimates they can't generate from tap events alone."),
    ("Sponsored corridor deployments", "Secondary", "Government agencies (LSETF, LAMATA) or NGOs fund BusBoard deployment on specific priority corridors — especially for accessibility, safety, or ridership growth programs. Revenue per-corridor."),
]
for i, (stream, typ, desc) in enumerate(biz_data):
    row = biz_table.rows[i + 1]
    p = row.cells[0].paragraphs[0]
    r = p.add_run(stream)
    r.bold = True
    r.font.size = Pt(10)
    p = row.cells[1].paragraphs[0]
    r = p.add_run(typ)
    r.font.size = Pt(10)
    r.font.color.rgb = AMBER if typ == "Primary" else GRAY
    r.bold = True
    p = row.cells[2].paragraphs[0]
    r = p.add_run(desc)
    r.font.size = Pt(10)

add_separator(doc)

# ════════════════════════════════════════════════════════════════
# 7. TRACTION & MILESTONES
# ════════════════════════════════════════════════════════════════
add_heading_styled(doc, "7. Traction & Milestones", level=1)

add_body(doc, "Started from a hackathon rejection. Built it anyway.", bold=True, size=14, color=DARK)

doc.add_paragraph()

milestones = [
    ("May 2026", "Idea rejected from Kingdom Hack 3.0", "Brought BusBoard as a hackathon project. Didn't make it in. Started building it solo the same week."),
    ("June 2026", "MVP live end-to-end", "WhatsApp bot processes boarding reports, calculates real-time ETAs via OpenRouteService, and responds — all working on 8 routes across 4 corridors."),
    ("July 2026", "Cold-emailed TAP's CEO", "Sent a cold email to the CEO of TAP Technologies (YC-backed, runs Cowry NFC cards on Lagos BRT). Got a meeting with their Product Manager, Ugochi Nwokonko."),
    ("October 2026", "CAC incorporation in view", "Formalizing BusBoard as a Nigerian Private Limited Company. Founding team of two. Founders' agreement and equity structure being finalized."),
]

ms_table = doc.add_table(rows=len(milestones) + 1, cols=3)
ms_table.style = 'Table Grid'
for i, header in enumerate(["Date", "Milestone", "Details"]):
    cell = ms_table.rows[0].cells[i]
    set_cell_shading(cell, "0F2540")
    p = cell.paragraphs[0]
    r = p.add_run(header)
    r.bold = True
    r.font.size = Pt(10)
    r.font.color.rgb = WHITE

for i, (date, title_text, desc) in enumerate(milestones):
    row = ms_table.rows[i + 1]
    p = row.cells[0].paragraphs[0]
    r = p.add_run(date)
    r.bold = True
    r.font.size = Pt(10)
    r.font.color.rgb = TEAL
    p = row.cells[1].paragraphs[0]
    r = p.add_run(title_text)
    r.bold = True
    r.font.size = Pt(10)
    p = row.cells[2].paragraphs[0]
    r = p.add_run(desc)
    r.font.size = Pt(10)
    r.font.color.rgb = GRAY

add_separator(doc)

# ════════════════════════════════════════════════════════════════
# 8. COMPETITIVE LANDSCAPE
# ════════════════════════════════════════════════════════════════
add_heading_styled(doc, "8. Competitive Landscape", level=1)

add_body(doc, "Nobody else is solving this with what riders already have.", bold=True, size=14, color=DARK)

doc.add_paragraph()

comp_table = doc.add_table(rows=5, cols=3)
comp_table.style = 'Table Grid'

# Header
for i, header in enumerate(["BusBoard", "TAP / Cowry NFC", "Google Maps / Moovit"]):
    cell = comp_table.rows[0].cells[i]
    set_cell_shading(cell, "0F2540" if i == 0 else "F7F6F2")
    p = cell.paragraphs[0]
    r = p.add_run(header)
    r.bold = True
    r.font.size = Pt(11)
    r.font.color.rgb = WHITE if i == 0 else DARK

subs = ["WhatsApp · crowdsourced · no hardware", "Card-tap infrastructure", "General transit apps"]
for i, sub in enumerate(subs):
    cell = comp_table.rows[1].cells[i]
    if i == 0:
        set_cell_shading(cell, "16324F")
    p = cell.paragraphs[0]
    r = p.add_run(sub)
    r.italic = True
    r.font.size = Pt(9)
    r.font.color.rgb = RGBColor(0x93, 0xA6, 0xC2) if i == 0 else GRAY

comp_points = [
    ["Works today with zero infrastructure", "Accurate per-tap event data", "Broad coverage but no Lagos BRT live data"],
    ["Live on 8 routes across 4 corridors", "Requires card issuance & readers on every bus", "Shows scheduled times that don't match reality"],
    ["Under 10s response time on WhatsApp", "Potential data partner, not a direct competitor", "Requires app download + mobile data per session"],
]
for row_i, points in enumerate(comp_points):
    for col_i, point in enumerate(points):
        cell = comp_table.rows[row_i + 2].cells[col_i]
        if col_i == 0:
            set_cell_shading(cell, "16324F")
        p = cell.paragraphs[0]
        r = p.add_run("• " + point)
        r.font.size = Pt(9.5)
        r.font.color.rgb = WHITE if col_i == 0 else GRAY

add_separator(doc)

# ════════════════════════════════════════════════════════════════
# 9. STRATEGIC PARTNERSHIP
# ════════════════════════════════════════════════════════════════
add_heading_styled(doc, "9. Strategic Partnership — TAP Technologies", level=1)

add_body(doc, "TAP Technologies: from cold email to product discussion", bold=True, size=14, color=DARK)

add_body(doc, "TAP Technologies is the YC-backed company behind the Cowry NFC card — the tap-to-pay system used on Lagos BRT, ferries, and rail. They process real tap-event data on every boarding, which means they know exactly when and where passengers tap onto buses. That data could make BusBoard's arrival estimates significantly more accurate than crowdsourcing alone.", color=GRAY)

doc.add_paragraph()

partnership = [
    ("How it started", "I sent a cold email to TAP's CEO explaining BusBoard and asking whether a data partnership was feasible. He forwarded it to their Product Manager, Ugochi Nwokonko, and we had a meeting within the week."),
    ("What TAP asked for", "TAP requested a formal requirements document specifying the exact APIs and data fields BusBoard would need, the integration format, and projected API call volume. That doc is in progress."),
    ("Why this matters for BusBoard", "TAP's tap-event data could replace estimated travel times with actual bus positions — giving BusBoard GPS-level accuracy without any GPS hardware. TAP's YC network is also a warm path to investor introductions."),
    ("Why this matters for TAP", "TAP has tap data but no consumer-facing arrival tool. BusBoard gives them a distribution channel to riders — and a way to show their transit data creating real commuter value, which strengthens their LAMATA relationship."),
]
for title_text, desc in partnership:
    add_body(doc, title_text, bold=True, size=12, color=NAVY)
    add_body(doc, desc, color=GRAY)

add_separator(doc)

# ════════════════════════════════════════════════════════════════
# 10. TEAM
# ════════════════════════════════════════════════════════════════
add_heading_styled(doc, "10. Team", level=1)

add_body(doc, "One Team. One problem we deal with every day.", bold=True, size=14, color=DARK)

add_body(doc, "We're all Lagos commuters who've stood at BRT stops with no idea when the next bus was coming. This isn't a Silicon Valley idea imported to Africa — it started at a bus stop in Ikeja.", color=GRAY)

doc.add_paragraph()

team_table = doc.add_table(rows=3, cols=2)
team_table.style = 'Table Grid'

# Header
for i, header in enumerate(["Team Member", "Background"]):
    cell = team_table.rows[0].cells[i]
    set_cell_shading(cell, "0F2540")
    p = cell.paragraphs[0]
    r = p.add_run(header)
    r.bold = True
    r.font.size = Pt(10)
    r.font.color.rgb = WHITE

team_data = [
    ("Raphael Fulfilled\nFounder & CEO, EIGHTY-SIX", "Final-year CS, Anchor University, Lagos. Ideated and Designed the full BusBoard product. Prior UI/UX and fintech experience. Leads product, partnerships."),
    ("Akpan Robinson\nCo-founder & CTO, EIGHTY-SIX", "Final-year CS, Anchor University, Lagos. Joined as technical co-founder to own engineering as BusBoard scales beyond a solo codebase."),
]
for i, (name, bg_text) in enumerate(team_data):
    row = team_table.rows[i + 1]
    p = row.cells[0].paragraphs[0]
    parts = name.split("\n")
    r = p.add_run(parts[0])
    r.bold = True
    r.font.size = Pt(11)
    r.font.color.rgb = NAVY
    if len(parts) > 1:
        p2 = row.cells[0].add_paragraph()
        r2 = p2.add_run(parts[1])
        r2.font.size = Pt(9)
        r2.font.color.rgb = TEAL
        r2.italic = True
    p = row.cells[1].paragraphs[0]
    r = p.add_run(bg_text)
    r.font.size = Pt(10)
    r.font.color.rgb = GRAY

add_separator(doc)

# ════════════════════════════════════════════════════════════════
# 11. ROADMAP
# ════════════════════════════════════════════════════════════════
add_heading_styled(doc, "11. Roadmap", level=1)

add_body(doc, "What the next 12 months look like.", bold=True, size=14, color=DARK)

doc.add_paragraph()

roadmap = [
    ("Now → Q4 2026: Formalize & finalize TAP", [
        "Complete CAC incorporation as Nigerian PLC",
        "Sign founders' agreement — equity, vesting, IP assignment",
        "Deliver API requirements doc to TAP Technologies",
        "Agree data access terms and integration cost structure",
    ]),
    ("Q1 → Q2 2027: Pilot on priority corridors", [
        "Launch monitored pilot on Ikeja→Ikorodu and Ikeja→CMS corridors",
        "Integrate TAP tap-event data alongside crowdsourced reports",
        "Target 500+ daily active users across pilot corridors",
        "Migrate from SQLite to managed Postgres for production load",
    ]),
    ("Q3 → Q4 2027: Grow & monetize", [
        "Apply to CcHub, ARM Labs x Techstars, LSETF/LASRIC",
        "Sign first transit-data licensing deal with an operator or LAMATA",
        "Expand to remaining BRT corridors + BRT Lite routes",
        "Target 5,000+ daily active users",
    ]),
]
for phase_title, items in roadmap:
    add_body(doc, phase_title, bold=True, size=12, color=NAVY)
    for item in items:
        add_bullet(doc, item)
    doc.add_paragraph()

add_separator(doc)

# ════════════════════════════════════════════════════════════════
# 12. THE ASK
# ════════════════════════════════════════════════════════════════
add_heading_styled(doc, "12. The Ask", level=1)

add_body(doc, "Pre-seed funding to get from working product to proven pilot.", bold=True, size=14, color=DARK)

add_body(doc, "BusBoard works. The tech is built. What we need now is the capital to run a proper pilot — hire a second engineer, fund the TAP integration, and operate on real corridors long enough to prove unit economics.", color=GRAY)

doc.add_paragraph()

ask_p = doc.add_paragraph()
ask_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = ask_p.add_run("$50K – $150K")
r.font.size = Pt(28)
r.font.color.rgb = AMBER
r.bold = True
r.font.name = 'Cambria'

ask_sub = doc.add_paragraph()
ask_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = ask_sub.add_run("pre-seed range")
r.font.size = Pt(12)
r.font.color.rgb = GRAY

doc.add_paragraph()
add_body(doc, "Use of funds:", bold=True, size=12, color=NAVY)

uses = [
    "Engineering — hire/contract a second technical developer",
    "TAP integration — API costs, data-partnership build-out",
    "Pilot operations — corridor launches, WhatsApp Business API fees",
    "Infrastructure — cloud hosting, managed database, monitoring",
    "Legal — CAC filing, founders' agreement, IP assignment",
]
for u in uses:
    add_bullet(doc, u)

doc.add_paragraph()
add_body(doc, "Target investors & programs:", bold=True, size=12, color=NAVY)

sources = ["CcHub Pre-Seed", "Google for Startups Africa", "ARM Labs x Techstars Lagos", "LSETF / LASRIC", "VestedWorld", "Launch Africa", "TAP's YC network"]
for s_name in sources:
    add_bullet(doc, s_name)

add_separator(doc)

# ════════════════════════════════════════════════════════════════
# CLOSING
# ════════════════════════════════════════════════════════════════
doc.add_paragraph()
doc.add_paragraph()

closing = doc.add_paragraph()
closing.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = closing.add_run("200,000+ people ride Lagos BRT every day.\nNone of them know when the next bus is coming.")
r.font.size = Pt(16)
r.font.color.rgb = NAVY
r.bold = True
r.font.name = 'Cambria'

closing2 = doc.add_paragraph()
closing2.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = closing2.add_run("BusBoard fixes that with the app they already have open.")
r.font.size = Pt(14)
r.font.color.rgb = TEAL
r.italic = True

doc.add_paragraph()

contact_p = doc.add_paragraph()
contact_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = contact_p.add_run("Raphael Fulfilled  |  Founder & CEO")
r.font.size = Pt(12)
r.font.color.rgb = NAVY
r.bold = True

email_p = doc.add_paragraph()
email_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = email_p.add_run("raphaelfulfilled@gmail.com  |  trybusboard.raphaelfulfilled.tech")
r.font.size = Pt(11)
r.font.color.rgb = GRAY

tagline = doc.add_paragraph()
tagline.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = tagline.add_run("Built in Lagos. Built for Lagos.")
r.font.size = Pt(12)
r.font.color.rgb = TEAL
r.italic = True

# ── Save ─────────────────────────────────────────────────────
output_path = r"c:\Users\Fulfilled\dev\BusBoard\EIGHTY-SIX_BusBoard_Pitch_Deck.docx"
doc.save(output_path)
print(f"DOCX saved to {output_path}")
