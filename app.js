/* Legal Grammar & Syntactic Corpus Explorer */
const CATEGORIES = ["Civil", "Criminal", "Family", "Peshawar High Court judgments"];
const CAT_COLORS = {
  "Civil": "#2b5c8f",
  "Criminal": "#d95f02",
  "Family": "#7570b3",
  "Peshawar High Court judgments": "#1b9e77",
};
const MASTER_FIGURES = [
  ["01_word_and_sentence_totals.png", "Figure 1. Overall Word Count & Sentences"],
  ["02_sentence_length.png", "Figure 2. Average Words per Sentence & Boxplot"],
  ["03_pos_distribution.png", "Figure 3. Parts of Speech (% of Words)"],
  ["04_passive_voice.png", "Figure 4. Passive Voice Density & Agency"],
  ["05_nominalization.png", "Figure 5. Nominalization Suffixes per 1,000 Words"],
  ["06_clauses.png", "Figure 6. Clauses per Sentence & Subordinate/Embedded Rates"],
  ["07_embedded_clauses.png", "Figure 7. Embedded Clauses by Type"],
  ["08_lexical_richness.png", "Figure 8. Vocabulary Size & Root TTR"],
  ["09_top_words_by_category.png", "Figure 9. Top 10 Content Words by Category"],
  ["10_judgment_length.png", "Figure 10. Judgment Length (Words per File)"],
  ["11_style_profile_radar.png", "Figure 11. Multidimensional Style Profile Radar"],
];

const state = {
  summary: null,
  articles: [],
  clauses: [],
  passives: [],
  textsCache: {},
  selectedFolder: null,
  selectedArticle: null,
  explorerMode: "clauses",
  explorerFiltered: [],
  explorerPage: 1,
  pageSize: 50,
  modalTarget: null,
};

const fmtInt = (n) => Number(n || 0).toLocaleString("en-US");
const fmtDec = (n, d = 2) => Number(n || 0).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
const esc = (s) => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

function catSafe(c) { return c.replace(/ /g, "_"); }

function clauseTagClass(t) {
  if (t.includes("Subordinate")) return "tag-sub";
  if (t.includes("relative")) return "tag-rel";
  if (t.includes("complement")) return "tag-comp";
  return "tag-nonf";
}

function highlightSpan(sentence, span) {
  const safeSent = esc(sentence);
  if (!span) return safeSent;
  const idx = sentence.toLowerCase().indexOf(span.toLowerCase());
  if (idx === -1) return safeSent;
  return (
    esc(sentence.slice(0, idx)) +
    `<span class="hl-span">${esc(sentence.slice(idx, idx + span.length))}</span>` +
    esc(sentence.slice(idx + span.length))
  );
}

async function init() {
  setupNavigation();
  try {
    const [sumRes, artRes, clRes, pasRes] = await Promise.all([
      fetch("web_data/summary.json").then((r) => r.json()),
      fetch("web_data/articles.json").then((r) => r.json()),
      fetch("web_data/clauses.json").then((r) => r.json()),
      fetch("web_data/passives.json").then((r) => r.json()),
    ]);
    state.summary = sumRes;
    state.articles = artRes;
    state.clauses = clRes;
    state.passives = pasRes;

    document.getElementById("loadingBanner").style.display = "none";
    renderOverview();
    renderFolders();
    setupExplorer();
    renderDownloads();
  } catch (err) {
    document.getElementById("loadingBanner").textContent = "Error loading corpus JSON files: " + err.message;
  }
}

function setupNavigation() {
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });
  document.getElementById("modalCloseBtn").addEventListener("click", () => {
    document.getElementById("provenanceModal").style.display = "none";
  });
  document.querySelector("#provenanceModal .modal-backdrop").addEventListener("click", () => {
    document.getElementById("provenanceModal").style.display = "none";
  });
  document.getElementById("imgModalCloseBtn").addEventListener("click", () => {
    document.getElementById("imageModal").style.display = "none";
  });
  document.querySelector("#imageModal .modal-backdrop").addEventListener("click", () => {
    document.getElementById("imageModal").style.display = "none";
  });
  document.getElementById("modalOpenArticleBtn").addEventListener("click", () => {
    if (!state.modalTarget) return;
    const { Category, File_Name, Sentence_Number } = state.modalTarget;
    document.getElementById("provenanceModal").style.display = "none";
    switchTab("folders");
    selectFolder(Category, false);
    openArticle(Category, File_Name, Sentence_Number);
  });
}

function switchTab(tabId) {
  document.querySelectorAll(".tab-btn").forEach((b) => b.classList.toggle("active", b.dataset.tab === tabId));
  document.querySelectorAll(".tab-panel").forEach((p) => p.classList.toggle("active", p.id === `tab-${tabId}`));
}

/* ---------------- OVERVIEW ---------------- */
function renderOverview() {
  const cats = state.summary.categories.filter((c) => c.Category !== "All 200 judgments");
  const all = state.summary.categories.find((c) => c.Category === "All 200 judgments");

  const kpis = [
    ["Total Judgments", fmtInt(all.files), "50 from each of 4 folders"],
    ["Overall Word Count", fmtInt(all.words), `${fmtInt(all.sentences)} sentences`],
    ["Avg Words / Sentence", fmtDec(all.avg_wps), `Median ${fmtDec(all.median_wps, 1)} · Max ${fmtInt(all.max_wps)}`],
    ["Passive Voice", fmtInt(all.passives), `${fmtDec(all.passive_rate)} per 1,000 words`],
    ["Nominalizations", fmtInt(all.nom_total), `${fmtDec(all.nom_rate)} per 1,000 words`],
    ["Subordinate & Embedded", fmtInt(all.subordinate + all.embedded), `${fmtInt(all.subordinate)} sub · ${fmtInt(all.embedded)} emb`],
  ];
  document.getElementById("kpiGrid").innerHTML = kpis
    .map(([l, v, s]) => `<div class="kpi-card"><div class="kpi-label">${l}</div><div class="kpi-value">${v}</div><div class="kpi-sub">${s}</div></div>`)
    .join("");

  const metrics = [
    ["Judgments", "files", 0], ["Word Count", "words", 0], ["Sentences", "sentences", 0],
    ["Avg Words / Sentence", "avg_wps", 2], ["Passive Voice (Total)", "passives", 0],
    ["Passives / 1,000 Words", "passive_rate", 2], ["Nominalizations (Total)", "nom_total", 0],
    ["Nominalizations / 1,000 Words", "nom_rate", 2], ["Independent Clauses", "independent", 0],
    ["Subordinate Clauses", "subordinate", 0], ["Embedded Clauses (Total)", "embedded", 0],
    ["Embedded Relative", "relative", 0], ["Embedded Complement", "complement", 0],
    ["Embedded Non-Finite", "nonfinite", 0], ["Clauses / Sentence", "clause_density", 2],
    ["Unique Vocabulary", "vocab", 0], ["Root TTR", "rttr", 2],
  ];
  const cols = [...cats, all];
  let tbl = `<thead><tr><th>Measure</th>${cols.map((c) => `<th>${esc(c.Category)}</th>`).join("")}</tr></thead><tbody>`;
  for (const [label, key, d] of metrics) {
    tbl += `<tr><td><strong>${label}</strong></td>${cols.map((c) => `<td>${d ? fmtDec(c[key], d) : fmtInt(c[key])}</td>`).join("")}</tr>`;
  }
  tbl += "</tbody>";
  document.getElementById("summaryTable").innerHTML = tbl;

  renderOverviewCharts(cats);

  document.getElementById("masterFiguresGrid").innerHTML = MASTER_FIGURES.map(
    ([fn, cap]) => `
      <div class="figure-card" onclick="openImageModal('Grammar_Analysis_50_Cases/Compiled_Corpus_Report/graphs/${fn}', '${esc(cap)}')">
        <img src="Grammar_Analysis_50_Cases/Compiled_Corpus_Report/graphs/${fn}" alt="${esc(cap)}" loading="lazy" />
        <div class="fig-cap">${esc(cap)}</div>
      </div>`
  ).join("");
}

function renderOverviewCharts(cats) {
  const labels = ["Civil", "Criminal", "Family", "High Court"];
  const colors = cats.map((c) => CAT_COLORS[c.Category]);

  new Chart(document.getElementById("chartWordsSents"), {
    type: "bar",
    data: {
      labels,
      datasets: [
        { label: "Total Words", data: cats.map((c) => c.words), backgroundColor: colors },
        { label: "Sentences (x10)", data: cats.map((c) => c.sentences * 10), backgroundColor: "rgba(15,23,42,0.22)" },
      ],
    },
    options: { responsive: true, maintainAspectRatio: false },
  });

  new Chart(document.getElementById("chartRates"), {
    type: "bar",
    data: {
      labels,
      datasets: [
        { label: "Passives / 1k", data: cats.map((c) => c.passive_rate), backgroundColor: "#2563eb" },
        { label: "Nominalizations / 1k", data: cats.map((c) => c.nom_rate), backgroundColor: "#16a34a" },
        { label: "Embedded Clauses / 1k", data: cats.map((c) => c.embedded_rate), backgroundColor: "#dc2626" },
      ],
    },
    options: { responsive: true, maintainAspectRatio: false },
  });

  new Chart(document.getElementById("chartEmbedded"), {
    type: "bar",
    data: {
      labels,
      datasets: [
        { label: "Relative", data: cats.map((c) => c.relative), backgroundColor: "#386cb0" },
        { label: "Complement", data: cats.map((c) => c.complement), backgroundColor: "#e15759" },
        { label: "Non-finite", data: cats.map((c) => c.nonfinite), backgroundColor: "#f28e2b" },
      ],
    },
    options: { responsive: true, maintainAspectRatio: false, scales: { x: { stacked: true }, y: { stacked: true } } },
  });

  const posKeys = ["POS_NOUN_pct", "POS_VERB_pct", "POS_PREP_pct", "POS_DET_pct", "POS_ADJ_pct", "POS_ADV_pct", "POS_MODAL_pct"];
  const posNames = ["Nouns", "Verbs", "Prepositions", "Determiners", "Adjectives", "Adverbs", "Modals"];
  new Chart(document.getElementById("chartPOS"), {
    type: "bar",
    data: {
      labels: posNames,
      datasets: cats.map((c, i) => ({
        label: labels[i],
        data: posKeys.map((k) => c[k]),
        backgroundColor: CAT_COLORS[c.Category],
      })),
    },
    options: { responsive: true, maintainAspectRatio: false },
  });
}

/* ---------------- 4 FOLDERS & CASES ---------------- */
function renderFolders() {
  const cats = state.summary.categories.filter((c) => c.Category !== "All 200 judgments");
  document.getElementById("folderCards").innerHTML = cats
    .map(
      (c) => `
      <div class="folder-card" data-cat="${esc(c.Category)}" style="border-top: 4px solid ${CAT_COLORS[c.Category]};">
        <div class="folder-top">
          <span class="folder-name">${esc(c.Category)}</span>
          <span class="badge">${c.files} Cases</span>
        </div>
        <div class="folder-stats">
          <span>Words: <strong>${fmtInt(c.words)}</strong></span>
          <span>Sentences: <strong>${fmtInt(c.sentences)}</strong></span>
          <span>Avg W/S: <strong>${fmtDec(c.avg_wps)}</strong></span>
          <span>Passives: <strong>${fmtInt(c.passives)}</strong></span>
          <span>Subordinate: <strong>${fmtInt(c.subordinate)}</strong></span>
          <span>Embedded: <strong>${fmtInt(c.embedded)}</strong></span>
        </div>
      </div>`
    )
    .join("");

  document.querySelectorAll(".folder-card").forEach((card) => {
    card.addEventListener("click", () => selectFolder(card.dataset.cat, true));
  });

  document.getElementById("caseSearchInput").addEventListener("input", renderCasesTable);
  document.getElementById("caseSortSelect").addEventListener("change", renderCasesTable);
  document.getElementById("closeInspectorBtn").addEventListener("click", () => {
    document.getElementById("articleInspector").style.display = "none";
    document.getElementById("folderCasesSection").style.display = "block";
  });

  // default select first folder
  selectFolder("Civil", false);
}

function selectFolder(cat, hideInspector = true) {
  state.selectedFolder = cat;
  document.querySelectorAll(".folder-card").forEach((c) => c.classList.toggle("active", c.dataset.cat === cat));
  if (hideInspector) document.getElementById("articleInspector").style.display = "none";
  document.getElementById("folderCasesSection").style.display = "block";
  const csum = state.summary.categories.find((c) => c.Category === cat);
  document.getElementById("selectedFolderTitle").textContent = `${cat} — 50 Sampled Cases`;
  document.getElementById("selectedFolderSubtitle").textContent =
    `${fmtInt(csum.words)} words · ${fmtInt(csum.sentences)} sentences · ${fmtInt(csum.subordinate)} subordinate clauses · ${fmtInt(csum.embedded)} embedded clauses. Click any case to inspect every sentence and clause.`;
  renderCasesTable();
}

function renderCasesTable() {
  const q = document.getElementById("caseSearchInput").value.trim().toLowerCase();
  const sortKey = document.getElementById("caseSortSelect").value;
  let list = state.articles.filter((a) => a.Category === state.selectedFolder);
  if (q) list = list.filter((a) => a.File_Name.toLowerCase().includes(q));
  list.sort((a, b) => (sortKey === "Sample_No" ? a.Sample_No - b.Sample_No : b[sortKey] - a[sortKey]));

  let html = `<thead><tr>
    <th>#</th><th>Case / Article File</th><th>Words</th><th>Sentences</th><th>Avg W/S</th>
    <th>Passives</th><th>Nominalizations</th><th>Subordinate</th><th>Embedded</th>
  </tr></thead><tbody>`;
  for (const a of list) {
    html += `<tr data-file="${esc(a.File_Name)}">
      <td>${a.Sample_No}</td>
      <td><strong>${esc(a.File_Name)}</strong></td>
      <td>${fmtInt(a.Word_Count)}</td>
      <td>${fmtInt(a.Sentence_Count)}</td>
      <td>${fmtDec(a.Avg_Words_Per_Sentence)}</td>
      <td>${fmtInt(a.Passive_Total)}</td>
      <td>${fmtInt(a.Nominalizations_Total)}</td>
      <td><span class="tag tag-sub">${fmtInt(a.Subordinate_Clauses)}</span></td>
      <td><span class="tag tag-rel">${fmtInt(a.Embedded_Clauses_Total)}</span></td>
    </tr>`;
  }
  html += "</tbody>";
  const tbl = document.getElementById("casesTable");
  tbl.innerHTML = html;
  tbl.querySelectorAll("tbody tr").forEach((tr) => {
    tr.addEventListener("click", () => openArticle(state.selectedFolder, tr.dataset.file));
  });
}

async function getCategoryTexts(cat) {
  if (state.textsCache[cat]) return state.textsCache[cat];
  const res = await fetch(`web_data/texts/${catSafe(cat)}.json`);
  const data = await res.json();
  state.textsCache[cat] = data;
  return data;
}

async function openArticle(cat, fileName, targetSentence = null) {
  const art = state.articles.find((a) => a.Category === cat && a.File_Name === fileName);
  if (!art) return;
  state.selectedArticle = art;

  document.getElementById("folderCasesSection").style.display = "none";
  const insp = document.getElementById("articleInspector");
  insp.style.display = "block";
  document.getElementById("inspectorBreadcrumb").textContent = `${cat} Folder  >  Sample #${art.Sample_No}`;
  document.getElementById("inspectorTitle").textContent = fileName;
  document.getElementById("inspectorDownloadTxt").href = `corpus_texts/${catSafe(cat)}/${encodeURIComponent(fileName)}`;

  const kpis = [
    ["Word Count", fmtInt(art.Word_Count)],
    ["Sentences", fmtInt(art.Sentence_Count)],
    ["Avg Words / Sent", fmtDec(art.Avg_Words_Per_Sentence)],
    ["Passives", fmtInt(art.Passive_Total)],
    ["Nominalizations", fmtInt(art.Nominalizations_Total)],
    ["Subordinate Clauses", fmtInt(art.Subordinate_Clauses)],
    ["Embedded Clauses", fmtInt(art.Embedded_Clauses_Total)],
    ["Total Clauses", fmtInt(art.Total_Clauses)],
  ];
  document.getElementById("inspectorKpis").innerHTML = kpis
    .map(([l, v]) => `<div class="kpi-card"><div class="kpi-label">${l}</div><div class="kpi-value">${v}</div></div>`)
    .join("");

  // setup subtabs
  document.querySelectorAll(".subtab-btn").forEach((b) => {
    b.onclick = () => {
      document.querySelectorAll(".subtab-btn").forEach((x) => x.classList.toggle("active", x === b));
      document.querySelectorAll(".subtab-panel").forEach((p) => p.classList.toggle("active", p.id === `subtab-${b.dataset.subtab}`));
    };
  });
  // reset to reader subtab
  document.querySelector('.subtab-btn[data-subtab="reader"]').click();

  const artClauses = state.clauses.filter((c) => c.Category === cat && c.File_Name === fileName);
  const artPassives = state.passives.filter((p) => p.Category === cat && p.File_Name === fileName);
  const textsMap = await getCategoryTexts(cat);
  const sentences = textsMap[fileName] || [];

  renderArticleReader(sentences, artClauses, artPassives, targetSentence);
  renderArticleClausesTable(artClauses);
  renderArticlePassivesTable(artPassives);
  renderArticlePosProfile(art);

  if (targetSentence) {
    setTimeout(() => {
      const el = document.getElementById(`sent-row-${targetSentence}`);
      if (el) el.scrollIntoView({ behavior: "smooth", block: "center" });
    }, 100);
  }
}

function renderArticleReader(sentences, artClauses, artPassives, targetSentence) {
  const clBySent = {};
  for (const c of artClauses) (clBySent[c.Sentence_Number] ||= []).push(c);
  const paBySent = {};
  for (const p of artPassives) (paBySent[p.Sentence_Number] ||= []).push(p);

  let activeFilter = "all";
  const draw = () => {
    const q = document.getElementById("sentenceSearchInput").value.trim().toLowerCase();
    const items = [];
    sentences.forEach((sent, idx) => {
      const sNum = idx + 1;
      const cls = clBySent[sNum] || [];
      const pas = paBySent[sNum] || [];
      if (activeFilter === "subordinate" && !cls.some((c) => c.Clause_Type.includes("Subordinate"))) return;
      if (activeFilter === "embedded" && !cls.some((c) => c.Clause_Type.includes("Embedded"))) return;
      if (activeFilter === "passive" && !pas.length) return;
      if (q && !sent.toLowerCase().includes(q)) return;

      const tags = cls
        .map((c) => `<span class="tag ${clauseTagClass(c.Clause_Type)}">${esc(c.Clause_Type)}: ${esc(c.Clausal_Marker)}</span>`)
        .concat(pas.map((p) => `<span class="tag tag-pass">${esc(p.Passive_Type)}: ${esc(p.Passive_Phrase)}</span>`))
        .join("");

      let renderedText = esc(sent);
      if (cls.length && cls[0].Extracted_Clause_Span) {
        renderedText = highlightSpan(sent, cls[0].Extracted_Clause_Span);
      }
      const ann = cls.length
        ? `<div class="sent-annotations">${cls
            .map((c) => `<div><strong>${esc(c.Clause_Type)}</strong> (${esc(c.Governing_or_Modified_Word)}): <em>"${esc(c.Extracted_Clause_Span)}"</em></div>`)
            .join("")}</div>`
        : "";

      items.push(`<div class="sent-item ${targetSentence === sNum ? "highlighted-sent" : ""}" id="sent-row-${sNum}">
        <div class="sent-meta"><span class="sent-num">Sentence ${sNum} of ${sentences.length}</span>${tags}</div>
        <div class="sent-text">${renderedText}</div>${ann}
      </div>`);
    });
    document.getElementById("sentenceList").innerHTML = items.length ? items.join("") : "<p class='muted'>No sentences match this filter.</p>";
  };

  document.querySelectorAll("#sentenceFilterPills .pill").forEach((p) => {
    p.classList.toggle("active", p.dataset.sfilter === "all");
    p.onclick = () => {
      activeFilter = p.dataset.sfilter;
      document.querySelectorAll("#sentenceFilterPills .pill").forEach((x) => x.classList.toggle("active", x === p));
      draw();
    };
  });
  document.getElementById("sentenceSearchInput").value = "";
  document.getElementById("sentenceSearchInput").oninput = draw;
  draw();
}

function renderArticleClausesTable(artClauses) {
  let html = `<thead><tr><th>Sentence #</th><th>Clause Type</th><th>Marker</th><th>Governing / Modified Word</th><th>Extracted Clause Span</th></tr></thead><tbody>`;
  for (const c of artClauses) {
    html += `<tr data-cid="${c.Clause_ID}">
      <td><strong>Sentence ${c.Sentence_Number}</strong></td>
      <td><span class="tag ${clauseTagClass(c.Clause_Type)}">${esc(c.Clause_Type)}</span></td>
      <td><code>${esc(c.Clausal_Marker)}</code></td>
      <td>${esc(c.Governing_or_Modified_Word)}</td>
      <td>${esc(c.Extracted_Clause_Span)}</td>
    </tr>`;
  }
  html += "</tbody>";
  const tbl = document.getElementById("articleClausesTable");
  tbl.innerHTML = html;
  tbl.querySelectorAll("tbody tr").forEach((tr) => {
    tr.addEventListener("click", () => {
      const rec = state.clauses.find((x) => x.Clause_ID == tr.dataset.cid);
      if (rec) openProvenanceModal(rec, "clause");
    });
  });
}

function renderArticlePassivesTable(artPassives) {
  let html = `<thead><tr><th>Sentence #</th><th>Passive Type</th><th>Passive Phrase</th><th>Full Sentence</th></tr></thead><tbody>`;
  for (const p of artPassives) {
    html += `<tr data-pid="${p.Passive_ID}">
      <td><strong>Sentence ${p.Sentence_Number}</strong></td>
      <td><span class="tag tag-pass">${esc(p.Passive_Type)}</span></td>
      <td><code>${esc(p.Passive_Phrase)}</code></td>
      <td>${esc(p.Sentence_Text)}</td>
    </tr>`;
  }
  html += "</tbody>";
  const tbl = document.getElementById("articlePassivesTable");
  tbl.innerHTML = html;
  tbl.querySelectorAll("tbody tr").forEach((tr) => {
    tr.addEventListener("click", () => {
      const rec = state.passives.find((x) => x.Passive_ID == tr.dataset.pid);
      if (rec) openProvenanceModal(rec, "passive");
    });
  });
}

function renderArticlePosProfile(art) {
  const posKeys = [
    ["Nouns", "POS_NOUN"], ["Verbs", "POS_VERB"], ["Prepositions", "POS_PREP"], ["Determiners", "POS_DET"],
    ["Adjectives", "POS_ADJ"], ["Adverbs", "POS_ADV"], ["Pronouns", "POS_PRON"], ["Conjunctions", "POS_CONJ"],
    ["Numbers", "POS_NUM"], ["Modals", "POS_MODAL"], ["Particles", "POS_PARTICLE"],
  ];
  const nomKeys = [
    "-tion/-sion", "-ment", "-ance/-ence", "-ity", "-ness", "-al", "-ure/-age", "-ing (nominal)"
  ];
  document.getElementById("articlePosDetails").innerHTML = `
    <div>
      <h4>Parts of Speech Breakdown</h4>
      <table class="data-table"><thead><tr><th>Class</th><th>Count</th><th>% of Words</th></tr></thead><tbody>
        ${posKeys.map(([l, k]) => `<tr><td>${l}</td><td>${fmtInt(art[k])}</td><td>${fmtDec((art[k] / art.Word_Count) * 100)}%</td></tr>`).join("")}
      </tbody></table>
    </div>
    <div>
      <h4>Nominalizations &amp; Clause Totals</h4>
      <table class="data-table"><thead><tr><th>Suffix / Feature</th><th>Count</th></tr></thead><tbody>
        ${nomKeys.map((s) => `<tr><td><code>${s}</code></td><td>${fmtInt(art["Nom_" + s])}</td></tr>`).join("")}
        <tr><td><strong>Independent Clauses</strong></td><td><strong>${fmtInt(art.Independent_Clauses)}</strong></td></tr>
        <tr><td><strong>Subordinate Clauses</strong></td><td><strong>${fmtInt(art.Subordinate_Clauses)}</strong></td></tr>
        <tr><td><strong>Embedded Relative / Complement / Non-Finite</strong></td><td><strong>${art.Embedded_Relative} / ${art.Embedded_Complement} / ${art.Embedded_NonFinite}</strong></td></tr>
      </tbody></table>
    </div>`;
}

/* ---------------- GLOBAL CLAUSE & PASSIVE EXPLORER ---------------- */
function setupExplorer() {
  const modeClauses = document.getElementById("modeClausesBtn");
  const modePassives = document.getElementById("modePassivesBtn");
  const setMode = (m) => {
    state.explorerMode = m;
    modeClauses.className = m === "clauses" ? "btn btn-primary" : "btn btn-outline";
    modePassives.className = m === "passives" ? "btn btn-primary" : "btn btn-outline";
    populateExplorerTypeFilter();
    state.explorerPage = 1;
    filterExplorer();
  };
  modeClauses.onclick = () => setMode("clauses");
  modePassives.onclick = () => setMode("passives");

  ["explorerSearch", "explorerMarkerFilter"].forEach((id) =>
    document.getElementById(id).addEventListener("input", () => { state.explorerPage = 1; filterExplorer(); })
  );
  ["explorerCatFilter", "explorerTypeFilter"].forEach((id) =>
    document.getElementById(id).addEventListener("change", () => { state.explorerPage = 1; filterExplorer(); })
  );
  document.getElementById("prevPageBtn").onclick = () => {
    if (state.explorerPage > 1) { state.explorerPage--; renderExplorerTable(); }
  };
  document.getElementById("nextPageBtn").onclick = () => {
    const maxP = Math.ceil(state.explorerFiltered.length / state.pageSize) || 1;
    if (state.explorerPage < maxP) { state.explorerPage++; renderExplorerTable(); }
  };
  setMode("clauses");
}

function populateExplorerTypeFilter() {
  const sel = document.getElementById("explorerTypeFilter");
  const opts = state.explorerMode === "clauses"
    ? ["Subordinate clause (adverbial)", "Embedded relative clause", "Embedded complement clause", "Embedded non-finite clause"]
    : ["Agentless passive", "Agentive passive", "Reduced passive"];
  sel.innerHTML = `<option value="">All Types</option>` + opts.map((o) => `<option value="${esc(o)}">${esc(o)}</option>`).join("");
}

function filterExplorer() {
  const q = document.getElementById("explorerSearch").value.trim().toLowerCase();
  const cat = document.getElementById("explorerCatFilter").value;
  const typ = document.getElementById("explorerTypeFilter").value;
  const mrk = document.getElementById("explorerMarkerFilter").value.trim().toLowerCase();

  const src = state.explorerMode === "clauses" ? state.clauses : state.passives;
  state.explorerFiltered = src.filter((r) => {
    if (cat && r.Category !== cat) return false;
    if (typ && (state.explorerMode === "clauses" ? r.Clause_Type : r.Passive_Type) !== typ) return false;
    if (mrk) {
      const mfield = state.explorerMode === "clauses" ? r.Clausal_Marker : r.Passive_Phrase;
      if (!mfield.toLowerCase().includes(mrk)) return false;
    }
    if (q) {
      const hay = state.explorerMode === "clauses"
        ? `${r.File_Name} ${r.Clausal_Marker} ${r.Extracted_Clause_Span} ${r.Sentence_Text}`
        : `${r.File_Name} ${r.Passive_Phrase} ${r.Sentence_Text}`;
      if (!hay.toLowerCase().includes(q)) return false;
    }
    return true;
  });
  renderExplorerTable();
}

function renderExplorerTable() {
  const total = state.explorerFiltered.length;
  const maxP = Math.ceil(total / state.pageSize) || 1;
  const start = (state.explorerPage - 1) * state.pageSize;
  const pageRows = state.explorerFiltered.slice(start, start + state.pageSize);

  document.getElementById("explorerCountLabel").textContent =
    `Showing ${fmtInt(total ? start + 1 : 0)}–${fmtInt(start + pageRows.length)} of ${fmtInt(total)} records`;
  document.getElementById("pageInfoLabel").textContent = `Page ${state.explorerPage} of ${maxP}`;

  const tbl = document.getElementById("explorerTable");
  if (state.explorerMode === "clauses") {
    let html = `<thead><tr><th>Folder</th><th>Article / File</th><th>Sent #</th><th>Clause Type</th><th>Marker</th><th>Extracted Clause</th></tr></thead><tbody>`;
    for (const r of pageRows) {
      html += `<tr data-id="${r.Clause_ID}">
        <td>${esc(r.Category)}</td>
        <td><strong>${esc(r.File_Name)}</strong></td>
        <td>#${r.Sentence_Number}</td>
        <td><span class="tag ${clauseTagClass(r.Clause_Type)}">${esc(r.Clause_Type)}</span></td>
        <td><code>${esc(r.Clausal_Marker)}</code></td>
        <td>${esc(r.Extracted_Clause_Span.slice(0, 140))}${r.Extracted_Clause_Span.length > 140 ? "..." : ""}</td>
      </tr>`;
    }
    tbl.innerHTML = html + "</tbody>";
    tbl.querySelectorAll("tbody tr").forEach((tr) => {
      tr.onclick = () => {
        const rec = state.clauses.find((x) => x.Clause_ID == tr.dataset.id);
        if (rec) openProvenanceModal(rec, "clause");
      };
    });
  } else {
    let html = `<thead><tr><th>Folder</th><th>Article / File</th><th>Sent #</th><th>Passive Type</th><th>Passive Phrase</th><th>Sentence Preview</th></tr></thead><tbody>`;
    for (const r of pageRows) {
      html += `<tr data-id="${r.Passive_ID}">
        <td>${esc(r.Category)}</td>
        <td><strong>${esc(r.File_Name)}</strong></td>
        <td>#${r.Sentence_Number}</td>
        <td><span class="tag tag-pass">${esc(r.Passive_Type)}</span></td>
        <td><code>${esc(r.Passive_Phrase)}</code></td>
        <td>${esc(r.Sentence_Text.slice(0, 140))}${r.Sentence_Text.length > 140 ? "..." : ""}</td>
      </tr>`;
    }
    tbl.innerHTML = html + "</tbody>";
    tbl.querySelectorAll("tbody tr").forEach((tr) => {
      tr.onclick = () => {
        const rec = state.passives.find((x) => x.Passive_ID == tr.dataset.id);
        if (rec) openProvenanceModal(rec, "passive");
      };
    });
  }
}

async function openProvenanceModal(rec, kind) {
  state.modalTarget = rec;
  const modal = document.getElementById("provenanceModal");
  modal.style.display = "grid";

  const isClause = kind === "clause";
  document.getElementById("modalTypeBadge").textContent = isClause ? rec.Clause_Type : rec.Passive_Type;
  document.getElementById("modalTitle").textContent = `${rec.Category}  >  ${rec.File_Name}  (Sentence #${rec.Sentence_Number})`;

  const texts = await getCategoryTexts(rec.Category);
  const sents = texts[rec.File_Name] || [];
  const idx = rec.Sentence_Number - 1;
  const prevS = idx > 0 ? sents[idx - 1] : null;
  const nextS = idx + 1 < sents.length ? sents[idx + 1] : null;
  const span = isClause ? rec.Extracted_Clause_Span : rec.Passive_Phrase;

  document.getElementById("modalBody").innerHTML = `
    <table class="data-table">
      <tbody>
        <tr><th style="width:210px;">Source Folder</th><td><strong>${esc(rec.Category)}</strong></td></tr>
        <tr><th>Judgment / Article</th><td><strong>${esc(rec.File_Name)}</strong></td></tr>
        <tr><th>Sentence Location</th><td>Sentence <strong>#${rec.Sentence_Number}</strong> of ${sents.length || "?"}</td></tr>
        <tr><th>${isClause ? "Clausal Marker" : "Passive Phrase"}</th><td><code>${esc(isClause ? rec.Clausal_Marker : rec.Passive_Phrase)}</code></td></tr>
        ${isClause ? `<tr><th>Governing / Modified Word</th><td>${esc(rec.Governing_or_Modified_Word)}</td></tr>` : ""}
        ${isClause ? `<tr><th>Extracted Clause Span</th><td><em>"${esc(rec.Extracted_Clause_Span)}"</em></td></tr>` : ""}
      </tbody>
    </table>
    <div class="ctx-box">
      <div class="kpi-label" style="margin-bottom:8px;">Sentence Context in Judgment</div>
      ${prevS ? `<div class="ctx-sent"><span class="muted">Sentence #${rec.Sentence_Number - 1}:</span> ${esc(prevS)}</div>` : ""}
      <div class="ctx-sent target"><span class="sent-num">Sentence #${rec.Sentence_Number}:</span> ${highlightSpan(rec.Sentence_Text, span)}</div>
      ${nextS ? `<div class="ctx-sent"><span class="muted">Sentence #${rec.Sentence_Number + 1}:</span> ${esc(nextS)}</div>` : ""}
    </div>`;
}

/* ---------------- DOWNLOADS ---------------- */
function renderDownloads() {
  document.getElementById("categoryDownloadsGrid").innerHTML = CATEGORIES.map((cat) => {
    const safe = catSafe(cat);
    const base = `Grammar_Analysis_50_Cases/${safe}_Report`;
    return `<div class="cat-dl-box">
      <h4>${esc(cat)}</h4>
      <ul>
        <li><a href="${base}/${safe}_Report.docx" download>Category Report (.DOCX)</a> &middot; <a href="${base}/${safe}_Report.html" target="_blank">HTML</a></li>
        <li><a href="${base}/${safe}_Extracted_Clauses_Detail.xlsx" download>Extracted Clauses (.XLSX)</a> &middot; <a href="${base}/${safe}_Extracted_Clauses_Detail.csv" download>CSV</a></li>
        <li><a href="${base}/${safe}_Passive_Voice_Detail.xlsx" download>Passive Voice Detail (.XLSX)</a> &middot; <a href="${base}/${safe}_Passive_Voice_Detail.csv" download>CSV</a></li>
        <li><a href="${base}/${safe}_Per_File_Stats.xlsx" download>Per-File Grammar Stats (.XLSX)</a></li>
        <li><a href="${base}/${safe}_Word_Frequency_All_Words.csv" download>Word Frequency List (.CSV)</a></li>
        <li><a href="${base}/${safe}_Top_Nominalizations.csv" download>Top Nominalizations (.CSV)</a></li>
      </ul>
    </div>`;
  }).join("");
}

window.openImageModal = function (src, title) {
  document.getElementById("imgModalSrc").src = src;
  document.getElementById("imgModalTitle").textContent = title;
  document.getElementById("imageModal").style.display = "grid";
};

init();
