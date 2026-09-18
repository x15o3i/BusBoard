const pptxgen = require("pptxgenjs");
const pres = new pptxgen();
pres.layout = "LAYOUT_16x9";
pres.title = "BusBoard Pitch Deck";

// ── PALETTE ───────────────────────────────────────────────────
const NAVY = "0D1B2A";
const BLUE = "2563EB";
const WHITE = "FFFFFF";
const OFF = "F8FAFC";
const SLATE = "1E293B";
const MUTED = "64748B";
const LBLUE = "DBEAFE";
const MONO = "Courier New";
const HEAD = "Cambria";
const BODY = "Calibri";

// ── SHARED HELPERS ───────────────────────────────────────────
const M = 0.6;
const W = 8.8;

function addLogoD(s) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x: M, y: 0.28, w: 0.36, h: 0.36,
    fill: { color: BLUE }, line: { color: BLUE }, rectRadius: 0.06
  });
  s.addText("BB", {
    x: M, y: 0.28, w: 0.36, h: 0.36,
    fontSize: 9, fontFace: MONO, bold: true,
    color: WHITE, align: "center", valign: "middle", margin: 0
  });
  s.addText("BusBoard", {
    x: M + 0.45, y: 0.28, w: 2, h: 0.36,
    fontSize: 12, fontFace: HEAD, bold: true,
    color: "94A3B8", valign: "middle", margin: 0
  });
}

function addLogoL(s) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x: M, y: 0.28, w: 0.36, h: 0.36,
    fill: { color: NAVY }, line: { color: NAVY }, rectRadius: 0.06
  });
  s.addText("BB", {
    x: M, y: 0.28, w: 0.36, h: 0.36,
    fontSize: 9, fontFace: MONO, bold: true,
    color: WHITE, align: "center", valign: "middle", margin: 0
  });
  s.addText("BusBoard", {
    x: M + 0.45, y: 0.28, w: 2, h: 0.36,
    fontSize: 12, fontFace: HEAD, bold: true,
    color: MUTED, valign: "middle", margin: 0
  });
}

function addPageL(s, n, total = 12) {
  s.addText(`${n} / ${total}`, {
    x: 8.8, y: 5.2, w: 0.9, h: 0.28,
    fontSize: 10, fontFace: MONO, color: "CBD5E1",
    align: "right", valign: "middle", margin: 0
  });
}
function addPageD(s, n, total = 12) {
  s.addText(`${n} / ${total}`, {
    x: 8.8, y: 5.2, w: 0.9, h: 0.28,
    fontSize: 10, fontFace: MONO, color: "334155",
    align: "right", valign: "middle", margin: 0
  });
}

// ══════════════════════════════════════════════
// 1. COVER  (dark)
// ══════════════════════════════════════════════
{
  const s = pres.addSlide();
  s.background = { color: NAVY };
  addLogoD(s);
  addPageD(s, 1);

  s.addText("ACT 1  ·  THE PROBLEM", {
    x: M, y: 1.0, w: W, h: 0.28,
    fontSize: 10, fontFace: MONO, color: "334155",
    charSpacing: 2, valign: "middle", margin: 0
  });

  s.addText("30 million Lagos commuters\nnever know when the\nnext bus is coming.", {
    x: M, y: 1.35, w: 8.2, h: 3.0,
    fontSize: 38, fontFace: HEAD, bold: true,
    color: WHITE, valign: "top", margin: 0
  });

  s.addText("BusBoard fixes that. Entirely on WhatsApp.", {
    x: M, y: 4.5, w: W, h: 0.5,
    fontSize: 16, fontFace: BODY, italic: true,
    color: BLUE, valign: "middle", margin: 0
  });
}

// ══════════════════════════════════════════════
// 2. THE WAIT  (light)
// ══════════════════════════════════════════════
{
  const s = pres.addSlide();
  s.background = { color: OFF };
  addLogoL(s);
  addPageL(s, 2);

  s.addText("You're standing at a BRT stop.\nYou have absolutely no idea\nwhen you'll get to work.", {
    x: M, y: 0.85, w: 7.5, h: 2.6,
    fontSize: 36, fontFace: HEAD, bold: true,
    color: SLATE, valign: "top", margin: 0
  });

  const problems = [
    "No departure boards at any Lagos BRT stop.",
    "No official tracking app, and no reliable schedules.",
    "Passengers waste hours waiting, completely in the dark."
  ];

  problems.forEach((p, i) => {
    s.addShape(pres.shapes.RECTANGLE, {
      x: M, y: 3.62 + i * 0.52, w: 0.22, h: 0.04,
      fill: { color: BLUE }, line: { color: BLUE }
    });
    s.addText(p, {
      x: M + 0.35, y: 3.52 + i * 0.52, w: W - 0.35, h: 0.38,
      fontSize: 15, fontFace: BODY, color: SLATE,
      valign: "middle", margin: 0
    });
  });

  s.addText("This happens every single day, to millions of people.", {
    x: M, y: 5.1, w: W, h: 0.3,
    fontSize: 12, fontFace: BODY, italic: true,
    color: MUTED, valign: "middle", margin: 0
  });
}

// ══════════════════════════════════════════════
// 3. THE INSIGHT  (dark)
// ══════════════════════════════════════════════
{
  const s = pres.addSlide();
  s.background = { color: NAVY };
  addLogoD(s);
  addPageD(s, 3);

  s.addText("ACT 2  ·  THE SOLUTION", {
    x: M, y: 1.0, w: W, h: 0.28,
    fontSize: 10, fontFace: MONO, color: "334155",
    charSpacing: 2, valign: "middle", margin: 0
  });

  s.addText("The bus driver isn't\nthe only person\non that bus.", {
    x: M, y: 1.35, w: 8.2, h: 2.6,
    fontSize: 38, fontFace: HEAD, bold: true,
    color: WHITE, valign: "top", margin: 0
  });

  s.addText("Every passenger is a walking data source.", {
    x: M, y: 4.1, w: W, h: 0.5,
    fontSize: 20, fontFace: BODY, bold: true,
    color: BLUE, valign: "middle", margin: 0
  });

  s.addText("If we can get them to report when they board, we can tell everyone else when the bus will arrive.", {
    x: M, y: 4.65, w: 7.0, h: 0.4,
    fontSize: 14, fontFace: BODY, color: "94A3B8", valign: "middle", margin: 0
  });
}

// ══════════════════════════════════════════════
// 4. HOW IT WORKS  (light)
// ══════════════════════════════════════════════
{
  const s = pres.addSlide();
  s.background = { color: OFF };
  addLogoL(s);
  addPageL(s, 4);

  s.addText("Three texts is all it takes.", {
    x: M, y: 0.85, w: W, h: 0.85,
    fontSize: 38, fontFace: HEAD, bold: true,
    color: SLATE, valign: "middle", margin: 0
  });

  const steps = [
    { n: "01", action: "Passenger boards a bus and texts their route.", cmd: "boarded ikeja ikorodu" },
    { n: "02", action: "Someone else waiting at the next stop texts to check.", cmd: "ojota ikorodu" },
    { n: "03", action: "BusBoard calculates the distance and replies with the ETA.", cmd: "Next bus: 4 mins away from Ojota" },
  ];

  steps.forEach((st, i) => {
    const y = 2.0 + i * 1.05;

    s.addText(st.n, {
      x: M, y, w: 0.42, h: 0.75,
      fontSize: 11, fontFace: MONO, bold: true,
      color: BLUE, valign: "middle", margin: 0
    });
    s.addText(st.action, {
      x: M + 0.52, y: y + 0.04, w: 5.5, h: 0.42,
      fontSize: 15, fontFace: BODY, color: SLATE, valign: "middle", margin: 0
    });
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, {
      x: M + 0.52, y: y + 0.48, w: 4.0, h: 0.34,
      fill: { color: LBLUE }, line: { color: "BFDBFE" }, rectRadius: 0.06
    });
    s.addText(st.cmd, {
      x: M + 0.52, y: y + 0.48, w: 4.0, h: 0.34,
      fontSize: 11, fontFace: MONO, color: BLUE,
      align: "center", valign: "middle", margin: 0
    });
    if (i < 2) {
      s.addShape(pres.shapes.LINE, { x: M, y: y + 0.95, w: W, h: 0, line: { color: "E2E8F0", width: 0.75 } });
    }
  });
}

// ══════════════════════════════════════════════
// 5. WHY WHATSAPP? (dark)
// ══════════════════════════════════════════════
{
  const s = pres.addSlide();
  s.background = { color: NAVY };
  addLogoD(s);
  addPageD(s, 5);

  s.addText("ACT 3  ·  THE APPROACH", {
    x: M, y: 1.0, w: W, h: 0.28,
    fontSize: 10, fontFace: MONO, color: "334155", charSpacing: 2, valign: "middle", margin: 0
  });

  s.addText("Why build this on WhatsApp?", {
    x: M, y: 1.35, w: 8.0, h: 1.0,
    fontSize: 36, fontFace: HEAD, bold: true, color: WHITE, valign: "top", margin: 0
  });

  const moats = [
    { title: "No friction. No app fatigue.", desc: "Nobody wants to download another app for public transit. With BusBoard, they don't have to." },
    { title: "Massive existing user base.", desc: "WhatsApp is the default communication app for millions of Lagosians. The infrastructure is already in everyone's pocket." },
    { title: "Cheap and fast.", desc: "Sending a WhatsApp text takes almost no mobile data, making it perfectly suited for daily commuters." }
  ];

  moats.forEach((m, i) => {
    const y = 2.4 + i * 0.9;
    s.addShape(pres.shapes.RECTANGLE, { x: M, y: y + 0.1, w: 0.22, h: 0.04, fill: { color: BLUE }, line: { color: BLUE } });
    s.addText(m.title, { x: M + 0.35, y, w: 3.5, h: 0.3, fontSize: 16, fontFace: BODY, bold: true, color: WHITE, valign: "middle", margin: 0 });
    s.addText(m.desc, { x: M + 0.35, y: y + 0.35, w: 7.0, h: 0.4, fontSize: 14, fontFace: BODY, color: "94A3B8", valign: "top", margin: 0 });
  });
}

// ══════════════════════════════════════════════
// 6. MARKET SIZE (light)
// ══════════════════════════════════════════════
{
  const s = pres.addSlide();
  s.background = { color: OFF };
  addLogoL(s);
  addPageL(s, 6);

  s.addText("The Market", {
    x: M, y: 0.85, w: W, h: 0.85,
    fontSize: 38, fontFace: HEAD, bold: true, color: SLATE, valign: "middle", margin: 0
  });

  const mkts = [
    { num: "20M", label: "Daily commuters across the Lagos metropolis." },
    { num: "300K", label: "Passengers using the BRT lines every day." },
    { num: "1st", label: "To market with a crowdsourced ETA solution." }
  ];

  mkts.forEach((m, i) => {
    const x = M + (i * 2.8);
    s.addText(m.num, { x, y: 2.5, w: 2.5, h: 0.8, fontSize: 44, fontFace: HEAD, bold: true, color: BLUE, valign: "middle", margin: 0 });
    s.addShape(pres.shapes.LINE, { x, y: 3.4, w: 2.0, h: 0, line: { color: "CBD5E1", width: 2 } });
    s.addText(m.label, { x, y: 3.6, w: 2.5, h: 0.8, fontSize: 16, fontFace: BODY, color: SLATE, valign: "top", margin: 0 });
  });
}

// ══════════════════════════════════════════════
// 7. BUSINESS MODEL (light)
// ══════════════════════════════════════════════
{
  const s = pres.addSlide();
  s.background = { color: OFF };
  addLogoL(s);
  addPageL(s, 7);

  s.addText("Business Model", {
    x: M, y: 0.85, w: W, h: 0.85,
    fontSize: 38, fontFace: HEAD, bold: true, color: SLATE, valign: "middle", margin: 0
  });

  s.addText("BusBoard is free for commuters. The product is the data.", {
    x: M, y: 1.8, w: W, h: 0.5,
    fontSize: 18, fontFace: BODY, bold: true, color: BLUE, valign: "middle", margin: 0
  });

  const models = [
    { title: "B2B Data Licensing", desc: "We track where people get on and where they are going. We sell real-time rider density and transit flow analytics directly to LAMATA and private operators." },
    { title: "Hyper-Local Text Ads", desc: "Since we know exactly which bus stop a user is standing at, we can attach relevant, hyper-local ads (like nearby retail offers) directly to the ETA reply." }
  ];

  models.forEach((m, i) => {
    const y = 2.6 + i * 1.2;
    s.addText(m.title, { x: M, y, w: 8.0, h: 0.4, fontSize: 16, fontFace: BODY, bold: true, color: SLATE, valign: "middle", margin: 0 });
    s.addText(m.desc, { x: M, y: y + 0.4, w: 7.5, h: 0.6, fontSize: 14, fontFace: BODY, color: MUTED, valign: "top", margin: 0 });
  });
}

// ══════════════════════════════════════════════
// 8. TRACTION  (dark)
// ══════════════════════════════════════════════
{
  const s = pres.addSlide();
  s.background = { color: NAVY };
  addLogoD(s);
  addPageD(s, 8);

  s.addText("ACT 4  ·  PROOF OF WORK", {
    x: M, y: 1.0, w: W, h: 0.28,
    fontSize: 10, fontFace: MONO, color: "334155", charSpacing: 2, valign: "middle", margin: 0
  });

  s.addText("This isn't an idea.\nIt's already live.", {
    x: M, y: 1.35, w: 8.0, h: 2.4,
    fontSize: 36, fontFace: HEAD, bold: true, color: WHITE, valign: "top", margin: 0
  });

  s.addText("We built it, and it works.", {
    x: M, y: 3.9, w: W, h: 0.6,
    fontSize: 26, fontFace: HEAD, bold: true, color: BLUE, valign: "middle", margin: 0
  });

  const facts = [
    { val: "8", label: "BRT corridors" },
    { val: "100%", label: "2-way routing" },
    { val: "MVP", label: "Live right now" },
    { val: "0", label: "App installs" },
  ];

  facts.forEach((f, i) => {
    const x = M + i * 2.2;
    s.addShape(pres.shapes.LINE, { x, y: 4.72, w: 1.9, h: 0, line: { color: "1E3A5F", width: 1 } });
    s.addText(f.val, { x, y: 4.78, w: 1.9, h: 0.5, fontSize: 22, fontFace: HEAD, bold: true, color: WHITE, valign: "middle", margin: 0 });
    s.addText(f.label, { x, y: 5.18, w: 1.9, h: 0.28, fontSize: 11, fontFace: BODY, color: "475569", valign: "middle", margin: 0 });
  });
}

// ══════════════════════════════════════════════
// 9. ROUTES  (light)
// ══════════════════════════════════════════════
{
  const s = pres.addSlide();
  s.background = { color: OFF };
  addLogoL(s);
  addPageL(s, 9);

  s.addText("Coverage", {
    x: M, y: 0.85, w: W, h: 0.65,
    fontSize: 32, fontFace: HEAD, bold: true, color: SLATE, valign: "middle", margin: 0
  });

  s.addText("We currently support 4 major routes, running in both directions.", {
    x: M, y: 1.48, w: W, h: 0.35,
    fontSize: 14, fontFace: BODY, color: MUTED, valign: "middle", margin: 0
  });

  const routes = [
    { from: "Ikeja", to: "Ikorodu", stops: "Ketu · Ojota · Mile 12", t: "27 min" },
    { from: "Ikeja", to: "CMS", stops: "Oshodi · Mushin · Yaba · National Theatre", t: "20 min" },
    { from: "Ikeja", to: "Ayobo", stops: "Agege", t: "15 min" },
    { from: "Ikeja", to: "Abule Egba", stops: "Agege", t: "20 min" },
  ];

  routes.forEach((r, i) => {
    const y = 2.05 + i * 0.8;
    const bg = i % 2 === 0 ? WHITE : OFF;

    s.addShape(pres.shapes.RECTANGLE, { x: M, y, w: W, h: 0.7, fill: { color: bg }, line: { color: "E2E8F0", width: 0.75 } });
    s.addText(`${r.from}`, { x: M + 0.18, y: y + 0.04, w: 1.0, h: 0.62, fontSize: 13, fontFace: BODY, bold: true, color: SLATE, valign: "middle", margin: 0 });
    s.addText("→", { x: M + 1.18, y: y + 0.04, w: 0.35, h: 0.62, fontSize: 12, fontFace: BODY, color: BLUE, align: "center", valign: "middle", margin: 0 });
    s.addText(r.to, { x: M + 1.5, y: y + 0.04, w: 1.3, h: 0.62, fontSize: 13, fontFace: BODY, bold: true, color: BLUE, valign: "middle", margin: 0 });
    s.addText(r.stops, { x: M + 3.0, y: y + 0.04, w: 4.4, h: 0.62, fontSize: 12, fontFace: BODY, color: MUTED, valign: "middle", margin: 0 });
    s.addText(r.t, { x: 9.0, y: y + 0.12, w: 0.8, h: 0.44, fontSize: 11, fontFace: MONO, color: MUTED, align: "right", valign: "middle", margin: 0 });
  });
}

// ══════════════════════════════════════════════
// 10. THE TEAM (light)
// ══════════════════════════════════════════════
{
  const s = pres.addSlide();
  s.background = { color: OFF };
  addLogoL(s);
  addPageL(s, 10);

  s.addText("The Team", {
    x: M, y: 0.85, w: W, h: 0.85,
    fontSize: 38, fontFace: HEAD, bold: true, color: SLATE, valign: "middle", margin: 0
  });

  s.addText("Raphael", {
    x: M, y: 2.0, w: 8.0, h: 0.6,
    fontSize: 28, fontFace: HEAD, bold: true, color: BLUE, valign: "middle", margin: 0
  });

  s.addText("Founder & Developer", {
    x: M, y: 2.6, w: 8.0, h: 0.4,
    fontSize: 16, fontFace: BODY, italic: true, color: SLATE, valign: "middle", margin: 0
  });

  s.addText("I built BusBoard because I was tired of standing at the BRT stop, having no idea when I'd get to where I needed to go. I write code, I live in Lagos, and I built this to solve my own problem.", {
    x: M, y: 3.2, w: 6.5, h: 1.0,
    fontSize: 15, fontFace: BODY, color: MUTED, valign: "top", margin: 0
  });
}

// ══════════════════════════════════════════════
// 11. THE ASK  (dark)
// ══════════════════════════════════════════════
{
  const s = pres.addSlide();
  s.background = { color: NAVY };
  addLogoD(s);
  addPageD(s, 11);

  s.addText("What I'm looking for.", {
    x: M, y: 0.85, w: W, h: 0.75,
    fontSize: 34, fontFace: HEAD, bold: true, color: WHITE, valign: "middle", margin: 0
  });

  const asks = [
    { title: "Early Users", desc: "Commuters on our 4 main routes to start texting the bot so we can stress-test the data." },
    { title: "LAMATA Access", desc: "An introduction to the transport authority so we can discuss backing our crowdsourced data." },
    { title: "Advice", desc: "Mentorship on how to scale a WhatsApp-based data product to a whole city." },
    { title: "Word of Mouth", desc: "Share BusBoard in your community WhatsApp groups so people stop waiting blindly." },
  ];

  asks.forEach((a, i) => {
    const y = 1.82 + i * 0.84;
    s.addShape(pres.shapes.LINE, { x: M, y, w: W, h: 0, line: { color: "1E293B", width: 1 } });
    s.addText(a.title, { x: M, y: y + 0.1, w: 1.8, h: 0.6, fontSize: 14, fontFace: BODY, bold: true, color: WHITE, valign: "middle", margin: 0 });
    s.addText(a.desc, { x: M + 2.0, y: y + 0.1, w: 6.8, h: 0.6, fontSize: 13, fontFace: BODY, color: "64748B", valign: "middle", margin: 0 });
  });

  s.addShape(pres.shapes.LINE, { x: M, y: 5.18, w: W, h: 0, line: { color: "1E293B", width: 1 } });
}

// ══════════════════════════════════════════════
// 12. CLOSE  (dark)
// ══════════════════════════════════════════════
{
  const s = pres.addSlide();
  s.background = { color: NAVY };
  addPageD(s, 12);

  s.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x: 4.32, y: 0.8, w: 1.36, h: 1.36,
    fill: { color: BLUE }, line: { color: BLUE }, rectRadius: 0.2
  });
  s.addText("BB", {
    x: 4.32, y: 0.8, w: 1.36, h: 1.36,
    fontSize: 30, fontFace: MONO, bold: true, color: WHITE, align: "center", valign: "middle", margin: 0
  });

  s.addText("BusBoard", {
    x: 2.0, y: 2.3, w: 6, h: 0.7,
    fontSize: 28, fontFace: HEAD, bold: true, color: WHITE, align: "center", valign: "middle", margin: 0
  });

  s.addText("Know before you go.", {
    x: 2.0, y: 3.05, w: 6, h: 0.45,
    fontSize: 15, fontFace: BODY, italic: true, color: "475569", align: "center", valign: "middle", margin: 0
  });

  s.addShape(pres.shapes.LINE, { x: 3.5, y: 3.65, w: 3, h: 0, line: { color: "1E293B", width: 1 } });

  s.addText("Raphael  ·  08146251103", {
    x: 2.0, y: 3.75, w: 6, h: 0.38,
    fontSize: 13, fontFace: BODY, color: "475569", align: "center", valign: "middle", margin: 0
  });

  s.addText("github.com/x15o3i/BusBoard", {
    x: 2.0, y: 4.15, w: 6, h: 0.32,
    fontSize: 12, fontFace: MONO, color: "334155", align: "center", valign: "middle", margin: 0
  });
}

// Write
pres.writeFile({ fileName: "BusBoard-Pitch-v4.pptx" })
  .then(() => console.log("done"))
  .catch(e => console.error(e));
