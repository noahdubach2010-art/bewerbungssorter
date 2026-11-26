const PIPELINE_STAGES = [
  "KI-Vorschlag",
  "Vorauswahl",
  "Interview",
  "Angebot",
  "Eingestellt",
  "Warteliste",
  "Abgelehnt",
];

const SCORECARD_DIMENSIONS = [
  { key: "fachlich", label: "Fachkompetenz" },
  { key: "praxis", label: "Praxiserfahrung" },
  { key: "kommunikation", label: "Kommunikation" },
  { key: "kultur_fit", label: "Team- & Kultur-Fit" },
];

const state = {
  view: "applications",
  explorerMode: "list",
  analyticsExpanded: false,
  filtersExpanded: false,
  category: "all",
  humanStatus: "all",
  minScore: "",
  minExperience: "",
  sort: "score",
  search: "",
  onlyStarred: false,
  onlyUnreviewed: false,
  onlyMustMet: false,
  onlyInjection: false,
  blindMode: false,
  uploadMode: "auto",
  pendingIds: new Map(),
  pollTimer: null,
  progressTickTimer: null,
  pendingDeleteAction: null,
  candidates: [],
  candidateCache: new Map(),
  compareIds: new Set(),
  currentCandidate: null,
  currentModalTab: "overview",
  currentModalHrRating: 0,
  currentModalScorecard: {},
  currentPdfKey: null,
  pdfBlindRevealed: false,
  fetchSeq: 0,
  searchDebounceTimer: null,
  lastRaiAnswerRaw: "",
  lastPoolAnswerRaw: "",
  savedProfile: {
    job_title: "",
    custom_description: "",
    bias_free_mode: true,
    criteria: [],
  },
  profile: {
    job_title: "",
    custom_description: "",
    bias_free_mode: true,
    criteria: [],
  },
};

const dropzone = document.getElementById("dropzone");
const fileInput = document.getElementById("file-input");
const uploadQueue = document.getElementById("upload-queue");
const candidatesContainer = document.getElementById("candidates-container");
const kanbanContainer = document.getElementById("kanban-container");
const kanbanBoard = document.getElementById("kanban-board");
const viewModeListBtn = document.getElementById("view-mode-list");
const viewModeKanbanBtn = document.getElementById("view-mode-kanban");
const searchInput = document.getElementById("search-input");
const statusFilter = document.getElementById("status-filter");
const minScoreFilter = document.getElementById("min-score-filter");
const minExpFilter = document.getElementById("min-exp-filter");
const sortSelect = document.getElementById("sort-select");
const blindModeBtn = document.getElementById("blind-mode-btn");
const exportCsvBtn = document.getElementById("export-csv-btn");
const folderTabs = document.getElementById("folder-tabs");
const detailModal = document.getElementById("detail-modal");
const modalClose = document.getElementById("modal-close");

const toggleFiltersBtn = document.getElementById("toggle-filters-btn");
const activeFiltersBadge = document.getElementById("active-filters-badge");
const filterDrawer = document.getElementById("filter-drawer");
const filterChipStarred = document.getElementById("filter-chip-starred");
const filterChipUnreviewed = document.getElementById("filter-chip-unreviewed");
const filterChipMust = document.getElementById("filter-chip-must");
const filterChipInjection = document.getElementById("filter-chip-injection");
const resetFiltersBtn = document.getElementById("reset-filters-btn");
const selectAllVisible = document.getElementById("select-all-visible");
const visibleCountLabel = document.getElementById("visible-count-label");

const analyticsPanel = document.getElementById("analytics-panel");
const toggleAnalyticsBtn = document.getElementById("toggle-analytics-btn");

const viewApplications = document.getElementById("view-applications");
const viewProfile = document.getElementById("view-profile");
const viewRai = document.getElementById("view-rai");
const navApplications = document.getElementById("nav-applications");
const navProfile = document.getElementById("nav-profile");
const navRai = document.getElementById("nav-rai");
const sidebarActiveProfileBtn = document.getElementById("sidebar-active-profile-btn");
const sidebarBiasDot = document.getElementById("sidebar-bias-dot");
const modeAutoBtn = document.getElementById("mode-auto");
const modeBundleBtn = document.getElementById("mode-bundle");
const modeBatchBtn = document.getElementById("mode-batch");
const uploadModeHint = document.getElementById("upload-mode-hint");

const headerActiveRole = document.getElementById("header-active-role");
const jobTitleInput = document.getElementById("job-title-input");
const jobDescriptionInput = document.getElementById("job-description-input");
const biasFreeCheckbox = document.getElementById("bias-free-checkbox");
const criterionType = document.getElementById("criterion-type");
const criterionLabel = document.getElementById("criterion-label");
const criterionPriority = document.getElementById("criterion-priority");
const addCriterionBtn = document.getElementById("add-criterion-btn");
const criteriaList = document.getElementById("criteria-list");
const criteriaCount = document.getElementById("criteria-count");
const saveProfileBtn = document.getElementById("save-profile-btn");
const resetProfileBtn = document.getElementById("reset-profile-btn");
const profileSaveFeedback = document.getElementById("profile-save-feedback");

const raiProfilePrompt = document.getElementById("rai-profile-prompt");
const raiGenerateProfileBtn = document.getElementById("rai-generate-profile-btn");
const raiJobAdBox = document.getElementById("rai-job-ad-box");
const raiJobAdText = document.getElementById("rai-job-ad-text");
const copyJobAdBtn = document.getElementById("copy-job-ad-btn");
const closeJobAdBtn = document.getElementById("close-job-ad-btn");

const raiPoolContextRole = document.getElementById("rai-pool-context-role");
const raiPoolContextCount = document.getElementById("rai-pool-context-count");
const raiPoolCategory = document.getElementById("rai-pool-category");
const raiPoolAnonymize = document.getElementById("rai-pool-anonymize");
const raiPoolQuestion = document.getElementById("rai-pool-question");
const raiPoolSendBtn = document.getElementById("rai-pool-send-btn");
const raiPoolOutput = document.getElementById("rai-pool-output");
const raiPoolAnswer = document.getElementById("rai-pool-answer");
const raiPoolMeta = document.getElementById("rai-pool-meta");
const raiPoolCopy = document.getElementById("rai-pool-copy");

const compareBar = document.getElementById("compare-bar");
const compareCountLabel = document.getElementById("compare-count-label");
const bulkStatusSelect = document.getElementById("bulk-status-select");
const bulkStatusApplyBtn = document.getElementById("bulk-status-apply-btn");
const bulkCategorySelect = document.getElementById("bulk-category-select");
const bulkCategoryApplyBtn = document.getElementById("bulk-category-apply-btn");
const bulkStarBtn = document.getElementById("bulk-star-btn");
const bulkDeleteBtn = document.getElementById("bulk-delete-btn");
const kpiUnreviewedCard = document.getElementById("kpi-unreviewed-card");
const openCompareBtn = document.getElementById("open-compare-btn");
const clearCompareBtn = document.getElementById("clear-compare-btn");
const compareModal = document.getElementById("compare-modal");
const compareModalClose = document.getElementById("compare-modal-close");
const compareModalBody = document.getElementById("compare-modal-body");
const modalAddDocsDropzone = document.getElementById("modal-add-docs-dropzone");
const modalAddDocsInput = document.getElementById("modal-add-docs-input");
const deleteCandidateBtn = document.getElementById("delete-candidate-btn");
const confirmDeleteModal = document.getElementById("confirm-delete-modal");
const confirmDeleteTitle = document.getElementById("confirm-delete-title");
const confirmDeleteText = document.getElementById("confirm-delete-text");
const confirmDeleteCancel = document.getElementById("confirm-delete-cancel");
const confirmDeleteSubmit = document.getElementById("confirm-delete-submit");

const toastContainer = document.getElementById("toast-container");

function escapeHtml(value) {
  const div = document.createElement("div");
  div.textContent = value ?? "";
  return div.innerHTML;
}

function cleanPlainTextClient(rawText) {
  return String(rawText ?? "")
    .replace(/\r\n?/g, "\n")
    .split("\n")
    .filter((line) => !/^\s*[-*_]{3,}\s*$/.test(line))
    .map((line) =>
      line
        .replace(/^\s*#{1,6}\s*/, "")
        .replace(/\*\*(.+?)\*\*/g, "$1")
        .replace(/__(.+?)__/g, "$1")
        .replace(/`([^`]+)`/g, "$1")
        .replace(/(?<![A-Za-zÀ-ÖØ-öø-ÿ0-9_])#[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ0-9_-]*/g, "")
        .replace(/^\s*[-*•]\s+/, "• ")
        .replace(/[ \t]{2,}/g, " ")
        .trim()
    )
    .join("\n")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}

function formatSafeMarkdown(rawText) {
  const cleaned = String(rawText ?? "")
    .replace(/\r\n?/g, "\n")
    .split("\n")
    .filter((line) => !/^\s*[-*_]{3,}\s*$/.test(line))
    .map((line) =>
      line.replace(/(?<![A-Za-zÀ-ÖØ-öø-ÿ0-9_])#[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ0-9_-]*/g, "")
    )
    .join("\n");
  const escaped = escapeHtml(cleaned);
  const lines = escaped.split("\n");
  const formatted = lines.map((line) => {
    let out = line
      .replace(/\*\*(.+?)\*\*/g, '<strong class="font-semibold text-slate-900">$1</strong>')
      .replace(/__(.+?)__/g, '<strong class="font-semibold text-slate-900">$1</strong>')
      .replace(/`([^`]+)`/g, '<span class="px-1 py-0.5 rounded bg-indigo-50 text-indigo-800 text-xs font-medium">$1</span>');
    if (/^\s*#{1,6}\s+/.test(out)) {
      return `<div class="font-bold text-slate-900 pt-1.5">${out.replace(/^\s*#{1,6}\s+/, "")}</div>`;
    }
    if (/^\s*[-*•]\s+/.test(out)) {
      return `<div class="pl-3 flex gap-1.5"><span class="text-indigo-500 font-bold">•</span><span>${out.replace(/^\s*[-*•]\s+/, "")}</span></div>`;
    }
    return out;
  });
  return formatted.join("<br />").replace(/(<\/div>)<br \/>/g, "$1");
}

async function copyTextSafe(text) {
  const value = String(text ?? "");
  if (navigator.clipboard && window.isSecureContext) {
    await navigator.clipboard.writeText(value);
    return;
  }
  const ta = document.createElement("textarea");
  ta.value = value;
  ta.setAttribute("readonly", "");
  ta.style.position = "fixed";
  ta.style.left = "-9999px";
  document.body.appendChild(ta);
  ta.select();
  const ok = document.execCommand("copy");
  document.body.removeChild(ta);
  if (!ok) {
    throw new Error("Kopieren fehlgeschlagen");
  }
}

function showToast(message, tone = "info") {
  if (!toastContainer) return;
  const tones = {
    success: "bg-emerald-600 text-white border-emerald-500 shadow-emerald-500/25",
    info: "bg-indigo-600 text-white border-indigo-500 shadow-indigo-500/25",
    warning: "bg-amber-500 text-white border-amber-400 shadow-amber-500/25",
    error: "bg-rose-600 text-white border-rose-500 shadow-rose-500/25",
  };
  const toast = document.createElement("div");
  toast.className = `pointer-events-auto px-4 py-2.5 rounded-xl border text-xs font-semibold shadow-lg animate-fade-up flex items-center gap-2 ${tones[tone] || tones.info}`;
  toast.textContent = message;
  toastContainer.appendChild(toast);
  setTimeout(() => {
    toast.classList.add("opacity-0", "transition-opacity", "duration-300");
    setTimeout(() => toast.remove(), 300);
  }, 2600);
}

function scoreBadgeClass(score, status) {
  if (status === "ERROR") {
    return "bg-rose-50 text-rose-700 border border-rose-200";
  }
  if (status === "ANALYZING") {
    return "bg-sky-50 text-sky-700 border border-sky-200";
  }
  if (score >= 80) {
    return "bg-emerald-50 text-emerald-700 border border-emerald-200";
  }
  if (score >= 50) {
    return "bg-amber-50 text-amber-700 border border-amber-200";
  }
  return "bg-rose-50 text-rose-700 border border-rose-200";
}

function scoreColorHex(score, status) {
  if (status === "ERROR") return "#ef4444";
  if (score >= 80) return "#10b981";
  if (score >= 50) return "#f59e0b";
  return "#f43f5e";
}

function scoreBarGradientClass(score) {
  if (score >= 80) return "bg-emerald-500";
  if (score >= 50) return "bg-amber-400";
  return "bg-rose-500";
}

function cardAccentBorderClass(item) {
  if (item.status === "ERROR") return "border-l-2 border-l-red-500";
  const score = Number(item.score) || 0;
  if (score >= 80) return "border-l-2 border-l-emerald-500";
  if (score >= 50) return "border-l-2 border-l-amber-400";
  return "border-l-2 border-l-rose-400";
}

function categoryBadgeClass(category) {
  switch (category) {
    case "top-kandidaten":
      return "bg-emerald-50 text-emerald-700 border border-emerald-200";
    case "nachpruefung":
      return "bg-amber-50 text-amber-700 border border-amber-200";
    case "absage":
      return "bg-rose-50 text-rose-700 border border-rose-200";
    case "fehler":
      return "bg-red-50 text-red-700 border border-red-200";
    default:
      return "bg-slate-100 text-slate-700 border border-slate-200";
  }
}

function humanStatusBadgeClass(status) {
  switch (status) {
    case "Vorauswahl":
      return "bg-sky-100 text-sky-800 border border-sky-200";
    case "Interview":
      return "bg-violet-100 text-violet-800 border border-violet-200";
    case "Angebot":
      return "bg-teal-100 text-teal-800 border border-teal-200";
    case "Eingestellt":
      return "bg-emerald-600 text-white border border-emerald-700";
    case "Warteliste":
      return "bg-amber-100 text-amber-800 border border-amber-200";
    case "Abgelehnt":
      return "bg-rose-100 text-rose-800 border border-rose-200";
    default:
      return "bg-indigo-50 text-indigo-700 border border-indigo-200";
  }
}

function stageHeaderStyle(stage) {
  switch (stage) {
    case "KI-Vorschlag":
      return { bg: "bg-indigo-50/90 border-indigo-200", dot: "bg-indigo-500", text: "text-indigo-800" };
    case "Vorauswahl":
      return { bg: "bg-sky-50/90 border-sky-200", dot: "bg-sky-500", text: "text-sky-800" };
    case "Interview":
      return { bg: "bg-violet-50/90 border-violet-200", dot: "bg-violet-500", text: "text-violet-800" };
    case "Angebot":
      return { bg: "bg-teal-50/90 border-teal-200", dot: "bg-teal-500", text: "text-teal-800" };
    case "Eingestellt":
      return { bg: "bg-emerald-50/90 border-emerald-200", dot: "bg-emerald-500", text: "text-emerald-800" };
    case "Warteliste":
      return { bg: "bg-amber-50/90 border-amber-200", dot: "bg-amber-500", text: "text-amber-800" };
    case "Abgelehnt":
      return { bg: "bg-rose-50/90 border-rose-200", dot: "bg-rose-500", text: "text-rose-800" };
    default:
      return { bg: "bg-slate-50 border-slate-200", dot: "bg-slate-400", text: "text-slate-700" };
  }
}

function criterionTypeBadgeClass(type) {
  switch (type) {
    case "Skill":
      return "bg-indigo-50 text-indigo-700 border-indigo-200";
    case "Zertifikat":
      return "bg-violet-50 text-violet-700 border-violet-200";
    case "Sprache":
      return "bg-sky-50 text-sky-700 border-sky-200";
    case "Erfahrung":
      return "bg-teal-50 text-teal-700 border-teal-200";
    default:
      return "bg-amber-50 text-amber-700 border-amber-200";
  }
}

function criterionPriorityBadgeClass(priority) {
  switch (priority) {
    case "Muss":
      return "bg-rose-50 text-rose-700 border-rose-200";
    case "Bonus":
      return "bg-emerald-50 text-emerald-700 border-emerald-200";
    default:
      return "bg-indigo-50 text-indigo-700 border-indigo-200";
  }
}

function categoryLabel(category) {
  switch (category) {
    case "top-kandidaten":
      return "Top-Kandidaten";
    case "nachpruefung":
      return "Nachprüfung";
    case "absage":
      return "Absage";
    case "fehler":
      return "Fehler";
    default:
      return category || "Unbekannt";
  }
}

function candidateDisplayName(item, index = null) {
  if (state.blindMode) {
    if (index !== null) return `Kandidat #${index + 1}`;
    const shortId = String(item.candidate_id || "XXXX").slice(0, 6).toUpperCase();
    return `Profil ${shortId}`;
  }
  return item.name || item.original_filename || "Unbekannt";
}

function candidateDisplayMeta(item) {
  if (state.blindMode) {
    return `[Anonymisiert] · ${item.experience_years ?? 0} Jahre Erfahrung`;
  }
  return `${item.email || "–"} · ${item.location || "–"} · ${item.experience_years ?? 0} Jahre Erfahrung`;
}

function escapeRegExp(str) {
  return String(str).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function redactBlindText(text, item) {
  const raw = String(text ?? "");
  if (!state.blindMode || !raw || !item) return raw;

  const tokens = [];
  const name = String(item.name || "").trim();
  if (name && !["unbekannt", "nicht angegeben"].includes(name.toLowerCase())) {
    tokens.push(name);
    for (const part of name.split(/[\s,]+/)) {
      const cleaned = part.trim();
      if (cleaned.length >= 3) tokens.push(cleaned);
    }
  }
  for (const field of ["email", "phone"]) {
    const val = String(item[field] || "").trim();
    if (val && !["nicht angegeben", "unbekannt"].includes(val.toLowerCase())) {
      tokens.push(val);
    }
  }
  const rawLoc = String(item.location || "").trim();
  if (rawLoc && !["nicht angegeben", "unbekannt"].includes(rawLoc.toLowerCase())) {
    tokens.push(rawLoc);
    for (const part of rawLoc.split(/[,/;\s]+/)) {
      const cleaned = part.trim();
      if (cleaned.length >= 3 && !["nicht", "angegeben", "unbekannt"].includes(cleaned.toLowerCase())) {
        tokens.push(cleaned);
      }
    }
  }
  if (Array.isArray(item.work_history)) {
    for (const w of item.work_history) {
      const comp = String(w?.company || "").trim();
      if (comp.length >= 4 && !["nicht angegeben", "unbekannt"].includes(comp.toLowerCase())) {
        tokens.push(comp);
        const withoutParens = comp.replace(/\s*\([^)]*\)/g, "").trim();
        if (withoutParens.length >= 4) tokens.push(withoutParens);
        const coreComp = withoutParens
          .replace(/\b(?:AG|GmbH|SA|Sàrl|SARL|Inc\.?|Ltd\.?|LLC|SE|KG|UG|Co\.?)\b/gi, "")
          .trim();
        if (coreComp.length >= 4) tokens.push(coreComp);
        for (const m of comp.matchAll(/\(([^)]+)\)/g)) {
          for (const part of m[1].split(/[,/;\s]+/)) {
            const cleaned = part.trim();
            if (cleaned.length >= 3) tokens.push(cleaned);
          }
        }
      }
    }
  }

  const unique = [...new Set(tokens)].sort((a, b) => b.length - a.length);
  let out = raw;
  for (const tok of unique) {
    const escaped = escapeRegExp(tok);
    const isWordLike = /^[A-Za-zÀ-ÖØ-öø-ÿ0-9_-]+$/.test(tok);
    const re = isWordLike
      ? new RegExp(`(?<![A-Za-zÀ-ÖØ-öø-ÿ0-9_])${escaped}(?![A-Za-zÀ-ÖØ-öø-ÿ0-9_])`, "gi")
      : new RegExp(escaped, "gi");
    out = out.replace(re, "[Anonymisiert]");
  }
  return out;
}

function getMustCriteriaSummary(item) {
  const matches = Array.isArray(item.criteria_matches) ? item.criteria_matches : [];
  const mustItems = matches.filter((m) => String(m.priority || "").toLowerCase() === "muss");
  if (!mustItems.length) return null;
  const fulfilled = mustItems.filter((m) => String(m.status || "").toLowerCase() === "erfüllt").length;
  return { fulfilled, total: mustItems.length };
}

function switchView(viewName) {
  state.view = viewName;
  viewApplications.classList.toggle("hidden", viewName !== "applications");
  viewProfile.classList.toggle("hidden", viewName !== "profile");
  viewRai.classList.toggle("hidden", viewName !== "rai");

  const titles = {
    applications: "Bewerbungen",
    profile: "Stellenprofil",
    rai: "KI-Assistent Rai",
  };
  const titleEl = document.getElementById("workspace-title");
  if (titleEl) {
    titleEl.textContent = titles[viewName] || "Bewerbungen";
  }

  const mapping = [
    [navApplications, "applications"],
    [navProfile, "profile"],
    [navRai, "rai"],
  ];
  for (const [btn, key] of mapping) {
    const active = viewName === key;
    btn.dataset.active = active ? "true" : "false";
    btn.className = active
      ? "nav-btn lg:w-full px-2.5 flex items-center gap-2 lg:gap-2.5 bg-indigo-50/90 text-indigo-700 border border-indigo-200/80 font-semibold transition-all"
      : "nav-btn lg:w-full px-2.5 flex items-center gap-2 lg:gap-2.5 text-slate-600 hover:bg-slate-50 hover:text-slate-900 border border-transparent transition-all";
  }

  updateCompareBar();
}

function setExplorerMode(mode) {
  state.explorerMode = mode;
  const isList = mode === "list";
  viewModeListBtn.className = isList
    ? "h-7 px-3 rounded-full text-xs font-semibold bg-white text-slate-900 shadow-sm transition-all inline-flex items-center gap-1.5 whitespace-nowrap"
    : "h-7 px-3 rounded-full text-xs font-medium text-slate-600 hover:text-slate-900 transition-all inline-flex items-center gap-1.5 whitespace-nowrap";
  viewModeKanbanBtn.className = !isList
    ? "h-7 px-3 rounded-full text-xs font-semibold bg-white text-slate-900 shadow-sm transition-all inline-flex items-center gap-1.5 whitespace-nowrap"
    : "h-7 px-3 rounded-full text-xs font-medium text-slate-600 hover:text-slate-900 transition-all inline-flex items-center gap-1.5 whitespace-nowrap";

  candidatesContainer.classList.toggle("hidden", !isList);
  kanbanContainer.classList.toggle("hidden", isList);
  renderCurrentView();
}

function setUploadMode(mode) {
  const normalized = ["auto", "bundle", "single"].includes(mode) ? mode : "auto";
  state.uploadMode = normalized;
  const activeClass = "upload-mode-btn h-7 px-3 rounded-full text-xs font-semibold bg-slate-900 text-white transition-all";
  const idleClass = "upload-mode-btn h-7 px-3 rounded-full text-xs font-medium text-slate-600 hover:text-slate-900 transition-all";
  if (modeAutoBtn) modeAutoBtn.className = normalized === "auto" ? activeClass : idleClass;
  modeBundleBtn.className = normalized === "bundle" ? activeClass : idleClass;
  modeBatchBtn.className = normalized === "single" ? activeClass : idleClass;

  const maxMb = uploadModeHint.dataset.maxMb || "15";
  const hintMap = {
    auto: `Auto (erkennt Personen) · Max. ${maxMb} MB`,
    bundle: `1 Profil · Max. ${maxMb} MB`,
    single: `Einzel-PDFs · Max. ${maxMb} MB`,
  };
  uploadModeHint.textContent = hintMap[normalized];
}

function toggleBlindMode() {
  state.blindMode = !state.blindMode;
  state.pdfBlindRevealed = false;
  blindModeBtn.textContent = state.blindMode
    ? "Blind-Screening: An"
    : "Blind-Screening: Aus";
  blindModeBtn.className = state.blindMode
    ? "h-8 px-3 rounded-full bg-indigo-600 text-white border border-indigo-600 text-xs font-semibold transition-all inline-flex items-center gap-1.5 whitespace-nowrap"
    : "h-8 px-3 rounded-full bg-white hover:bg-slate-50 border border-[#e6e8ec] text-xs font-medium text-slate-700 transition-all inline-flex items-center gap-1.5 whitespace-nowrap";
  renderCurrentView();
  if (typeof compareModal !== "undefined" && !compareModal.classList.contains("hidden")) {
    renderCompareModal();
  }
  if (state.currentCandidate && !detailModal.classList.contains("hidden")) {
    populateCandidateModal(state.currentCandidate, { preservePdfState: true });
    if (state.currentModalTab === "pdf") {
      switchModalTab("pdf");
    }
  }
  showToast(
    state.blindMode ? "Anonymisiertes Screening aktiviert" : "Anonymisiertes Screening deaktiviert",
    "info"
  );
}

function updateCompareBar() {
  const count = state.compareIds.size;
  const showBar = count >= 1 && state.view === "applications";
  compareBar.classList.toggle("hidden", !showBar);
  if (count >= 1) {
    compareCountLabel.textContent = `${count} ausgewählt`;
    const canCompare = count >= 2 && count <= 3;
    openCompareBtn.disabled = !canCompare;
    openCompareBtn.classList.toggle("opacity-50", !canCompare);
    openCompareBtn.title = canCompare ? "Kandidaten vergleichen" : "Für Vergleich 2–3 Kandidaten wählen";
    if (bulkStarBtn) {
      const selected = Array.from(state.compareIds)
        .map((id) => state.candidateCache.get(id))
        .filter(Boolean);
      const allStarred = selected.length > 0 && selected.every((c) => Boolean(c.starred));
      bulkStarBtn.textContent = allStarred ? "☆ Favorit entfernen" : "★ Als Favorit";
      bulkStarBtn.dataset.targetStarred = allStarred ? "false" : "true";
    }
    if (exportCsvBtn) {
      exportCsvBtn.title = `Ausgewählte ${count} Kandidaten als CSV exportieren`;
    }
  } else {
    if (exportCsvBtn) {
      exportCsvBtn.title = "Aktuelle Ansicht als CSV exportieren";
    }
  }
  if (selectAllVisible) {
    selectAllVisible.checked =
      state.candidates.length > 0 &&
      state.candidates.every((c) => state.compareIds.has(c.candidate_id));
  }
}

function updateQuickFilterChipsUI() {
  const configs = [
    [filterChipStarred, state.onlyStarred, "bg-amber-500 text-white border-amber-500"],
    [filterChipUnreviewed, state.onlyUnreviewed, "bg-indigo-600 text-white border-indigo-600"],
    [filterChipMust, state.onlyMustMet, "bg-emerald-600 text-white border-emerald-600"],
    [filterChipInjection, state.onlyInjection, "bg-rose-600 text-white border-rose-600"],
  ];
  for (const [el, active, activeCls] of configs) {
    el.className = active
      ? `quick-chip h-8 px-3 rounded-full text-xs font-semibold border transition whitespace-nowrap inline-flex items-center gap-1.5 ${activeCls}`
      : "quick-chip h-8 px-3 rounded-full text-xs font-medium bg-white text-slate-600 border border-[#e6e8ec] hover:bg-slate-50 hover:text-slate-900 transition whitespace-nowrap inline-flex items-center gap-1.5";
  }

  const secondaryCount = [
    state.humanStatus !== "all",
    Boolean(state.minScore),
    Boolean(state.minExperience),
    state.onlyStarred,
    state.onlyUnreviewed,
    state.onlyMustMet,
    state.onlyInjection,
  ].filter(Boolean).length;

  if (activeFiltersBadge) {
    activeFiltersBadge.textContent = String(secondaryCount);
    activeFiltersBadge.classList.toggle("hidden", secondaryCount === 0);
  }
  if (toggleFiltersBtn) {
    const highlighted = state.filtersExpanded || secondaryCount > 0;
    toggleFiltersBtn.className = highlighted
      ? "h-8 px-3 rounded-full bg-indigo-50 text-indigo-700 border border-indigo-200 text-xs font-semibold transition-all inline-flex items-center gap-1.5 whitespace-nowrap"
      : "h-8 px-3 rounded-full bg-white hover:bg-slate-50 border border-[#e6e8ec] text-xs font-medium text-slate-700 transition-all inline-flex items-center gap-1.5 whitespace-nowrap";
  }

  const hasAnyFilter =
    state.category !== "all" ||
    Boolean(state.search) ||
    secondaryCount > 0;
  resetFiltersBtn.classList.toggle("hidden", !hasAnyFilter);
}

function updateFolderTabsUI() {
  for (const b of folderTabs.querySelectorAll(".tab-btn")) {
    const cat = b.dataset.category;
    const isActive = state.category === cat;
    const countSpan = b.querySelector(".tab-count");
    const countText = countSpan ? countSpan.outerHTML : "";

    const activeCls =
      "tab-btn h-8 px-3 rounded-full text-xs font-medium bg-slate-900 text-white border border-slate-900 inline-flex items-center gap-1.5 whitespace-nowrap transition-all";
    const inactiveCls =
      "tab-btn h-8 px-3 rounded-full text-xs font-medium bg-white text-slate-600 border border-[#e6e8ec] hover:bg-slate-50 hover:text-slate-900 inline-flex items-center gap-1.5 whitespace-nowrap transition-all";

    b.className = isActive ? activeCls : inactiveCls;

    const dot = b.querySelector(".tab-dot");
    if (dot) {
      const dotColors = {
        "top-kandidaten": isActive ? "bg-emerald-400" : "bg-emerald-500",
        nachpruefung: isActive ? "bg-amber-400" : "bg-amber-500",
        absage: isActive ? "bg-rose-400" : "bg-rose-500",
        fehler: isActive ? "bg-red-400" : "bg-red-500",
      };
      dot.className = `tab-dot w-1.5 h-1.5 rounded-full shrink-0 ${dotColors[cat] || (isActive ? "bg-red-400" : "bg-red-500")}`;
    }

    if (!countSpan && countText) b.innerHTML += countText;
  }
}

function buildFilterQueryParams() {
  const params = new URLSearchParams({
    category: state.category,
    search: state.search,
    human_status: state.humanStatus,
    sort: state.sort,
  });
  if (state.minScore) params.set("min_score", state.minScore);
  if (state.minExperience) params.set("min_experience", state.minExperience);
  if (state.onlyStarred) params.set("only_starred", "true");
  if (state.onlyUnreviewed) params.set("only_unreviewed", "true");
  if (state.onlyMustMet) params.set("must_criteria_met", "true");
  if (state.onlyInjection) params.set("only_injection_warnings", "true");
  return params;
}

function renderAnalytics(data) {
  const counts = data.counts || {};
  const total = counts.total || 0;
  const reviewed = data.human_reviewed_count ?? 0;
  const reviewPct = total > 0 ? Math.round((reviewed / total) * 100) : 0;

  document.getElementById("analytics-review-badge").textContent = `${reviewPct}% gesichtet (${reviewed}/${total})`;
  document.getElementById("analytics-starred-badge").textContent = `★ ${data.starred_count ?? 0}`;

  // Update tab count pills
  for (const el of folderTabs.querySelectorAll(".tab-count")) {
    const key = el.dataset.countFor;
    const val = key === "all" ? (counts.all ?? total) : (counts[key] ?? 0);
    el.textContent = String(val);
  }

  // Segmented pipeline stage pills (details.so style)
  const stageCounts = data.status_counts || {};
  const pipeEl = document.getElementById("analytics-pipeline-bars");
  pipeEl.innerHTML = PIPELINE_STAGES.map((stage) => {
    const count = stageCounts[stage] ?? 0;
    const style = stageHeaderStyle(stage);
    const active = state.humanStatus === stage;
    const pillCls = active
      ? "bg-slate-900 text-white border-slate-900"
      : "bg-white text-slate-700 border-[#e6e8ec] hover:bg-slate-50";
    return `
      <button type="button" data-stage-filter="${escapeHtml(stage)}"
        class="h-8 px-3 rounded-full text-xs font-medium border inline-flex items-center gap-1.5 transition-all ${pillCls}">
        <span class="w-1.5 h-1.5 rounded-full ${style.dot} shrink-0"></span>
        <span>${escapeHtml(stage)}</span>
        <span class="tnum font-semibold opacity-75">${count}</span>
      </button>`;
  }).join("");

  // Score distribution bar
  const dist = data.score_distribution || {};
  const topN = dist.top || 0;
  const revN = dist.review || 0;
  const rejN = dist.reject || 0;
  const errN = dist.error || 0;
  const sumDist = topN + revN + rejN + errN;
  const barEl = document.getElementById("analytics-score-bar");
  const legEl = document.getElementById("analytics-score-legend");

  if (sumDist > 0) {
    barEl.innerHTML = `
      ${topN ? `<div style="width:${(topN / sumDist) * 100}%" class="bg-emerald-500 transition-all duration-500" title="Top: ${topN}"></div>` : ""}
      ${revN ? `<div style="width:${(revN / sumDist) * 100}%" class="bg-amber-400 transition-all duration-500" title="Nachprüfung: ${revN}"></div>` : ""}
      ${rejN ? `<div style="width:${(rejN / sumDist) * 100}%" class="bg-rose-500 transition-all duration-500" title="Absage: ${rejN}"></div>` : ""}
      ${errN ? `<div style="width:${(errN / sumDist) * 100}%" class="bg-red-700" title="Fehler: ${errN}"></div>` : ""}
    `;
    legEl.innerHTML = `
      <span class="inline-flex items-center gap-1"><span class="w-1.5 h-1.5 rounded-full bg-emerald-500"></span>${topN}</span>
      <span class="inline-flex items-center gap-1"><span class="w-1.5 h-1.5 rounded-full bg-amber-400"></span>${revN}</span>
      <span class="inline-flex items-center gap-1"><span class="w-1.5 h-1.5 rounded-full bg-rose-500"></span>${rejN}</span>
      ${errN ? `<span class="inline-flex items-center gap-1"><span class="w-1.5 h-1.5 rounded-full bg-red-700"></span>${errN}</span>` : ""}
    `;
  } else {
    barEl.innerHTML = `<div class="w-full bg-slate-200"></div>`;
    legEl.innerHTML = `<span class="text-slate-400">–</span>`;
  }

  // Top skills chips
  const topSkillsEl = document.getElementById("analytics-top-skills");
  const skills = data.top_skills || [];
  if (skills.length) {
    topSkillsEl.innerHTML = skills
      .slice(0, 8)
      .map((s) => {
        const active = state.search.trim().toLowerCase() === String(s.skill).toLowerCase();
        const cls = active
          ? "bg-indigo-600 text-white border-indigo-600"
          : "bg-white text-slate-700 border-[#e6e8ec] hover:bg-slate-50";
        return `
          <button type="button" data-skill-filter="${escapeHtml(s.skill)}"
            class="h-7 px-2.5 rounded-full text-[11px] font-medium border transition inline-flex items-center gap-1 ${cls}" title="${escapeHtml(s.skill)}">
            <span class="max-w-[160px] truncate">${escapeHtml(s.skill)}</span>
            <span class="opacity-65 tnum shrink-0">${s.count}</span>
          </button>`;
      })
      .join("");
  } else {
    topSkillsEl.innerHTML = ``;
  }
}

async function fetchStats() {
  const res = await fetch("/api/stats");
  if (!res.ok) return;
  const data = await res.json();
  document.getElementById("stat-total").textContent = data.counts.total ?? 0;
  document.getElementById("stat-top").textContent = data.counts["top-kandidaten"] ?? 0;
  document.getElementById("stat-review").textContent = data.counts.nachpruefung ?? 0;
  document.getElementById("stat-reject").textContent = data.counts.absage ?? 0;
  const eingangEl = document.getElementById("stat-eingang");
  if (eingangEl) {
    eingangEl.textContent = data.counts.eingang ?? 0;
  }
  document.getElementById("stat-avg").textContent = data.average_score ?? 0;
  document.getElementById("stat-avg-exp").textContent = data.average_experience ?? 0;

  const warnings = data.counts.injection_warnings ?? 0;
  const reviewed = data.human_reviewed_count ?? 0;
  const unreviewed = Math.max(0, (data.counts.total ?? 0) - reviewed);
  const unreviewedEl = document.getElementById("stat-unreviewed");
  if (unreviewedEl) {
    unreviewedEl.textContent = unreviewed;
  }

  const secEl = document.getElementById("stat-security-note");
  if (secEl) {
    if (warnings > 0) {
      secEl.innerHTML = `<span class="font-semibold text-rose-700">${warnings} Warnung</span> · <span id="stat-reviewed-note">${reviewed} gesichtet</span>`;
    } else {
      secEl.innerHTML = `<span id="stat-reviewed-note">${reviewed} gesichtet</span>`;
    }
  }

  if (raiPoolContextCount) {
    const total = data.counts.total ?? 0;
    raiPoolContextCount.textContent = `${total} ${total === 1 ? "Bewerbung" : "Bewerbungen"}`;
  }

  renderAnalytics(data);
}

function updateKPIHighlight() {
  for (const card of document.querySelectorAll(".kpi-card[data-kpi-filter]")) {
    const active = state.category === card.dataset.kpiFilter && !state.onlyUnreviewed;
    card.classList.toggle("ring-1", active);
    card.classList.toggle("ring-indigo-500/30", active);
    card.classList.toggle("border-indigo-400", active);
  }
  if (kpiUnreviewedCard) {
    const active = Boolean(state.onlyUnreviewed);
    kpiUnreviewedCard.classList.toggle("ring-1", active);
    kpiUnreviewedCard.classList.toggle("ring-indigo-500/30", active);
    kpiUnreviewedCard.classList.toggle("border-indigo-400", active);
  }
}

async function fetchCandidates() {
  const seq = ++state.fetchSeq;
  const params = buildFilterQueryParams();
  const res = await fetch(`/api/candidates?${params.toString()}`);
  if (seq !== state.fetchSeq) return;
  if (!res.ok) {
    candidatesContainer.innerHTML = `<p class="text-sm text-rose-600 py-8 text-center font-medium">Fehler beim Laden der Kandidaten.</p>`;
    return;
  }
  const data = await res.json();
  if (seq !== state.fetchSeq) return;
  state.candidates = data.candidates || [];
  for (const cand of state.candidates) {
    if (cand && cand.candidate_id) {
      state.candidateCache.set(cand.candidate_id, cand);
    }
  }
  visibleCountLabel.textContent = `${state.candidates.length} Treffer`;
  updateQuickFilterChipsUI();
  updateFolderTabsUI();
  updateKPIHighlight();
  renderCurrentView();
  updateCompareBar();
}

function renderCurrentView() {
  if (state.explorerMode === "kanban") {
    renderKanbanBoard(state.candidates);
  } else {
    renderCandidates(state.candidates);
  }
}

function renderStarsInline(rating) {
  const r = Number(rating) || 0;
  if (!r) return "";
  return `<span class="inline-flex items-center gap-0.5 px-1.5 py-0.5 leading-none rounded-full bg-amber-50 border border-amber-200 text-[10px] font-bold text-amber-600 whitespace-nowrap shrink-0" title="HR-Bewertung ${r}/5">★ ${r}/5</span>`;
}

function renderCandidates(candidates) {
  if (!candidates.length) {
    candidatesContainer.innerHTML = `
      <div class="rounded-xl border border-dashed border-[#e6e8ec] bg-slate-50/50 py-12 px-4 text-center">
        <p class="text-[13px] font-medium text-slate-600">Keine Bewerbungen gefunden</p>
      </div>`;
    return;
  }

  const rowsHtml = candidates
    .map((item, idx) => {
      const matchedSet = new Set((item.matched_skills || []).map((s) => String(s).toLowerCase()));
      const skillsList = item.skills || [];
      const visibleSkills = skillsList.slice(0, 2);
      const extraSkillsCount = Math.max(0, skillsList.length - visibleSkills.length);
      const skillsHtml = visibleSkills
        .map((s) => {
          const isMatch = matchedSet.has(String(s).toLowerCase());
          const cls = isMatch
            ? "px-1.5 py-0.5 rounded-md bg-indigo-50 text-indigo-700 border border-indigo-200/80 text-[11px] font-medium max-w-[92px] truncate"
            : "px-1.5 py-0.5 rounded-md bg-slate-100 text-slate-600 border border-slate-200/80 text-[11px] max-w-[92px] truncate";
          return `<span class="${cls}" title="${escapeHtml(s)}">${escapeHtml(s)}</span>`;
        })
        .join("")
        + (extraSkillsCount > 0
          ? `<span class="px-1.5 py-0.5 rounded-md bg-slate-50 text-slate-500 border border-slate-200/80 text-[11px] tnum">+${extraSkillsCount}</span>`
          : "");

      const humanStatus = item.human_status || "KI-Vorschlag";
      const statusOptions = PIPELINE_STAGES.map(
        (st) => `<option value="${escapeHtml(st)}" ${st === humanStatus ? "selected" : ""}>${escapeHtml(st)}</option>`
      ).join("");

      const quickStatusControl =
        item.status === "ERROR"
          ? ""
          : `<select data-quick-status="${escapeHtml(item.candidate_id)}" title="Status"
              class="h-7 pl-2 pr-1 rounded-full text-[11px] font-semibold cursor-pointer shrink-0 focus:outline-none focus:ring-2 focus:ring-indigo-400/30 ${humanStatusBadgeClass(humanStatus)}">
              ${statusOptions}
            </select>`;

      const mustSummary = getMustCriteriaSummary(item);
      const mustBadge = mustSummary
        ? `<span class="px-1.5 py-0.5 leading-4 rounded-full text-[11px] font-semibold tnum whitespace-nowrap shrink-0 ${
            mustSummary.fulfilled === mustSummary.total
              ? "bg-emerald-50 text-emerald-700 border border-emerald-200"
              : "bg-amber-50 text-amber-800 border border-amber-200"
          }">${mustSummary.fulfilled === mustSummary.total ? "✓" : "⚠"} ${mustSummary.fulfilled}/${mustSummary.total} Muss</span>`
        : "";

      const injectionBadge = item.prompt_injection_detected
        ? `<span class="px-1.5 py-0.5 leading-none rounded-full text-[10px] font-semibold bg-rose-600 text-white whitespace-nowrap shrink-0 inline-flex items-center gap-1">⚠ Warnung</span>`
        : "";

      const scoreCellHtml =
        item.status === "ERROR"
          ? `<span class="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-semibold bg-rose-50 text-rose-700 border border-rose-200 whitespace-nowrap">Fehler</span>`
          : item.status === "ANALYZING"
          ? `<span class="inline-flex items-center px-2 py-0.5 rounded-full bg-sky-50 border border-sky-200 whitespace-nowrap"><span class="shimmer text-xs">Analysiert…</span></span>`
          : `<span class="inline-flex items-center justify-center min-w-[40px] px-2 py-0.5 rounded-full text-xs font-bold tnum ${scoreBadgeClass(item.score, item.status)}">${escapeHtml(String(item.score ?? 0))}</span>`;

      const expLabel = `${item.experience_years ?? 0} J.`;
      const rolePart = item.evaluated_role ? escapeHtml(item.evaluated_role) : "";
      const locPart = state.blindMode ? "[Anonymisiert]" : escapeHtml(item.location || "–");
      const metaPrefix = [rolePart, locPart].filter(Boolean).join(" · ");

      const isStarred = Boolean(item.starred);
      const isChecked = state.compareIds.has(item.candidate_id);

      return `
        <tr class="hover:bg-slate-50/80 transition-colors text-[13px]">
          <td class="py-3 pl-3.5 pr-1 align-middle w-8">
            <input type="checkbox" class="compare-checkbox w-4 h-4 rounded border-slate-300 accent-indigo-600 cursor-pointer" data-id="${escapeHtml(item.candidate_id)}" ${isChecked ? "checked" : ""} />
          </td>
          <td class="py-3 px-2 align-middle whitespace-nowrap">
            ${scoreCellHtml}
          </td>
          <td class="py-3 px-2 align-middle w-[185px] max-w-[185px]">
            <div class="flex items-center gap-1.5 min-w-0 max-w-[172px]">
              <button type="button" data-action="details" data-id="${escapeHtml(item.candidate_id)}"
                class="font-semibold text-slate-900 hover:text-indigo-600 transition text-left truncate">
                ${escapeHtml(candidateDisplayName(item, idx))}
              </button>
              ${renderStarsInline(item.hr_rating)}
              ${injectionBadge}
            </div>
            <div class="flex items-center gap-1 text-xs text-slate-500 mt-0.5 min-w-0 max-w-[172px]">
              <span class="truncate">${metaPrefix}</span>
              <span class="shrink-0 tnum text-slate-400">· ${expLabel}</span>
            </div>
          </td>
          <td class="py-3 px-2 align-middle">
            <div class="flex items-center gap-1 whitespace-nowrap flex-nowrap">
              <span class="px-2 py-0.5 rounded-full text-[11px] font-medium whitespace-nowrap shrink-0 ${categoryBadgeClass(item.category)}">
                ${escapeHtml(categoryLabel(item.category))}
              </span>
              ${quickStatusControl}
            </div>
          </td>
          <td class="py-3 px-2 align-middle">
            <div class="flex flex-wrap items-center gap-1">
              ${mustBadge}
              ${skillsHtml}
            </div>
          </td>
          <td class="py-3 pl-1.5 pr-3 align-middle text-right whitespace-nowrap">
            <div class="inline-flex items-center justify-end gap-1">
              <button type="button" data-action="star" data-id="${escapeHtml(item.candidate_id)}" title="Favorit"
                class="w-7 h-7 rounded-lg border flex items-center justify-center text-sm transition ${
                  isStarred ? "bg-amber-50 text-amber-500 border-amber-300" : "bg-white text-slate-400 hover:text-amber-500 border-[#e6e8ec]"
                }">
                ${isStarred ? "★" : "☆"}
              </button>
              <button type="button" data-action="details" data-id="${escapeHtml(item.candidate_id)}"
                class="h-7 px-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold transition">
                Öffnen
              </button>
              <button type="button" data-action="pdf" data-id="${escapeHtml(item.candidate_id)}"
                class="h-7 px-2 rounded-lg bg-white hover:bg-slate-50 text-slate-700 border border-[#e6e8ec] text-xs font-medium transition">
                PDF
              </button>
            </div>
          </td>
        </tr>`;
    })
    .join("");

  candidatesContainer.innerHTML = `
    <div class="rounded-xl border border-[#e6e8ec] bg-[#f8fafc] overflow-hidden">
      <div class="overflow-x-auto">
        <table class="w-full text-left border-collapse">
          <thead>
            <tr class="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              <th class="py-2.5 pl-3.5 pr-1 w-8"></th>
              <th class="py-2.5 px-2 w-16 whitespace-nowrap">Score</th>
              <th class="py-2.5 px-2">Kandidat</th>
              <th class="py-2.5 px-2 whitespace-nowrap">Ordner &amp; Status</th>
              <th class="py-2.5 px-2 whitespace-nowrap">Kriterien &amp; Skills</th>
              <th class="py-2.5 pl-1.5 pr-3 text-right whitespace-nowrap">Aktionen</th>
            </tr>
          </thead>
          <tbody class="bg-white divide-y divide-[#e6e8ec] border-t border-[#e6e8ec]">
            ${rowsHtml}
          </tbody>
        </table>
      </div>
    </div>`;
}

function renderKanbanBoard(candidates) {
  kanbanBoard.innerHTML = "";
  const buckets = new Map(PIPELINE_STAGES.map((s) => [s, []]));
  for (const cand of candidates) {
    const stage = PIPELINE_STAGES.includes(cand.human_status) ? cand.human_status : "KI-Vorschlag";
    buckets.get(stage).push(cand);
  }

  for (const stage of PIPELINE_STAGES) {
    const items = buckets.get(stage) || [];
    const style = stageHeaderStyle(stage);
    const avg = items.length
      ? Math.round(items.reduce((acc, i) => acc + (Number(i.score) || 0), 0) / items.length)
      : 0;

    const col = document.createElement("div");
    col.dataset.kanbanStage = stage;
    col.className =
      "kanban-column w-72 shrink-0 rounded-2xl bg-slate-50/90 border border-slate-200/90 flex flex-col max-h-[680px] transition-colors";

    const header = document.createElement("div");
    header.className = `px-3.5 py-3 rounded-t-2xl border-b flex items-center justify-between ${style.bg}`;
    header.innerHTML = `
      <div class="flex items-center gap-2 min-w-0">
        <span class="w-2.5 h-2.5 rounded-full ${style.dot} shrink-0"></span>
        <span class="text-xs font-bold ${style.text} truncate">${escapeHtml(stage)}</span>
      </div>
      <div class="flex items-center gap-1.5 text-[11px] font-bold ${style.text}">
        ${items.length ? `<span class="opacity-75">Ø ${avg}</span>` : ""}
        <span class="px-2 py-0.5 rounded-full bg-white/90 border border-white shadow-sm">${items.length}</span>
      </div>
    `;

    const list = document.createElement("div");
    list.className = "p-2.5 space-y-2.5 overflow-y-auto flex-1 min-h-[140px]";

    if (!items.length) {
      list.innerHTML = `<div class="rounded-xl border border-dashed border-slate-200 p-4 text-center text-[11px] text-slate-400">Kandidat hierher ziehen</div>`;
    } else {
      items.forEach((item, idx) => {
        const card = document.createElement("div");
        card.draggable = item.status !== "ERROR";
        card.dataset.candidateId = item.candidate_id;
        card.className =
          `kanban-card cursor-grab active:cursor-grabbing rounded-xl bg-white border border-slate-200/90 ${cardAccentBorderClass(item)} p-3 space-y-2 shadow-sm hover:shadow-md hover:border-indigo-300 transition-all`;

        const matched = (item.matched_skills || item.skills || []).slice(0, 3);
        const skillsTags = matched
          .map((s) => `<span class="px-1.5 py-0.5 rounded bg-indigo-50 text-indigo-700 border border-indigo-100 text-[10px] font-semibold">${escapeHtml(s)}</span>`)
          .join("");

        const mustSummary = getMustCriteriaSummary(item);
        const mustBadge = mustSummary
          ? `<span class="px-1.5 py-0.5 rounded-full text-[10px] font-semibold ${
              mustSummary.fulfilled === mustSummary.total
                ? "bg-emerald-50 text-emerald-700 border border-emerald-200"
                : "bg-amber-50 text-amber-800 border border-amber-200"
            }">${mustSummary.fulfilled === mustSummary.total ? "✓" : "⚠"} ${mustSummary.fulfilled}/${mustSummary.total} Muss</span>`
          : "";

        const injBadge = item.prompt_injection_detected
          ? `<span class="px-1.5 py-0.5 rounded-full text-[10px] font-bold bg-rose-600 text-white whitespace-nowrap shrink-0">⚠ Manipulation</span>`
          : "";

        const isChecked = state.compareIds.has(item.candidate_id);

        const stageOptions = PIPELINE_STAGES.map(
          (st) => `<option value="${escapeHtml(st)}" ${st === stage ? "selected" : ""}>→ ${escapeHtml(st)}</option>`
        ).join("");

        const scoreLabel =
          item.status === "ERROR"
            ? "Fehler"
            : item.status === "ANALYZING"
            ? `<span class="shimmer text-[11px]">Analysiert…</span>`
            : `${escapeHtml(String(item.score))}/100`;

        card.innerHTML = `
          <div class="flex items-center justify-between gap-1.5">
            <div class="flex items-center gap-1.5 min-w-0">
              <input type="checkbox" class="compare-checkbox accent-indigo-600 shrink-0" title="Auswählen" data-id="${escapeHtml(item.candidate_id)}" ${isChecked ? "checked" : ""} />
              <span class="px-2 py-0.5 rounded-full text-[11px] font-bold tnum ${scoreBadgeClass(item.score, item.status)}">
                ${scoreLabel}
              </span>
            </div>
            <div class="flex items-center gap-1">
              ${renderStarsInline(item.hr_rating)}
              <button type="button" data-action="star" data-id="${escapeHtml(item.candidate_id)}"
                class="text-sm ${item.starred ? "text-amber-500" : "text-slate-300 hover:text-amber-500"}">
                ${item.starred ? "★" : "☆"}
              </button>
            </div>
          </div>
          <div>
            <h4 class="text-sm font-bold text-slate-900 truncate">${escapeHtml(candidateDisplayName(item, idx))}</h4>
            <p class="text-[11px] text-slate-500 truncate">${escapeHtml(redactBlindText(item.headline || item.evaluated_role || "", item))}</p>
          </div>
          ${mustBadge || injBadge ? `<div class="flex flex-wrap gap-1">${mustBadge}${injBadge}</div>` : ""}
          <div class="flex flex-wrap gap-1">${skillsTags}</div>
          <div class="pt-1.5 border-t border-slate-100 flex items-center justify-between gap-1.5">
            <select data-quick-status="${escapeHtml(item.candidate_id)}" class="max-w-[125px] px-1.5 py-1 rounded-lg bg-slate-50 border border-slate-200 text-[11px] font-medium text-slate-700">
              ${stageOptions}
            </select>
            <button type="button" data-action="details" data-id="${escapeHtml(item.candidate_id)}"
              class="px-2.5 py-1 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-[11px] font-semibold transition">
              Öffnen
            </button>
          </div>
        `;

        card.addEventListener("dragstart", (e) => {
          state.draggedCandidateId = item.candidate_id;
          if (e.dataTransfer) {
            e.dataTransfer.setData("text/plain", item.candidate_id);
            e.dataTransfer.effectAllowed = "move";
          }
          card.classList.add("opacity-50");
        });
        card.addEventListener("dragend", () => {
          state.draggedCandidateId = null;
          card.classList.remove("opacity-50");
        });
        list.appendChild(card);
      });
    }

    col.addEventListener("dragover", (e) => {
      e.preventDefault();
      col.classList.add("ring-2", "ring-indigo-400", "bg-indigo-50/40");
    });
    col.addEventListener("dragleave", (e) => {
      if (e.relatedTarget && col.contains(e.relatedTarget)) return;
      col.classList.remove("ring-2", "ring-indigo-400", "bg-indigo-50/40");
    });
    col.addEventListener("drop", async (e) => {
      e.preventDefault();
      col.classList.remove("ring-2", "ring-indigo-400", "bg-indigo-50/40");
      const cid = (e.dataTransfer && e.dataTransfer.getData("text/plain")) || state.draggedCandidateId;
      state.draggedCandidateId = null;
      if (!cid) return;
      const existing = state.candidateCache.get(cid);
      if (existing && (existing.human_status || "KI-Vorschlag") === stage) return;
      await patchCandidateQuick(cid, { human_status: stage }, `Status auf "${stage}" gesetzt`);
    });

    col.appendChild(header);
    col.appendChild(list);
    kanbanBoard.appendChild(col);
  }
}

async function patchCandidateQuick(candidateId, payload, toastMessage = "Aktualisiert") {
  const res = await fetch(`/api/candidates/${encodeURIComponent(candidateId)}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    showToast("Änderung konnte nicht gespeichert werden.", "error");
    return null;
  }
  const data = await res.json();
  if (data.candidate) {
    state.candidateCache.set(candidateId, data.candidate);
    if (state.currentCandidate && state.currentCandidate.candidate_id === candidateId) {
      state.currentCandidate = data.candidate;
      populateCandidateModal(data.candidate, { preservePdfState: true });
    }
  }
  showToast(toastMessage, "success");
  await refreshAll();
  return data.candidate;
}

async function openPdf(candidateId, s3Key = null) {
  const query = s3Key ? `?key=${encodeURIComponent(s3Key)}` : "";
  const res = await fetch(`/api/candidates/${encodeURIComponent(candidateId)}/pdf${query}`);
  if (!res.ok) {
    showToast("Pre-signed PDF-URL konnte nicht erzeugt werden.", "error");
    return;
  }
  const data = await res.json();
  window.open(data.url, "_blank", "noopener,noreferrer");
}

async function loadInlinePdfPreview(candidateId, s3Key = null) {
  const frame = document.getElementById("modal-pdf-frame");
  const emptyEl = document.getElementById("modal-pdf-empty");
  const guardEl = document.getElementById("modal-pdf-blind-guard");
  state.currentPdfKey = s3Key;

  if (state.blindMode && !state.pdfBlindRevealed) {
    if (frame) {
      frame.src = "about:blank";
      frame.classList.add("hidden");
    }
    if (emptyEl) emptyEl.classList.add("hidden");
    if (guardEl) guardEl.classList.remove("hidden");
    return;
  }
  if (guardEl) guardEl.classList.add("hidden");

  const query = s3Key ? `?key=${encodeURIComponent(s3Key)}` : "";
  const res = await fetch(`/api/candidates/${encodeURIComponent(candidateId)}/pdf${query}`);
  if (!res.ok) {
    if (frame) {
      frame.src = "about:blank";
      frame.classList.add("hidden");
    }
    if (emptyEl) emptyEl.classList.remove("hidden");
    return;
  }
  const data = await res.json();
  if (emptyEl) emptyEl.classList.add("hidden");
  if (frame) {
    frame.classList.remove("hidden");
    frame.src = data.url;
  }
}

function renderModalPdfTabs(item) {
  const tabsEl = document.getElementById("modal-pdf-doc-tabs");
  const docs =
    Array.isArray(item.documents) && item.documents.length
      ? item.documents
      : item.s3_key
      ? [{ filename: item.original_filename || "Original-PDF", s3_key: item.s3_key }]
      : [];

  if (!docs.length) {
    tabsEl.innerHTML = "";
    document.getElementById("modal-pdf-frame").classList.add("hidden");
    document.getElementById("modal-pdf-empty").classList.remove("hidden");
    return;
  }

  state.currentPdfKey = state.currentPdfKey || docs[0].s3_key;
  tabsEl.innerHTML = "";
  docs.forEach((doc, idx) => {
    const active = doc.s3_key === state.currentPdfKey;
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = active
      ? "px-3 py-1.5 rounded-xl bg-indigo-600 text-white text-xs font-semibold shadow-sm"
      : "px-3 py-1.5 rounded-xl bg-slate-100 hover:bg-indigo-50 text-slate-700 text-xs font-medium border border-slate-200";
    btn.textContent = state.blindMode ? `Dokument ${idx + 1}` : (doc.filename || `Dokument ${idx + 1}`);
    btn.onclick = () => {
      state.currentPdfKey = doc.s3_key;
      renderModalPdfTabs(item);
      loadInlinePdfPreview(item.candidate_id, doc.s3_key);
    };
    tabsEl.appendChild(btn);
  });
}

function switchModalTab(tabName) {
  state.currentModalTab = tabName;
  for (const btn of document.querySelectorAll(".modal-tab-btn")) {
    const active = btn.dataset.modalTab === tabName;
    btn.className = active
      ? "modal-tab-btn px-3.5 py-2.5 text-xs font-semibold border-b-2 border-indigo-600 text-indigo-700"
      : "modal-tab-btn px-3.5 py-2.5 text-xs font-medium border-b-2 border-transparent text-slate-500 hover:text-indigo-700";
  }
  document.getElementById("modal-panel-overview").classList.toggle("hidden", tabName !== "overview");
  document.getElementById("modal-panel-pdf").classList.toggle("hidden", tabName !== "pdf");
  document.getElementById("modal-panel-human").classList.toggle("hidden", tabName !== "human");
  document.getElementById("modal-panel-rai").classList.toggle("hidden", tabName !== "rai");

  if (tabName === "pdf" && state.currentCandidate) {
    renderModalPdfTabs(state.currentCandidate);
    loadInlinePdfPreview(state.currentCandidate.candidate_id, state.currentPdfKey);
  }
}

function renderModalSkills(item) {
  const skillsEl = document.getElementById("modal-skills");
  const matchedSet = new Set((item.matched_skills || []).map((s) => String(s).toLowerCase()));
  const skills = item.skills || [];
  if (!skills.length) {
    skillsEl.innerHTML = `<span class="text-xs text-slate-500">Keine Skills hinterlegt.</span>`;
    return;
  }
  skillsEl.innerHTML = skills
    .map((s, idx) => {
      const isMatch = matchedSet.has(String(s).toLowerCase());
      const cls = isMatch
        ? "bg-indigo-600 text-white border-indigo-600 shadow-sm"
        : "bg-slate-100 text-slate-800 border-slate-200";
      return `
        <span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-medium border ${cls}">
          ${isMatch ? "✓ " : ""}${escapeHtml(s)}
          <button type="button" data-remove-skill="${idx}" class="opacity-70 hover:opacity-100 font-bold" title="Skill entfernen">&times;</button>
        </span>`;
    })
    .join("");
}

function renderModalStarRating(rating) {
  state.currentModalHrRating = Number(rating) || 0;
  document.getElementById("modal-star-label").textContent = `${state.currentModalHrRating}/5`;
  for (const btn of document.querySelectorAll(".hr-star-btn")) {
    const val = Number(btn.dataset.star);
    btn.className =
      val <= state.currentModalHrRating
        ? "hr-star-btn text-2xl text-amber-400 hover:scale-110 transition drop-shadow-sm"
        : "hr-star-btn text-2xl text-slate-300 hover:text-amber-300 hover:scale-110 transition";
  }
}

function renderModalScorecard(scorecardObj) {
  state.currentModalScorecard = { ...(scorecardObj || {}) };
  const container = document.getElementById("modal-scorecard");
  container.innerHTML = SCORECARD_DIMENSIONS.map((dim) => {
    const currentVal = Number(state.currentModalScorecard[dim.key] || 0);
    const buttons = [1, 2, 3, 4, 5]
      .map((num) => {
        const active = num === currentVal;
        const cls = active
          ? "bg-indigo-600 text-white border-indigo-600 shadow-sm"
          : "bg-white text-slate-600 border-slate-200 hover:bg-indigo-50";
        return `<button type="button" data-scorecard-key="${dim.key}" data-scorecard-val="${num}"
          class="w-7 h-7 rounded-lg border text-xs font-bold transition ${cls}">${num}</button>`;
      })
      .join("");
    return `
      <div class="bg-white border border-slate-200 rounded-xl px-3 py-2 flex items-center justify-between gap-2">
        <span class="text-xs font-semibold text-slate-700">${escapeHtml(dim.label)}</span>
        <div class="flex items-center gap-1">${buttons}</div>
      </div>`;
  }).join("");
}

function renderModalActivityLog(item) {
  const el = document.getElementById("modal-activity-log");
  const logs = Array.isArray(item.activity_log) ? item.activity_log : [];
  if (!logs.length) {
    el.innerHTML = `<p class="text-xs text-slate-400">Keine Aktivitäten.</p>`;
    return;
  }
  el.innerHTML = logs
    .map((entry) => {
      const ts = entry.timestamp ? new Date(entry.timestamp).toLocaleString("de-CH") : "";
      return `
        <div class="flex items-start justify-between gap-3 rounded-xl bg-slate-50 border border-slate-200/80 px-3 py-2 text-xs">
          <div class="min-w-0">
            <span class="font-semibold text-indigo-700">${escapeHtml(entry.actor || "Recruiting-Team")}</span>
            <span class="text-slate-700"> · ${escapeHtml(redactBlindText(entry.action || "", item))}</span>
          </div>
          <span class="text-[11px] text-slate-400 shrink-0 tabular-nums">${escapeHtml(ts)}</span>
        </div>`;
    })
    .join("");
}

function populateCandidateModal(item, opts = {}) {
  state.currentCandidate = item;
  if (!opts.preservePdfState) {
    state.currentPdfKey = null;
  }
  if (item && item.candidate_id) {
    state.candidateCache.set(item.candidate_id, item);
  }
  const score = Math.max(0, Math.min(100, Number(item.score) || 0));
  const circumference = 213.6;
  const ring = document.getElementById("modal-ring");
  ring.style.strokeDashoffset = String(circumference);
  ring.setAttribute("stroke", scoreColorHex(score, item.status));
  document.getElementById("modal-score-num").textContent = item.status === "ERROR" ? "!" : String(score);

  const starBtn = document.getElementById("modal-star-btn");
  starBtn.textContent = item.starred ? "★" : "☆";
  starBtn.className = item.starred
    ? "w-7 h-7 rounded-lg border border-amber-300 bg-amber-100 text-amber-500 flex items-center justify-center text-sm transition"
    : "w-7 h-7 rounded-lg border border-slate-200 bg-white text-slate-400 hover:text-amber-500 hover:bg-amber-50 flex items-center justify-center text-sm transition";

  document.getElementById("modal-name").textContent = candidateDisplayName(item);
  document.getElementById("modal-headline").textContent = redactBlindText(item.headline || item.education || "", item);
  document.getElementById("modal-meta").textContent = state.blindMode
    ? `[Anonymisiert] · ${item.experience_years ?? 0} Jahre Erfahrung`
    : `${item.email || "–"} · ${item.phone || "–"} · ${item.location || "–"} · ${item.experience_years ?? 0} Jahre Erfahrung`;

  const catEl = document.getElementById("modal-category");
  catEl.textContent = categoryLabel(item.category);
  catEl.className = `px-2.5 py-0.5 rounded-full text-xs font-semibold ${categoryBadgeClass(item.category)}`;

  const stEl = document.getElementById("modal-human-status");
  const hStatus = item.status === "ERROR" ? "Fehler" : item.human_status || "KI-Vorschlag";
  stEl.textContent = hStatus;
  stEl.className = `px-2.5 py-0.5 rounded-full text-xs font-semibold ${
    item.status === "ERROR" ? "bg-red-600 text-white" : humanStatusBadgeClass(hStatus)
  }`;

  const roleEl = document.getElementById("modal-role");
  if (item.evaluated_role) {
    roleEl.textContent = `Bewertet für: ${item.evaluated_role}`;
    roleEl.classList.remove("hidden");
  } else {
    roleEl.classList.add("hidden");
  }

  const aiRefEl = document.getElementById("modal-ai-ref");
  if (item.ai_score !== undefined && Number(item.ai_score) !== Number(item.score)) {
    aiRefEl.textContent = `Original KI-Score: ${item.ai_score}/100`;
    aiRefEl.classList.remove("hidden");
    aiRefEl.classList.add("inline-block");
  } else {
    aiRefEl.classList.add("hidden");
    aiRefEl.classList.remove("inline-block");
  }

  // Prompt Injection Alert
  const injAlert = document.getElementById("modal-injection-alert");
  if (item.prompt_injection_detected) {
    injAlert.classList.remove("hidden");
    document.getElementById("modal-injection-notes").textContent = redactBlindText(
      item.prompt_injection_notes || "Verdächtige versteckte Anweisungen in den PDF-Unterlagen entdeckt.",
      item
    );
  } else {
    injAlert.classList.add("hidden");
  }

  document.getElementById("modal-summary").textContent = redactBlindText(item.summary || "", item);
  const rationaleEl = document.getElementById("modal-rationale");
  if (item.score_rationale) {
    rationaleEl.textContent = `Score-Begründung: ${redactBlindText(item.score_rationale, item)}`;
    rationaleEl.classList.remove("hidden");
  } else {
    rationaleEl.classList.add("hidden");
  }

  // Unter-Scores
  const subSection = document.getElementById("modal-subscores-section");
  const subContainer = document.getElementById("modal-subscores");
  const subScores = Array.isArray(item.sub_scores) ? item.sub_scores : [];
  if (subScores.length) {
    subSection.classList.remove("hidden");
    subContainer.innerHTML = subScores
      .map((sub) => {
        const val = Math.max(0, Math.min(100, Number(sub.score) || 0));
        return `
        <div class="rounded-xl border border-slate-200 bg-slate-50/80 p-3.5 space-y-2">
          <div class="flex items-center justify-between gap-2">
            <span class="text-xs font-bold text-slate-800">${escapeHtml(sub.category)}</span>
            <span class="text-xs font-bold tabular-nums px-2 py-0.5 rounded-full ${scoreBadgeClass(val, "PROCESSED")}">${escapeHtml(String(sub.score))}/100</span>
          </div>
          <div class="w-full h-2 bg-slate-200 rounded-full overflow-hidden">
            <div class="modal-subbar score-bar-fill h-full ${scoreBarGradientClass(val)} rounded-full" data-target="${val}" style="width: 0%"></div>
          </div>
          <p class="text-xs text-slate-600 leading-snug">${escapeHtml(redactBlindText(sub.reason || "", item))}</p>
        </div>`;
      })
      .join("");
  } else {
    subSection.classList.add("hidden");
    subContainer.innerHTML = "";
  }

  // Kriterien-Abgleich
  const critSection = document.getElementById("modal-criteria-section");
  const critListEl = document.getElementById("modal-criteria-matches");
  const critMatches = Array.isArray(item.criteria_matches) ? item.criteria_matches : [];
  if (critMatches.length) {
    critSection.classList.remove("hidden");
    critListEl.innerHTML = critMatches
      .map((cm) => {
        const badgeCls =
          cm.status === "erfüllt"
            ? "bg-emerald-100 text-emerald-800 border border-emerald-200"
            : cm.status === "teilweise"
            ? "bg-amber-100 text-amber-800 border border-amber-200"
            : "bg-rose-100 text-rose-800 border border-rose-200";
        return `
          <div class="p-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div class="min-w-0">
              <div class="flex items-center gap-2">
                <span class="text-[11px] font-semibold px-2 py-0.5 rounded-md border ${criterionPriorityBadgeClass(cm.priority || "Wunsch")}">${escapeHtml(cm.priority || "Wunsch")}</span>
                <span class="text-xs font-bold text-slate-900">${escapeHtml(cm.criterion)}</span>
              </div>
              <p class="text-xs text-slate-600 mt-1">${escapeHtml(redactBlindText(cm.evidence || "", item))}</p>
            </div>
            <span class="px-2.5 py-0.5 rounded-full text-[11px] font-bold shrink-0 self-start sm:self-center ${badgeCls}">
              ${escapeHtml(cm.status)}
            </span>
          </div>`;
      })
      .join("");
  } else {
    critSection.classList.add("hidden");
  }

  renderModalSkills(item);

  // Sprachen & Zertifikate
  const langsEl = document.getElementById("modal-languages");
  const langs = Array.isArray(item.languages) ? item.languages : [];
  langsEl.innerHTML = langs.length
    ? langs.map((l) => `<span class="px-2.5 py-0.5 rounded-lg bg-white border border-sky-200 text-sky-900 font-medium">${escapeHtml(l)}</span>`).join("")
    : `<span class="text-slate-500">Keine Angaben</span>`;

  const certsEl = document.getElementById("modal-certifications");
  const certs = Array.isArray(item.certifications) ? item.certifications : [];
  certsEl.innerHTML = certs.length
    ? certs.map((c) => `<span class="px-2.5 py-0.5 rounded-lg bg-white border border-violet-200 text-violet-900 font-medium">${escapeHtml(redactBlindText(c, item))}</span>`).join("")
    : `<span class="text-slate-500">${escapeHtml(redactBlindText(item.education || "Keine Angaben", item))}</span>`;

  // Berufserfahrung (CV-Parsing)
  const histSection = document.getElementById("modal-history-section");
  const histEl = document.getElementById("modal-history");
  const history = Array.isArray(item.work_history) ? item.work_history : [];
  if (history.length) {
    histSection.classList.remove("hidden");
    histEl.innerHTML = history
      .map(
        (w) => {
          const safeCompany = state.blindMode
            ? (w.company ? "[Arbeitgeber anonymisiert]" : "")
            : (w.company || "");
          return `
        <div class="rounded-xl border border-indigo-100 bg-indigo-50/30 p-3.5 relative pl-5">
          <span class="w-2 h-2 rounded-full bg-indigo-500 absolute left-2 top-4"></span>
          <div class="flex flex-wrap items-center justify-between gap-2">
            <span class="text-xs font-bold text-slate-900">${escapeHtml(redactBlindText(w.role || "", item))}${safeCompany ? ` · ${escapeHtml(safeCompany)}` : ""}</span>
            <span class="text-[11px] font-medium text-indigo-700 bg-indigo-50 px-2 py-0.5 rounded-full border border-indigo-100">${escapeHtml(redactBlindText(w.period || "", item))}</span>
          </div>
          ${w.highlights ? `<p class="text-xs text-slate-600 mt-1">${escapeHtml(redactBlindText(w.highlights, item))}</p>` : ""}
        </div>`;
        }
      )
      .join("");
  } else {
    histSection.classList.add("hidden");
  }

  const strengthsEl = document.getElementById("modal-strengths");
  strengthsEl.innerHTML =
    (item.strengths || []).map((s) => `<li>• ${escapeHtml(redactBlindText(s, item))}</li>`).join("") || "<li>Keine Angaben</li>";

  const gapsEl = document.getElementById("modal-gaps");
  gapsEl.innerHTML =
    (item.gaps || []).map((g) => `<li>• ${escapeHtml(redactBlindText(g, item))}</li>`).join("") || "<li>Keine Angaben</li>";

  // Dokumente-Liste
  const docsEl = document.getElementById("modal-documents");
  const docs =
    Array.isArray(item.documents) && item.documents.length
      ? item.documents
      : item.s3_key
      ? [{ filename: item.original_filename || "Original-PDF", s3_key: item.s3_key }]
      : [];

  docsEl.innerHTML = "";
  if (!docs.length) {
    docsEl.innerHTML = `<span class="text-xs text-slate-500">Keine Dokumente verknüpft.</span>`;
  } else {
    docs.forEach((doc, docIdx) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className =
        "px-3.5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 active:scale-[0.98] text-white text-xs font-semibold transition-all flex items-center gap-2 shadow-sm";
      btn.textContent = state.blindMode ? `Dokument ${docIdx + 1} (PDF)` : (doc.filename || "PDF öffnen");
      btn.onclick = () => {
        if (state.blindMode && !state.pdfBlindRevealed) {
          state.currentPdfKey = doc.s3_key;
          switchModalTab("pdf");
        } else {
          openPdf(item.candidate_id, doc.s3_key);
        }
      };
      docsEl.appendChild(btn);
    });
  }

  // Human-in-the-Loop inputs + Scorecard + Timeline
  document.getElementById("human-status-select").value = item.human_status || "KI-Vorschlag";
  const catSel = document.getElementById("human-category-select");
  catSel.value = ["top-kandidaten", "nachpruefung", "absage"].includes(item.category)
    ? item.category
    : "nachpruefung";
  document.getElementById("human-score-input").value = String(score);
  const notesInput = document.getElementById("human-notes-input");
  const notesBlindNotice = document.getElementById("human-notes-blind-notice");
  const notesBlindPreview = document.getElementById("human-notes-blind-preview");
  if (state.blindMode) {
    notesInput.value = "";
    notesInput.disabled = true;
    notesInput.placeholder = "Im Blind-Screening gesperrt.";
    if (notesBlindNotice) notesBlindNotice.classList.remove("hidden");
    if (notesBlindPreview) {
      const rawNotes = String(item.human_notes || "").trim();
      if (rawNotes) {
        notesBlindPreview.textContent = `Redigierte Vorschau: ${redactBlindText(rawNotes, item)}`;
        notesBlindPreview.classList.remove("hidden");
      } else {
        notesBlindPreview.textContent = "";
        notesBlindPreview.classList.add("hidden");
      }
    }
  } else {
    notesInput.disabled = false;
    notesInput.placeholder = "Notizen…";
    notesInput.value = item.human_notes || "";
    if (notesBlindNotice) notesBlindNotice.classList.add("hidden");
    if (notesBlindPreview) {
      notesBlindPreview.textContent = "";
      notesBlindPreview.classList.add("hidden");
    }
  }
  renderModalStarRating(item.hr_rating || 0);
  renderModalScorecard(item.scorecard || {});
  renderModalActivityLog(item);

  // Reset Rai candidate box
  document.getElementById("modal-rai-output").classList.add("hidden");
  document.getElementById("modal-rai-answer").textContent = "";
  state.lastRaiAnswerRaw = "";

  requestAnimationFrame(() => {
    const offset = circumference - (score / 100) * circumference;
    ring.style.strokeDashoffset = String(offset);
    for (const bar of subContainer.querySelectorAll(".modal-subbar")) {
      bar.style.width = `${bar.dataset.target}%`;
    }
  });
}

async function openDetails(candidateId, initialTab = "overview") {
  const res = await fetch(`/api/candidates/${encodeURIComponent(candidateId)}`);
  if (!res.ok) {
    showToast("Kandidatenprofil konnte nicht geladen werden.", "error");
    return;
  }
  const item = await res.json();
  state.pdfBlindRevealed = false;
  populateCandidateModal(item, { preservePdfState: false });
  switchModalTab(initialTab);
  detailModal.classList.remove("hidden");
  detailModal.classList.add("flex");
}

async function saveCandidateSkills(newSkills) {
  if (!state.currentCandidate) return;
  const res = await fetch(`/api/candidates/${encodeURIComponent(state.currentCandidate.candidate_id)}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ skills: newSkills }),
  });
  if (!res.ok) {
    showToast("Skills konnten nicht gespeichert werden.", "error");
    return;
  }
  const data = await res.json();
  state.currentCandidate = data.candidate;
  populateCandidateModal(data.candidate);
  showToast("Skill-Tags aktualisiert", "success");
  await refreshAll();
}

async function saveHumanReview() {
  if (!state.currentCandidate) return;
  const scoreVal = Number(document.getElementById("human-score-input").value);
  if (Number.isNaN(scoreVal) || scoreVal < 0 || scoreVal > 100) {
    showToast("Score muss zwischen 0 und 100 liegen.", "warning");
    return;
  }

  const payload = {
    human_status: document.getElementById("human-status-select").value,
    category: document.getElementById("human-category-select").value,
    score: Math.round(scoreVal),
    hr_rating: state.currentModalHrRating,
    scorecard: state.currentModalScorecard,
  };
  if (!state.blindMode) {
    payload.human_notes = document.getElementById("human-notes-input").value;
  }

  const res = await fetch(`/api/candidates/${encodeURIComponent(state.currentCandidate.candidate_id)}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    showToast("Änderungen konnten nicht gespeichert werden.", "error");
    return;
  }
  const data = await res.json();
  populateCandidateModal(data.candidate, { preservePdfState: true });
  const fb = document.getElementById("human-save-feedback");
  fb.classList.remove("hidden");
  setTimeout(() => fb.classList.add("hidden"), 2500);
  showToast("Entscheidung & Scorecard gespeichert", "success");
  await refreshAll();
}

async function reEvaluateCurrentCandidate() {
  if (!state.currentCandidate) return;
  const cid = state.currentCandidate.candidate_id;
  const btn = document.getElementById("re-evaluate-btn");
  btn.disabled = true;
  btn.textContent = "Neubewertung läuft…";

  const res = await fetch(`/api/candidates/${encodeURIComponent(cid)}/re-evaluate`, {
    method: "POST",
  });
  if (!res.ok) {
    btn.disabled = false;
    btn.textContent = "Neu bewerten";
    showToast("Neubewertung konnte nicht gestartet werden.", "error");
    return;
  }

  state.pendingIds.set(cid, {
    filename: state.currentCandidate.original_filename || "Neubewertung",
    actionLabel: "Neubewertung",
    status: "PENDING",
    startedAt: Date.now(),
    attempts: 0,
  });
  renderUploadQueue();
  ensureProgressTicker();
  detailModal.classList.add("hidden");
  detailModal.classList.remove("flex");
  btn.disabled = false;
  btn.textContent = "Neu bewerten";
  showToast("Neubewertung gestartet", "info");
  await refreshAll();
  schedulePendingPoll(1500);
}

async function addDocumentsToCurrentCandidate(fileList) {
  if (!state.currentCandidate) return;
  const files = Array.from(fileList || []).filter((f) => f.name.toLowerCase().endsWith(".pdf"));
  if (!files.length) {
    showToast("Bitte wähle mindestens eine gültige PDF-Datei aus.", "warning");
    return;
  }

  const cid = state.currentCandidate.candidate_id;
  const displayName = candidateDisplayName(state.currentCandidate);
  const formData = new FormData();
  for (const file of files) {
    formData.append("files", file);
  }

  if (modalAddDocsDropzone) {
    modalAddDocsDropzone.classList.add("opacity-60", "pointer-events-none");
  }
  const res = await fetch(`/api/candidates/${encodeURIComponent(cid)}/documents`, {
    method: "POST",
    body: formData,
  });
  if (modalAddDocsInput) modalAddDocsInput.value = "";
  if (modalAddDocsDropzone) {
    modalAddDocsDropzone.classList.remove("opacity-60", "pointer-events-none");
  }

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Dokumente konnten nicht hinzugefügt werden" }));
    showToast(err.detail || "Dokumente konnten nicht hinzugefügt werden", "error");
    return;
  }

  const data = await res.json();
  const addedCount = (data.added_files || []).length || files.length;
  state.pendingIds.set(cid, {
    filename: `${displayName} (+${addedCount} ${addedCount === 1 ? "Dokument" : "Dokumente"})`,
    actionLabel: "Dokumente ergänzt",
    status: "PENDING",
    startedAt: Date.now(),
    attempts: 0,
  });
  renderUploadQueue();
  ensureProgressTicker();
  detailModal.classList.add("hidden");
  detailModal.classList.remove("flex");
  document.getElementById("modal-pdf-frame").src = "about:blank";
  showToast(`${addedCount} Dokument(e) angehängt · Neubewertung läuft`, "info");
  await refreshAll();
  schedulePendingPoll(1500);
}

function openDeleteConfirm({ ids, title, message }) {
  const uniqueIds = [...new Set((ids || []).filter(Boolean))];
  if (!uniqueIds.length) return;
  state.pendingDeleteAction = { ids: uniqueIds };
  confirmDeleteTitle.textContent = title || "Kandidat löschen?";
  confirmDeleteText.textContent =
    message ||
    "Das Profil sowie alle verknüpften PDF-Dokumente in Amazon S3 und DynamoDB werden unwiderruflich gelöscht.";
  confirmDeleteSubmit.disabled = false;
  confirmDeleteSubmit.textContent = "Endgültig löschen";
  confirmDeleteModal.classList.remove("hidden");
  confirmDeleteModal.classList.add("flex");
}

function closeDeleteConfirm() {
  state.pendingDeleteAction = null;
  confirmDeleteModal.classList.add("hidden");
  confirmDeleteModal.classList.remove("flex");
}

async function executePendingDelete() {
  const pending = state.pendingDeleteAction;
  if (!pending || !pending.ids.length) {
    closeDeleteConfirm();
    return;
  }

  confirmDeleteSubmit.disabled = true;
  confirmDeleteSubmit.textContent = "Löscht…";

  try {
    let deletedIds = [];
    if (pending.ids.length === 1) {
      const targetId = pending.ids[0];
      const res = await fetch(`/api/candidates/${encodeURIComponent(targetId)}`, {
        method: "DELETE",
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: "Löschen fehlgeschlagen" }));
        throw new Error(err.detail || "Löschen fehlgeschlagen");
      }
      deletedIds = [targetId];
    } else {
      const res = await fetch("/api/candidates/bulk-delete", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ candidate_ids: pending.ids }),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: "Sammel-Löschen fehlgeschlagen" }));
        throw new Error(err.detail || "Sammel-Löschen fehlgeschlagen");
      }
      const data = await res.json();
      deletedIds = data.deleted_ids || pending.ids;
    }

    for (const id of deletedIds) {
      state.compareIds.delete(id);
      state.candidateCache.delete(id);
      state.pendingIds.delete(id);
    }
    if (state.currentCandidate && deletedIds.includes(state.currentCandidate.candidate_id)) {
      state.currentCandidate = null;
      detailModal.classList.add("hidden");
      detailModal.classList.remove("flex");
      const pdfFrame = document.getElementById("modal-pdf-frame");
      if (pdfFrame) pdfFrame.src = "about:blank";
    }

    closeDeleteConfirm();
    renderUploadQueue();
    updateCompareBar();
    showToast(
      deletedIds.length === 1
        ? "Profil & PDFs aus S3/DynamoDB gelöscht"
        : `${deletedIds.length} Profile & PDFs gelöscht`,
      "success"
    );
    await refreshAll();
  } catch (err) {
    confirmDeleteSubmit.disabled = false;
    confirmDeleteSubmit.textContent = "Endgültig löschen";
    showToast(err.message || "Löschen fehlgeschlagen", "error");
  }
}

async function askRaiOnCandidate(mode, question = "") {
  if (!state.currentCandidate) return;
  const outBox = document.getElementById("modal-rai-output");
  const ansEl = document.getElementById("modal-rai-answer");
  outBox.classList.remove("hidden");
  ansEl.innerHTML = `<span class="shimmer">Rai analysiert…</span>`;

  const res = await fetch("/api/assistant/candidate-help", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      candidate_id: state.currentCandidate.candidate_id,
      mode,
      question,
      anonymize: state.blindMode,
    }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Rai Anfrage fehlgeschlagen" }));
    state.lastRaiAnswerRaw = err.detail || "Fehler bei Rai.";
    ansEl.textContent = state.lastRaiAnswerRaw;
    return;
  }
  const data = await res.json();
  state.lastRaiAnswerRaw = cleanPlainTextClient(data.answer || "");
  ansEl.innerHTML = formatSafeMarkdown(state.lastRaiAnswerRaw);
}

function renderCompareModal() {
  const selected = Array.from(state.compareIds)
    .map((id) => state.candidateCache.get(id) || state.candidates.find((c) => c.candidate_id === id))
    .filter(Boolean)
    .slice(0, 3);
  if (selected.length < 2) {
    showToast("2–3 Kandidaten wählen.", "warning");
    return;
  }

  const maxScore = Math.max(...selected.map((c) => Number(c.score) || 0));
  const maxExp = Math.max(...selected.map((c) => Number(c.experience_years) || 0));

  const cols = selected
    .map((item, idx) => {
      const isTopScore = (Number(item.score) || 0) === maxScore && maxScore > 0;
      const isTopExp = (Number(item.experience_years) || 0) === maxExp && maxExp > 0;

      const subHtml = (item.sub_scores || [])
        .map(
          (s) =>
            `<div class="flex justify-between text-xs py-1.5 border-b border-slate-100">
              <span class="text-slate-600">${escapeHtml(s.category)}</span>
              <span class="font-bold tabular-nums text-slate-900">${escapeHtml(String(s.score))}</span>
            </div>`
        )
        .join("");

      const matched = (item.matched_skills || item.skills || [])
        .slice(0, 8)
        .map((s) => `<span class="px-2 py-0.5 rounded-md bg-indigo-50 text-indigo-700 border border-indigo-200 text-[11px] font-medium">${escapeHtml(s)}</span>`)
        .join("");

      const mustSummary = getMustCriteriaSummary(item);
      const mustBadge = mustSummary
        ? `<span class="px-2 py-0.5 rounded-full text-[11px] font-semibold ${
            mustSummary.fulfilled === mustSummary.total
              ? "bg-emerald-50 text-emerald-700 border border-emerald-200"
              : "bg-amber-50 text-amber-800 border border-amber-200"
          }">${mustSummary.fulfilled === mustSummary.total ? "✓" : "⚠"} ${mustSummary.fulfilled}/${mustSummary.total} Muss</span>`
        : "";

      return `
        <div class="border ${isTopScore ? "border-emerald-300 bg-emerald-50/20 ring-1 ring-emerald-200" : "border-slate-200 bg-slate-50/50"} rounded-2xl p-4 space-y-3">
          <div class="flex items-center justify-between gap-2">
            <h4 class="text-sm font-bold text-slate-900 truncate">${escapeHtml(candidateDisplayName(item, idx))}</h4>
            <span class="px-2.5 py-0.5 rounded-full text-xs font-bold tabular-nums ${scoreBadgeClass(item.score, item.status)}">
              ${escapeHtml(String(item.score))}/100
            </span>
          </div>
          <div class="flex flex-wrap items-center gap-1.5">
            <span class="px-2 py-0.5 rounded-full text-[11px] font-semibold ${categoryBadgeClass(item.category)}">${escapeHtml(categoryLabel(item.category))}</span>
            <span class="px-2 py-0.5 rounded-full text-[11px] font-semibold ${humanStatusBadgeClass(item.human_status || "KI-Vorschlag")}">${escapeHtml(item.human_status || "KI-Vorschlag")}</span>
            ${mustBadge}
            ${renderStarsInline(item.hr_rating)}
            ${isTopScore ? `<span class="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-600 text-white">★ Höchster Score</span>` : ""}
          </div>
          <p class="text-xs text-slate-700">
            Erfahrung: <strong>${escapeHtml(String(item.experience_years ?? 0))} Jahre</strong>
            ${isTopExp ? `<span class="ml-1 px-1.5 py-0.5 rounded bg-teal-100 text-teal-800 text-[10px] font-bold">Meiste Praxis</span>` : ""}
          </p>
          <div>
            <p class="text-[11px] font-bold uppercase tracking-wider text-slate-500 mb-1">Unter-Scores</p>
            ${subHtml || '<p class="text-xs text-slate-500">Keine Unter-Scores</p>'}
          </div>
          <div>
            <p class="text-[11px] font-bold uppercase tracking-wider text-slate-500 mb-1">Top-Skills</p>
            <div class="flex flex-wrap gap-1">${matched}</div>
          </div>
          <div>
            <p class="text-[11px] font-bold uppercase tracking-wider text-emerald-700 mb-1">Stärken</p>
            <ul class="text-xs text-slate-700 space-y-1">${(item.strengths || []).slice(0, 3).map((s) => `<li>+ ${escapeHtml(redactBlindText(s, item))}</li>`).join("")}</ul>
          </div>
          <div>
            <p class="text-[11px] font-bold uppercase tracking-wider text-amber-700 mb-1">Offene Punkte</p>
            <ul class="text-xs text-slate-600 space-y-1">${(item.gaps || []).slice(0, 3).map((g) => `<li>– ${escapeHtml(redactBlindText(g, item))}</li>`).join("")}</ul>
          </div>
        </div>`;
    })
    .join("");

  const gridColsClass = selected.length === 2 ? "md:grid-cols-2" : "md:grid-cols-3";
  compareModalBody.innerHTML = `<div class="grid grid-cols-1 ${gridColsClass} gap-4">${cols}</div>`;
  compareModal.classList.remove("hidden");
  compareModal.classList.add("flex");
}

const ANALYSIS_PROGRESS_STAGES = [
  { minMs: 0, pct: 20, step: 1, short: "Upload", text: "PDF in S3 eingang/ hochgeladen · Lambda startet…" },
  { minMs: 2000, pct: 46, step: 2, short: "PDF & Schutz", text: "Dokument wird ausgelesen & Sicherheitsprüfung läuft…" },
  { minMs: 5000, pct: 72, step: 3, short: "Skills & KI", text: "Skills, Berufserfahrung & Kriterien werden analysiert…" },
  { minMs: 9000, pct: 88, step: 4, short: "Score & S3", text: "Score wird erstellt & in S3-Zielordner sortiert…" },
];

function resolveProgressStage(info) {
  const elapsed = Math.max(0, Date.now() - (info.startedAt || Date.now()));
  let active = ANALYSIS_PROGRESS_STAGES[0];
  for (const stage of ANALYSIS_PROGRESS_STAGES) {
    if (elapsed >= stage.minMs) {
      active = stage;
    }
  }
  const pct =
    active.step === 4
      ? Math.min(95, active.pct + Math.floor((elapsed - active.minMs) / 3000))
      : active.pct;
  return { ...active, pct };
}

function ensureProgressTicker() {
  const hasPending = Array.from(state.pendingIds.values()).some((i) => i.status === "PENDING");
  if (!hasPending) {
    if (state.progressTickTimer) {
      clearInterval(state.progressTickTimer);
      state.progressTickTimer = null;
    }
    return;
  }
  if (!state.progressTickTimer) {
    state.progressTickTimer = setInterval(() => {
      const stillActive = Array.from(state.pendingIds.values()).some((i) => i.status === "PENDING");
      if (!stillActive) {
        clearInterval(state.progressTickTimer);
        state.progressTickTimer = null;
        return;
      }
      renderUploadQueue();
    }, 800);
  }
}

function renderUploadQueue() {
  if (!state.pendingIds.size) {
    uploadQueue.classList.add("hidden");
    ensureProgressTicker();
    return;
  }
  uploadQueue.classList.remove("hidden");
  uploadQueue.innerHTML = "";
  for (const [id, info] of state.pendingIds.entries()) {
    const isDone = info.status === "DONE";
    const isError = info.status === "ERROR";
    const stage = resolveProgressStage(info);
    const barPct = isDone || isError ? 100 : stage.pct;
    const barCls = isDone
      ? "bg-emerald-500"
      : isError
      ? "bg-rose-500"
      : "bg-indigo-600";

    const badge = isDone
      ? `<span class="px-2.5 py-0.5 rounded-full bg-emerald-100 text-emerald-800 border border-emerald-200 text-xs font-semibold whitespace-nowrap">Fertig (${escapeHtml(categoryLabel(info.category))} · ${info.score}/100)</span>`
      : isError
      ? `<span class="px-2.5 py-0.5 rounded-full bg-rose-100 text-rose-800 border border-rose-200 text-xs font-semibold whitespace-nowrap">${escapeHtml(info.message || "Fehler")}</span>`
      : `<span class="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-indigo-50 border border-indigo-200 text-xs font-semibold text-indigo-700 tnum whitespace-nowrap">
          <span class="w-1.5 h-1.5 rounded-full bg-indigo-500 animate-pulse"></span>
          Schritt ${stage.step}/4 · ${barPct}%
        </span>`;

    const dismissBtn =
      isDone || isError
        ? `<button type="button" data-dismiss-pending="${escapeHtml(id)}" title="Aus Liste entfernen"
            class="w-6 h-6 rounded-full text-slate-400 hover:text-slate-700 hover:bg-slate-200/70 flex items-center justify-center text-sm leading-none transition">&times;</button>`
        : "";

    const stepPills = !isDone && !isError
      ? `<div class="flex flex-wrap items-center gap-1.5 pt-1">
          ${ANALYSIS_PROGRESS_STAGES.map((st) => {
            const cls =
              st.step < stage.step
                ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                : st.step === stage.step
                ? "bg-indigo-50 text-indigo-700 border-indigo-200 font-semibold"
                : "bg-white text-slate-400 border-slate-200";
            const prefix = st.step < stage.step ? "✓ " : "";
            return `<span class="px-2 py-0.5 rounded-full border text-[10px] transition-colors ${cls}">${prefix}${escapeHtml(st.short)}</span>`;
          }).join("")}
        </div>`
      : "";

    const statusLine = isDone
      ? `<p class="text-[11px] text-emerald-700 font-medium">In ${escapeHtml(categoryLabel(info.category))} einsortiert &amp; in DynamoDB gespeichert</p>`
      : isError
      ? `<p class="text-[11px] text-rose-700 font-medium">${escapeHtml(info.message || "Verarbeitung fehlgeschlagen")}</p>`
      : `<p class="text-[11px] font-medium shimmer">${escapeHtml(stage.text)}</p>`;

    const el = document.createElement("div");
    el.className = "px-3.5 py-2.5 rounded-xl bg-slate-50 border border-[#e6e8ec] space-y-2 animate-fade-up";
    el.innerHTML = `
      <div class="flex items-center justify-between gap-2">
        <div class="flex items-center gap-2 min-w-0">
          <span class="text-[13px] font-semibold text-slate-800 truncate">${escapeHtml(info.filename)}</span>
          ${info.actionLabel ? `<span class="px-2 py-0.5 rounded-md bg-white border border-[#e6e8ec] text-[10px] font-semibold text-slate-600 shrink-0">${escapeHtml(info.actionLabel)}</span>` : ""}
        </div>
        <div class="flex items-center gap-1.5 shrink-0">
          ${badge}
          ${dismissBtn}
        </div>
      </div>
      <div class="w-full h-1.5 rounded-full bg-slate-200/80 overflow-hidden">
        <div class="h-full rounded-full ${barCls} transition-all duration-500" style="width: ${barPct}%"></div>
      </div>
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-1.5">
        ${statusLine}
        ${stepPills}
      </div>`;
    uploadQueue.appendChild(el);
  }
  ensureProgressTicker();
}

function schedulePendingPoll(delayMs = 1500) {
  if (state.pollTimer) {
    clearTimeout(state.pollTimer);
  }
  state.pollTimer = setTimeout(pollPendingCandidates, delayMs);
}

async function pollPendingCandidates() {
  state.pollTimer = null;
  let anyCompleted = false;
  let stillPending = false;

  for (const [id, info] of state.pendingIds.entries()) {
    if (info.status !== "PENDING") continue;
    const nextAttempts = (info.attempts || 0) + 1;
    try {
      const res = await fetch(`/api/candidates/${encodeURIComponent(id)}`);
      if (res.ok) {
        const item = await res.json();
        if (item.status === "ANALYZING") {
          if (nextAttempts >= 60) {
            state.pendingIds.set(id, {
              ...info,
              status: "ERROR",
              message: "Zeitüberschreitung bei Neubewertung",
            });
          } else {
            state.pendingIds.set(id, { ...info, attempts: nextAttempts });
            stillPending = true;
          }
          continue;
        }
        const isError = item.status === "ERROR";
        state.pendingIds.set(id, {
          ...info,
          status: isError ? "ERROR" : "DONE",
          category: item.category,
          score: item.score,
          message: item.error_message,
        });
        anyCompleted = true;
        showToast(
          isError
            ? `Fehler bei ${info.filename}`
            : `${info.filename} ausgewertet (${item.score}/100)`,
          isError ? "error" : "success"
        );
        continue;
      }
    } catch (_) {
      // ignore transient polling error
    }

    if (nextAttempts >= 60) {
      state.pendingIds.set(id, {
        ...info,
        status: "ERROR",
        message: "Zeitüberschreitung (Lambda-Status prüfen)",
      });
    } else {
      state.pendingIds.set(id, { ...info, attempts: nextAttempts });
      stillPending = true;
    }
  }

  renderUploadQueue();
  if (anyCompleted) {
    await refreshAll();
  } else if (stillPending) {
    await fetchStats();
  }
  if (stillPending) {
    schedulePendingPoll(1500);
  }
}

async function uploadFiles(fileList) {
  const files = Array.from(fileList || []).filter((f) => f.name.toLowerCase().endsWith(".pdf"));
  if (!files.length) {
    showToast("Bitte wähle mindestens eine gültige PDF-Datei aus.", "warning");
    return;
  }

  const formData = new FormData();
  formData.append("upload_mode", state.uploadMode);
  formData.append("bundle", state.uploadMode === "bundle" ? "true" : "false");
  for (const file of files) {
    formData.append("files", file);
  }

  const res = await fetch("/api/upload", { method: "POST", body: formData });
  fileInput.value = "";
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Upload fehlgeschlagen" }));
    showToast(err.detail || "Upload fehlgeschlagen", "error");
    return;
  }

  const data = await res.json();
  const uploadedItems = data.uploaded || [];
  const now = Date.now();
  for (const item of uploadedItems) {
    state.pendingIds.set(item.candidate_id, {
      filename: item.filename,
      actionLabel: item.documents_count > 1 ? `${item.documents_count} PDFs` : "Neu",
      status: "PENDING",
      startedAt: now,
      attempts: 0,
    });
  }
  renderUploadQueue();
  ensureProgressTicker();
  const toastMsg = uploadedItems.length > 1
    ? `${files.length} PDF(s) → ${uploadedItems.length} Profile erkannt & in eingang/ hochgeladen`
    : `${files.length} PDF(s) in eingang/ hochgeladen`;
  showToast(toastMsg, "info");
  await fetchStats();
  schedulePendingPoll(1500);
}

// --- Stellenprofil & Kriterien ---

function updateHeaderRole() {
  const active = state.savedProfile || state.profile;
  const count = (active.criteria || []).length;
  const title = active.job_title || "Nicht konfiguriert";
  headerActiveRole.textContent = `${title} (${count})`;
  if (raiPoolContextRole) {
    raiPoolContextRole.textContent = title;
  }
  if (sidebarBiasDot) {
    if (active.bias_free_mode !== false) {
      sidebarBiasDot.className = "w-2 h-2 rounded-full bg-emerald-500 shrink-0";
      sidebarBiasDot.title = "Bias-freier KI-Scan aktiv";
    } else {
      sidebarBiasDot.className = "w-2 h-2 rounded-full bg-amber-400 shrink-0";
      sidebarBiasDot.title = "Bias-freier KI-Scan inaktiv";
    }
  }
}

let profileFeedbackTimer = null;

function markProfileUnsaved(message = "Ungespeichert") {
  if (profileFeedbackTimer) {
    clearTimeout(profileFeedbackTimer);
    profileFeedbackTimer = null;
  }
  profileSaveFeedback.className = "text-xs font-semibold px-3 py-1 rounded-full bg-amber-100 text-amber-800 border border-amber-300";
  profileSaveFeedback.textContent = message;
  profileSaveFeedback.classList.remove("hidden");
}

function renderCriteriaList() {
  const items = state.profile.criteria || [];
  criteriaCount.textContent = `${items.length} ${items.length === 1 ? "Kriterium" : "Kriterien"}`;

  if (!items.length) {
    criteriaList.innerHTML = `<li class="p-4 text-[13px] text-slate-500 text-center">Keine Kriterien hinterlegt.</li>`;
    return;
  }

  criteriaList.innerHTML = "";
  items.forEach((item, index) => {
    const li = document.createElement("li");
    li.className = "px-4 py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-3 hover:bg-indigo-50/30 transition-colors";
    li.innerHTML = `
      <div class="flex flex-wrap items-center gap-2 min-w-0">
        <span class="px-2.5 py-0.5 rounded-lg text-xs font-semibold border ${criterionTypeBadgeClass(item.type)}">
          ${escapeHtml(item.type)}
        </span>
        <span class="text-[13px] text-slate-900 font-semibold break-words">${escapeHtml(item.label)}</span>
      </div>
      <div class="flex items-center gap-2 shrink-0">
        <select data-crit-index="${index}" class="crit-prio-select px-2.5 py-1 rounded-lg border text-xs font-semibold focus:outline-none ${criterionPriorityBadgeClass(item.priority)}">
          <option value="Muss" ${item.priority === "Muss" ? "selected" : ""}>Muss</option>
          <option value="Wunsch" ${item.priority === "Wunsch" ? "selected" : ""}>Wunsch</option>
          <option value="Bonus" ${item.priority === "Bonus" ? "selected" : ""}>Bonus</option>
        </select>
        <button data-remove-index="${index}" type="button"
          class="px-2.5 py-1 rounded-lg bg-white hover:bg-rose-50 hover:text-rose-700 hover:border-rose-200 text-xs font-medium text-slate-600 border border-slate-200 transition">
          Entfernen
        </button>
      </div>
    `;
    criteriaList.appendChild(li);
  });
}

function syncProfileInputs() {
  jobTitleInput.value = state.profile.job_title || "";
  jobDescriptionInput.value = state.profile.custom_description || "";
  biasFreeCheckbox.checked = state.profile.bias_free_mode !== false;

  renderCriteriaList();
  updateHeaderRole();
}

async function loadProfile() {
  const profileRes = await fetch("/api/profile");
  if (profileRes.ok) {
    const active = await profileRes.json();
    const loaded = {
      job_title: active.job_title || "",
      custom_description: active.custom_description || "",
      bias_free_mode: active.bias_free_mode !== false,
      criteria: Array.isArray(active.criteria) ? active.criteria : [],
    };
    state.savedProfile = {
      ...loaded,
      criteria: loaded.criteria.map((c) => ({ ...c })),
    };
    state.profile = loaded;
  }

  profileSaveFeedback.classList.add("hidden");
  syncProfileInputs();
}

function addCriterionFromInputs() {
  const label = criterionLabel.value.trim();
  if (!label) {
    criterionLabel.focus();
    return;
  }
  state.profile.criteria.push({
    type: criterionType.value,
    label,
    priority: criterionPriority.value,
  });
  criterionLabel.value = "";
  renderCriteriaList();
  markProfileUnsaved();
  criterionLabel.focus();
}

function showProfileFeedback(text) {
  if (profileFeedbackTimer) {
    clearTimeout(profileFeedbackTimer);
  }
  profileSaveFeedback.className = "text-xs font-semibold px-3 py-1 rounded-full bg-emerald-100 text-emerald-800 border border-emerald-300";
  profileSaveFeedback.textContent = text;
  profileSaveFeedback.classList.remove("hidden");
  profileFeedbackTimer = setTimeout(() => {
    profileSaveFeedback.classList.add("hidden");
    profileFeedbackTimer = null;
  }, 3500);
}

async function saveProfile() {
  const jobTitle = jobTitleInput.value.trim();
  if (jobTitle.length < 2) {
    showToast("Bitte gib eine gültige Zielposition ein.", "warning");
    jobTitleInput.focus();
    return;
  }

  state.profile.job_title = jobTitle;
  state.profile.custom_description = jobDescriptionInput.value.trim();
  state.profile.bias_free_mode = Boolean(biasFreeCheckbox.checked);

  const res = await fetch("/api/profile", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(state.profile),
  });

  if (!res.ok) {
    showToast("Stellenprofil konnte nicht gespeichert werden.", "error");
    return;
  }

  const data = await res.json();
  state.profile = data.profile;
  state.savedProfile = {
    ...data.profile,
    criteria: (data.profile.criteria || []).map((c) => ({ ...c })),
  };
  syncProfileInputs();
  showProfileFeedback("Gespeichert");
  showToast("Stellenprofil gespeichert", "success");
}

async function generateProfileWithRai() {
  const prompt = raiProfilePrompt.value.trim();
  if (prompt.length < 3) {
    raiProfilePrompt.focus();
    return;
  }
  raiGenerateProfileBtn.disabled = true;
  raiGenerateProfileBtn.textContent = "Rai generiert…";

  const currentProfilePayload = {
    job_title: jobTitleInput.value.trim(),
    custom_description: jobDescriptionInput.value.trim(),
    criteria: Array.isArray(state.profile.criteria) ? state.profile.criteria : [],
  };

  try {
    const res = await fetch("/api/assistant/generate-profile", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ prompt, current_profile: currentProfilePayload }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: "Fehler bei Rai" }));
      showToast(err.detail || "Profil konnte nicht generiert werden.", "error");
      return;
    }
    const data = await res.json();
    const gen = data.profile || {};
    const generatedCriteria = Array.isArray(gen.criteria) ? gen.criteria : [];
    state.profile = {
      job_title: cleanPlainTextClient(gen.job_title || ""),
      custom_description: cleanPlainTextClient(gen.custom_description || ""),
      bias_free_mode: biasFreeCheckbox.checked,
      criteria: generatedCriteria.map((c) => ({
        type: c.type || "Skill",
        label: cleanPlainTextClient(c.label || ""),
        priority: c.priority || "Wunsch",
      })).filter((c) => c.label),
    };
    syncProfileInputs();
    if (gen.job_ad_draft) {
      raiJobAdText.textContent = cleanPlainTextClient(gen.job_ad_draft);
      raiJobAdBox.classList.remove("hidden");
    }
    const critCount = state.profile.criteria.length;
    markProfileUnsaved(`Entwurf geladen (${critCount} Kriterien) – bitte speichern`);
    showToast(`Profil & ${critCount} Kriterien automatisch übernommen`, "success");
  } finally {
    raiGenerateProfileBtn.disabled = false;
    raiGenerateProfileBtn.textContent = "Mit Rai generieren";
  }
}

async function askRaiPool(questionText = null) {
  const question = (questionText ?? raiPoolQuestion.value).trim();
  if (!question) {
    raiPoolQuestion.focus();
    return;
  }
  raiPoolQuestion.value = question;
  raiPoolOutput.classList.remove("hidden");
  raiPoolAnswer.innerHTML = `<span class="shimmer">Rai analysiert…</span>`;
  raiPoolMeta.textContent = "";

  const res = await fetch("/api/assistant/pool-chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      question,
      category: raiPoolCategory.value,
      anonymize: raiPoolAnonymize.checked,
    }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Fehler bei Rai" }));
    raiPoolAnswer.textContent = err.detail || "Rai konnte nicht antworten.";
    return;
  }
  const data = await res.json();
  state.lastPoolAnswerRaw = cleanPlainTextClient(data.answer || "");
  raiPoolAnswer.innerHTML = formatSafeMarkdown(state.lastPoolAnswerRaw);
  const count = data.analyzed_candidates ?? 0;
  raiPoolMeta.textContent = `${count} ${count === 1 ? "Kandidat" : "Kandidaten"} analysiert`;
}

async function applyBulkPatch(payload, successMsg) {
  const ids = Array.from(state.compareIds);
  if (!ids.length) return;
  const res = await fetch("/api/candidates/bulk-patch", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ candidate_ids: ids, ...payload }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Sammel-Aktion fehlgeschlagen" }));
    showToast(err.detail || "Sammel-Aktion fehlgeschlagen", "error");
    return;
  }
  const data = await res.json();
  showToast(`${successMsg} (${data.updated_count} aktualisiert)`, "success");
  await refreshAll();
}

function resetAllFilters() {
  state.category = "all";
  state.humanStatus = "all";
  state.minScore = "";
  state.minExperience = "";
  state.search = "";
  state.onlyStarred = false;
  state.onlyUnreviewed = false;
  state.onlyMustMet = false;
  state.onlyInjection = false;
  searchInput.value = "";
  statusFilter.value = "all";
  minScoreFilter.value = "";
  minExpFilter.value = "";
  fetchCandidates();
}

async function refreshAll() {
  await Promise.all([fetchStats(), fetchCandidates()]);
}

// Navigation & View Mode Events
navApplications.addEventListener("click", () => switchView("applications"));
navProfile.addEventListener("click", () => switchView("profile"));
navRai.addEventListener("click", () => switchView("rai"));
sidebarActiveProfileBtn.addEventListener("click", () => switchView("profile"));
if (modeAutoBtn) modeAutoBtn.addEventListener("click", () => setUploadMode("auto"));
modeBundleBtn.addEventListener("click", () => setUploadMode("bundle"));
modeBatchBtn.addEventListener("click", () => setUploadMode("single"));
viewModeListBtn.addEventListener("click", () => setExplorerMode("list"));
viewModeKanbanBtn.addEventListener("click", () => setExplorerMode("kanban"));
blindModeBtn.addEventListener("click", toggleBlindMode);

toggleFiltersBtn.addEventListener("click", () => {
  state.filtersExpanded = !state.filtersExpanded;
  filterDrawer.classList.toggle("hidden", !state.filtersExpanded);
  updateQuickFilterChipsUI();
});

exportCsvBtn.addEventListener("click", () => {
  const params = buildFilterQueryParams();
  if (state.blindMode) params.set("anonymize", "true");
  if (state.compareIds.size > 0) {
    params.set("category", "all");
    params.set("ids", Array.from(state.compareIds).join(","));
  }
  window.location.href = `/api/candidates/export?${params.toString()}`;
  showToast("CSV-Export gestartet", "info");
});

toggleAnalyticsBtn.addEventListener("click", () => {
  state.analyticsExpanded = !state.analyticsExpanded;
  analyticsPanel.classList.toggle("hidden", !state.analyticsExpanded);
  toggleAnalyticsBtn.textContent = state.analyticsExpanded ? "Ausblenden" : "Details";
});

// KPI Card shortcut clicks
for (const card of document.querySelectorAll(".kpi-card[data-kpi-filter]")) {
  card.addEventListener("click", () => {
    state.onlyUnreviewed = false;
    state.category = card.dataset.kpiFilter;
    fetchCandidates();
  });
}

if (kpiUnreviewedCard) {
  kpiUnreviewedCard.addEventListener("click", () => {
    state.onlyUnreviewed = !state.onlyUnreviewed;
    if (state.onlyUnreviewed) {
      state.category = "all";
    }
    fetchCandidates();
  });
}

// Analytics drill-down clicks (Pipeline Stage & Top Skill)
analyticsPanel.addEventListener("click", (e) => {
  const stageBtn = e.target.closest("button[data-stage-filter]");
  if (stageBtn) {
    const clickedStage = stageBtn.dataset.stageFilter;
    state.humanStatus = state.humanStatus === clickedStage ? "all" : clickedStage;
    statusFilter.value = state.humanStatus;
    fetchCandidates();
    return;
  }

  const skillBtn = e.target.closest("button[data-skill-filter]");
  if (skillBtn) {
    const clickedSkill = skillBtn.dataset.skillFilter;
    if (state.search.trim().toLowerCase() === clickedSkill.toLowerCase()) {
      state.search = "";
      searchInput.value = "";
    } else {
      state.search = clickedSkill;
      searchInput.value = clickedSkill;
    }
    fetchCandidates();
  }
});

// Filter & Search Events
statusFilter.addEventListener("change", (e) => {
  state.humanStatus = e.target.value;
  fetchCandidates();
});
minScoreFilter.addEventListener("change", (e) => {
  state.minScore = e.target.value;
  fetchCandidates();
});
minExpFilter.addEventListener("change", (e) => {
  state.minExperience = e.target.value;
  fetchCandidates();
});
sortSelect.addEventListener("change", (e) => {
  state.sort = e.target.value;
  fetchCandidates();
});
searchInput.addEventListener("input", (e) => {
  state.search = e.target.value;
  if (state.view !== "applications") {
    switchView("applications");
  }
  if (state.searchDebounceTimer) {
    clearTimeout(state.searchDebounceTimer);
  }
  state.searchDebounceTimer = setTimeout(() => {
    state.searchDebounceTimer = null;
    fetchCandidates();
  }, 180);
});

filterChipStarred.addEventListener("click", () => {
  state.onlyStarred = !state.onlyStarred;
  fetchCandidates();
});
filterChipUnreviewed.addEventListener("click", () => {
  state.onlyUnreviewed = !state.onlyUnreviewed;
  fetchCandidates();
});
filterChipMust.addEventListener("click", () => {
  state.onlyMustMet = !state.onlyMustMet;
  fetchCandidates();
});
filterChipInjection.addEventListener("click", () => {
  state.onlyInjection = !state.onlyInjection;
  fetchCandidates();
});
resetFiltersBtn.addEventListener("click", resetAllFilters);

selectAllVisible.addEventListener("change", (e) => {
  if (e.target.checked) {
    for (const c of state.candidates) {
      if (c.candidate_id) state.compareIds.add(c.candidate_id);
    }
  } else {
    for (const c of state.candidates) {
      state.compareIds.delete(c.candidate_id);
    }
  }
  updateCompareBar();
  renderCurrentView();
});

// Job Profile Events
jobTitleInput.addEventListener("input", () => markProfileUnsaved());
jobDescriptionInput.addEventListener("input", () => markProfileUnsaved());
biasFreeCheckbox.addEventListener("change", () => markProfileUnsaved());

addCriterionBtn.addEventListener("click", addCriterionFromInputs);
criterionLabel.addEventListener("keydown", (e) => {
  if (e.key === "Enter") {
    e.preventDefault();
    addCriterionFromInputs();
  }
});

criteriaList.addEventListener("click", (e) => {
  const btn = e.target.closest("button[data-remove-index]");
  if (!btn) return;
  const idx = Number(btn.dataset.removeIndex);
  state.profile.criteria.splice(idx, 1);
  renderCriteriaList();
  markProfileUnsaved();
});

criteriaList.addEventListener("change", (e) => {
  const sel = e.target.closest("select.crit-prio-select");
  if (!sel) return;
  const idx = Number(sel.dataset.critIndex);
  if (state.profile.criteria[idx]) {
    state.profile.criteria[idx].priority = sel.value;
    renderCriteriaList();
    markProfileUnsaved();
  }
});

saveProfileBtn.addEventListener("click", saveProfile);
resetProfileBtn.addEventListener("click", () => {
  raiJobAdBox.classList.add("hidden");
  loadProfile();
});
raiGenerateProfileBtn.addEventListener("click", generateProfileWithRai);
raiProfilePrompt.addEventListener("keydown", (e) => {
  if (e.key === "Enter") {
    e.preventDefault();
    generateProfileWithRai();
  }
});
copyJobAdBtn.addEventListener("click", async () => {
  try {
    await copyTextSafe(raiJobAdText.textContent || "");
    copyJobAdBtn.textContent = "Kopiert!";
    setTimeout(() => (copyJobAdBtn.textContent = "Kopieren"), 2000);
  } catch {
    showToast("Kopieren in Zwischenablage fehlgeschlagen.", "warning");
  }
});
closeJobAdBtn.addEventListener("click", () => {
  raiJobAdBox.classList.add("hidden");
});

raiPoolSendBtn.addEventListener("click", () => askRaiPool());
raiPoolQuestion.addEventListener("keydown", (e) => {
  if (e.key === "Enter") {
    e.preventDefault();
    askRaiPool();
  }
});
for (const btn of document.querySelectorAll(".rai-quick-btn")) {
  btn.addEventListener("click", () => askRaiPool(btn.dataset.raiQuick));
}
raiPoolCopy.addEventListener("click", async () => {
  const text = state.lastPoolAnswerRaw || raiPoolAnswer.textContent || "";
  try {
    await copyTextSafe(cleanPlainTextClient(text));
    raiPoolCopy.textContent = "Kopiert!";
    setTimeout(() => (raiPoolCopy.textContent = "Kopieren"), 2000);
  } catch {
    showToast("Kopieren in Zwischenablage fehlgeschlagen.", "warning");
  }
});

// Dropzone Events
dropzone.addEventListener("click", () => fileInput.click());
fileInput.addEventListener("change", (e) => uploadFiles(e.target.files));

dropzone.addEventListener("dragover", (e) => {
  e.preventDefault();
  dropzone.classList.add("border-indigo-500", "bg-indigo-50/90", "scale-[1.005]");
});

dropzone.addEventListener("dragleave", () => {
  dropzone.classList.remove("border-indigo-500", "bg-indigo-50/90", "scale-[1.005]");
});

dropzone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropzone.classList.remove("border-indigo-500", "bg-indigo-50/90", "scale-[1.005]");
  uploadFiles(e.dataTransfer.files);
});

folderTabs.addEventListener("click", (e) => {
  const btn = e.target.closest(".tab-btn");
  if (!btn) return;
  state.category = btn.dataset.category;
  fetchCandidates();
});

// Shared candidate action handlers (List & Kanban)
function handleCandidateContainerClick(e) {
  const cb = e.target.closest("input.compare-checkbox");
  if (cb) {
    const id = cb.dataset.id;
    if (cb.checked) {
      state.compareIds.add(id);
    } else {
      state.compareIds.delete(id);
    }
    updateCompareBar();
    return;
  }

  const btn = e.target.closest("button[data-action]");
  if (!btn) return;
  const { action, id } = btn.dataset;
  if (action === "details") openDetails(id);
  if (action === "pdf") {
    if (state.blindMode) {
      openDetails(id, "pdf");
    } else {
      openPdf(id);
    }
  }
  if (action === "star") {
    const item = state.candidateCache.get(id);
    const nextStar = !(item && item.starred);
    patchCandidateQuick(
      id,
      { starred: nextStar },
      nextStar ? "Als Favorit markiert" : "Aus Favoriten entfernt"
    );
  }
}

function handleCandidateContainerChange(e) {
  const sel = e.target.closest("select[data-quick-status]");
  if (!sel) return;
  const cid = sel.dataset.quickStatus;
  const newStatus = sel.value;
  patchCandidateQuick(cid, { human_status: newStatus }, `Status auf "${newStatus}" geändert`);
}

candidatesContainer.addEventListener("click", handleCandidateContainerClick);
candidatesContainer.addEventListener("change", handleCandidateContainerChange);
kanbanBoard.addEventListener("click", handleCandidateContainerClick);
kanbanBoard.addEventListener("change", handleCandidateContainerChange);

// Bulk Bar Events
bulkStatusApplyBtn.addEventListener("click", () => {
  const val = bulkStatusSelect.value;
  if (!val) {
    showToast("Bitte zuerst einen Status auswählen.", "warning");
    return;
  }
  applyBulkPatch({ human_status: val }, `Status auf "${val}" gesetzt`);
  bulkStatusSelect.value = "";
});

bulkCategoryApplyBtn.addEventListener("click", () => {
  const val = bulkCategorySelect.value;
  if (!val) {
    showToast("Bitte zuerst einen Zielordner auswählen.", "warning");
    return;
  }
  applyBulkPatch({ category: val }, `In Ordner "${categoryLabel(val)}" verschoben`);
  bulkCategorySelect.value = "";
});

if (bulkStarBtn) {
  bulkStarBtn.addEventListener("click", () => {
    const targetStarred = bulkStarBtn.dataset.targetStarred !== "false";
    applyBulkPatch(
      { starred: targetStarred },
      targetStarred ? "Auswahl als Favorit markiert" : "Favorit bei Auswahl entfernt"
    );
  });
}

if (bulkDeleteBtn) {
  bulkDeleteBtn.addEventListener("click", () => {
    const ids = Array.from(state.compareIds);
    if (!ids.length) return;
    openDeleteConfirm({
      ids,
      title: `${ids.length} ${ids.length === 1 ? "Kandidat" : "Kandidaten"} löschen?`,
      message: `Es werden ${ids.length} ausgewählte ${ids.length === 1 ? "Kandidatenakte" : "Kandidatenakten"} inklusive aller verknüpften PDF-Dateien dauerhaft aus Amazon S3 und DynamoDB gelöscht.`,
    });
  });
}

uploadQueue.addEventListener("click", (e) => {
  const btn = e.target.closest("button[data-dismiss-pending]");
  if (!btn) return;
  state.pendingIds.delete(btn.dataset.dismissPending);
  renderUploadQueue();
});

openCompareBtn.addEventListener("click", renderCompareModal);
clearCompareBtn.addEventListener("click", () => {
  state.compareIds.clear();
  updateCompareBar();
  renderCurrentView();
});
compareModalClose.addEventListener("click", () => {
  compareModal.classList.add("hidden");
  compareModal.classList.remove("flex");
});
compareModal.addEventListener("click", (e) => {
  if (e.target === compareModal) {
    compareModal.classList.add("hidden");
    compareModal.classList.remove("flex");
  }
});

// Modal Tab switching & actions
for (const btn of document.querySelectorAll(".modal-tab-btn")) {
  btn.addEventListener("click", () => switchModalTab(btn.dataset.modalTab));
}

document.getElementById("modal-star-btn").addEventListener("click", () => {
  if (!state.currentCandidate) return;
  const nextStar = !state.currentCandidate.starred;
  patchCandidateQuick(
    state.currentCandidate.candidate_id,
    { starred: nextStar },
    nextStar ? "Als Favorit markiert" : "Aus Favoriten entfernt"
  );
});

document.getElementById("modal-pdf-open-new").addEventListener("click", () => {
  if (!state.currentCandidate) return;
  if (state.blindMode && !state.pdfBlindRevealed) {
    showToast("Im Blind-Mode zuerst in der PDF-Vorschau explizit freigeben.", "warning");
    return;
  }
  openPdf(state.currentCandidate.candidate_id, state.currentPdfKey);
});

const modalPdfBlindRevealBtn = document.getElementById("modal-pdf-blind-reveal");
if (modalPdfBlindRevealBtn) {
  modalPdfBlindRevealBtn.addEventListener("click", () => {
    state.pdfBlindRevealed = true;
    if (state.currentCandidate) {
      loadInlinePdfPreview(state.currentCandidate.candidate_id, state.currentPdfKey);
    }
  });
}

document.getElementById("modal-star-rating").addEventListener("click", (e) => {
  const btn = e.target.closest("button.hr-star-btn");
  if (!btn) return;
  const clicked = Number(btn.dataset.star);
  renderModalStarRating(clicked === state.currentModalHrRating ? 0 : clicked);
});

document.getElementById("modal-scorecard").addEventListener("click", (e) => {
  const btn = e.target.closest("button[data-scorecard-key]");
  if (!btn) return;
  const key = btn.dataset.scorecardKey;
  const val = Number(btn.dataset.scorecardVal);
  const next = { ...state.currentModalScorecard };
  if (next[key] === val) {
    delete next[key];
  } else {
    next[key] = val;
  }
  renderModalScorecard(next);
});

document.getElementById("modal-skills").addEventListener("click", (e) => {
  const btn = e.target.closest("button[data-remove-skill]");
  if (!btn || !state.currentCandidate) return;
  const idx = Number(btn.dataset.removeSkill);
  const next = [...(state.currentCandidate.skills || [])];
  next.splice(idx, 1);
  saveCandidateSkills(next);
});

function addModalSkillFromInput() {
  if (!state.currentCandidate) return;
  const inp = document.getElementById("modal-add-skill-input");
  const val = inp.value.trim();
  if (!val) return;
  const existing = state.currentCandidate.skills || [];
  if (existing.some((s) => String(s).toLowerCase() === val.toLowerCase())) {
    inp.value = "";
    return;
  }
  if (existing.length >= 30) {
    showToast("Maximal 30 Skill-Tags pro Profil möglich.", "warning");
    return;
  }
  const next = [...existing, val];
  inp.value = "";
  saveCandidateSkills(next);
}

document.getElementById("modal-add-skill-btn").addEventListener("click", addModalSkillFromInput);
document.getElementById("modal-add-skill-input").addEventListener("keydown", (e) => {
  if (e.key === "Enter") {
    e.preventDefault();
    addModalSkillFromInput();
  }
});

document.getElementById("save-human-btn").addEventListener("click", saveHumanReview);
document.getElementById("re-evaluate-btn").addEventListener("click", reEvaluateCurrentCandidate);

if (deleteCandidateBtn) {
  deleteCandidateBtn.addEventListener("click", () => {
    if (!state.currentCandidate) return;
    const cid = state.currentCandidate.candidate_id;
    const label = candidateDisplayName(state.currentCandidate);
    openDeleteConfirm({
      ids: [cid],
      title: `Profil «${label}» löschen?`,
      message: "Dieses Kandidatenprofil und alle zugehörigen PDF-Dokumente werden dauerhaft aus Amazon S3 und DynamoDB entfernt.",
    });
  });
}

if (modalAddDocsDropzone && modalAddDocsInput) {
  modalAddDocsDropzone.addEventListener("click", () => modalAddDocsInput.click());
  modalAddDocsInput.addEventListener("change", (e) => addDocumentsToCurrentCandidate(e.target.files));
  modalAddDocsDropzone.addEventListener("dragover", (e) => {
    e.preventDefault();
    modalAddDocsDropzone.classList.add("border-indigo-500", "bg-indigo-50/80");
  });
  modalAddDocsDropzone.addEventListener("dragleave", () => {
    modalAddDocsDropzone.classList.remove("border-indigo-500", "bg-indigo-50/80");
  });
  modalAddDocsDropzone.addEventListener("drop", (e) => {
    e.preventDefault();
    modalAddDocsDropzone.classList.remove("border-indigo-500", "bg-indigo-50/80");
    addDocumentsToCurrentCandidate(e.dataTransfer.files);
  });
}

if (confirmDeleteCancel) {
  confirmDeleteCancel.addEventListener("click", closeDeleteConfirm);
}
if (confirmDeleteSubmit) {
  confirmDeleteSubmit.addEventListener("click", executePendingDelete);
}
if (confirmDeleteModal) {
  confirmDeleteModal.addEventListener("click", (e) => {
    if (e.target === confirmDeleteModal) {
      closeDeleteConfirm();
    }
  });
}

for (const btn of document.querySelectorAll(".modal-rai-btn")) {
  btn.addEventListener("click", () => askRaiOnCandidate(btn.dataset.raiMode));
}
document.getElementById("modal-rai-ask-btn").addEventListener("click", () => {
  const q = document.getElementById("modal-rai-question").value;
  askRaiOnCandidate("custom", q);
});
document.getElementById("modal-rai-question").addEventListener("keydown", (e) => {
  if (e.key === "Enter") {
    e.preventDefault();
    const q = document.getElementById("modal-rai-question").value;
    askRaiOnCandidate("custom", q);
  }
});
document.getElementById("modal-rai-copy").addEventListener("click", async () => {
  const text = state.lastRaiAnswerRaw || document.getElementById("modal-rai-answer").textContent || "";
  try {
    await copyTextSafe(cleanPlainTextClient(text));
    document.getElementById("modal-rai-copy").textContent = "Kopiert!";
    setTimeout(() => (document.getElementById("modal-rai-copy").textContent = "Kopieren"), 2000);
  } catch {
    showToast("Kopieren in Zwischenablage fehlgeschlagen.", "warning");
  }
});

modalClose.addEventListener("click", () => {
  detailModal.classList.add("hidden");
  detailModal.classList.remove("flex");
  document.getElementById("modal-pdf-frame").src = "about:blank";
});

detailModal.addEventListener("click", (e) => {
  if (e.target === detailModal) {
    detailModal.classList.add("hidden");
    detailModal.classList.remove("flex");
    document.getElementById("modal-pdf-frame").src = "about:blank";
  }
});

window.addEventListener("keydown", (e) => {
  if (e.key !== "Escape") return;
  if (confirmDeleteModal && !confirmDeleteModal.classList.contains("hidden")) {
    closeDeleteConfirm();
    return;
  }
  if (!compareModal.classList.contains("hidden")) {
    compareModal.classList.add("hidden");
    compareModal.classList.remove("flex");
  }
  if (!detailModal.classList.contains("hidden")) {
    detailModal.classList.add("hidden");
    detailModal.classList.remove("flex");
    const pdfFrame = document.getElementById("modal-pdf-frame");
    if (pdfFrame) pdfFrame.src = "about:blank";
  }
});

refreshAll();
loadProfile();