/**
 * Resume Builder Studio Client Logic
 */

let currentProfileMode = 'pdf';
let selectedPdfFile = null;
let selectedPdfBase64 = null;
let currentPromptsData = {};

// Switch navigation tabs
function switchTab(tabId) {
  document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
  document.querySelectorAll('.tab-content').forEach(content => content.classList.remove('active'));

  event.currentTarget.classList.add('active');
  const target = document.getElementById(tabId);
  if (target) target.classList.add('active');

  if (tabId === 'prompts-tab') {
    loadPrompts();
  } else if (tabId === 'models-tab') {
    loadModelsDiscovery();
  }
}

// Profile Source Mode: 'pdf' | 'text' | 'json'
function setProfileMode(mode) {
  currentProfileMode = mode;
  document.querySelectorAll('.source-btn').forEach(b => b.classList.remove('active'));

  const btnMap = {
    pdf: 'btnModePdf',
    text: 'btnModeText',
    json: 'btnModeJson'
  };
  if (btnMap[mode]) document.getElementById(btnMap[mode]).classList.add('active');

  document.getElementById('boxPdfUpload').style.display = (mode === 'pdf') ? 'block' : 'none';
  document.getElementById('boxTextInput').style.display = (mode === 'text') ? 'block' : 'none';
  document.getElementById('boxJsonInput').style.display = (mode === 'json') ? 'block' : 'none';
}

// Handle PDF Selection
function handlePdfSelected(input) {
  if (input.files && input.files[0]) {
    selectedPdfFile = input.files[0];
    const chip = document.getElementById('pdfFileName');
    chip.style.display = 'inline-block';
    chip.textContent = `📎 ${selectedPdfFile.name} (${Math.round(selectedPdfFile.size / 1024)} KB)`;

    const reader = new FileReader();
    reader.onload = function(e) {
      // Remove data:application/pdf;base64, prefix
      const b64 = e.target.result.split(',')[1];
      selectedPdfBase64 = b64;
    };
    reader.readAsDataURL(selectedPdfFile);
  }
}

// Load Sample Senior SWE Profile JSON
function loadSampleProfile() {
  const sample = {
    fullName: "Alex Morgan",
    phone: "+1-555-0199",
    email: "alex.morgan.jobs@gmail.com",
    currentLocation: "San Francisco, CA",
    yearsOfExperience: 7,
    professionalSummary: "Senior Backend Engineer with 7 years of experience building distributed event systems in Go, Kafka, and AWS.",
    targetTitles: ["Senior Distributed Systems Engineer", "Staff Backend Engineer"],
    workExperiences: [
      {
        company: "Acme Cloud Inc",
        title: "Lead Backend Engineer",
        startDate: "2022-01-01",
        isCurrent: true,
        bullets: [
          "Built event stream platform handling 50k events/sec with Kafka and Go",
          "Reduced AWS Lambda cold starts by 45%",
          "Engineered zero-downtime database migration for 12TB PostgreSQL cluster"
        ],
        technologiesUsed: ["Go", "Kafka", "PostgreSQL", "AWS", "Kubernetes"]
      }
    ],
    skills: [
      { name: "Go", category: "Languages" },
      { name: "Kafka", category: "Distributed Systems" },
      { name: "Kubernetes", category: "DevOps" },
      { name: "PostgreSQL", category: "Databases" }
    ],
    educations: [
      {
        institution: "UC Berkeley",
        degree: "B.S. Computer Science",
        fieldOfStudy: "Computer Science",
        startYear: 2015,
        endYear: 2019
      }
    ]
  };
  document.getElementById('profileJsonInput').value = JSON.stringify(sample, null, 2);
}

// Load Sample JD
function loadSampleJd() {
  document.getElementById('jdInput').value =
    "We are seeking a Senior Distributed Systems Engineer to scale our core event ledger. " +
    "Must have 5+ years of experience with Go, Kafka, Kubernetes, and high-throughput databases. " +
    "Experience with zero-downtime migrations and Google Cloud/AWS infrastructure required.";
}

// Get Auth Header
function getAuthHeaders() {
  const apiKey = document.getElementById('optApiKey').value.trim();
  return {
    "X-Internal-API-Key": apiKey,
    "Content-Type": "application/json"
  };
}

// Submit Full Tailor Pipeline
async function submitTailorResume() {
  const btn = document.getElementById('btnSubmitTailor');
  const jd = document.getElementById('jdInput').value.trim();

  if (!jd) {
    alert("Please enter a target Job Description.");
    return;
  }

  // Construct options
  const pageTargetVal = document.getElementById('optPageTarget').value;
  const pageTarget = pageTargetVal ? parseInt(pageTargetVal, 10) : null;
  const density = document.getElementById('optDensity').value || null;
  const visualTone = document.getElementById('optVisualTone').value || null;
  const accentColor = document.getElementById('optAccentColor').value.trim() || null;
  const passThreshold = parseInt(document.getElementById('optPassThreshold').value, 10);
  const maxRetries = parseInt(document.getElementById('optMaxRetries').value, 10);
  const strategistProvider = document.getElementById('optStrategistProv').value;
  const architectProvider = document.getElementById('optArchitectProv').value;
  const criticProvider = document.getElementById('optCriticProv').value;

  const payload = {
    job_description: jd,
    options: {
      page_target: pageTarget,
      style_intent: {
        density: density,
        visual_tone: visualTone,
        accent_color: accentColor
      },
      pass_threshold: passThreshold,
      max_retries: maxRetries,
      strategist_provider: strategistProvider,
      architect_provider: architectProvider,
      critic_provider: criticProvider
    }
  };

  // Attach profile according to mode
  if (currentProfileMode === 'pdf') {
    if (!selectedPdfBase64) {
      alert("Please upload a base resume PDF file, or switch to JSON/Text mode.");
      return;
    }
    payload.base_resume_pdf_base64 = selectedPdfBase64;
  } else if (currentProfileMode === 'text') {
    const textVal = document.getElementById('rawResumeText').value.trim();
    if (!textVal) {
      alert("Please enter candidate resume text.");
      return;
    }
    payload.base_resume_text = textVal;
  } else if (currentProfileMode === 'json') {
    const jsonVal = document.getElementById('profileJsonInput').value.trim();
    if (!jsonVal) {
      alert("Please enter or load Candidate Profile JSON.");
      return;
    }
    try {
      payload.base_profile = JSON.parse(jsonVal);
    } catch (e) {
      alert("Invalid JSON in Candidate Profile: " + e.message);
      return;
    }
  }

  btn.disabled = true;
  btn.innerHTML = `<span>⏳ Synthesizing Vector Resume...</span>`;

  try {
    const res = await fetch("/api/v1/tailor", {
      method: "POST",
      headers: getAuthHeaders(),
      body: JSON.stringify(payload)
    });

    const resJson = await res.json();
    if (!res.ok || !resJson.success) {
      throw new Error(resJson.detail || resJson.error || "Generation failed");
    }

    renderTailorResult(resJson.data);
  } catch (err) {
    alert("Tailor Pipeline Error: " + err.message);
  } finally {
    btn.disabled = false;
    btn.innerHTML = `<span>⚡ Synthesize Tailored Vector Resume</span>`;
  }
}

// Render Results and 5-Pillar Scores
function renderTailorResult(data) {
  document.getElementById('emptyPreview').style.display = 'none';
  document.getElementById('scoreBanner').style.display = 'grid';

  // Overall & Pillars
  document.getElementById('scoreOverall').textContent = `${data.overall_quality_score}`;
  document.getElementById('scoreAts').textContent = `${data.audit_report.ats_keyword_pillar.score}`;
  document.getElementById('scoreMetrics').textContent = `${data.audit_report.metric_density_pillar.score}`;
  document.getElementById('scoreTone').textContent = `${data.audit_report.human_tone_pillar.score}`;
  document.getElementById('scorePlausibility').textContent = `${data.audit_report.plausibility_pillar.score}`;
  document.getElementById('scorePageBudget').textContent = `${data.audit_report.page_budget_pillar.score}`;

  document.getElementById('timingBadge').textContent =
    `Built in ${data.compilation_time_ms}ms • ${data.page_count} page(s) • ${data.iterations_required} iteration(s)`;

  // Live PDF Iframe preview
  const frame = document.getElementById('pdfFrame');
  const pdfDataUrl = `data:application/pdf;base64,${data.pdf_base64}`;
  frame.src = pdfDataUrl;
  frame.style.display = 'block';

  // Download Link
  const dlBtn = document.getElementById('btnDownloadPdf');
  dlBtn.href = pdfDataUrl;
  document.getElementById('resultActions').style.display = 'flex';

  // Typst source
  document.getElementById('typstSourceCode').textContent = data.typst_markup;
}

function toggleTypstView() {
  const box = document.getElementById('typstViewBox');
  box.style.display = (box.style.display === 'none') ? 'block' : 'none';
}

// Dynamic Prompts State & Configuration
let activePromptStage = 'architect';
let isPromptModified = false;

const PROMPT_STAGE_METADATA = {
  strategist: {
    title: "🧠 Stage 1: Career Strategist System Prompt",
    badge: "Semantic Profile Projection",
    desc: "Directs deep semantic projection of candidate career trajectory into target JD, enforcing Google X-Y-Z formula (>= 70% quantified) and seasoned multi-page career depth."
  },
  architect: {
    title: "📐 Stage 2: Document Architect System Prompt",
    badge: "Typst Vector Designer",
    desc: "Synthesizes compile-ready native Typst markup (.typ) with fluid typography, linear ATS hierarchy, reusable Typst functions, and syntax escaping (e.g. \\@ for emails)."
  },
  critic: {
    title: "⚖️ Stage 3: Quality Critic System Prompt",
    badge: "5-Pillar Rubric Audit",
    desc: "Examines ATS keywords, Google X-Y-Z metric density, anti-cliché tone, plausibility, and formatting, returning strict structured scoring JSON."
  },
  raw: {
    title: "📜 Complete Configuration: prompts.json",
    badge: "Full Schema JSON",
    desc: "Direct view of the complete prompts.json file. Edits made here will update all stages when saved."
  }
};

// Toast Notification Helper
function showToast(message, icon = '✨') {
  const container = document.getElementById('toastContainer');
  if (!container) return;

  const toast = document.createElement('div');
  toast.className = 'toast';
  toast.innerHTML = `<span>${icon}</span><span>${message}</span>`;
  container.appendChild(toast);

  setTimeout(() => {
    toast.style.transition = 'opacity 0.3s ease, transform 0.3s ease';
    toast.style.opacity = '0';
    toast.style.transform = 'translateY(10px)';
    setTimeout(() => toast.remove(), 300);
  }, 3000);
}

// Load Prompts from /api/v1/prompts
async function loadPrompts() {
  try {
    const res = await fetch("/api/v1/prompts", { headers: getAuthHeaders() });
    const json = await res.json();
    if (json.success && json.prompts) {
      currentPromptsData = json.prompts;
      
      // Sync backward-compatible hidden elements
      const s = document.getElementById('promptStrategist');
      const a = document.getElementById('promptArchitect');
      const c = document.getElementById('promptCritic');
      if (s) s.value = json.prompts.strategist?.system_prompt || '';
      if (a) a.value = json.prompts.architect?.system_prompt || '';
      if (c) c.value = json.prompts.critic?.system_prompt || '';

      renderActivePromptStage();
      setPromptModified(false);
    }
  } catch (e) {
    console.error("Error loading prompts:", e);
    showToast("Failed to load prompts: " + e.message, "⚠️");
  }
}

// Switch Active Stage Tab
function switchPromptStage(newStage) {
  if (activePromptStage === newStage) return;

  // Flush current editor into state
  flushCurrentEditorToState();

  activePromptStage = newStage;

  // Update navigation button states
  const btnMap = {
    strategist: 'btnPromptStrategist',
    architect: 'btnPromptArchitect',
    critic: 'btnPromptCritic',
    raw: 'btnPromptRaw'
  };

  document.querySelectorAll('.prompt-stage-btn').forEach(btn => {
    btn.classList.remove('active');
    btn.setAttribute('aria-selected', 'false');
  });

  const activeBtn = document.getElementById(btnMap[newStage]);
  if (activeBtn) {
    activeBtn.classList.add('active');
    activeBtn.setAttribute('aria-selected', 'true');
  }

  renderActivePromptStage();
}

// Render active stage prompt into vertical full editor
function renderActivePromptStage() {
  const meta = PROMPT_STAGE_METADATA[activePromptStage] || PROMPT_STAGE_METADATA.architect;
  const editor = document.getElementById('promptActiveEditor');
  if (!editor) return;

  document.getElementById('promptStageTitle').textContent = meta.title;
  document.getElementById('promptStageBadge').textContent = meta.badge;
  document.getElementById('promptStageDesc').textContent = meta.desc;

  if (activePromptStage === 'raw') {
    editor.value = JSON.stringify(currentPromptsData, null, 2);
  } else {
    editor.value = currentPromptsData[activePromptStage]?.system_prompt || '';
  }

  updatePromptStats();
}

// Flush current editor content into currentPromptsData
function flushCurrentEditorToState() {
  const editor = document.getElementById('promptActiveEditor');
  if (!editor) return;

  const text = editor.value;

  if (activePromptStage === 'raw') {
    try {
      const parsed = JSON.parse(text);
      if (parsed.strategist && parsed.architect && parsed.critic) {
        currentPromptsData = parsed;
      }
    } catch (e) {
      console.warn("Unparseable raw JSON, keeping current parsed state:", e);
    }
  } else {
    if (!currentPromptsData[activePromptStage]) {
      currentPromptsData[activePromptStage] = { system_prompt: '' };
    }
    currentPromptsData[activePromptStage].system_prompt = text;

    // Sync backward compatible hidden element
    const hiddenMap = {
      strategist: 'promptStrategist',
      architect: 'promptArchitect',
      critic: 'promptCritic'
    };
    const hiddenEl = document.getElementById(hiddenMap[activePromptStage]);
    if (hiddenEl) hiddenEl.value = text;
  }
}

// Handle typing input inside vertical editor
function handlePromptInput() {
  setPromptModified(true);
  updatePromptStats();

  // Keep state updated in real time
  const editor = document.getElementById('promptActiveEditor');
  if (editor && activePromptStage !== 'raw') {
    if (!currentPromptsData[activePromptStage]) {
      currentPromptsData[activePromptStage] = { system_prompt: '' };
    }
    currentPromptsData[activePromptStage].system_prompt = editor.value;
  }
}

// Update stats (lines, words, characters)
function updatePromptStats() {
  const editor = document.getElementById('promptActiveEditor');
  const statsEl = document.getElementById('promptStatsText');
  if (!editor || !statsEl) return;

  const val = editor.value;
  const lines = val ? val.split('\n').length : 0;
  const words = val.trim() ? val.trim().split(/\s+/).length : 0;
  const chars = val.length;

  statsEl.textContent = `${lines} line${lines === 1 ? '' : 's'} • ${words} word${words === 1 ? '' : 's'} • ${chars} character${chars === 1 ? '' : 's'}`;
}

// Set status indicator (synced vs modified)
function setPromptModified(modified) {
  isPromptModified = modified;
  const dot = document.getElementById('promptStatusDot');
  const text = document.getElementById('promptStatusText');
  if (!dot || !text) return;

  if (modified) {
    dot.className = 'status-indicator-dot modified';
    text.textContent = 'Unsaved changes (in memory)';
  } else {
    dot.className = 'status-indicator-dot synced';
    text.textContent = 'Synced with prompts.json';
  }
}

// Save prompts to server (prompts.json)
async function savePrompts() {
  flushCurrentEditorToState();

  const btn = document.getElementById('btnSavePrompts');
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = `<span>⏳ Saving...</span>`;
  }

  const payload = {
    prompts: currentPromptsData
  };

  try {
    const res = await fetch("/api/v1/prompts", {
      method: "PUT",
      headers: getAuthHeaders(),
      body: JSON.stringify(payload)
    });
    const json = await res.json();
    if (res.ok && json.success) {
      currentPromptsData = json.prompts;
      setPromptModified(false);
      showToast("Prompts saved successfully to prompts.json!", "💾");
    } else {
      showToast("Validation Error: " + (json.detail ? JSON.stringify(json.detail) : "Save failed"), "⚠️");
    }
  } catch (e) {
    showToast("Error saving prompts: " + e.message, "❌");
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = `<span>💾 Save & Apply Prompts</span>`;
    }
  }
}

// Revert unsaved edits from server
async function reloadPrompts() {
  await loadPrompts();
  showToast("Prompts reloaded from prompts.json", "🔄");
}

// Copy prompt text to clipboard
async function copyActivePrompt() {
  const editor = document.getElementById('promptActiveEditor');
  if (!editor) return;

  try {
    await navigator.clipboard.writeText(editor.value);
    showToast("Prompt copied to clipboard!", "📋");
  } catch (err) {
    editor.select();
    document.execCommand('copy');
    showToast("Prompt copied to clipboard!", "📋");
  }
}

// Toggle Fullscreen View
function togglePromptFullscreen() {
  const card = document.getElementById('promptEditorCard');
  const btn = document.getElementById('btnToggleFullscreen');
  if (!card) return;

  card.classList.toggle('fullscreen');
  const isFull = card.classList.contains('fullscreen');

  if (btn) {
    btn.innerHTML = isFull ? "🗗 Minimize" : "⛶ Fullscreen";
  }

  showToast(isFull ? "Entered full-screen focus mode (Press Esc to exit)" : "Exited full-screen mode", "⛶");
}

// Global escape listener for fullscreen
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') {
    const card = document.getElementById('promptEditorCard');
    if (card && card.classList.contains('fullscreen')) {
      togglePromptFullscreen();
    }
  }
});

// Direct Typst Compiler
async function compileDirectTypst() {
  const markup = document.getElementById('directTypstInput').value.trim();
  if (!markup) {
    alert("Please enter Typst markup (.typ).");
    return;
  }

  try {
    const res = await fetch("/api/v1/compile-typst", {
      method: "POST",
      headers: getAuthHeaders(),
      body: JSON.stringify({ typst_markup: markup })
    });
    const json = await res.json();
    if (!res.ok || !json.success) {
      throw new Error(json.detail || "Compilation failed");
    }

    const pdfUrl = `data:application/pdf;base64,${json.data.pdf_base64}`;
    document.getElementById('directPdfFrame').src = pdfUrl;
    document.getElementById('compilerTimingBadge').textContent =
      `Compiled in ${json.data.compilation_time_ms}ms • ${json.data.page_count} page(s)`;
  } catch (e) {
    alert("Compiler Error: " + e.message);
  }
}

// Models Discovery
async function loadModelsDiscovery() {
  const box = document.getElementById('modelsJsonBox');
  try {
    const res = await fetch("/api/v1/models", { headers: getAuthHeaders() });
    const json = await res.json();
    box.textContent = JSON.stringify(json, null, 2);
  } catch (e) {
    box.textContent = "Error loading models: " + e.message;
  }
}

// Health Check
async function checkHealth() {
  try {
    const res = await fetch("/health");
    const json = await res.json();
    if (json.status === 'ok') {
      document.getElementById('healthStatusText').textContent =
        `Typst ${json.typst_compiler.version} Ready (< 25ms)`;
    }
  } catch (e) {
    document.getElementById('healthStatusText').textContent = "Service Offline";
  }
}

// Initial direct Typst template
document.addEventListener("DOMContentLoaded", () => {
  checkHealth();
  loadSampleProfile();
  loadSampleJd();

  document.getElementById('directTypstInput').value =
`#set page(paper: "us-letter", margin: 1.5cm)
#set text(font: ("Inter", "Helvetica", "Arial"), size: 10pt)

#align(center)[
  #text(size: 16pt, weight: "bold")[Alex Morgan] \\
  #text(size: 9pt, fill: rgb("#475569"))[San Francisco, CA | alex.morgan\\@gmail.com | +1-555-0199]
]

#v(8pt)
#text(size: 11pt, weight: "bold", fill: rgb("#0f172a"))[PROFESSIONAL SUMMARY]
#line(length: 100%, stroke: 0.75pt + rgb("#cbd5e1"))

Senior Systems Engineer with 7+ years of experience architecting high-throughput distributed ledger platforms in Go and Kafka.
`;
});
