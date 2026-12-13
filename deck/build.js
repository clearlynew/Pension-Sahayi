// Pension Sahayi: finale deck (Scaler x Wispr, "India Runs on Voice", 13 Dec 2026)
const pptxgen = require("pptxgenjs");
const React = require("react");
const RDS = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa6");
const gi = require("react-icons/gi");
const fs = require("fs");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const THEME = {
  name: "Pension Sahayi",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "2B2118", lt1: "FFFFFF", dk2: "1E4A32", lt2: "FAF5E9",
    accent1: "A84024", accent2: "C9A23F", accent3: "2F6B45", accent4: "D9A58F", accent5: "6B4A2E", accent6: "7C7565",
    hlink: "A84024", folHlink: "5A3A2E",
  },
};
const HEX = THEME.colors;

async function icon(Comp, color, size = 256) {
  const svg = RDS.renderToStaticMarkup(React.createElement(Comp, { color: "#" + color, size: String(size) }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_16x9";                      // 10 x 5.625 in
  pres.title = "Pension Sahayi: finale deck";
  pres.author = "Team Pension Sahayi";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;

  // ---------- layouts
  pres.defineSlideMaster({
    title: "DARK",
    background: { color: HEX.dk2 },
    objects: [
      { rect: { x: 0, y: 5.29, w: 10, h: 0.14, fill: { color: HEX.accent2 }, line: { color: HEX.accent2 } } },
      { rect: { x: 0, y: 5.48, w: 10, h: 0.04, fill: { color: HEX.accent2 }, line: { color: HEX.accent2 } } },
      { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.25, w: 5.6, h: 1.3, fontSize: 40, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
      { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 2.7, w: 5.6, h: 1.4, fontSize: 18, color: C.background2, valign: "top", margin: 0 }, text: "" } },
    ],
  });
  pres.defineSlideMaster({
    title: "CONTENT",
    background: { color: HEX.lt2 },
    margin: [0.5, 0.5, 0.45, 0.5],
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.28, w: 9.0, h: 0.8, fontSize: 24, bold: true, color: C.text2, valign: "middle", align: "left", margin: 0 }, text: "" } },
      { text: { text: "Pension Sahayi · India Runs on Voice", options: { x: 0.5, y: 5.25, w: 5, h: 0.25, fontSize: 9, color: HEX.accent6, margin: 0 } } },
    ],
    slideNumber: { x: 9.1, y: 5.25, w: 0.4, h: 0.25, fontSize: 9, color: HEX.accent6, align: "right" },
  });

  const I = {
    mic: await icon(fa.FaMicrophone, HEX.lt1), clock: await icon(fa.FaUserClock, HEX.lt1), plane: await icon(fa.FaPlaneDeparture, HEX.lt1),
    phone: await icon(fa.FaMobileScreen, HEX.lt1), server: await icon(fa.FaServer, HEX.lt1), brain: await icon(fa.FaBrain, HEX.lt1), code: await icon(fa.FaLaptopCode, HEX.lt1), sms: await icon(fa.FaCommentSms, HEX.lt1), ok: await icon(fa.FaCircleCheck, HEX.lt1), chrome: await icon(fa.FaChrome, HEX.lt1), letter: await icon(fa.FaFileSignature, HEX.lt1), bell: await icon(fa.FaBell, HEX.lt1),
    search: await icon(fa.FaMagnifyingGlass, HEX.lt1), shield: await icon(fa.FaShieldHalved, HEX.lt1), users: await icon(fa.FaUsers, HEX.lt1),
    rupee: await icon(fa.FaIndianRupeeSign, HEX.lt1), warn: await icon(fa.FaTriangleExclamation, HEX.lt1), check: await icon(fa.FaCheck, HEX.lt1),
    brain: await icon(fa.FaGears, HEX.lt1), speak: await icon(fa.FaVolumeHigh, HEX.lt1), eye: await icon(fa.FaGlasses, HEX.lt1),
    house: await icon(fa.FaHouseUser, HEX.lt1), road: await icon(fa.FaRoute, HEX.lt1), q: await icon(fa.FaCircleQuestion, HEX.lt1),
  };
  const art = { elder: await icon(fa.FaPersonCane, HEX.dk2, 512), palm: await icon(gi.GiPalmTree, HEX.accent2, 512), family: await icon(fa.FaPeopleRoof, HEX.dk2, 512) };
  // the elder in a kasavu circle with coconut palms: title and closing art
  const elderArt = (s, img, name) => {
    s.addShape(pres.shapes.OVAL, { x: 6.55, y: 0.85, w: 3.0, h: 3.0, fill: { color: HEX.lt2 }, line: { color: HEX.accent2, width: 4 }, objectName: name + " circle" });
    s.addImage({ data: img, x: 7.3, y: 1.45, w: 1.5, h: 1.8, objectName: name, altText: name });
    s.addImage({ data: art.palm, x: 6.05, y: 2.85, w: 1.15, h: 1.5, objectName: "palm left", altText: "coconut palm" });
    s.addImage({ data: art.palm, x: 8.95, y: 3.05, w: 0.85, h: 1.1, objectName: "palm right", altText: "coconut palm" });
  };

  // a filled circle with a white icon: the deck's one motif
  const dot = (s, img, x, y, d, fill, name) => {
    s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { color: HEX.accent2, width: 2 }, objectName: name + " circle" });
    const p = d * 0.26;
    s.addImage({ data: img, x: x + p, y: y + p, w: d - 2 * p, h: d - 2 * p, objectName: name + " icon", altText: name });
  };
  const src = (s, text) => s.addText(text, { x: 0.5, y: 4.93, w: 9.0, h: 0.28, fontSize: 9, color: HEX.accent6, italic: true, margin: 0, isTextBox: true, objectName: "source" });
  const card = (s, x, y, w, h, fill, name) => s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: fill === HEX.lt2 ? HEX.lt1 : fill }, line: { color: fill === HEX.lt2 ? "E6D9B5" : fill, width: 1 }, objectName: name });

  // ================= 1. Title
  pres.addSection({ title: "Opening" });
  let s = pres.addSlide({ masterName: "DARK", sectionTitle: "Opening" });
  s.addText("Pension Sahayi", { placeholder: "title" });
  s.addText([
    { text: "പെൻഷൻ സഹായി", options: { fontSize: 22, color: C.accent2, bold: true, breakLine: true } },
    { text: "A Malayalam voice assistant that finds why a welfare pension stopped, writes the right letter, and keeps following up until it restarts.", options: { fontSize: 16 } },
  ], { placeholder: "body" });
  s.addText("India Runs on Voice · Finale · 13 December 2026", { x: 0.6, y: 4.75, w: 5.6, h: 0.3, fontSize: 12, color: HEX.accent4, margin: 0, isTextBox: true });
  elderArt(s, art.elder, "elderly pensioner");
  s.addText("For Kerala’s elders, in their own language", { x: 6.3, y: 4.45, w: 3.5, h: 0.3, fontSize: 12, italic: true, color: HEX.accent2, align: "center", margin: 0, isTextBox: true });
  s.addNotes("10 s. Pension Sahayi helps Kerala's welfare pensioners get a stopped pension restarted, by voice, in Malayalam.");

  // ================= 2. Oldest state
  pres.addSection({ title: "Problem and market" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Problem and market" });
  s.addText("Kerala is India’s oldest state, and its elderly will double", { placeholder: "title" });
  s.addText("22.8%", { x: 0.5, y: 1.3, w: 4.0, h: 1.1, fontSize: 66, bold: true, color: HEX.accent1, fontFace: "Cambria", margin: 0, isTextBox: true });
  s.addText("of Keralites will be over 60 by 2036, up from 12.6% in 2011. India’s share in 2036: about 15%.", { x: 0.5, y: 2.4, w: 4.0, h: 0.8, fontSize: 15, color: HEX.dk1, margin: 0, isTextBox: true });
  card(s, 0.5, 3.4, 4.0, 1.3, HEX.lt2, "callout card");
  s.addText([{ text: "42 lakh → 84 lakh", options: { bold: true, fontSize: 20, color: HEX.dk2, breakLine: true } },
    { text: "people over 60 in Kerala, 2011 → 2036. Every one of them is a likely pensioner.", options: { fontSize: 14, color: HEX.dk1 } }],
    { x: 0.7, y: 3.5, w: 3.6, h: 1.1, valign: "middle", margin: 0, isTextBox: true });
  s.addChart(pres.charts.BAR, [{ name: "People over 60 (lakh)", labels: ["2011", "2036 (projected)"], values: [42, 84] }], {
    x: 5.0, y: 1.2, w: 4.5, h: 3.6, barDir: "col", chartColors: [HEX.accent4, HEX.accent1], invertedColors: [HEX.accent1],
    showTitle: true, title: "People over 60 in Kerala (lakh)", titleFontSize: 13, titleColor: HEX.dk2, titleFontFace: "+mn-lt",
    showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 16, dataLabelFontBold: true, dataLabelColor: HEX.dk2, dataLabelFontFace: "+mn-lt",
    catAxisLabelColor: HEX.accent5, catAxisLabelFontSize: 13, catAxisLabelFontFace: "+mn-lt", valAxisHidden: true,
    valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false, barGapWidthPct: 60, varyColors: true,
  });
  src(s, "Sources: Census 2011; UNFPA & IIPS, India Ageing Report 2023; Kerala Elderly Budget projection (4.2 → 8.4 million).");
  s.addNotes("20 s. Kerala is the oldest state in India. By 2036 almost one in four Keralites will be over 60, and the number of older people doubles from 42 lakh to 84 lakh. That is our market, and it is growing.");

  // ================= 3. 62 lakh pensioners
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Problem and market" });
  s.addText("62 lakh Keralites live on a ₹2,000 monthly pension", { placeholder: "title" });
  const stats = [
    ["62 lakh", "people get a social security or welfare board pension", I.users, HEX.accent1],
    ["₹2,000", "a month each, raised from ₹1,600 in late 2025", I.rupee, HEX.dk2],
    ["₹15,000 cr", "paid out a year (62 lakh × ₹2,000 × 12)", I.house, HEX.accent3],
  ];
  stats.forEach(([big, small, img, col], i) => {
    const x = 0.5 + i * 3.08;
    card(s, x, 1.3, 2.84, 2.55, HEX.lt2, "stat card " + (i + 1));
    dot(s, img, x + 0.25, 1.5, 0.62, col, "stat " + (i + 1));
    s.addText(big, { x: x + 0.2, y: 2.22, w: 2.55, h: 0.75, fontSize: 27, bold: true, color: col, fontFace: "Cambria", margin: 0, isTextBox: true });
    s.addText(small, { x: x + 0.25, y: 2.97, w: 2.4, h: 0.8, fontSize: 14, color: HEX.dk1, margin: 0, valign: "top", isTextBox: true });
  });
  s.addText("When it stops, the pensioner rarely learns why, and the money stops every month until someone fixes the record.",
    { x: 0.5, y: 4.1, w: 9.0, h: 0.6, fontSize: 16, bold: true, color: HEX.dk2, margin: 0, isTextBox: true });
  src(s, "Sources: Government of Kerala pension releases reported by Onmanorama (Sept 2025, Jan 2026); ₹2,000 hike announced Oct 2025. Yearly total is our arithmetic.");
  s.addNotes("15 s. 62 lakh people, ₹2,000 a month each. That is about ₹15,000 crore a year flowing to the people who can least afford a gap.");

  // ================= 4. The user and the pain
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Problem and market" });
  s.addText("Our user: a pensioner whose pension stopped, with no reason", { placeholder: "title" });
  card(s, 0.5, 1.25, 3.3, 3.5, HEX.dk2, "persona card");
  dot(s, I.clock, 0.75, 1.45, 0.7, HEX.accent1, "persona");
  s.addText([
    { text: "Mary, 68", options: { bold: true, fontSize: 20, color: HEX.lt1, breakLine: true } },
    { text: "Fisheries pensioner, Kodungallur", options: { fontSize: 14, color: HEX.accent2, breakLine: true } },
    { text: " ", options: { fontSize: 6, breakLine: true } },
    { text: "Speaks Malayalam, reads little English, weak eyesight. Her son works in the Gulf. One day the ₹2,000 does not arrive.", options: { fontSize: 14, color: HEX.lt2 } },
  ], { x: 0.75, y: 2.3, w: 2.85, h: 2.3, valign: "top", margin: 0, isTextBox: true });
  const pains = [
    ["16,632", "fisheries pensions suspended in a single month over a name spelled differently on Aadhaar and the passbook"],
    ["5.73 lakh", "pension applicants (of 54.56 lakh) waited past the 40-day legal limit, the state auditor (CAG) found"],
    ["0", "follow-up: after a letter, nobody tracks the 40 days or the three appeal levels the law gives her"],
  ];
  pains.forEach(([big, text], i) => {
    const y = 1.25 + i * 1.2;
    s.addText(big, { x: 4.1, y, w: 2.0, h: 1.0, fontSize: 26, bold: true, color: HEX.accent1, fontFace: "Cambria", valign: "middle", margin: 0, isTextBox: true });
    s.addText(text, { x: 6.1, y, w: 3.4, h: 1.0, fontSize: 14, color: HEX.dk1, valign: "middle", margin: 0, isTextBox: true });
  });
  src(s, "Sources: Kerala Fisheries Welfare Fund Board suspension (reported Oct); CAG audit of pension sanction under the Right to Service rules; Kerala RTPS Act 2025.");
  s.addNotes("30 s. Our user is specific: an elderly welfare pensioner like Mary. The usual causes are small: a name spelled differently, a missed mustering, a missing certificate. In one month 16,632 fisheries pensions were suspended over name mismatches. The auditor found 5.7 lakh applicants waited past the legal 40 days. Every month it is not fixed costs her ₹2,000 and more trips to the panchayat.");

  // ================= 5. Family abroad
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Problem and market" });
  s.addText("The children who would help are often working abroad", { placeholder: "title" });
  const abroad = [
    ["22 lakh", "Keralites live and work abroad", I.plane, HEX.dk2],
    ["44 per 100", "emigrants per 100 homes in Pathanamthitta, the oldest district", I.house, HEX.accent1],
    ["₹2.17 lakh cr", "sent home in 2023: the family cares, from far away", I.rupee, HEX.accent3],
  ];
  abroad.forEach(([big, small, img, col], i) => {
    const y = 1.25 + i * 1.15;
    dot(s, img, 0.5, y + 0.12, 0.72, col, "abroad " + (i + 1));
    s.addText(big, { x: 1.4, y, w: 2.5, h: 0.95, fontSize: 24, bold: true, color: col, fontFace: "Cambria", valign: "middle", margin: 0, isTextBox: true });
    s.addText(small, { x: 4.15, y, w: 2.1, h: 0.95, fontSize: 14, color: HEX.dk1, valign: "middle", margin: 0, isTextBox: true });
  });
  card(s, 6.5, 1.25, 3.0, 3.45, HEX.lt2, "so what card");
  s.addText([
    { text: "So we built for the pair", options: { bold: true, fontSize: 16, color: HEX.dk2, breakLine: true } },
    { text: " ", options: { fontSize: 6, breakLine: true } },
    { text: "The pensioner speaks and decides.", options: { bullet: true, fontSize: 14, color: HEX.dk1, breakLine: true } },
    { text: "The son or daughter abroad gets every letter on Telegram and can flag a mistake.", options: { bullet: true, fontSize: 14, color: HEX.dk1, breakLine: true } },
    { text: "Only the pensioner’s own yes sends anything.", options: { bullet: true, fontSize: 14, color: HEX.dk1 } },
  ], { x: 6.7, y: 1.4, w: 2.65, h: 3.2, valign: "top", margin: 0, paraSpaceAfter: 6, isTextBox: true });
  src(s, "Source: Kerala Migration Survey 2023 (IIMAD / Gulati Institute): 2.2 million emigrants, ₹2,16,893 crore remittances, district emigration rates.");
  s.addNotes("20 s. About 22 lakh Keralites work abroad. In Pathanamthitta, the oldest district, there are 44 emigrants for every 100 households. The helper is in Dubai. So the app works for the pair: she speaks, he watches from abroad.");

  // ================= 6. Why voice first
  pres.addSection({ title: "Competitive edge" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Competitive edge" });
  s.addText("Why voice first: the family types, the pensioner speaks", { placeholder: "title" });
  card(s, 0.5, 1.3, 4.3, 3.4, HEX.lt2, "literacy card");
  dot(s, I.phone, 0.75, 1.5, 0.66, HEX.dk2, "digital literacy");
  s.addText([
    { text: "India’s first fully digitally literate state", options: { bold: true, fontSize: 17, color: HEX.dk2, breakLine: true } },
    { text: "Declared Aug 2025 (Digi Kerala): 99.98% of 21.87 lakh learners, aged 14 to 65.", options: { fontSize: 14, color: HEX.dk1, breakLine: true } },
    { text: " ", options: { fontSize: 6, breakLine: true } },
    { text: "So the family is online. But most pensioners are over 65, and only half of over-60s own a smartphone (49.8%).", options: { fontSize: 14, color: HEX.dk1 } },
  ], { x: 0.75, y: 2.25, w: 3.85, h: 2.35, valign: "top", margin: 0, isTextBox: true });
  const why = [
    [I.mic, "Speak, don’t type", "Malayalam, English or Manglish (“pension kittunnilla”). No keyboard, no spelling."],
    [I.eye, "No small print", "Answers are read aloud; ten text sizes; every setting by voice (“അക്ഷരം വലുതാക്കൂ”)."],
    [I.check, "Read back, then yes", "Names, numbers and dates are read back; numbers fill on screen as she speaks."],
  ];
  why.forEach(([img, h, t], i) => {
    const y = 1.3 + i * 1.15;
    dot(s, img, 5.15, y + 0.08, 0.62, HEX.accent1, h);
    s.addText([{ text: h, options: { bold: true, fontSize: 15, color: HEX.dk2, breakLine: true } }, { text: t, options: { fontSize: 13, color: HEX.dk1 } }],
      { x: 5.95, y, w: 3.55, h: 1.0, valign: "top", margin: 0, isTextBox: true });
  });
  src(s, "Sources: Government of Kerala, Digi Kerala declaration (21 Aug 2025); smartphone ownership among over-60s, Pathanamthitta community study.");
  s.addNotes("25 s. Kerala is the first fully digitally literate state, but that drive trained people aged 14 to 65. The pensioner is older, half have no smartphone of their own, many read little and see poorly. Voice is the only interface that needs none of that. And it works in Manglish, which is how people actually type and talk.");

  // ================= 7. Competition
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Competitive edge" });
  s.addText("Places to file exist; no one explains or follows up", { placeholder: "title" });
  const Y = { text: "✓", options: { color: HEX.accent3, bold: true, align: "center" } };
  const N = { text: "–", options: { color: HEX.accent6, align: "center" } };
  const P = (t) => ({ text: t, options: { color: HEX.accent5, align: "center", fontSize: 11 } });
  const hdr = (t) => ({ text: t, options: { bold: true, color: HEX.lt1, fill: { color: HEX.dk2 }, align: "center", valign: "middle", fontSize: 12 } });
  const row = (name, cells, hi) => [{ text: name, options: { bold: true, color: hi ? HEX.lt1 : HEX.dk2, fill: { color: hi ? HEX.accent1 : HEX.lt1 }, fontSize: 13 } },
    ...cells.map(c => hi ? { text: c.text, options: { ...c.options, color: HEX.lt1, fill: { color: HEX.accent1 } } } : c)];
  s.addTable([
    [hdr("How people manage today"), hdr("Explains why it stopped"), hdr("Writes the right letter"), hdr("Follows up and escalates"), hdr("Malayalam voice"), hdr("Family can see")],
    row("Akshaya centre", [N, P("one visit, paid"), N, P("in person"), N]),
    row("Pension status portal", [P("status only"), N, N, N, N]),
    row("CM portal / 1076 helpline", [N, P("complaint only"), N, P("phone call"), N]),
    row("General AI chatbot", [P("may guess"), P("may invent rules"), N, P("partly"), N]),
    row("Pension Sahayi", [Y, Y, Y, Y, Y], true),
  ], { x: 0.5, y: 1.25, w: 9.0, colW: [2.4, 1.32, 1.32, 1.32, 1.32, 1.32], rowH: 0.48, fontSize: 13, fontFace: "Calibri", valign: "middle",
       border: { type: "solid", pt: 1, color: "FFFFFF" }, fill: { color: "FFFFFF" } });
  s.addText("Akshaya and the portals are channels, not rivals: the app sends people to them for mustering and filing.",
    { x: 0.5, y: 4.62, w: 9.0, h: 0.3, fontSize: 13, color: HEX.dk2, margin: 0, isTextBox: true });
  s.addNotes("20 s. Today she can file at Akshaya, check status on the portal, complain to the CM's portal. Nobody tells her why it stopped, writes the right letter to the right office, or comes back on day 15. A general chatbot can make up an office or a rule. That gap is the product.");

  // ================= 8. How it works / demo
  pres.addSection({ title: "Technical depth" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Technical depth" });
  s.addText("Live demo: one stopped pension, start to finish, by voice", { placeholder: "title" });
  const steps = [
    [I.mic, "1. She speaks", "“പെൻഷൻ നിന്നുപോയി” (my pension stopped). It asks a few questions, one at a time."],
    [I.search, "2. It finds why", "Aadhaar says “Mary Thomas”, the passbook “Mary T”: the likely reason, and the real fix."],
    [I.letter, "3. Letter, on her yes", "The right office from 1,034 local bodies. Malayalam letter, English meaning. Sent only on her yes."],
    [I.bell, "4. It follows up", "Day-15 reminder, then appeals by law. Her son sees it all on Telegram."],
  ];
  steps.forEach(([img, h, t], i) => {
    const x = 0.5 + i * 2.31;
    card(s, x, 1.3, 2.11, 2.75, HEX.lt2, "step card " + (i + 1));
    dot(s, img, x + 0.2, 1.48, 0.62, i === 3 ? HEX.accent3 : HEX.accent1, h);
    s.addText([{ text: h, options: { bold: true, fontSize: 15, color: HEX.dk2, breakLine: true } }, { text: t, options: { fontSize: 13, color: HEX.dk1 } }],
      { x: x + 0.2, y: 2.2, w: 1.76, h: 1.8, valign: "top", margin: 0, isTextBox: true });
  });
  s.addText([{ text: "Also in the app: ", options: { bold: true, color: HEX.accent1 } },
    { text: "a helper on the pension website (next slide) · settings by voice · SMS sign-in · installs to the home screen · works with the AI switched off", options: { color: HEX.dk1 } }],
    { x: 0.5, y: 4.25, w: 9.0, h: 0.55, fontSize: 14, margin: 0, isTextBox: true });
  s.addNotes("2 to 3 minutes: do the demo live, not from the slide. Mary's demo: say 'പെൻഷൻ നിന്നുപോയി', answer, show the mismatch, the letter, the Telegram message on the phone, 'yes, send it', the case tracker. Then show the strongest extra: the portal guide or the voice settings mic.");

  // ================= 8b. Pension website helper: extension on laptop, built-in portal on phone
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Technical depth" });
  s.addText("Help on the pension website itself, on laptop and phone", { placeholder: "title" });
  const ways = [
    [I.chrome, "Laptop: Chrome extension", "A side panel beside the pension website", [
      "Guides every step by voice: status, form, check, code",
      "Reads back what she said; fills only after her yes",
      "For an Akshaya helper or the family"]],
    [I.phone, "Phone: portal inside the app", "Phones can’t run extensions, so the app opens the site", [
      "The same guided journey, by voice",
      "Installs to the home screen like an app",
      "Nothing to set up for the pensioner"]],
  ];
  ways.forEach(([img, h, sub, pts], i) => {
    const x = 0.5 + i * 4.65;
    card(s, x, 1.2, 4.35, 2.5, HEX.lt2, "way card " + (i + 1));
    dot(s, img, x + 0.22, 1.38, 0.62, i ? HEX.accent1 : HEX.dk2, h);
    s.addText([{ text: h, options: { bold: true, fontSize: 15, color: HEX.dk2, breakLine: true } }, { text: sub, options: { fontSize: 12, italic: true, color: HEX.accent5 } }],
      { x: x + 1.0, y: 1.33, w: 3.2, h: 0.75, valign: "middle", margin: 0, isTextBox: true });
    s.addText(pts.map((t, k) => ({ text: t, options: { bullet: true, breakLine: k < pts.length - 1 } })),
      { x: x + 0.25, y: 2.2, w: 3.95, h: 1.4, fontSize: 13, color: HEX.dk1, valign: "top", margin: 0, paraSpaceAfter: 5, isTextBox: true });
  });
  const both = ["Fills one field per tap from saved details", "She presses Submit, never the app", "Never touches passwords or OTPs", "Page text masked before the AI"];
  s.addText("Both, the same engine:", { x: 0.5, y: 3.85, w: 9.0, h: 0.3, fontSize: 13, bold: true, color: HEX.accent1, margin: 0, isTextBox: true });
  both.forEach((t, i) => {
    const x = 0.5 + i * 2.3;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 4.2, w: 2.1, h: 0.58, rectRadius: 0.1, fill: { color: HEX.dk2 }, line: { color: HEX.accent2, width: 1 }, objectName: "guarantee " + (i + 1) });
    s.addText(t, { x: x + 0.1, y: 4.2, w: 1.9, h: 0.58, fontSize: 11, color: HEX.lt1, align: "center", valign: "middle", margin: 0, isTextBox: true });
  });
  src(s, "Shown on a made-up practice portal that ships with the app. It is not a government site; a real portal needs the department’s go-ahead.");
  s.addNotes("30 s. Most pension work ends on a government website. On a laptop, our Chrome extension opens beside it: reads the page, explains the status, fills the form one field per tap. Phones can't run extensions, so on a phone the app opens the website inside itself and does the same by voice. Either way she presses Submit, and it never touches an OTP. Show the Portal tab if there's time.");

  // ================= 9. What we built
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Technical depth" });
  s.addText("Not a chatbot: the AI listens, rules decide, she approves", { placeholder: "title" });
  const flow = [
    [I.mic, "Voice in", "Sarvam speech-to-text; digits fill live; browser fallback"],
    [I.shield, "Understand", "Word rules first; Claude only reads meaning, names and numbers masked"],
    [I.brain, "Decide", "Server state machine + rules file: 21 rules, each with its government source"],
    [I.letter, "Act", "Letters, case tracker, appeals, Telegram, website helper"],
    [I.speak, "Voice out", "Sarvam speech, first sentence plays while the rest loads"],
  ];
  flow.forEach(([img, h, t], i) => {
    const x = 0.5 + i * 1.84;
    dot(s, img, x + 0.47, 1.2, 0.7, i === 2 ? HEX.accent1 : HEX.dk2, h);
    if (i < 4) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + 1.38, y: 1.43, w: 0.38, h: 0.24, fill: { color: HEX.accent4 }, line: { color: HEX.accent4 }, objectName: "arrow " + (i + 1) });
    s.addText([{ text: h, options: { bold: true, fontSize: 14, color: HEX.dk2, breakLine: true } }, { text: t, options: { fontSize: 12, color: HEX.dk1 } }],
      { x: x, y: 2.0, w: 1.64, h: 1.25, align: "center", valign: "top", margin: 0, isTextBox: true });
  });
  const nums = [["88%", "of 72 unseen pension sentences understood; 0 of 18 off-topic taken as pension"], ["12 / 12", "same answer on 3 runs each with Claude, median 2.4 s"],
    ["483", "automated tests, 90% code coverage, run on every change"], ["200", "people at once in a load test: 0 errors, 95% of replies within 0.75 s"]];
  nums.forEach(([big, t], i) => {
    const x = 0.5 + i * 2.31;
    card(s, x, 3.4, 2.11, 1.35, HEX.lt2, "proof card " + (i + 1));
    s.addText([{ text: big, options: { bold: true, fontSize: 24, color: HEX.accent1, fontFace: "Cambria", breakLine: true } }, { text: t, options: { fontSize: 11, color: HEX.dk1 } }],
      { x: x + 0.15, y: 3.48, w: 1.85, h: 1.2, valign: "top", margin: 0, isTextBox: true });
  });
  s.addNotes("20 s. This is not a chatbot. The model only reads what she means: which situation, yes or no. The server does every step from a rules file where each rule has its government source. Sending needs her clear yes. Names and numbers are swapped for placeholders before any text reaches the AI. Measured: 88% on 72 sentences written and frozen before testing; Claude gave the same answer every time.");

  // ================= 9c. Tech stack
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Technical depth" });
  s.addText("Tech stack: simple parts, each with a fallback", { placeholder: "title" });
  const stack = [
    [I.server, "Backend", "Python 3.12 · FastAPI · SQLite", "Rules file: offices, time limits, appeals, each with its source", HEX.dk2],
    [I.brain, "Understanding", "Claude (Anthropic API)", "Names and numbers masked first; word rules if the AI is off", HEX.accent1],
    [I.speak, "Voice", "Sarvam AI: Malayalam speech in and out", "Fallbacks: Piper offline voices, browser speech", HEX.accent3],
    [I.code, "Front end", "Plain JavaScript, no build step", "Home-screen app · Chrome extension (Manifest V3)", HEX.dk2],
    [I.sms, "Messages", "Twilio Verify: SMS sign-in codes", "Telegram bot: updates for the family", HEX.accent1],
    [I.ok, "Quality and running", "483 tests, 90% coverage · ruff · Playwright", "GitHub Actions CI · Docker Compose", HEX.accent3],
  ];
  stack.forEach(([img, h, a, b, col], i) => {
    const x = 0.5 + (i % 3) * 3.08, y = 1.15 + Math.floor(i / 3) * 1.85;
    card(s, x, y, 2.84, 1.72, HEX.lt2, "stack card " + (i + 1));
    dot(s, img, x + 0.18, y + 0.18, 0.55, col, h);
    s.addText(h, { x: x + 0.85, y: y + 0.18, w: 1.9, h: 0.55, fontSize: 15, bold: true, color: HEX.dk2, valign: "middle", margin: 0, isTextBox: true });
    s.addText([{ text: a, options: { bold: true, breakLine: true } }, { text: b, options: {} }],
      { x: x + 0.18, y: y + 0.8, w: 2.52, h: 0.85, fontSize: 11, color: HEX.dk1, valign: "top", margin: 0, isTextBox: true });
  });
  s.addText("Runs on one laptop with Docker; with no keys at all it still works (word rules, offline voices, demo sign-in).",
    { x: 0.5, y: 4.88, w: 9.0, h: 0.3, fontSize: 12, italic: true, color: HEX.accent5, margin: 0, isTextBox: true });
  s.addNotes("15 s, or for questions. Every piece has a fallback: no AI key, the word rules answer; no Sarvam, offline voices; no Twilio, demo sign-in. It all runs on this laptop.");

  // ================= 10. Adoption and moat
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Competitive edge" });
  s.addText("Adoption: through the desks pensioners already visit", { placeholder: "title" });
  const phases = [
    ["Pilot · 3 months", "1 local body, its pension desk and 2–3 Akshaya centres. 200–500 pensioners with their families. ₹2–3 lakh grant (Startup Mission or CSR).", HEX.accent1],
    ["Then · if it works", "Departments pay a yearly licence for the pension-desk view: about ₹20,000–50,000 per local body. Pensioners never pay.", HEX.dk2],
    ["Kerala · 1,034 local bodies", "≈ ₹2–5 crore a year (our estimate). Same engine, new rules file for each scheme or state.", HEX.accent3],
  ];
  phases.forEach(([h, t, col], i) => {
    const x = 0.5 + i * 3.08;
    card(s, x, 1.25, 2.84, 1.95, HEX.lt2, "phase " + (i + 1));
    s.addText([{ text: h, options: { bold: true, fontSize: 15, color: col, breakLine: true } }, { text: t, options: { fontSize: 13, color: HEX.dk1 } }],
      { x: x + 0.2, y: 1.38, w: 2.45, h: 1.75, valign: "top", margin: 0, isTextBox: true });
    if (i < 2) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + 2.86, y: 2.1, w: 0.2, h: 0.24, fill: { color: HEX.accent4 }, line: { color: HEX.accent4 }, objectName: "phase arrow " + (i + 1) });
  });
  s.addText("Pilot targets: 60% finish a letter · 40% use voice · under 20% need a human. Below 30% finishing, even with a helper: stop and redesign.",
    { x: 0.5, y: 3.35, w: 9.0, h: 0.5, fontSize: 14, bold: true, color: HEX.dk2, margin: 0, isTextBox: true });
  s.addText([{ text: "Hard to copy: ", options: { bold: true, color: HEX.accent1 } },
    { text: "the code is open, on purpose. What grows around it is not: a rules file kept current against government orders, Malayalam and Manglish phrases learned from real misses (opt-in, masked), and trust through official pension desks.", options: { color: HEX.dk1 } }],
    { x: 0.5, y: 3.9, w: 9.0, h: 0.85, fontSize: 14, margin: 0, valign: "top", isTextBox: true });
  s.addNotes("20 s. We do not sell to pensioners; they are owed this money. We go through the pension desk and Akshaya. The pilot has numbers we will be held to, and a stop rule. The business is a yearly licence per local body; the engine is generic, so each new scheme or state is a new rules file, not a rebuild.");

  // ================= 11. Risks
  pres.addSection({ title: "Risks" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Risks" });
  s.addText("Risks, and the fallback already built for each", { placeholder: "title" });
  const rh = (t) => ({ text: t, options: { bold: true, color: HEX.lt1, fill: { color: HEX.dk2 }, fontSize: 13 } });
  const rr = (a, b, alt) => [{ text: a, options: { bold: true, color: HEX.dk2, fill: { color: alt ? HEX.lt2 : HEX.lt1 } } }, { text: b, options: { color: HEX.dk1, fill: { color: alt ? HEX.lt2 : HEX.lt1 } } }];
  s.addTable([
    [rh("Risk"), rh("Fallback, already built")],
    rr("AI misreads, or is down", "Word rules answer at once; it asks when unsure; ‘AI off’ finishes the same case", true),
    rr("Speech errors (Manglish, numbers)", "Everything is read back before it is used; tap and type always work"),
    rr("API cost", "At most about ₹9 a case; free offline voices for routine replies", true),
    rr("Privacy, consent (DPDP Act)", "Names and numbers masked before the AI; no audio kept; Aadhaar last 4 only; delete all"),
    rr("Fraud, wrong sends", "Never asks for an OTP or password; only her yes sends; family can flag, not approve", true),
    rr("SMS rules (DLT)", "Twilio Verify for real codes; demo sign-in always works"),
  ], { x: 0.5, y: 1.2, w: 5.9, colW: [2.0, 3.9], rowH: 0.44, fontSize: 11, fontFace: "Calibri", valign: "middle", border: { type: "solid", pt: 1, color: "FFFFFF" } });
  card(s, 6.65, 1.2, 2.85, 3.55, HEX.dk2, "unknowns card");
  dot(s, I.q, 6.85, 1.38, 0.55, HEX.accent2, "unknowns");
  s.addText([
    { text: "What we don’t know yet", options: { bold: true, fontSize: 15, color: HEX.lt1, breakLine: true } },
    { text: "Can a 70-year-old finish a letter alone? The pilot measures it.", options: { bullet: true, fontSize: 12, color: HEX.lt2, breakLine: true } },
    { text: "Is restarting a pension a notified 40-day service?", options: { bullet: true, fontSize: 12, color: HEX.lt2, breakLine: true } },
    { text: "No department letter of intent yet.", options: { bullet: true, fontSize: 12, color: HEX.lt2 } },
  ], { x: 6.85, y: 2.05, w: 2.5, h: 2.6, valign: "top", margin: 0, paraSpaceAfter: 6, isTextBox: true });
  s.addNotes("25 s. Each risk has a fallback that is already in the product, and we can show it: switch the AI off and the same case finishes. And three things we honestly do not know yet; the pilot is designed to answer the first.");

  // ================= 12. Close
  pres.addSection({ title: "Close" });
  s = pres.addSlide({ masterName: "DARK", sectionTitle: "Close" });
  s.addText("Next: one local body, three months", { placeholder: "title" });
  s.addText([
    { text: "84 lakh Keralites over 60 by 2036, many with their children abroad. They already speak Malayalam; now the system listens.", options: { fontSize: 17, breakLine: true } },
    { text: " ", options: { fontSize: 8, breakLine: true } },
    { text: "We are asking for a pilot partner and a ₹2–3 lakh grant.", options: { fontSize: 17, bold: true, color: C.accent2 } },
  ], { placeholder: "body" });
  elderArt(s, art.family, "pensioner and family");
  s.addText("She speaks · her family helps", { x: 6.3, y: 4.45, w: 3.5, h: 0.3, fontSize: 12, italic: true, color: HEX.accent2, align: "center", margin: 0, isTextBox: true });
  s.addNotes("10 s. Close: the pilot ask. Offer to let a judge try the demo on this laptop.");

  // ================= 13. Sources (appendix)
  pres.addSection({ title: "Appendix" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Appendix" });
  s.addText("Sources", { placeholder: "title" });
  s.addText([
    "Census of India 2011: 12.6% of Kerala aged 60+ (about 42 lakh).",
    "UNFPA & IIPS, India Ageing Report 2023: Kerala above 20% elderly by 2036; India 10.1% (2021) → 15% (2036). Kerala Elderly Budget projection: 4.2 → 8.4 million, 22.8% by 2036.",
    "Kerala Migration Survey 2023 (IIMAD / Gulati Institute, S. Irudaya Rajan): 2.2 million emigrants; ₹2,16,893 crore remittances; Pathanamthitta 44.3 emigrants per 100 households (draft report figures).",
    "Government of Kerala, Digi Kerala declaration, 21 Aug 2025: 21.87 lakh learners, 99.98% completion, ages 14–65.",
    "Welfare pensions: about 62 lakh beneficiaries; ₹1,600 to ₹2,000 a month from Nov 2025 (Government releases reported by Onmanorama, 2025–26).",
    "CAG audit: 40-day limit missed for 5,73,406 of 54,56,498 pension applicants. Kerala Right to Public Service Act 2025; LSGD notification, 26 July 2024.",
    "Fisheries Welfare Fund Board: 16,632 pensions suspended over Aadhaar–passbook name mismatches (news reports, October).",
    "Smartphone ownership among over-60s: 49.8% (community study, Pathanamthitta district).",
    "Our measurements: 72 frozen test sentences (88%); Claude consistency check, 12 sentences × 3 runs; load test, 200 concurrent users; 483 automated tests.",
  ].map((t, i, a) => ({ text: t, options: { bullet: true, breakLine: i < a.length - 1 } })),
  { x: 0.5, y: 1.15, w: 9.0, h: 3.75, fontSize: 11, color: HEX.dk1, valign: "top", margin: 0, paraSpaceAfter: 4, isTextBox: true });
  s.addNotes("For questions: where each number comes from.");

  const out = process.argv[2] || "deck.pptx";
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log("wrote", out);
})().catch(e => { console.error(e); process.exit(1); });
