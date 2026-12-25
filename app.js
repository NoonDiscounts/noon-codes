/* ====== المتاجر ======
   links: روابط المتاجر المعتمدة في هذا الموقع. about: نبذة قصيرة. */
const MARKS = {"noon-egypt": "نو", "noon-ksa-uae": "نو", "noon-gcc": "نو", "defacto": "دي", "namshi": "نم", "mumzworld": "مم"};
const LOGOS = {"noon-egypt": "logos/noon.png", "noon-ksa-uae": "logos/noon.png", "noon-gcc": "logos/noon.png", "defacto": "logos/defacto.svg", "namshi": "logos/namshi.svg", "mumzworld": "logos/mumzworld.svg"};
const logoImg = slug => `<span class="logo-tile" style="--mark:${STORES[slug]?.mark || "#1c1c1c"}"><span class="ava-mark" aria-hidden="true">${MARKS[slug] || "كو"}</span><img src="${LOGOS[slug] || "logo.svg"}" alt="شعار ${STORES[slug]?.name || "المتجر"}" width="44" height="44" loading="lazy" decoding="async" onerror="this.remove()"></span>`;
const STORES = {
  "noon-egypt":   { accent: "#feee00", ink: "#1c1c1c", mark: "#1c1c1c", name: "نون مصر", color: "#c2410c", about: "منصة تسوق إلكتروني متاحة في مصر، تضم الإلكترونيات والموضة والمنزل والمزيد.",
    links: [{ label: "نون مصر", url: "https://www.noon.com/egypt-ar/" }] },
  "noon-ksa-uae": { accent: "#feee00", ink: "#1c1c1c", mark: "#1c1c1c", name: "نون السعودية والإمارات", color: "#c2410c", about: "نون في السعودية والإمارات. اختر الدولة الصحيحة قبل استخدام الكود.",
    links: [{ label: "نون السعودية", url: "https://www.noon.com/saudi-ar/" }, { label: "نون الإمارات", url: "https://www.noon.com/uae-ar/" }] },
  "noon-gcc":     { name: "نون الخليج", color: "#c2410c", about: "أكواد مخصصة لمتجر نون في دول الخليج.",
    links: [{ label: "نون السعودية", url: "https://www.noon.com/saudi-ar/" }, { label: "نون الإمارات", url: "https://www.noon.com/uae-ar/" }] },
  "defacto":      { name: "ديفاكتو", color: "#c2410c", about: "علامة أزياء تقدم ملابس للرجال والنساء والأطفال.",
    links: [{ label: "ديفاكتو", url: "https://www.defacto.com.eg/" }] },
  "namshi":       { name: "نمشي", color: "#c2410c", about: "متجر إلكتروني للأزياء والجمال والأحذية في المنطقة.",
    links: [{ label: "نمشي السعودية", url: "https://www.namshi.com/saudi-ar/" }, { label: "نمشي الإمارات", url: "https://www.namshi.com/uae-ar/" }] },
  "mumzworld":    { name: "ممزورلد", color: "#c2410c", about: "متجر متخصص في مستلزمات الأمهات والأطفال.",
    links: [{ label: "ممزورلد", url: "https://www.mumzworld.com/ar" }] }
};

const BASE_TITLE = document.title, BASE_H1 = document.getElementById("pageTitle").textContent; // العنوان والـH1 الثابتين من index.html
let allCodes = [], activeStore = "all", query = "";
const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fmtDate = iso => { const d = new Date(iso + "T00:00:00"); return isNaN(d) ? "—" : d.toLocaleDateString("ar-EG", { day: "numeric", month: "long", year: "numeric" }); };
 
const verLabel = c => { const d = typeof c.verified === "string" ? fmtDate(c.verified) : ""; return d ? `آخر تحقق: ${d}` : "تم التحقق"; };
const daysLeft = iso => Math.ceil((new Date(iso + "T23:59:59") - new Date()) / 86400000);
const STORE_LINKS = {
  "noon:EG": { label: "نون مصر", url: "https://www.noon.com/egypt-ar/" },
  "noon:SA": { label: "نون السعودية", url: "https://www.noon.com/saudi-ar/" },
  "noon:AE": { label: "نون الإمارات", url: "https://www.noon.com/uae-ar/" },
  "defacto:EG": { label: "ديفاكتو", url: "https://www.defacto.com.eg/" },
  "namshi:SA": { label: "نمشي السعودية", url: "https://www.namshi.com/saudi-ar/" },
  "namshi:AE": { label: "نمشي الإمارات", url: "https://www.namshi.com/uae-ar/" },
  "mumzworld:AE": { label: "ممزورلد", url: "https://www.mumzworld.com/ar" }
};
// زرار لكل سوق يعمل فيه الكود (حسب markets في codes.json)
const linksOf = c => {
  const fam = c.store.startsWith("noon") ? "noon" : c.store;
  const links = Object.keys(c.markets || {}).map(m => STORE_LINKS[fam + ":" + m]).filter(Boolean);
  return links.length ? links : (STORES[c.store]?.links || []);
};
// ZV124 يعمل في مصر أيضاً رغم أن متجره الأساسي noon-ksa-uae، فيظهر في قائمتي مصر والسعودية والإمارات، ويُحسب مرة واحدة في إجمالي الأكواد.
const codeStores = c => c.id === "noon-all-zv124" ? ["noon-ksa-uae", "noon-egypt"] : [c.store];

async function loadCodes() {
  try {
    const res = await fetch("codes.json", { cache: "no-store" });
    if (!res.ok) throw new Error(res.status);
    allCodes = (await res.json()).filter(c => !c.expiry || daysLeft(c.expiry) >= 0);
  } catch (e) {
    $("cards").innerHTML = `<p class="empty">تعذّر تحميل الأكواد. حدّث الصفحة وحاول مرة أخرى.</p>`;
    return;
  }
  $("statCodes").textContent = allCodes.length;
  $("statStores").textContent = new Set(allCodes.map(c => c.store)).size;
  const p = new URLSearchParams(location.search);
  if (p.get("q")) { query = p.get("q"); $("q").value = query; }
  if (STORES[p.get("store")]) activeStore = p.get("store");
  renderStoreGrids();
  try { renderHeroTicket(); } catch (_) {}
  setStore(activeStore, false);
  registerWebMCP();
}

function storeCard(slug) {
  const s = STORES[slug], n = allCodes.filter(c => codeStores(c).includes(slug)).length;
  const b = document.createElement("button");
  b.className = "store-card"; b.type = "button";
  b.style.setProperty("--accent", s.accent); b.style.setProperty("--accent-ink", s.ink); b.style.setProperty("--mark", s.mark);
  b.innerHTML = `${logoImg(slug)}<span><strong>${esc(s.name)}</strong><small>${n} كود</small></span>`;
  b.addEventListener("click", () => { setStore(slug); $("codes").scrollIntoView({ behavior: "smooth" }); });
  return b;
}
function renderStoreGrids() {
  $("storeGrid").replaceChildren(...Object.keys(STORES).map(storeCard));
  $("footStores").innerHTML = Object.entries(STORES).map(([k, s]) => `<li><a href="?store=${k}">${esc(s.name)}</a></li>`).join("");
}

function setStore(slug, scrollSync = true) {
  activeStore = slug;
  document.querySelectorAll(".filter").forEach(b => {
    const on = b.dataset.store === slug;
    b.classList.toggle("is-active", on); b.setAttribute("aria-pressed", on);
  });
  const s = STORES[slug];
  $("codesTitle").textContent = s ? `أكواد خصم ${s.name}` : "كل أكواد الخصم";
  document.title = s ? `أكواد خصم ${s.name} 2026 | كود تشيك` : BASE_TITLE;
  if (s) $("pageTitle").textContent = `أكواد خصم ${s.name}`; else $("pageTitle").innerHTML = BASE_H1.replace("ديسمبر 2026", "<mark>ديسمبر 2026</mark>");
  $("aboutTitle").textContent = s ? `عن ${s.name}` : "عن المتاجر";
  $("aboutText").textContent = s ? s.about : "اختر متجرًا من القائمة لعرض معلومات سريعة عنه.";
  const a = $("aboutLink");
  if (s) { a.hidden = false; a.href = s.links[0].url; a.style.setProperty("--accent", s.accent); a.style.setProperty("--accent-ink", s.ink); a.style.setProperty("--mark", s.mark); } else a.hidden = true;
  render();
}

function filtered(q = query, store = activeStore) {
  q = q.trim().toLowerCase();
  return allCodes.filter(c => {
    if (store !== "all" && !codeStores(c).includes(store)) return false;
    if (!q) return true;
    const s = STORES[c.store];
    return [c.code, c.title, c.description, s?.name, c.store].join(" ").toLowerCase().includes(q);
  });
}

function storeButtons(c) {
  const l = linksOf(c);
  return l.map(x => {
    const t = `اذهب إلى ${x.label}`;
    return `<a class="btn btn-store" href="${esc(x.url)}" target="_blank" rel="noopener noreferrer sponsored" aria-label="${esc(t)} (يفتح في نافذة جديدة)"><svg class="ic" width="20" height="20"><use href="#i-cart"/></svg>${esc(t)}</a>`;
  }).join("");
}

function rowHTML(c, s) {
  return `
    <td data-label="المتجر"><span class="store-cell">${logoImg(c.store)}<span><b>${esc(s?.name || c.store)}</b>${c.verified ? `<small class="vstamp" data-verified="${c.verified}">${verLabel(c)}</small>` : ""}</span></span></td>
    <td class="mono" data-label="الكود">${esc(c.code)}</td>
    <td data-label="الخصم"><span class="chip">${esc(c.discount || "—")}</span></td>
    <td data-label="نسخ"><button class="btn-copy" type="button" data-code="${esc(c.code)}">نسخ</button></td>
    <td data-label="الشروط"><details class="terms"><summary>الشروط</summary><p>${esc(c.terms || c.description)}</p>${storeButtons(c)}</details></td>`;
}
function wireCard(el, c) {
  const cp = el.querySelector(".btn-copy");
  cp.addEventListener("click", () => { copyCode(c.code); cp.textContent = "تم ✓"; cp.classList.add("is-copied"); setTimeout(() => { cp.textContent = "نسخ"; cp.classList.remove("is-copied"); }, 1800); });
  el.querySelectorAll(".btn-store").forEach(a => a.addEventListener("click", () => copyCode(c.code, "تم نسخ الكود وفتح المتجر: ")));
}
function renderHeroTicket() {
  const c = allCodes.find(x => x.featured) || allCodes.find(x => x.store === "noon-egypt") || allCodes[0], box = $("heroTicket");
  if (!c) { box.hidden = true; return; }
  const s = STORES[c.store];
  box.style.setProperty("--accent", s?.accent || "#feee00"); box.style.setProperty("--accent-ink", s?.ink || "#1c1c1c"); box.style.setProperty("--mark", s?.mark || "#1c1c1c");
  box.innerHTML = `<p class="t-top">${logoImg(c.store)}<span>أحدث كود ${esc(s?.name || "")}</span></p><div class="code-box"><span class="code">${esc(c.code)}</span><button class="btn-copy" type="button">نسخ</button></div>${c.verified ? `<p class="ver vstamp" data-verified="${c.verified}"><svg class="ic" width="20" height="20"><use href="#i-check"/></svg>${verLabel(c)}</p>` : ""}${storeButtons(c)}`;
  wireCard(box, c);
}
function render() {
  const list = filtered(), box = $("cards"), frag = document.createDocumentFragment();
  $("resultCount").textContent = `عدد الأكواد المعروضة: ${list.length}`;
  if (!list.length) {
    const tr = document.createElement("tr");
    tr.innerHTML = `<td colspan="5"><p class="empty">لا توجد نتائج. جرّب كلمة أخرى أو اختر «الكل».</p></td>`;
    frag.appendChild(tr);
  }
  list.forEach(c => {
    const s = STORES[c.store], el = document.createElement("tr");
    el.style.setProperty("--accent", s?.accent || "#feee00");
    el.style.setProperty("--accent-ink", s?.ink || "#1c1c1c");
    el.style.setProperty("--mark", s?.mark || "#1c1c1c");
    el.innerHTML = rowHTML(c, s);
    wireCard(el, c);
    frag.appendChild(el);
  });
  box.replaceChildren(frag);
  if (typeof stampRelative === 'function') stampRelative(document);
}

function copyCode(code, prefix = "تم نسخ الكود: ") {
  const done = () => toast(prefix + code);
  if (navigator.clipboard?.writeText) navigator.clipboard.writeText(code).then(done, () => fallbackCopy(code, done));
  else fallbackCopy(code, done);
}
function fallbackCopy(code, done) {
  const t = document.createElement("textarea");
  t.value = code; t.style.cssText = "position:fixed;opacity:0";
  document.body.appendChild(t); t.select();
  try { document.execCommand("copy"); } catch (_) {}
  t.remove(); done();
}
let tt;
function toast(m) { const t = $("toast"); t.textContent = m; t.classList.add("show"); clearTimeout(tt); tt = setTimeout(() => t.classList.remove("show"), 2400); }

/* WebMCP: أداة بحث الأكواد لوكلاء الذكاء الاصطناعي (لو المتصفح يدعمها) */
function registerWebMCP() {
  const mc = document.modelContext || navigator.modelContext;
  if (!mc?.registerTool) return;
  try {
    mc.registerTool({
      name: "search_coupon_codes",
      description: "البحث في أكواد الخصم الحالية حسب المتجر أو كلمة بحث، ويرجع الكود والمتجر ونسبة الخصم ورابط المتجر.",
      inputSchema: { type: "object", properties: {
        query: { type: "string", description: "كلمة بحث اختيارية" },
        store: { type: "string", enum: ["all", ...Object.keys(STORES)], description: "معرّف المتجر" } } },
      async execute({ query: q = "", store = "all" } = {}) {
        const out = filtered(q, store).map(c => ({ code: c.code, store: STORES[c.store]?.name, discount: c.discount, url: linksOf(c)[0]?.url }));
        return { content: [{ type: "text", text: JSON.stringify(out) }] };
      }
    });
  } catch (_) {}
}

$("q").addEventListener("input", e => { query = e.target.value; render(); });
$("clearSearch").addEventListener("click", () => { $("q").value = ""; query = ""; render(); });
document.querySelectorAll(".filter").forEach(b => b.addEventListener("click", () => setStore(b.dataset.store)));
loadCodes();

// Relative "last verified" stamps (item 20)
function relVerified(iso){
  const d = new Date(iso + "T00:00:00"), now = new Date();
  const days = Math.floor((now - d) / 86400000);
  if (days <= 0) return "اليوم";
  if (days === 1) return "أمس";
  if (days === 2) return "منذ يومين";
  if (days < 7) return "منذ " + days + " أيام";
  if (days < 14) return "منذ أسبوع";
  if (days < 30) return "منذ " + Math.floor(days/7) + " أسابيع";
  if (days < 60) return "منذ شهر";
  return "منذ " + Math.floor(days/30) + " أشهر";
}
function stampRelative(root){
  (root || document).querySelectorAll("[data-verified]").forEach(el => {
    const rel = relVerified(el.dataset.verified);
    let tn = null;
    el.childNodes.forEach(n => { if (n.nodeType === 3 && n.textContent.includes("آخر تحقق")) tn = n; });
    if (tn) tn.textContent = "آخر تحقق: " + rel;
    else el.textContent = el.textContent.includes("آخر تحقق") ? "آخر تحقق: " + rel : rel;
  });
}
document.addEventListener("DOMContentLoaded", () => stampRelative(document));
