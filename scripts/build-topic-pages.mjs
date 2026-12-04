/**
 * build-topic-pages.mjs
 *
 * Gives every topic and subtopic on the home page its own real page + link, e.g.
 *
 *   /topic/shabbos-and-yom-tov/            (the whole topic)
 *   /topic/shabbos-and-yom-tov/chanukah/   (one subtopic)
 *
 * Each page is a copy of index.html with its own <title>, description, canonical URL and
 * social-preview tags, so a shared link shows "Chanukah — TorahMoment". The home page's script
 * reads which topic to show from the address. It also writes data/topic-pages.json, which the
 * home page uses to turn clicks into these clean addresses.
 *
 * The topic/subtopic grouping below mirrors add() in index.html — keep the two in step.
 *
 * Run manually:  node scripts/build-topic-pages.mjs
 */
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const SITE = "https://torahmoment.com";
const readJson = (p) => { try { return JSON.parse(fs.readFileSync(path.join(ROOT, p), "utf8")); } catch { return null; } };

// ---- same grouping rules as index.html ----
const FIX = { chinuch: "Chinuch", Tefilah: "Tefila", "Yomim Tovim": "Shabbos and Yom Tov", Shabbos: "Shabbos and Yom Tov" };
const HM = ["Hashkafa", "Middos", "Chinuch"];
const TISHREI = { "Rosh Hashana": 1, "Yom Kippur": 1 };
const groups = {}; // category -> sub -> count
function add(c, s) {
  c = FIX[c] || c; s = s || "";
  if (HM.includes(c)) { s = c; c = "Hashkafa/Middos"; }
  else if (c === "Tzedakah") { s = "Tzedakah"; c = "Halacha"; }
  if (c === "Halacha" && !s) s = "General halacha";
  if (c === "Shabbos and Yom Tov" && TISHREI[s]) s = "Elul/Tishrei";
  if (c === "Parsha" || c === "More One-Minute" || c === "Mishna") return; // own pages / not a topic
  (groups[c] = groups[c] || {})[s] = ((groups[c] || {})[s] || 0) + 1;
}
(readJson("data.json") || []).forEach((x) => add(x.category || "More One-Minute", x.categoryDetail));
(readJson("data/halacha.json") || []).forEach((sec) => {
  const walk = (sub, items) => (items || []).forEach((it) => {
    if (it.type === "note" || !it.url) return;
    add(it.category || sec.category, it.categoryDetail || sub || "");
  });
  walk("", sec.items);
  (sec.subcategories || []).forEach((sb) => walk(sb.name || sb.title || "", sb.items));
});
(readJson("data/tefilah-extra.json") || []).forEach(() => add("Tefila", "Videos"));

// ---- slugs ----
const slugify = (t) => String(t).toLowerCase().replace(/&/g, " and ").replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "") || "topic";
const uniq = (base, used) => { let s = base, n = 2; while (used.has(s)) s = `${base}-${n++}`; used.add(s); return s; };

const esc = (t) => String(t ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const template = fs.readFileSync(path.join(ROOT, "index.html"), "utf8");

function swap(html, re, to) {
  if (!re.test(html)) throw new Error("index.html template changed — could not find " + re);
  return html.replace(re, () => to);
}
function page({ route, title, desc, url }) {
  let h = template;
  h = swap(h, /<link rel="canonical" href="[^"]*">/, `<link rel="canonical" href="${url}">`);
  h = swap(h, /<meta property="og:title" content="[^"]*">/, `<meta property="og:title" content="${esc(title)}">`);
  h = swap(h, /<meta property="og:description" content="[^"]*">/, `<meta property="og:description" content="${esc(desc)}">`);
  h = swap(h, /<meta property="og:url" content="[^"]*">/, `<meta property="og:url" content="${url}">`);
  h = swap(h, /<title>[^<]*<\/title>/, `<title>${esc(title)}</title>`);
  h = swap(h, /<meta name="description" content="[^"]*">/, `<meta name="description" content="${esc(desc)}">`);
  h = swap(h, /<\/head>/, `<script>window.TM_ROUTE=${JSON.stringify(route).replace(/</g, "\\u003c")};</script>\n</head>`);
  return h;
}
function write(rel, html) {
  const f = path.join(ROOT, rel, "index.html");
  fs.mkdirSync(path.dirname(f), { recursive: true });
  fs.writeFileSync(f, html);
}

fs.rmSync(path.join(ROOT, "topic"), { recursive: true, force: true });
const map = {}; let pages = 0;
const usedCats = new Set();
for (const cat of Object.keys(groups).sort()) {
  const subs = groups[cat];
  const total = Object.values(subs).reduce((a, b) => a + b, 0);
  const cslug = uniq(slugify(cat), usedCats);
  map[cat] = { slug: cslug, subs: {} };
  write(`topic/${cslug}`, page({
    route: [cat], url: `${SITE}/topic/${cslug}/`,
    title: `${cat} — TorahMoment`,
    desc: `${total} shiurim on ${cat} by Shloimy Zelcer.`,
  })); pages++;
  const names = Object.keys(subs).filter(Boolean);
  if (names.length < 2) continue; // the topic page already shows everything
  const usedSubs = new Set();
  for (const sub of names.sort()) {
    const sslug = uniq(slugify(sub), usedSubs);
    map[cat].subs[sub] = sslug;
    write(`topic/${cslug}/${sslug}`, page({
      route: [cat, sub], url: `${SITE}/topic/${cslug}/${sslug}/`,
      title: `${sub} — ${cat} — TorahMoment`,
      desc: `${subs[sub]} shiurim on ${sub} (${cat}) by Shloimy Zelcer.`,
    })); pages++;
  }
}
fs.writeFileSync(path.join(ROOT, "data", "topic-pages.json"), JSON.stringify(map, null, 1) + "\n");
console.log(`Built ${pages} topic pages.`);
