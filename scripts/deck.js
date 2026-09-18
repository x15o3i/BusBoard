const pptxgen = require("pptxgenjs");

const NAVY = "0F2540";
const NAVY2 = "16324F";
const TEAL = "1C7293";
const AMBER = "F2A93B";
const WHITE = "FFFFFF";
const OFFWHITE = "F7F6F2";
const DARK = "1A1A1A";
const GRAY = "5B6472";
const LIGHTGRAY = "E7E5DF";

let pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.3 x 7.5

const TITLE_FONT = "Cambria";
const BODY_FONT = "Calibri";

function bg(slide, color) {
  slide.background = { color };
}

function pageNum(slide, n) {
  slide.addText(String(n).padStart(2, "0"), {
    x: 12.55, y: 7.05, w: 0.6, h: 0.3, fontFace: BODY_FONT, fontSize: 10, color: GRAY, align: "right",
  });
}

function kicker(slide, text, color) {
  slide.addText(text.toUpperCase(), {
    x: 0.7, y: 0.55, w: 8, h: 0.35, fontFace: BODY_FONT, fontSize: 13, bold: true,
    color, charSpacing: 2,
  });
}

// ---------- Slide 1: Title ----------
{
  const s = pres.addSlide();
  bg(s, NAVY);
  // subtle geometric motif: route stop dots
  s.addShape("ellipse", { x: 10.6, y: -1.2, w: 4.5, h: 4.5, fill: { color: NAVY2 }, line: { type: "none" } });
  s.addShape("ellipse", { x: 12.4, y: 4.6, w: 3, h: 3, fill: { color: NAVY2 }, line: { type: "none" } });
  for (let i = 0; i < 5; i++) {
    s.addShape("ellipse", {
      x: 1.0 + i * 0.55, y: 5.55, w: 0.12, h: 0.12,
      fill: { color: i === 2 ? AMBER : "3A5470" }, line: { type: "none" },
    });
    if (i < 4) {
      s.addShape("line", {
        x: 1.12 + i * 0.55, y: 5.61, w: 0.43, h: 0, line: { color: "3A5470", width: 1.5 },
      });
    }
  }
  s.addText("BUSBOARD", {
    x: 0.9, y: 2.35, w: 10, h: 1.0, fontFace: TITLE_FONT, fontSize: 54, bold: true, color: WHITE, charSpacing: 1,
  });
  s.addText("WhatsApp-based bus arrival times for Lagos BRT commuters", {
    x: 0.95, y: 3.35, w: 9.5, h: 0.7, fontFace: BODY_FONT, fontSize: 18, color: "CADCFC", italic: true,
  });
  s.addText("Raphael  |  Founder & CEO", {
    x: 0.95, y: 6.55, w: 6, h: 0.4, fontFace: BODY_FONT, fontSize: 13, color: WHITE, bold: true,
  });
  s.addText("August 2026  |  Pre-Seed", {
    x: 0.95, y: 6.85, w: 6, h: 0.35, fontFace: BODY_FONT, fontSize: 11, color: "93A6C2",
  });
}

// ---------- Slide 2: The Problem ----------
{
  const s = pres.addSlide();
  bg(s, OFFWHITE);
  kicker(s, "The Problem", TEAL);
  s.addText("There's no way to know when the next bus is coming.", {
    x: 0.7, y: 0.95, w: 10.5, h: 0.9, fontFace: TITLE_FONT, fontSize: 30, bold: true, color: DARK,
  });
  s.addText("Lagos BRT corridors carry over 200,000 passengers a day. There are no departure boards at stops, no tracking apps that work, and schedules are unreliable. People just stand there and wait.", {
    x: 0.7, y: 1.75, w: 10.8, h: 0.75, fontFace: BODY_FONT, fontSize: 14, color: GRAY, lineSpacingMultiple: 1.2,
  });

  const rows = [
    { t: "20–45 minute blind waits", d: "A commuter at Ojota heading to CMS has no idea whether the next bus is 3 minutes out or 30. There's nothing to check — no screen, no app, no number to call." },
    { t: "GPS tracking hasn't scaled", d: "LAMATA and TAP Technologies have tap-card infrastructure on some buses, but real-time passenger-facing tracking hasn't launched. Hardware rollout is slow and expensive." },
    { t: "Transit apps don't fit here", d: "Google Maps shows scheduled times that don't match reality. Dedicated transit apps require downloads, data, and storage most daily commuters won't spend on another app." },
  ];
  let y = 2.75;
  rows.forEach((r, i) => {
    s.addShape("ellipse", { x: 0.7, y: y + 0.05, w: 0.42, h: 0.42, fill: { color: NAVY }, line: { type: "none" } });
    s.addText(String(i + 1), { x: 0.7, y: y + 0.05, w: 0.42, h: 0.42, align: "center", valign: "middle", fontFace: BODY_FONT, fontSize: 16, bold: true, color: WHITE });
    s.addText(r.t, { x: 1.35, y: y - 0.02, w: 5.4, h: 0.4, fontFace: BODY_FONT, fontSize: 15, bold: true, color: DARK });
    s.addText(r.d, { x: 1.35, y: y + 0.38, w: 5.4, h: 0.85, fontFace: BODY_FONT, fontSize: 12, color: GRAY, lineSpacingMultiple: 1.15 });
    y += 1.4;
  });

  // right stat callout
  s.addShape("roundRect", { x: 7.55, y: 2.75, w: 4.95, h: 3.9, rectRadius: 0.08, fill: { color: NAVY }, line: { type: "none" }, shadow: { type: "outer", color: "000000", opacity: 0.25, blur: 8, offset: 3, angle: 90 } });
  s.addText("200,000+", { x: 7.85, y: 3.15, w: 4.35, h: 0.9, fontFace: TITLE_FONT, fontSize: 46, bold: true, color: AMBER });
  s.addText("daily riders across Lagos BRT corridors (LAMATA, 2023)", { x: 7.85, y: 3.95, w: 4.35, h: 0.6, fontFace: BODY_FONT, fontSize: 12.5, color: "CADCFC" });
  s.addShape("line", { x: 7.85, y: 4.75, w: 4.35, h: 0, line: { color: "3A5470", width: 1 } });
  s.addText("0", { x: 7.85, y: 4.95, w: 4.35, h: 0.7, fontFace: TITLE_FONT, fontSize: 40, bold: true, color: WHITE });
  s.addText("real-time arrival tools available to those riders today", { x: 7.85, y: 5.55, w: 4.35, h: 0.9, fontFace: BODY_FONT, fontSize: 12.5, color: "93A6C2" });
  pageNum(s, 2);
}

// ---------- Slide 3: Solution ----------
{
  const s = pres.addSlide();
  bg(s, WHITE);
  kicker(s, "The Solution", TEAL);
  s.addText("Passengers already on buses report their location.\nPassengers at stops get the ETA.", {
    x: 0.7, y: 0.95, w: 11.6, h: 1.0, fontFace: TITLE_FONT, fontSize: 26, bold: true, color: DARK,
  });
  s.addText(
    "BusBoard runs entirely inside WhatsApp. A rider boarding at Ketu texts \"boarded ketu ikorodu\" — that single message logs the bus, and BusBoard calculates arrival estimates for every stop ahead on the route. When someone at Mile 12 texts \"mile 12 ikorodu\", they instantly see how far away the nearest bus is.\n\nNo app to download. No account to create. No GPS hardware needed on the bus.",
    { x: 0.7, y: 1.9, w: 6.4, h: 2.3, fontFace: BODY_FONT, fontSize: 13, color: GRAY, lineSpacingMultiple: 1.25 }
  );

  const feats = [
    "Uses WhatsApp — already on 95% of Nigerian smartphones, doesn't cost extra data",
    "Zero hardware — works today, on any BRT route, without operator cooperation",
    "Self-improving — accuracy increases with each rider who reports. More riders = better ETAs",
    "15-minute freshness window — stale reports auto-expire so estimates stay current",
  ];
  let fy = 4.35;
  feats.forEach((f) => {
    s.addShape("ellipse", { x: 0.7, y: fy + 0.03, w: 0.16, h: 0.16, fill: { color: AMBER }, line: { type: "none" } });
    s.addText(f, { x: 1.05, y: fy - 0.1, w: 6.15, h: 0.48, fontFace: BODY_FONT, fontSize: 11.5, color: DARK, valign: "top" });
    fy += 0.55;
  });

  // right: WhatsApp mockup with real example messages
  s.addShape("roundRect", { x: 7.75, y: 1.55, w: 4.85, h: 5.5, rectRadius: 0.15, fill: { color: "0B141A" }, line: { type: "none" }, shadow: { type: "outer", color: "000000", opacity: 0.3, blur: 10, offset: 4, angle: 90 } });
  s.addShape("roundRect", { x: 7.95, y: 1.75, w: 4.45, h: 5.1, rectRadius: 0.08, fill: { color: "ECE5DD" }, line: { type: "none" } });
  s.addShape("rect", { x: 7.95, y: 1.75, w: 4.45, h: 0.55, fill: { color: TEAL }, line: { type: "none" } });
  s.addText("BusBoard", { x: 8.2, y: 1.75, w: 3.9, h: 0.55, fontFace: BODY_FONT, fontSize: 14, bold: true, color: WHITE, valign: "middle" });

  const bubbles = [
    { from: "user", text: "boarded ketu ikorodu" },
    { from: "bot", text: "Got it. Recorded a bus at Ketu heading to Ikorodu.\n\n\u{1F68F} Next stop: Ojota (~6 min away)\n\u{1F3C1} Total travel time to Ikorodu: ~22 mins\n\nThanks for reporting!" },
    { from: "user", text: "mile 12 ikorodu" },
    { from: "bot", text: "\u{1F68C} Next bus to Ikorodu: ~10 minute(s) away from Mile 12 (boarded at Ketu)." },
  ];
  let by = 2.55;
  bubbles.forEach((b) => {
    const isUser = b.from === "user";
    const w = isUser ? 2.8 : 3.6;
    const x = isUser ? 12.4 - w - 0.2 : 8.2;
    const fillC = isUser ? "DCF8C6" : WHITE;
    const lines = b.text.split("\n").length + Math.ceil(b.text.length / 38);
    const h = Math.max(0.4, 0.15 + lines * 0.2);
    s.addShape("roundRect", { x, y: by, w, h, rectRadius: 0.06, fill: { color: fillC }, line: { type: "none" } });
    s.addText(b.text, { x: x + 0.12, y: by + 0.06, w: w - 0.24, h: h - 0.12, fontFace: BODY_FONT, fontSize: 9.5, color: "1A1A1A", valign: "top" });
    by += h + 0.15;
  });
  pageNum(s, 3);
}

// ---------- Slide 4: How It Works ----------
{
  const s = pres.addSlide();
  bg(s, OFFWHITE);
  kicker(s, "How It Works", TEAL);
  s.addText("One message in, live ETAs out.", {
    x: 0.7, y: 0.95, w: 10, h: 0.8, fontFace: TITLE_FONT, fontSize: 30, bold: true, color: DARK,
  });

  const steps = [
    {
      n: "1", t: "Rider boards & texts",
      d: "Commuter gets on a bus and sends:\n\"boarded ikeja ikorodu\"\n\nBusBoard identifies the route (Ikeja \u2192 Ketu \u2192 Ojota \u2192 Mile 12 \u2192 Ikorodu), logs the boarding stop and timestamp, and calls OpenRouteService for the real-time driving duration.",
    },
    {
      n: "2", t: "System calculates ETAs",
      d: "BusBoard stores the report in SQLite with the route, stop index, and ORS travel time. It then replies with the next stop ETA and total trip time.\n\nReports older than 15 minutes are automatically excluded from all queries.",
    },
    {
      n: "3", t: "Waiting rider queries",
      d: "Someone at a downstream stop texts their stop and destination.\n\nBusBoard finds all active reports on that route, calculates how far each bus has traveled since its report, and returns the nearest bus ETA. If two buses are active, it shows both.",
    },
  ];

  const cardW = 3.75, gap = 0.35, startX = 0.7, y = 2.15, cardH = 4.5;
  steps.forEach((st, i) => {
    const x = startX + i * (cardW + gap);
    s.addShape("roundRect", { x, y, w: cardW, h: cardH, rectRadius: 0.08, fill: { color: WHITE }, line: { color: LIGHTGRAY, width: 1 }, shadow: { type: "outer", color: "000000", opacity: 0.12, blur: 6, offset: 2, angle: 90 } });
    s.addShape("ellipse", { x: x + 0.35, y: y + 0.35, w: 0.65, h: 0.65, fill: { color: i === 1 ? AMBER : NAVY }, line: { type: "none" } });
    s.addText(st.n, { x: x + 0.35, y: y + 0.35, w: 0.65, h: 0.65, align: "center", valign: "middle", fontFace: TITLE_FONT, fontSize: 24, bold: true, color: WHITE });
    s.addText(st.t, { x: x + 0.35, y: y + 1.25, w: cardW - 0.7, h: 0.5, fontFace: BODY_FONT, fontSize: 16, bold: true, color: DARK });
    s.addText(st.d, { x: x + 0.35, y: y + 1.8, w: cardW - 0.7, h: 2.5, fontFace: BODY_FONT, fontSize: 11, color: GRAY, lineSpacingMultiple: 1.15 });
    if (i < 2) {
      s.addShape("line", { x: x + cardW + 0.03, y: y + cardH / 2, w: gap - 0.06, h: 0, line: { color: TEAL, width: 2, endArrowType: "triangle" } });
    }
  });
  pageNum(s, 4);
}

// ---------- Slide 5: What's Built ----------
{
  const s = pres.addSlide();
  bg(s, WHITE);
  kicker(s, "What's Built Today", TEAL);
  s.addText("This is a working product, not a mockup.", {
    x: 0.7, y: 0.95, w: 10.8, h: 0.8, fontFace: TITLE_FONT, fontSize: 28, bold: true, color: DARK,
  });
  s.addText("BusBoard is live and functional end-to-end. The WhatsApp bot processes messages, calculates ETAs from real OpenRouteService data, and returns responses in under 2 seconds.", {
    x: 0.7, y: 1.7, w: 11, h: 0.6, fontFace: BODY_FONT, fontSize: 13.5, color: GRAY,
  });

  // Left column: tech stack
  s.addShape("roundRect", { x: 0.7, y: 2.55, w: 5.5, h: 4.2, rectRadius: 0.08, fill: { color: OFFWHITE }, line: { type: "none" } });
  s.addText("Technical Stack", { x: 1.0, y: 2.75, w: 5, h: 0.4, fontFace: BODY_FONT, fontSize: 15, bold: true, color: DARK });

  const stack = [
    ["Backend", "Python + Flask, running on Gunicorn"],
    ["Bot Logic", "WhatsApp Cloud API (Meta Graph v18.0)"],
    ["Routing", "OpenRouteService driving-car directions API"],
    ["Database", "SQLite — zero-config, single-file DB"],
    ["Tunneling", "ngrok for webhook exposure (dev)"],
    ["Frontend", "Landing page + admin dashboard (vanilla HTML/CSS/JS)"],
  ];
  let sy = 3.25;
  stack.forEach(([label, desc]) => {
    s.addText(label, { x: 1.0, y: sy, w: 1.6, h: 0.38, fontFace: BODY_FONT, fontSize: 11, bold: true, color: NAVY });
    s.addText(desc, { x: 2.65, y: sy, w: 3.3, h: 0.38, fontFace: BODY_FONT, fontSize: 10.5, color: GRAY });
    sy += 0.45;
  });

  // Right column: live routes
  s.addShape("roundRect", { x: 6.5, y: 2.55, w: 5.8, h: 4.2, rectRadius: 0.08, fill: { color: NAVY }, line: { type: "none" } });
  s.addText("Live Routes (8 total, bi-directional)", { x: 6.8, y: 2.75, w: 5.2, h: 0.4, fontFace: BODY_FONT, fontSize: 14, bold: true, color: WHITE });

  const routes = [
    ["IKORODU", "Ikeja \u2192 Ketu \u2192 Ojota \u2192 Mile 12 \u2192 Ikorodu"],
    ["CMS", "Ikeja \u2192 Oshodi \u2192 Mushin \u2192 Yaba \u2192 Ojuelegba \u2192 Nat'l Theatre \u2192 CMS"],
    ["AYOBO", "Ikeja \u2192 Agege \u2192 Ayobo"],
    ["ABULE EGBA", "Ikeja \u2192 Agege \u2192 Abule Egba"],
  ];
  let ry = 3.3;
  routes.forEach(([name, stops]) => {
    s.addText(name, { x: 6.8, y: ry, w: 2.0, h: 0.35, fontFace: BODY_FONT, fontSize: 11, bold: true, color: AMBER });
    s.addText(stops, { x: 8.8, y: ry, w: 3.3, h: 0.35, fontFace: BODY_FONT, fontSize: 9.5, color: "CADCFC" });
    ry += 0.42;
  });
  s.addShape("line", { x: 6.8, y: ry + 0.1, w: 5.2, h: 0, line: { color: "3A5470", width: 1 } });
  s.addText("+ 4 return routes (Ikorodu\u2192Ikeja, CMS\u2192Ikeja, etc.)", { x: 6.8, y: ry + 0.2, w: 5.2, h: 0.35, fontFace: BODY_FONT, fontSize: 10, italic: true, color: "93A6C2" });

  // Bottom: features shipped
  s.addText("Also shipped:", { x: 6.8, y: ry + 0.7, w: 5.2, h: 0.3, fontFace: BODY_FONT, fontSize: 12, bold: true, color: WHITE });
  const shipped = ["Fuzzy stop-name matching (handles typos)", "Admin dashboard with live report feed", "Waitlist landing page with form + CSV export", "HTTP Basic Auth on admin routes"];
  let sby = ry + 1.05;
  shipped.forEach((item) => {
    s.addShape("ellipse", { x: 6.8, y: sby + 0.05, w: 0.1, h: 0.1, fill: { color: AMBER }, line: { type: "none" } });
    s.addText(item, { x: 7.05, y: sby - 0.05, w: 5.0, h: 0.3, fontFace: BODY_FONT, fontSize: 9.5, color: "E5E9F0" });
    sby += 0.32;
  });
  pageNum(s, 5);
}

// ---------- Slide 6: Market ----------
{
  const s = pres.addSlide();
  bg(s, NAVY);
  kicker(s, "Market", AMBER);
  s.addText("Lagos has 22 million people and almost none of them\nknow when their bus is coming.", {
    x: 0.7, y: 0.95, w: 11.5, h: 0.9, fontFace: TITLE_FONT, fontSize: 26, bold: true, color: WHITE,
  });

  const stats = [
    { big: "22.5M", label: "Lagos metro\npopulation (NBS)" },
    { big: "71%", label: "of daily trips by\npublic transport" },
    { big: "200K+", label: "daily BRT\ncorridor riders" },
    { big: "95%", label: "of NG internet users\nalready on WhatsApp" },
  ];
  const cw = 2.85, gap = 0.25, sx = 0.7, sty = 2.2;
  stats.forEach((st, i) => {
    const x = sx + i * (cw + gap);
    s.addShape("roundRect", { x, y: sty, w: cw, h: 2.0, rectRadius: 0.06, fill: { color: NAVY2 }, line: { type: "none" } });
    s.addText(st.big, { x: x + 0.2, y: sty + 0.25, w: cw - 0.4, h: 0.8, fontFace: TITLE_FONT, fontSize: 32, bold: true, color: AMBER });
    s.addText(st.label, { x: x + 0.2, y: sty + 1.1, w: cw - 0.4, h: 0.8, fontFace: BODY_FONT, fontSize: 11.5, color: "CADCFC" });
  });

  s.addText("Sizing", { x: 0.7, y: 4.55, w: 4, h: 0.4, fontFace: BODY_FONT, fontSize: 14, bold: true, color: WHITE });
  const tam = [
    ["TAM", "All Lagos public-transport users — ~16M daily trips across bus, BRT, rail, and ferry"],
    ["SAM", "BRT corridor riders reachable via WhatsApp — 200K+ daily, concentrated on 4 main corridors"],
    ["SOM", "Riders on BusBoard's initial 4 launch corridors within 18 months of pilot — targeting 5,000+ daily active users"],
  ];
  let ty = 5.05;
  tam.forEach((row) => {
    s.addText(row[0], { x: 0.7, y: ty, w: 0.9, h: 0.5, fontFace: BODY_FONT, fontSize: 13, bold: true, color: AMBER });
    s.addText(row[1], { x: 1.7, y: ty, w: 10.5, h: 0.5, fontFace: BODY_FONT, fontSize: 12, color: "E5E9F0" });
    ty += 0.55;
  });
  pageNum(s, 6);
}

// ---------- Slide 7: Business Model ----------
{
  const s = pres.addSlide();
  bg(s, WHITE);
  kicker(s, "Business Model", TEAL);
  s.addText("Riders use it for free. The value is in what the data tells operators.", {
    x: 0.7, y: 0.95, w: 11, h: 0.8, fontFace: TITLE_FONT, fontSize: 26, bold: true, color: DARK,
  });
  s.addText("BusBoard is free for commuters — that's non-negotiable, because adoption is what produces the data. Revenue comes from the parties who can act on that data: transit operators, agencies, and integration partners.", {
    x: 0.7, y: 1.75, w: 11, h: 0.75, fontFace: BODY_FONT, fontSize: 13, color: GRAY, lineSpacingMultiple: 1.2,
  });

  const streams = [
    {
      t: "Transit data licensing",
      d: "Aggregated, anonymized arrival demand data sold to LAMATA and private operators for route planning, frequency optimization, and performance benchmarking. They currently have no real-time passenger demand signal.",
      tag: "Primary",
    },
    {
      t: "API access for partners (e.g. TAP)",
      d: "Fee-based API for partners like TAP Technologies to combine their Cowry NFC tap data with BusBoard's crowdsourced bus-position layer — giving them arrival estimates they can't generate from tap events alone.",
      tag: "Primary",
    },
    {
      t: "Sponsored corridor deployments",
      d: "Government agencies (LSETF, LAMATA) or NGOs fund BusBoard deployment on specific priority corridors — especially for accessibility, safety, or ridership growth programs. Revenue per-corridor.",
      tag: "Secondary",
    },
  ];
  let y = 2.85;
  streams.forEach((st) => {
    s.addShape("roundRect", { x: 0.7, y, w: 11.6, h: 1.35, rectRadius: 0.06, fill: { color: OFFWHITE }, line: { type: "none" } });
    s.addText(st.t, { x: 1.0, y: y + 0.13, w: 4.2, h: 0.4, fontFace: BODY_FONT, fontSize: 15, bold: true, color: DARK });
    s.addShape("roundRect", { x: 1.0, y: y + 0.65, w: st.tag.length * 0.09 + 0.35, h: 0.32, rectRadius: 0.16, fill: { color: st.tag === "Primary" ? AMBER : LIGHTGRAY }, line: { type: "none" } });
    s.addText(st.tag, { x: 1.0, y: y + 0.65, w: st.tag.length * 0.09 + 0.35, h: 0.32, align: "center", valign: "middle", fontFace: BODY_FONT, fontSize: 10, bold: true, color: st.tag === "Primary" ? NAVY : GRAY });
    s.addText(st.d, { x: 5.4, y: y + 0.13, w: 6.65, h: 1.1, fontFace: BODY_FONT, fontSize: 11.5, color: GRAY, valign: "top", lineSpacingMultiple: 1.15 });
    y += 1.6;
  });
  pageNum(s, 7);
}

// ---------- Slide 8: Traction ----------
{
  const s = pres.addSlide();
  bg(s, OFFWHITE);
  kicker(s, "Traction & Milestones", TEAL);
  s.addText("Started from a hackathon rejection. Built it anyway.", {
    x: 0.7, y: 0.95, w: 11, h: 0.8, fontFace: TITLE_FONT, fontSize: 28, bold: true, color: DARK,
  });

  const milestones = [
    { d: "May 2026", t: "Idea rejected from Kingdom Hack 3.0", s: "Pitched BusBoard as a hackathon project. Didn't make it in. Started building it solo the same week." },
    { d: "June 2026", t: "MVP live end-to-end", s: "WhatsApp bot processes boarding reports, calculates real-time ETAs via OpenRouteService, and responds — all working on 8 routes across 4 corridors." },
    { d: "July 2026", t: "Cold-emailed TAP's CEO", s: "Sent a cold email to the CEO of TAP Technologies (YC-backed, runs Cowry NFC cards on Lagos BRT). Got a meeting with their Product Manager, Ugochi Nwokonko." },
    { d: "August 2026", t: "CAC incorporation in progress", s: "Formalizing BusBoard as a Nigerian Private Limited Company. Founding team of three. Founders' agreement and equity structure being finalized." },
  ];
  const y0 = 2.2;
  s.addShape("line", { x: 1.15, y: y0 + 0.15, w: 0, h: 4.4, line: { color: LIGHTGRAY, width: 2 } });
  let y = y0;
  milestones.forEach((m) => {
    s.addShape("ellipse", { x: 1.0, y: y, w: 0.3, h: 0.3, fill: { color: AMBER }, line: { color: OFFWHITE, width: 3 } });
    s.addText(m.d.toUpperCase(), { x: 1.45, y: y - 0.08, w: 1.5, h: 0.35, fontFace: BODY_FONT, fontSize: 11, bold: true, color: TEAL });
    s.addText(m.t, { x: 3.0, y: y - 0.12, w: 4.0, h: 0.4, fontFace: BODY_FONT, fontSize: 14, bold: true, color: DARK });
    s.addText(m.s, { x: 7.0, y: y - 0.12, w: 5.5, h: 0.85, fontFace: BODY_FONT, fontSize: 11.5, color: GRAY, lineSpacingMultiple: 1.15 });
    y += 1.1;
  });
  pageNum(s, 8);
}

// ---------- Slide 9: Competitive Landscape ----------
{
  const s = pres.addSlide();
  bg(s, WHITE);
  kicker(s, "Competitive Landscape", TEAL);
  s.addText("Nobody else is solving this with what riders already have.", {
    x: 0.7, y: 0.95, w: 10.8, h: 0.8, fontFace: TITLE_FONT, fontSize: 26, bold: true, color: DARK,
  });

  const cols = [
    { name: "BusBoard", sub: "WhatsApp \u00B7 crowdsourced \u00B7 no hardware", pts: ["Works today with zero infrastructure", "Live on 8 routes across 4 corridors", "Accuracy improves with every rider", "Under 2s response time on WhatsApp"], hl: true },
    { name: "TAP / Cowry NFC", sub: "Card-tap infrastructure", pts: ["Accurate per-tap event data", "Requires card issuance & readers on every bus", "No passenger-facing ETA tool shipped yet", "Potential data partner, not a direct competitor"], hl: false },
    { name: "Google Maps / Moovit", sub: "General transit apps", pts: ["Broad coverage but no Lagos BRT live data", "Shows scheduled times that don't match reality", "Requires app download + mobile data per session", "No crowd-reported real-time bus positions"], hl: false },
  ];
  const cw = 3.75, gap = 0.35, sx = 0.7, sy = 2.0, ch = 4.6;
  cols.forEach((c, i) => {
    const x = sx + i * (cw + gap);
    s.addShape("roundRect", { x, y: sy, w: cw, h: ch, rectRadius: 0.08, fill: { color: c.hl ? NAVY : OFFWHITE }, line: c.hl ? { type: "none" } : { color: LIGHTGRAY, width: 1 } });
    s.addText(c.name, { x: x + 0.3, y: sy + 0.28, w: cw - 0.6, h: 0.45, fontFace: BODY_FONT, fontSize: 16, bold: true, color: c.hl ? WHITE : DARK });
    s.addText(c.sub, { x: x + 0.3, y: sy + 0.7, w: cw - 0.6, h: 0.35, fontFace: BODY_FONT, fontSize: 11, italic: true, color: c.hl ? "93A6C2" : GRAY });
    let py = sy + 1.35;
    c.pts.forEach((p) => {
      s.addShape("ellipse", { x: x + 0.3, y: py + 0.06, w: 0.12, h: 0.12, fill: { color: c.hl ? AMBER : TEAL }, line: { type: "none" } });
      s.addText(p, { x: x + 0.56, y: py - 0.08, w: cw - 0.86, h: 0.65, fontFace: BODY_FONT, fontSize: 11, color: c.hl ? "E5E9F0" : GRAY, valign: "top" });
      py += 0.75;
    });
  });
  pageNum(s, 9);
}

// ---------- Slide 10: TAP Partnership ----------
{
  const s = pres.addSlide();
  bg(s, OFFWHITE);
  kicker(s, "Strategic Partnership", TEAL);
  s.addText("TAP Technologies: from cold email to product discussion", {
    x: 0.7, y: 0.95, w: 11, h: 0.8, fontFace: TITLE_FONT, fontSize: 26, bold: true, color: DARK,
  });
  s.addText(
    "TAP Technologies is the YC-backed company behind the Cowry NFC card — the tap-to-pay system used on Lagos BRT, ferries, and rail. They process real tap-event data on every boarding, which means they know exactly when and where passengers tap onto buses. That data could make BusBoard's arrival estimates significantly more accurate than crowdsourcing alone.",
    { x: 0.7, y: 1.75, w: 11.2, h: 0.85, fontFace: BODY_FONT, fontSize: 13, color: GRAY, lineSpacingMultiple: 1.2 }
  );

  const boxes = [
    { t: "How it started", d: "I sent a cold email to TAP's CEO explaining BusBoard and asking whether a data partnership was feasible. He forwarded it to their Product Manager, Ugochi Nwokonko, and we had a meeting within the week." },
    { t: "What TAP asked for", d: "TAP requested a formal requirements document specifying the exact APIs and data fields BusBoard would need, the integration format, and projected API call volume. That doc is in progress." },
    { t: "Why this matters for BusBoard", d: "TAP's tap-event data could replace estimated travel times with actual bus positions — giving BusBoard GPS-level accuracy without any GPS hardware. TAP's YC network is also a warm path to investor introductions." },
    { t: "Why this matters for TAP", d: "TAP has tap data but no consumer-facing arrival tool. BusBoard gives them a distribution channel to riders — and a way to show their transit data creating real commuter value, which strengthens their LAMATA relationship." },
  ];
  let y = 2.85;
  boxes.forEach((b) => {
    s.addShape("roundRect", { x: 0.7, y, w: 11.6, h: 1.05, rectRadius: 0.06, fill: { color: WHITE }, line: { color: LIGHTGRAY, width: 1 } });
    s.addText(b.t, { x: 1.0, y: y + 0.15, w: 2.8, h: 0.8, fontFace: BODY_FONT, fontSize: 13, bold: true, color: NAVY, valign: "top" });
    s.addText(b.d, { x: 3.9, y: y + 0.1, w: 8.15, h: 0.9, fontFace: BODY_FONT, fontSize: 11, color: GRAY, valign: "top", lineSpacingMultiple: 1.15 });
    y += 1.2;
  });
  pageNum(s, 10);
}

// ---------- Slide 11: Team ----------
{
  const s = pres.addSlide();
  bg(s, WHITE);
  kicker(s, "Team", TEAL);
  s.addText("Three founders. One problem we deal with every day.", {
    x: 0.7, y: 0.95, w: 10.8, h: 0.8, fontFace: TITLE_FONT, fontSize: 28, bold: true, color: DARK,
  });
  s.addText("We're all Lagos commuters who've stood at BRT stops with no idea when the next bus was coming. This isn't a Silicon Valley idea imported to Africa — it started at a bus stop in Ikeja.", {
    x: 0.7, y: 1.65, w: 11, h: 0.6, fontFace: BODY_FONT, fontSize: 13, color: GRAY, lineSpacingMultiple: 1.2,
  });

  const team = [
    {
      role: "Founder & CEO", name: "Raphael",
      d: "Final-year Computer Science, Anchor University Lagos. Built the full BusBoard product — backend, WhatsApp integration, routing logic, landing page, and admin dashboard. Prior UI/UX and fintech experience. Leads product, partnerships, and fundraising.",
    },
    {
      role: "Co-founder & CTO", name: "TBD",
      d: "Joining as technical co-founder to own engineering as BusBoard scales beyond a solo codebase. Responsible for TAP API integration, database migration (SQLite \u2192 Postgres), and system reliability. Actively recruiting.",
    },
    {
      role: "Co-founder", name: "TBD",
      d: "Third founding member joining as BusBoard incorporates. Role and focus area (ops, growth, or engineering) to be finalized in the founders' agreement currently being drafted.",
    },
  ];
  const cw = 3.75, gap = 0.35, sx = 0.7, sy = 2.5, ch = 4.2;
  team.forEach((m, i) => {
    const x = sx + i * (cw + gap);
    s.addShape("roundRect", { x, y: sy, w: cw, h: ch, rectRadius: 0.08, fill: { color: OFFWHITE }, line: { type: "none" } });
    s.addShape("ellipse", { x: x + cw / 2 - 0.55, y: sy + 0.35, w: 1.1, h: 1.1, fill: { color: i === 0 ? AMBER : NAVY }, line: { type: "none" } });
    const initials = m.name === "TBD" ? "?" : m.name.slice(0, 1);
    s.addText(initials, { x: x + cw / 2 - 0.55, y: sy + 0.35, w: 1.1, h: 1.1, align: "center", valign: "middle", fontFace: TITLE_FONT, fontSize: 32, bold: true, color: WHITE });
    s.addText(m.name, { x: x + 0.25, y: sy + 1.6, w: cw - 0.5, h: 0.4, align: "center", fontFace: BODY_FONT, fontSize: 15, bold: true, color: DARK });
    s.addText(m.role, { x: x + 0.25, y: sy + 2.0, w: cw - 0.5, h: 0.35, align: "center", fontFace: BODY_FONT, fontSize: 11.5, italic: true, color: TEAL });
    s.addText(m.d, { x: x + 0.3, y: sy + 2.5, w: cw - 0.6, h: 1.7, align: "center", fontFace: BODY_FONT, fontSize: 10, color: GRAY, lineSpacingMultiple: 1.15 });
  });
  pageNum(s, 11);
}

// ---------- Slide 12: Roadmap ----------
{
  const s = pres.addSlide();
  bg(s, NAVY);
  kicker(s, "Roadmap", AMBER);
  s.addText("What the next 12 months look like.", {
    x: 0.7, y: 0.95, w: 10.8, h: 0.8, fontFace: TITLE_FONT, fontSize: 28, bold: true, color: WHITE,
  });

  const phases = [
    {
      p: "Now \u2192 Q4 2026", t: "Formalize & finalize TAP",
      items: [
        "Complete CAC incorporation as Nigerian PLC",
        "Sign founders' agreement — equity, vesting, IP assignment",
        "Deliver API requirements doc to TAP Technologies",
        "Agree data access terms and integration cost structure",
      ],
    },
    {
      p: "Q1 \u2192 Q2 2027", t: "Pilot on priority corridors",
      items: [
        "Launch monitored pilot on Ikeja\u2192Ikorodu and Ikeja\u2192CMS corridors",
        "Integrate TAP tap-event data alongside crowdsourced reports",
        "Target 500+ daily active users across pilot corridors",
        "Migrate from SQLite to managed Postgres for production load",
      ],
    },
    {
      p: "Q3 \u2192 Q4 2027", t: "Grow & monetize",
      items: [
        "Apply to CcHub, ARM Labs x Techstars, LSETF/LASRIC",
        "Sign first transit-data licensing deal with an operator or LAMATA",
        "Expand to remaining BRT corridors + BRT Lite routes",
        "Target 5,000+ daily active users",
      ],
    },
  ];
  const cw = 3.75, gap = 0.35, sx = 0.7, sy = 2.15, ch = 4.6;
  phases.forEach((ph, i) => {
    const x = sx + i * (cw + gap);
    s.addShape("roundRect", { x, y: sy, w: cw, h: ch, rectRadius: 0.08, fill: { color: NAVY2 }, line: { type: "none" } });
    s.addText(ph.p.toUpperCase(), { x: x + 0.3, y: sy + 0.25, w: cw - 0.6, h: 0.35, fontFace: BODY_FONT, fontSize: 10.5, bold: true, color: AMBER, charSpacing: 1 });
    s.addText(ph.t, { x: x + 0.3, y: sy + 0.6, w: cw - 0.6, h: 0.7, fontFace: BODY_FONT, fontSize: 15, bold: true, color: WHITE });
    let iy = sy + 1.4;
    ph.items.forEach((it) => {
      s.addText("\u2014", { x: x + 0.3, y: iy, w: 0.25, h: 0.5, fontFace: BODY_FONT, fontSize: 11, color: AMBER });
      s.addText(it, { x: x + 0.58, y: iy, w: cw - 0.9, h: 0.75, fontFace: BODY_FONT, fontSize: 10, color: "CADCFC", valign: "top", lineSpacingMultiple: 1.1 });
      iy += 0.72;
    });
  });
  pageNum(s, 12);
}

// ---------- Slide 13: The Ask ----------
{
  const s = pres.addSlide();
  bg(s, OFFWHITE);
  kicker(s, "The Ask", TEAL);
  s.addText("Pre-seed funding to get from working product to proven pilot.", {
    x: 0.7, y: 0.95, w: 11, h: 0.8, fontFace: TITLE_FONT, fontSize: 26, bold: true, color: DARK,
  });
  s.addText(
    "BusBoard works. The tech is built. What we need now is the capital to run a proper pilot — hire a second engineer, fund the TAP integration, and operate on real corridors long enough to prove unit economics.",
    { x: 0.7, y: 1.7, w: 11.2, h: 0.6, fontFace: BODY_FONT, fontSize: 13, color: GRAY, lineSpacingMultiple: 1.2 }
  );

  s.addShape("roundRect", { x: 0.7, y: 2.55, w: 5.5, h: 4.2, rectRadius: 0.08, fill: { color: NAVY }, line: { type: "none" } });
  s.addText("$50K \u2013 $150K", { x: 1.0, y: 2.85, w: 5, h: 0.9, fontFace: TITLE_FONT, fontSize: 38, bold: true, color: AMBER });
  s.addText("pre-seed range", { x: 1.0, y: 3.6, w: 5, h: 0.4, fontFace: BODY_FONT, fontSize: 12, color: "CADCFC" });

  const uses = [
    "Engineering \u2014 hire/contract a second technical co-founder",
    "TAP integration \u2014 API costs, data-partnership build-out",
    "Pilot operations \u2014 corridor launches, WhatsApp Business API fees",
    "Infrastructure \u2014 cloud hosting, managed database, monitoring",
    "Legal \u2014 CAC filing, founders' agreement, IP assignment",
  ];
  let uy = 4.2;
  uses.forEach((u) => {
    s.addShape("ellipse", { x: 1.0, y: uy + 0.06, w: 0.12, h: 0.12, fill: { color: AMBER }, line: { type: "none" } });
    s.addText(u, { x: 1.25, y: uy - 0.06, w: 4.7, h: 0.45, fontFace: BODY_FONT, fontSize: 10.5, color: "E5E9F0", valign: "top" });
    uy += 0.45;
  });

  s.addShape("roundRect", { x: 6.5, y: 2.55, w: 5.8, h: 4.2, rectRadius: 0.08, fill: { color: WHITE }, line: { color: LIGHTGRAY, width: 1 } });
  s.addText("Target investors & programs", { x: 6.8, y: 2.8, w: 5.2, h: 0.4, fontFace: BODY_FONT, fontSize: 14, bold: true, color: DARK });

  const sources = ["CcHub Pre-Seed", "Google for Startups Africa", "ARM Labs x Techstars Lagos", "LSETF / LASRIC", "VestedWorld", "Launch Africa", "TAP's YC network"];
  let chipX = 6.8, chipY = 3.35;
  const maxX = 6.8 + 5.2;
  sources.forEach((src) => {
    const w = src.length * 0.078 + 0.35;
    if (chipX + w > maxX) {
      chipX = 6.8;
      chipY += 0.5;
    }
    s.addShape("roundRect", { x: chipX, y: chipY, w, h: 0.4, rectRadius: 0.2, fill: { color: OFFWHITE }, line: { color: LIGHTGRAY, width: 0.75 } });
    s.addText(src, { x: chipX, y: chipY, w, h: 0.4, align: "center", valign: "middle", fontFace: BODY_FONT, fontSize: 10, color: NAVY });
    chipX += w + 0.15;
  });

  s.addText("CAC registration is in progress specifically to strengthen credibility with these programs before outreach.", {
    x: 6.8, y: chipY + 0.7, w: 5.2, h: 0.9, fontFace: BODY_FONT, fontSize: 10.5, italic: true, color: GRAY, valign: "top",
  });
  pageNum(s, 13);
}

// ---------- Slide 14: Closing ----------
{
  const s = pres.addSlide();
  bg(s, NAVY);
  s.addShape("ellipse", { x: -1.5, y: 5.2, w: 5, h: 5, fill: { color: NAVY2 }, line: { type: "none" } });
  s.addText("200,000+ people ride Lagos BRT every day.\nNone of them know when the next bus is coming.", {
    x: 1.0, y: 2.0, w: 11.3, h: 1.4, fontFace: TITLE_FONT, fontSize: 28, bold: true, color: WHITE, align: "center",
  });
  s.addText("BusBoard fixes that with the app they already have open.", {
    x: 1.0, y: 3.35, w: 11.3, h: 0.6, fontFace: BODY_FONT, fontSize: 16, color: "CADCFC", align: "center", italic: true,
  });
  s.addShape("line", { x: 5.65, y: 4.3, w: 2.0, h: 0, line: { color: AMBER, width: 2 } });
  s.addText("Raphael  |  Founder & CEO", { x: 1.0, y: 4.65, w: 11.3, h: 0.4, fontFace: BODY_FONT, fontSize: 13, bold: true, color: WHITE, align: "center" });
  s.addText("raphael@busboard.ng  |  github.com/x15o3i/BusBoard", { x: 1.0, y: 5.0, w: 11.3, h: 0.4, fontFace: BODY_FONT, fontSize: 11, color: "93A6C2", align: "center" });
  s.addText("Built in Lagos. Built for Lagos.", { x: 1.0, y: 5.5, w: 11.3, h: 0.4, fontFace: BODY_FONT, fontSize: 12, italic: true, color: "93A6C2", align: "center" });
}

pres.writeFile({ fileName: "BusBoard-Pitch-Deck.pptx" }).then(() => {
  console.log("done");
});