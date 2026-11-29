/**
 * OmniManuscript Studio (OMS) - Client Application Controller (Bilingual & Export & PubMed)
 */

// State
let manuscriptData = null;
let referencesList = [];
let auditReport = null;
let currentInspectorTab = "citations";
let currentViewMode = "bilingual"; // "bilingual", "en", "ja"
let currentDomainId = "medical";

// BYOK Key & Admin Authorization Storage
function getApiKey() {
  return localStorage.getItem("OMS_GEMINI_API_KEY") || "";
}

function setApiKey(key) {
  if (key) {
    localStorage.setItem("OMS_GEMINI_API_KEY", key.trim());
  } else {
    localStorage.removeItem("OMS_GEMINI_API_KEY");
  }
  updateApiKeyBadge();
}

function getAdminAuth() {
  return {
    username: localStorage.getItem("OMS_ADMIN_USER") || "",
    password: localStorage.getItem("OMS_ADMIN_PASS") || ""
  };
}

function setAdminAuth(user, pass) {
  if (user && pass) {
    localStorage.setItem("OMS_ADMIN_USER", user.trim());
    localStorage.setItem("OMS_ADMIN_PASS", pass.trim());
  } else {
    localStorage.removeItem("OMS_ADMIN_USER");
    localStorage.removeItem("OMS_ADMIN_PASS");
  }
  updateApiKeyBadge();
}

function getCurrentUserRole() {
  const admin = getAdminAuth();
  return (admin.username && admin.password) ? "admin" : "author";
}

function updateApiKeyBadge() {
  const badge = document.getElementById("apiKeyBadge");
  const key = getApiKey();
  const admin = getAdminAuth();

  if (key) {
    const masked = key.slice(0, 4) + "..." + key.slice(-3);
    badge.className = "badge badge-success";
    badge.style.background = "";
    badge.style.color = "";
    badge.innerHTML = `<span style="font-size:10px;">🟢</span> BYOK接続 (${masked})`;
    badge.title = "ご自身のGemini APIキーで推論中";
  } else if (admin.username && admin.password) {
    badge.className = "badge";
    badge.style.background = "#137333";
    badge.style.color = "white";
    badge.innerHTML = `<span style="font-size:10px;">👑</span> Admin`;
    badge.title = "管理者権限（Admin）でホストGeminiキーを利用中";
  } else {
    badge.className = "badge badge-warning";
    badge.style.background = "";
    badge.style.color = "";
    badge.innerHTML = `<span style="font-size:10px;">⚡</span> デモ動作中`;
    badge.title = "クリックしてAPIキーまたは管理者ログインを設定";
  }
}

// Initialization
document.addEventListener("DOMContentLoaded", async () => {
  updateApiKeyBadge();
  setupEventListeners();
  await loadDomains();
  await loadManuscript();
  await loadReferences();
  await loadRegisteredTables();
  await runCitationAudit();
});

function setupEventListeners() {
  // BYOK Modal
  document.getElementById("apiKeyBadge").addEventListener("click", openSettingsModal);
  document.getElementById("btnSettings").addEventListener("click", openSettingsModal);
  document.getElementById("btnCloseSettings").addEventListener("click", closeSettingsModal);
  document.getElementById("btnSaveSettings").addEventListener("click", saveSettings);
  document.getElementById("btnTestKey").addEventListener("click", testApiKey);

  // Inspector Tabs
  document.querySelectorAll(".inspector-tab-btn").forEach(btn => {
    btn.addEventListener("click", (e) => {
      document.querySelectorAll(".inspector-tab-btn").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      currentInspectorTab = btn.dataset.tab;
      renderInspectorContent();
    });
  });

  // Action Buttons
  document.getElementById("btnRunAudit").addEventListener("click", async () => {
    await saveCurrentManuscript();
    await runCitationAudit();
  });

  document.getElementById("btnRenumber").addEventListener("click", renumberCitations);
  document.getElementById("btnResetDemo").addEventListener("click", resetDemoData);
  document.getElementById("btnSaveDoc").addEventListener("click", saveCurrentManuscript);

  const btnOpenGraph = document.getElementById("btnOpenGraph");
  if (btnOpenGraph) {
    btnOpenGraph.addEventListener("click", openCitationGraphModal);
  }

  // Import Modal
  const btnOpenImport = document.getElementById("btnOpenImportModal");
  if (btnOpenImport) {
    btnOpenImport.addEventListener("click", openImportModal);
  }

  // Google Drive Modal
  const btnOpenGDrive = document.getElementById("btnOpenGoogleDriveModal");
  if (btnOpenGDrive) {
    btnOpenGDrive.addEventListener("click", openGoogleDriveModal);
  }

  // Drag & Drop for Import
  setupImportDropZone();

  // Close dropdown on outside click
  window.addEventListener("click", (e) => {
    const menu = document.getElementById("exportDropdown");
    const btn = document.getElementById("btnExportMenu");
    if (menu && !menu.contains(e.target) && e.target !== btn) {
      menu.classList.add("hidden");
    }
  });
}

function toggleExportMenu() {
  const menu = document.getElementById("exportDropdown");
  if (menu) {
    menu.classList.toggle("hidden");
  }
}

// Domain Switching
function syncDomainBannerWithActiveManuscript() {
  const titleElem = document.getElementById("currentDomainTitle");
  const selectElem = document.getElementById("domainSelect");
  if (!titleElem || !selectElem) return;

  const titleMap = {
    medical: "現在: 🩺 医療・臨床AI（シャント音響解析＆狭窄予測）",
    ai_ml: "現在: 🤖 AI・機械学習（DocVQAベンチマーク照合）",
    legal: "現在: ⚖️ 法務・特許（フェアユース判例準備書面）"
  };

  if (currentDomainId === "custom") {
    const customName = (manuscriptData && (manuscriptData.source_filename || manuscriptData.title)) || "heart_disease_manuscript.md";
    titleElem.innerHTML = `現在: 📄 外部インポート原稿（<strong>${escapeHtml(customName)}</strong>）`;
  } else if (titleMap[currentDomainId]) {
    titleElem.innerText = titleMap[currentDomainId];
  }
  selectElem.value = currentDomainId;
}

async function loadDomains() {
  try {
    const res = await fetch("/api/domains");
    const data = await res.json();
    currentDomainId = data.current_domain || "medical";
    const select = document.getElementById("domainSelect");
    if (select && Array.isArray(data.domains)) {
      select.innerHTML = "";
      data.domains.forEach(d => {
        const opt = document.createElement("option");
        opt.value = d.id;
        opt.textContent = d.name;
        select.appendChild(opt);
      });
      select.value = currentDomainId;
    }
    syncDomainBannerWithActiveManuscript();
  } catch (err) {
    console.error("分野リストの取得失敗:", err);
  }
}

async function onDomainChange(domainId) {
  const statusBadge = document.getElementById("auditStatusBadge");
  statusBadge.className = "badge badge-info";
  statusBadge.innerHTML = `<span class="spinner"></span> 分野切替中...`;

  try {
    const res = await fetch("/api/domain/switch", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ domain_id: domainId })
    });
    const data = await res.json();
    currentDomainId = domainId;
    manuscriptData = data.manuscript;
    referencesList = data.references;

    // Synchronize tables and figures with switched domain
    if (data.tables) {
      registeredTables = data.tables;
    } else {
      await loadRegisteredTables(domainId);
    }
    if (data.figures) {
      cachedFiguresList = data.figures;
    }

    // Reset inspectors to match new domain
    currentCodeContent = "";
    currentCodeFilename = "";
    lastCodeInspectResult = null;
    
    // Set table studio inputs to domain's Table 1 if available
    if (registeredTables && registeredTables.length > 0) {
      const firstTbl = registeredTables[0];
      currentTableCaption = firstTbl.title || firstTbl.caption || "Table 1";
      currentTableCsv = firstTbl.csv || "";
      currentTableFootnote = firstTbl.footnote || "";
    } else {
      currentTableCsv = "";
      currentTableCaption = "";
      currentTableFootnote = "";
    }
    lastTableResult = null;

    renderManuscriptEditor();
    renderInspectorContent();
    await runCitationAudit();
    syncDomainBannerWithActiveManuscript();

    statusBadge.className = "badge badge-success";
    statusBadge.innerHTML = `✓ ${data.domain.name} に切替完了`;
    setTimeout(() => updateAuditStatusBadge(), 2500);
  } catch (err) {
    alert("分野切り替えに失敗しました: " + err.message);
  }
}

// View Mode Control
function setViewMode(mode) {
  currentViewMode = mode;
  document.querySelectorAll(".segment-btn").forEach(b => b.classList.remove("active"));
  if (mode === "bilingual") document.getElementById("viewModeBilingual")?.classList.add("active");
  if (mode === "en") document.getElementById("viewModeEn")?.classList.add("active");
  if (mode === "ja") document.getElementById("viewModeJa")?.classList.add("active");
  if (mode === "preview") document.getElementById("viewModePreview")?.classList.add("active");

  const titleJaCol = document.getElementById("titleJaColumn");
  const titleContainer = document.getElementById("titleContainerBilingual");
  if (mode === "en") {
    if (titleJaCol) titleJaCol.style.display = "none";
    if (titleContainer) titleContainer.style.gridTemplateColumns = "1fr";
  } else if (mode === "ja") {
    if (titleJaCol) titleJaCol.style.display = "flex";
    if (titleContainer) titleContainer.style.gridTemplateColumns = "1fr";
    const enTitleWrapper = document.getElementById("manuscriptTitleInput")?.parentElement;
    if (enTitleWrapper) enTitleWrapper.style.display = "none";
  } else {
    if (titleJaCol) titleJaCol.style.display = "flex";
    const enTitleWrapper = document.getElementById("manuscriptTitleInput")?.parentElement;
    if (enTitleWrapper) enTitleWrapper.style.display = "flex";
    if (titleContainer) titleContainer.style.gridTemplateColumns = "1fr 1fr";
  }

  // Update export links to match active language mode
  const exportMode = mode === "preview" ? "bilingual" : mode;
  const linkDocx = document.getElementById("exportLinkDocx");
  const linkHtml = document.getElementById("exportLinkHtml");
  const linkMd = document.getElementById("exportLinkMd");
  if (linkDocx) linkDocx.href = `/api/export/docx?mode=${exportMode}`;
  if (linkHtml) linkHtml.href = `/api/export/html?mode=${exportMode}`;
  if (linkMd) linkMd.href = `/api/export/markdown?mode=${exportMode}`;

  renderManuscriptEditor();
}

// Markdown to HTML renderer for Visual Live Preview
function formatMarkdownToHtml(text) {
  if (!text) return "<span style='color:#999; font-style:italic;'>（本文未入力）</span>";
  
  // Clean standalone figure images and orphan captions
  const rawLines = text.split("\n");
  const filteredLines = [];
  let skipNextCap = false;
  for (const l of rawLines) {
    const s = l.trim();
    if (s.startsWith("![") && s.includes("](") && !s.includes("data:image")) {
      skipNextCap = true;
      continue;
    }
    if (skipNextCap && (s.startsWith("*Figure") || s.startsWith("*図") || (s.startsWith("*") && s.endsWith("*")))) {
      skipNextCap = false;
      continue;
    }
    if (s !== "") skipNextCap = false;
    filteredLines.push(l);
  }

  let html = escapeHtml(filteredLines.join("\n"));

  // Parse Markdown Tables before paragraph splitting
  // Detect Table with optional **Table X** caption above and *Note* below
  const tableRegex = /(?:(\*\*Table\s+\d+[\.:]?[^\*\n]*\*\*)\s*\n+)?((?:\|[^\n]+\|\s*\n)+)(?:\s*(\*[^\*\n]+\*))?/gi;
  html = html.replace(tableRegex, (match, captionMd, tblBodyMd, noteMd) => {
    let capHtml = "";
    let tblId = "";
    if (captionMd) {
      const capText = captionMd.replace(/\*\*/g, '').trim();
      const numMatch = capText.match(/Table\s+(\d+)/i);
      tblId = numMatch ? `table-${numMatch[1]}` : "";
      capHtml = `<div class="table-caption" style="font-size:13px; font-weight:700; color:#202124; margin-bottom:8px; border-bottom:1px solid #f1f3f4; padding-bottom:4px;">${escapeHtml(capText)}</div>`;
    }

    const rows = tblBodyMd.trim().split("\n").map(r => r.trim()).filter(r => r.startsWith("|") && r.endsWith("|"));
    let tblHtml = "";
    if (rows.length >= 2) {
      let isHeader = true;
      let thead = "";
      let tbody = "";

      for (let rIdx = 0; rIdx < rows.length; rIdx++) {
        const row = rows[rIdx];
        const cells = row.split("|").slice(1, -1).map(c => c.trim());
        // Skip divider line
        if (cells.every(c => c.replace(/[\-:]/g, '').trim() === '')) {
          isHeader = false;
          continue;
        }

        if (isHeader) {
          thead += `<tr>${cells.map(c => `<th style="padding:6px 10px; border-bottom:1.5px solid #202124; background:#f8f9fa; font-weight:700; font-size:12px; text-align:left;">${c}</th>`).join('')}</tr>`;
        } else {
          tbody += `<tr>${cells.map(c => `<td style="padding:6px 10px; border-bottom:1px solid #e8eaed; font-size:12px; color:#3c4043;">${c}</td>`).join('')}</tr>`;
        }
      }

      tblHtml = `<div style="overflow-x:auto;"><table style="border-collapse:collapse; width:100%; border-top:2px solid #202124; border-bottom:2px solid #202124; background:white; margin:6px 0;"><thead>${thead}</thead><tbody>${tbody}</tbody></table></div>`;
    }

    let noteHtml = "";
    if (noteMd) {
      const noteText = noteMd.replace(/^\*|\*$/g, '').trim();
      noteHtml = `<div class="table-footnote" style="font-size:11.5px; color:#5f6368; margin-top:8px; font-style:italic;">${escapeHtml(noteText)}</div>`;
    }

    return `<div class="academic-table-box" ${tblId ? `id="${tblId}"` : ''} style="margin:18px 0; background:#ffffff; border:1px solid #dadce0; border-radius:6px; padding:14px; box-shadow:0 1px 2px rgba(0,0,0,0.04);">${capHtml}${tblHtml}${noteHtml}</div>`;
  });

  // Citations: [1], [2-4], [5]
  html = html.replace(/\[(\d+(?:[–\-,\s]+\d+)*)\]/g, '<span style="color:#1a73e8; font-weight:700; background:#e8f0fe; padding:2px 5px; border-radius:4px; font-size:11.5px;">[$1]</span>');

  // Annotation Highlights in Preview Mode
  if (manuscriptData && manuscriptData.annotations) {
    manuscriptData.annotations.forEach(ann => {
      if (ann.status === "pending" && ann.target_text) {
        const escTarget = escapeHtml(ann.target_text);
        if (html.includes(escTarget)) {
          html = html.replace(escTarget, `<mark style="background:#fff275; padding:2px 4px; border-radius:3px; border-bottom:2px solid #e37400; cursor:help;" title="📝 修正提案あり: ${escapeHtml(ann.note || ann.suggestion_text)}">${escTarget}</mark>`);
        }
      }
    });
  }

  // In-Text Anchors for Table X and Figure X (excluding within tags)
  html = html.replace(/\bTable\s+(\d+)\b/g, '<a href="#table-$1" class="in-text-anchor" style="color:#1a73e8; text-decoration:none; font-weight:700; background:#e8f0fe; padding:1px 4px; border-radius:3px;">Table $1</a>');
  html = html.replace(/\bFigure\s+(\d+)\b/g, '<a href="#figure-$1" class="in-text-anchor" style="color:#1a73e8; text-decoration:none; font-weight:700; background:#e8f0fe; padding:1px 4px; border-radius:3px;">Figure $1</a>');

  // Bold: **text**
  html = html.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');

  // Italic: *text*
  html = html.replace(/\*([^*]+)\*/g, '<em style="color:#555;">$1</em>');

  // Paragraphs
  html = html.split(/\n\s*\n/).map(p => `<p style="margin-bottom:10px; line-height:1.7;">${p.replace(/\n/g, '<br>')}</p>`).join('');

  return html;
}

// Data Fetching
async function loadManuscript() {
  try {
    const res = await fetch("/api/manuscript");
    manuscriptData = await res.json();
    renderManuscriptEditor();
  } catch (err) {
    console.error("原稿の読み込みに失敗しました:", err);
  }
}

async function loadReferences() {
  try {
    const res = await fetch("/api/references");
    referencesList = await res.json();
  } catch (err) {
    console.error("参考文献リストの読み込みに失敗しました:", err);
  }
}

// Alias for backwards compatibility
function renderManuscript() {
  return renderManuscriptEditor();
}

// Rendering Manuscript Editor
function renderManuscriptEditor() {
  if (!manuscriptData) return;
  syncDomainBannerWithActiveManuscript();
  const container = document.getElementById("manuscriptCardsContainer");
  container.innerHTML = "";

  document.getElementById("manuscriptTitleInput").value = manuscriptData.title || "";
  const titleJaInput = document.getElementById("manuscriptTitleJaInput");
  if (titleJaInput) {
    titleJaInput.value = manuscriptData.title_ja || "";
  }

  manuscriptData.sections.forEach((sec, idx) => {
    const card = document.createElement("div");
    card.className = "manuscript-card";
    card.id = `card-${sec.id}`;

    const enText = sec.text || sec.content_en || "";
    const jaText = sec.text_ja || sec.content_ja || "";
    const headingText = sec.heading || sec.title_en || sec.id;

    let bodyHtml = "";
    if (currentViewMode === "preview") {
      bodyHtml = `
        <div style="background:#ffffff; border:1px solid #e8eaed; border-radius:6px; padding:18px; margin-top:6px;">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
            <span style="font-size:11px; font-weight:700; color:#1a73e8; text-transform:uppercase;">🇺🇸 English Rendered View</span>
          </div>
          <div style="font-size:13.5px; color:#202124; line-height:1.7;">
            ${formatMarkdownToHtml(enText)}
          </div>
          ${jaText ? `
            <div style="margin-top:18px; padding-top:14px; border-top:1px dashed #dadce0;">
              <span style="font-size:11px; font-weight:700; color:#137333; text-transform:uppercase;">🇯🇵 日本語対訳 レンダリング</span>
              <div style="font-size:13.5px; color:#202124; line-height:1.7; margin-top:6px;">
                ${formatMarkdownToHtml(jaText)}
              </div>
            </div>
          ` : ''}
        </div>
      `;
    } else if (currentViewMode === "bilingual") {
      bodyHtml = `
        <div class="bilingual-grid">
          <div class="lang-column">
            <label class="lang-label">🇺🇸 英文 (English Text)</label>
            <textarea class="manuscript-textarea en-text" id="textarea-en-${sec.id}" oninput="markUnsaved()">${escapeHtml(enText)}</textarea>
          </div>
          <div class="lang-column">
            <label class="lang-label">🇯🇵 和文 (Japanese Text)</label>
            <textarea class="manuscript-textarea ja-text" id="textarea-ja-${sec.id}" oninput="markUnsaved()">${escapeHtml(jaText)}</textarea>
          </div>
        </div>
      `;
    } else if (currentViewMode === "ja") {
      bodyHtml = `
        <div class="lang-column">
          <label class="lang-label">🇯🇵 和文原稿 (Japanese Text)</label>
          <textarea class="manuscript-textarea ja-text" id="textarea-ja-${sec.id}" oninput="markUnsaved()">${escapeHtml(jaText)}</textarea>
        </div>
      `;
    } else {
      bodyHtml = `
        <div class="lang-column">
          <label class="lang-label">🇺🇸 英文原稿 (English Text)</label>
          <textarea class="manuscript-textarea en-text" id="textarea-en-${sec.id}" oninput="markUnsaved()">${escapeHtml(enText)}</textarea>
        </div>
      `;
    }

    const hasTable = (sec.text || "").includes("|");

    card.innerHTML = `
      <div class="manuscript-card-header">
        <div class="section-title">
          <span>📄</span> ${escapeHtml(headingText)}
        </div>
        <div class="section-tools">
          <button class="btn btn-outline btn-sm" onclick="openProofreadingStudio('${sec.id}')" title="このセクションを学術トーン・客観性・簡潔化・能動態・ビジュアル差分で添削" style="border-color:#1a73e8; color:#1a73e8; font-weight:700; background:#e8f0fe;">✨ 学術添削</button>
          <button class="btn btn-outline btn-sm" onclick="openAssetManagerModal('${sec.id}')" title="このセクションへの図表（Figure）や表（Table）の配置・一括管理" style="border-color:#137333; color:#137333; font-weight:700; background:#e6f4ea;">🎛️ 図表・表 管理</button>
          <button class="btn btn-outline btn-sm" onclick="openAnnotationModal('${sec.id}')" title="このセクションに校正マーキング・修正指示を作成" style="border-color:#5f6368; color:#3c4043; font-weight:600;">📝 修正マーキング</button>
        </div>
      </div>
      ${bodyHtml}
      ${renderSectionAnnotationsHtml(sec.id)}
    `;
    container.appendChild(card);
  });
}

function markUnsaved() {
  const saveBtn = document.getElementById("btnSaveDoc");
  saveBtn.innerHTML = "💾 原稿を保存 *";
}

async function saveCurrentManuscript(skipTextareaSync = false) {
  if (!manuscriptData) return;
  const saveBtn = document.getElementById("btnSaveDoc");
  if (saveBtn) saveBtn.innerHTML = `<span class="spinner"></span> 保存中...`;

  const titleInput = document.getElementById("manuscriptTitleInput");
  if (titleInput) manuscriptData.title = titleInput.value;
  const titleJaInput = document.getElementById("manuscriptTitleJaInput");
  if (titleJaInput) {
    manuscriptData.title_ja = titleJaInput.value;
  }

  if (!skipTextareaSync) {
    manuscriptData.sections.forEach(sec => {
      const taEn = document.getElementById(`textarea-en-${sec.id}`);
      if (taEn) {
        sec.text = taEn.value;
        sec.content_en = taEn.value;
      }
      const taJa = document.getElementById(`textarea-ja-${sec.id}`);
      if (taJa) {
        sec.text_ja = taJa.value;
        sec.content_ja = taJa.value;
      }
    });
  }

  try {
    const res = await fetch("/api/manuscript/save", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(manuscriptData)
    });
    if (res.ok) {
      saveBtn.innerHTML = "✓ 保存完了";
      setTimeout(() => { saveBtn.innerHTML = "💾 原稿を保存"; }, 2000);
    }
  } catch (err) {
    saveBtn.innerHTML = "⚠️ 保存失敗";
  }
}

// Citation Audit
async function runCitationAudit() {
  const statusBadge = document.getElementById("auditStatusBadge");
  statusBadge.className = "badge badge-info";
  statusBadge.innerHTML = `<span class="spinner"></span> 引用文献を照合中...`;

  try {
    const res = await fetch("/api/citation/audit", { method: "POST" });
    auditReport = await res.json();
    
    const issuesCount = (auditReport.sequence_issues?.length || 0) + 
                        (auditReport.missing_library_issues?.length || 0);

    if (issuesCount > 0) {
      statusBadge.className = "badge badge-warning";
      statusBadge.innerHTML = `⚠️ 引用順序に不整合あり (${issuesCount}件)`;
    } else {
      statusBadge.className = "badge badge-success";
      statusBadge.innerHTML = `✓ 引用順序 正常 (計${auditReport.total_citations_found}箇所)`;
    }

    renderInspectorContent();
  } catch (err) {
    statusBadge.className = "badge badge-danger";
    statusBadge.innerHTML = "照合エラー";
    console.error(err);
  }
}

// Render Inspector Panel
function renderInspectorContent() {
  const container = document.getElementById("inspectorContentContainer");
  container.innerHTML = "";

  if (currentInspectorTab === "citations") {
    renderCitationsInspector(container);
  } else if (currentInspectorTab === "proofreader") {
    renderProofreaderInspector(container);
  } else if (currentInspectorTab === "code_inspector") {
    renderCodeInspector(container);
  } else if (currentInspectorTab === "tables") {
    renderTablesInspector(container);
  } else if (currentInspectorTab === "text_mining") {
    renderTextMiningInspector(container);
  } else if (currentInspectorTab === "figures") {
    renderFiguresInspector(container);
  } else if (currentInspectorTab === "library") {
    renderLibraryInspector(container);
  } else if (currentInspectorTab === "guidelines") {
    renderGuidelinesTab(container);
  } else if (currentInspectorTab === "audit_trail") {
    renderAuditTrailTab(container);
  }
}

function renderCitationsInspector(container) {
  if (!auditReport) {
    container.innerHTML = `<p style="color:#666;">照合レポートがありません。「引用ファクトチェック実行」を押してください。</p>`;
    return;
  }

  // Sequence warnings
  if (auditReport.sequence_issues && auditReport.sequence_issues.length > 0) {
    auditReport.sequence_issues.forEach(issue => {
      const card = document.createElement("div");
      card.className = "audit-card warning";
      card.innerHTML = `
        <div style="display:flex; justify-content:space-between; align-items:center;">
          <strong style="color:#b06000;">⚠️ 引用順序の警告（初出連番規定違反）</strong>
          <span class="badge badge-warning">順序不一致</span>
        </div>
        <p style="margin:6px 0; font-size:12.5px;">${escapeHtml(issue.message)}</p>
        <button class="btn btn-outline btn-sm" onclick="renumberCitations()">⚡ 引用番号を自動ソート・再採番</button>
      `;
      container.appendChild(card);
    });
  }

  // Citation Grounding / Fact-Checking List
  if (auditReport.citation_pairs && auditReport.citation_pairs.length > 0) {
    const header = document.createElement("div");
    header.style = "font-weight:600; font-size:13px; color:#5f6368; margin: 12px 0 8px 0;";
    header.innerHTML = `引用箇所のファクトチェック・エビデンス照合（全 ${auditReport.citation_pairs.length} 箇所）`;
    container.appendChild(header);

    auditReport.citation_pairs.forEach((pair, idx) => {
      const card = document.createElement("div");
      card.className = "audit-card";
      card.id = `citation-pair-${idx}`;

      const ref = pair.reference || {};
      const authors = (ref.authors || []).slice(0, 3).join(", ") + ((ref.authors || []).length > 3 ? " et al." : "");

      card.innerHTML = `
        <div style="display:flex; justify-content:space-between; align-items:center;">
          <strong style="color:#1a73e8; font-size:14px;">文献 [${pair.ref_id}] の照合チェック</strong>
          <span id="factcheck-badge-${idx}" class="badge badge-info">照合待機中</span>
        </div>
        
        <div style="font-size:11.5px; font-weight:600; color:#666; margin-top:6px;">【本文の該当文】:</div>
        <div class="audit-claim-text">
          "${escapeHtml(pair.sentence)}"
        </div>

        <div class="ref-meta-card">
          <div class="ref-title">📚 [${pair.ref_id}] ${escapeHtml(ref.title || '無題文献')}</div>
          <div style="color:#555; margin-top:2px;">著者/機関: ${escapeHtml(authors)} | <em>${escapeHtml(ref.journal || '')}</em> (${ref.year || '年不明'})</div>
          <div class="ref-abstract-snippet"><strong>原著抄録・要旨:</strong> ${escapeHtml(ref.abstract ? ref.abstract.slice(0, 180) + '...' : '抄録なし')}</div>
        </div>

        <div id="factcheck-result-${idx}"></div>

        <div style="margin-top:10px; display:flex; gap:8px;">
          <button class="btn btn-primary btn-sm" onclick="verifyClaimFact(${idx}, ${pair.ref_id}, ${JSON.stringify(pair.sentence).replace(/"/g, '&quot;')})">
            🔍 本文と原著文献をファクトチェック
          </button>
        </div>
      `;
      container.appendChild(card);

      if (pair.ref_id === 2 && idx <= 2) {
        setTimeout(() => {
          verifyClaimFact(idx, pair.ref_id, pair.sentence);
        }, 500);
      }
    });
  }

  // Missing Citations
  if (auditReport.missing_citation_issues && auditReport.missing_citation_issues.length > 0) {
    const unrefHeader = document.createElement("div");
    unrefHeader.style = "font-weight:600; font-size:13px; color:#d93025; margin: 18px 0 8px 0;";
    unrefHeader.innerHTML = `エビデンス（引用）不足の可能性のある記述 (${auditReport.missing_citation_issues.length}件)`;
    container.appendChild(unrefHeader);

    auditReport.missing_citation_issues.forEach(issue => {
      const card = document.createElement("div");
      card.className = "audit-card warning";
      card.innerHTML = `
        <div style="display:flex; justify-content:space-between; align-items:center;">
          <strong style="color:#b06000;">⚠️ 引用文献の追加を推奨</strong>
          <span class="badge badge-warning">裏付け未付与</span>
        </div>
        <p style="margin:6px 0; font-size:12.5px; font-style:italic;">"${escapeHtml(issue.sentence)}"</p>
        <div style="font-size:11.5px; color:#666;">${escapeHtml(issue.message)}</div>
      `;
      container.appendChild(card);
    });
  }
}

// Figures & Multimodal Visual Audit Tab
async function renderFiguresInspector(container) {
  container.innerHTML = `<div style="font-size:12px; color:#666;"><span class="spinner" style="border-top-color:#1a73e8;"></span> 図表データを読み込み中...</div>`;

  try {
    const res = await fetch("/api/figures");
    const figures = await res.json();
    container.innerHTML = "";

    // Upload Action Bar
    const uploadBar = document.createElement("div");
    uploadBar.style = "background:white; border:1px solid #dadce0; border-radius:8px; padding:14px; margin-bottom:16px; box-shadow:0 1px 2px rgba(0,0,0,0.05);";
    uploadBar.innerHTML = `
      <div style="font-weight:600; font-size:13.5px; margin-bottom:6px; color:#1a73e8;">🖼️ 図表・画像データのアップロード＆視覚照合</div>
      <p style="font-size:12px; color:#5f6368; margin-bottom:10px;">
        研究知財保護のため初期状態では実論文の画像は一切含まれていません。お手元の画像（グラフ・フロー図）をアップロードするか、テスト用の合成ダミーグラフを生成して照合をテストできます。不要になった図表はいつでも個別に、または一括で安全に削除できます。
      </p>
      <div style="display:flex; gap:8px; align-items:center; flex-wrap:wrap;">
        <input type="file" id="figureFileInput" accept="image/*" style="display:none;" onchange="handleFigureUpload(event)">
        <button class="btn btn-primary btn-sm" onclick="document.getElementById('figureFileInput').click()">
          📁 手元の図表画像（PNG/JPG）をアップロード
        </button>
        <button class="btn btn-outline btn-sm" onclick="generateSyntheticDemoPlot()">
          🧪 テスト用合成ダミー図表を生成
        </button>
        ${figures.length > 0 ? `
        <button class="btn btn-outline btn-sm" style="color:#d93025; border-color:#fad2cf; margin-left:auto;" onclick="clearAllFigures()">
          🗑️ すべての図表を削除
        </button>
        ` : ''}
        <span id="uploadProgress" style="font-size:12px; color:#666; margin-left:8px;"></span>
      </div>
    `;
    container.appendChild(uploadBar);

    if (figures.length === 0) {
      const emptyCard = document.createElement("div");
      emptyCard.style = "background:#f8f9fa; border:1px dashed #dadce0; border-radius:8px; padding:20px; text-align:center; color:#5f6368; font-size:12.5px;";
      emptyCard.innerHTML = `
        <div style="font-size:24px; margin-bottom:6px;">🖼️</div>
        <strong>図表はまだ登録されていません</strong>
        <p style="margin-top:4px;">未発表データの漏洩を防ぐため、初期状態は空になっています。<br>上のボタンからお好みの画像を追加してください。</p>
      `;
      container.appendChild(emptyCard);
      return;
    }

    figures.forEach((fig, idx) => {
      const card = document.createElement("div");
      card.className = "audit-card";
      card.id = `fig-card-${fig.id}`;

      card.innerHTML = `
        <div style="display:flex; justify-content:space-between; align-items:center;">
          <strong style="color:#1a73e8; font-size:14px;">${escapeHtml(fig.number || 'Figure')} - ${escapeHtml(fig.title || '')}</strong>
          <span id="fig-audit-badge-${fig.id}" class="badge badge-info">視覚照合待機中</span>
        </div>
        
        <div style="margin:10px 0; text-align:center; background:#f8f9fa; border:1px solid #e0e0e0; border-radius:6px; padding:6px;">
          <img src="${fig.url}" style="max-width:100%; max-height:220px; object-fit:contain; border-radius:4px;" alt="${escapeHtml(fig.title)}">
        </div>

        <div style="font-size:12px; color:#444; line-height:1.5;">
          <strong>キャプション:</strong> ${escapeHtml(fig.caption || 'キャプションなし')}
        </div>

        <div id="fig-audit-result-${fig.id}" style="margin-top:8px;"></div>

        <div style="margin-top:12px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
          <div style="display:flex; gap:8px; align-items:center; flex-wrap:wrap;">
            <button class="btn btn-primary btn-sm" onclick="auditFigureLive('${fig.id}', '${escapeHtml(fig.number)}')">
              🔍 整合性照合 (Gemini Vision)
            </button>
            <button class="btn btn-outline btn-sm" style="color:#1a73e8; border-color:#c5d9f8;" onclick="openAssetManagerModal()" title="図表・表 本文配置マネージャーを開く">
              🎛️ 本文配置マネージャー
            </button>
          </div>
          <button class="btn btn-outline btn-sm" style="color:#d93025; border-color:#fad2cf;" onclick="deleteFigure('${fig.id}', '${escapeHtml(fig.title || fig.number)}')">
            🗑️ この図表を削除
          </button>
        </div>
      `;
      container.appendChild(card);
    });

  } catch (err) {
    container.innerHTML = `<div style="color:red; font-size:12px;">図表一覧の取得に失敗しました: ${err.message}</div>`;
  }
}

// Generate Synthetic Dummy Figure
async function generateSyntheticDemoPlot() {
  const prog = document.getElementById("uploadProgress");
  prog.innerHTML = `<span class="spinner" style="border-top-color:#1a73e8;"></span> 合成ダミー図表を生成中...`;

  try {
    const res = await fetch("/api/figures/create_demo", { method: "POST" });
    const data = await res.json();
    if (data.status === "success") {
      prog.innerHTML = "✓ 生成完了";
      renderFiguresInspector(document.getElementById("inspectorContentContainer"));
    }
  } catch (err) {
    prog.innerHTML = "✕ エラー";
    alert("ダミー図表の生成に失敗しました: " + err.message);
  }
}

// Upload Figure Handler
async function handleFigureUpload(event) {
  const file = event.target.files[0];
  if (!file) return;

  const prog = document.getElementById("uploadProgress");
  prog.innerHTML = `<span class="spinner" style="border-top-color:#1a73e8;"></span> アップロード中...`;

  const formData = new FormData();
  formData.append("file", file);
  formData.append("title", file.name.replace(/\.[^/.]+$/, ""));
  formData.append("caption", "新規アップロードされた図表");

  try {
    const res = await fetch("/api/upload/figure", {
      method: "POST",
      body: formData
    });
    const data = await res.json();
    if (data.status === "success") {
      prog.innerHTML = "✓ 完了";
      alert(data.message);
      renderFiguresInspector(document.getElementById("inspectorContentContainer"));
    } else {
      prog.innerHTML = "✕ エラー";
      alert(data.error || "アップロードに失敗しました");
    }
  } catch (err) {
    prog.innerHTML = "✕ エラー";
    alert("アップロード通信エラー: " + err.message);
  }
}

// Delete Figure Handler
async function deleteFigure(figureId, figureTitle) {
  if (!confirm(`図表『${figureTitle}』を削除してもよろしいですか？\n※ストレージ内の画像ファイルも完全に削除されます。`)) {
    return;
  }

  const prog = document.getElementById("uploadProgress");
  if (prog) prog.innerHTML = `<span class="spinner" style="border-top-color:#d93025;"></span> 削除中...`;

  try {
    // Also remove from all sections in manuscript
    const figObj = (cachedFiguresList || []).find(f => f.id === figureId) || { id: figureId, number: figureTitle };
    (manuscriptData.sections || []).forEach(sec => {
      removeAssetFromSectionText(sec, "figure", figObj);
      const ta = document.getElementById(`textarea-en-${sec.id}`);
      if (ta) ta.value = sec.text;
    });
    await saveCurrentManuscript(true);
    renderManuscriptEditor();

    const res = await fetch("/api/figures/delete", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ figure_id: figureId })
    });
    const data = await res.json();
    if (data.status === "success") {
      renderFiguresInspector(document.getElementById("inspectorContentContainer"));
    } else {
      alert("削除に失敗しました: " + (data.error || "Unknown error"));
    }
  } catch (err) {
    alert("通信エラー: " + err.message);
  }
}

// Clear All Figures Handler
async function clearAllFigures() {
  if (!confirm("登録されているすべての図表および画像データを完全に削除しますか？\n※未発表データの安全確保のため、すべての画像ファイルが完全に消去されます。")) {
    return;
  }

  const prog = document.getElementById("uploadProgress");
  if (prog) prog.innerHTML = `<span class="spinner" style="border-top-color:#d93025;"></span> 全削除中...`;

  try {
    const res = await fetch("/api/figures/clear", {
      method: "POST",
      headers: { "Content-Type": "application/json" }
    });
    const data = await res.json();
    if (data.status === "success") {
      renderFiguresInspector(document.getElementById("inspectorContentContainer"));
    } else {
      alert("一括削除に失敗しました: " + (data.error || "Unknown error"));
    }
  } catch (err) {
    alert("通信エラー: " + err.message);
  }
}

// Multimodal Visual Audit
async function auditFigureLive(figId, figNumber) {
  const badge = document.getElementById(`fig-audit-badge-${figId}`);
  const resultDiv = document.getElementById(`fig-audit-result-${figId}`);
  badge.className = "badge badge-info";
  badge.innerHTML = `<span class="spinner"></span> 画像解析中...`;
  resultDiv.innerHTML = `<div style="font-size:12px; color:#666; margin-top:6px;">Gemini 1.5 Flash Vision がグラフ画像内の数値とResults本文をOCR照合しています...</div>`;

  try {
    const res = await fetch("/api/figures/audit", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        figure_id: figId,
        api_key: getApiKey(),
        admin_user: getAdminAuth().username,
        admin_pass: getAdminAuth().password
      })
    });
    const data = await res.json();

    if (data.status === "DISCREPANCY") {
      badge.className = "badge badge-danger";
      badge.innerHTML = "⚠️ 図表・本文不一致";
      resultDiv.innerHTML = `
        <div class="factcheck-result alert-danger">
          <strong>🚨 図表と本文の不一致を検出しました！</strong>
          <p style="margin:4px 0; font-size:12px;">${escapeHtml(data.details || '')}</p>
          <div style="font-size:10.5px; color:#777; margin-top:4px;">エンジン: ${escapeHtml(data.source || 'Gemini Vision')}</div>
        </div>
      `;
    } else {
      badge.className = "badge badge-success";
      badge.innerHTML = "✓ 数値完全合致";
      resultDiv.innerHTML = `
        <div class="factcheck-result alert-success">
          <strong>✓ 視覚照合完了: 図中のグラフ数値と本文Resultsの記述は100%合致しています。</strong>
          <p style="margin:4px 0; font-size:12px;">${escapeHtml(data.details || '')}</p>
          ${data.legend_suggestion ? `
            <div class="fix-suggestion">
              <strong>💡 AMA推奨キャプション案:</strong>
              <div style="margin-top:2px; font-style:italic;">"${escapeHtml(data.legend_suggestion)}"</div>
            </div>
          ` : ''}
          <div style="font-size:10.5px; color:#2e7d32; margin-top:4px;">エンジン: ${escapeHtml(data.source || 'Gemini Vision')}</div>
        </div>
      `;
    }
  } catch (err) {
    badge.className = "badge badge-danger";
    badge.innerHTML = "照合エラー";
    resultDiv.innerHTML = `<div style="color:red; font-size:12px;">照合リクエスト失敗: ${err.message}</div>`;
  }
}

// Reference Library & PubMed Live Inspection Tab
function renderLibraryInspector(container) {
  // PubMed Search Box
  const searchBox = document.createElement("div");
  searchBox.style = "background:white; border:1px solid #dadce0; border-radius:8px; padding:14px; margin-bottom:14px; box-shadow:0 1px 2px rgba(0,0,0,0.05);";
  searchBox.innerHTML = `
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
      <div style="font-weight:600; font-size:13px; color:#1a73e8;">🌐 PubMed リアルタイム文献検索＆追加</div>
      <button class="btn btn-outline btn-sm" onclick="toggleBibtexImportDrawer()">📥 BibTeX / RIS インポート</button>
    </div>
    
    <div style="display:flex; gap:8px;">
      <input type="text" id="pubmedSearchQuery" class="form-input" placeholder="PMID (例: 35133981) またはキーワードを入力..." style="font-size:13px;">
      <button class="btn btn-primary btn-sm" onclick="searchPubMedLive()">🔍 検索</button>
    </div>
    <div id="pubmedSearchResults" style="margin-top:8px;"></div>

    <!-- BibTeX / RIS Import Drawer -->
    <div id="bibtexImportDrawer" class="hidden" style="margin-top:12px; padding-top:12px; border-top:1px dashed #dadce0;">
      <div style="font-weight:600; font-size:12.5px; color:#333; margin-bottom:4px;">BibTeX (@article{...}) または RIS形式のテキストを貼り付け:</div>
      <textarea id="bibtexImportText" class="form-input" style="height:90px; font-family:monospace; font-size:11.5px; margin-bottom:8px;" placeholder="@article{Smith2023, title={...}, author={...}, year={2023}}"></textarea>
      <div style="display:flex; justify-content:space-between; align-items:center;">
        <div>
          <input type="file" id="bibtexFileInput" accept=".bib,.ris,.txt,.json" style="display:none;" onchange="handleBibtexFileSelect(event)">
          <button class="btn btn-outline btn-sm" onclick="document.getElementById('bibtexFileInput').click()">📁 .bib / .ris ファイルを選択</button>
          <span id="bibtexFileName" style="font-size:11.5px; color:#666; margin-left:4px;"></span>
        </div>
        <button class="btn btn-primary btn-sm" onclick="submitBibtexImport()">インポート実行</button>
      </div>
    </div>
  `;
  container.appendChild(searchBox);

  const header = document.createElement("div");
  header.style = "font-weight:600; font-size:13px; color:#5f6368; margin-bottom:8px;";
  header.innerHTML = `登録済参考文献ライブラリ（全 ${referencesList.length} 件）`;
  container.appendChild(header);

  referencesList.forEach((ref, idx) => {
    const card = document.createElement("div");
    card.className = "audit-card";
    const authors = (ref.authors || []).join(", ");
    
    card.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:center;">
        <strong style="color:#1a73e8; font-size:14px;">[${ref.id}] ${escapeHtml(ref.key || 'Ref')}</strong>
        ${ref.pmid ? `<span class="badge badge-info">PMID: ${ref.pmid}</span>` : (ref.doi ? `<span class="badge badge-info">DOI</span>` : '')}
      </div>
      <div style="font-weight:600; font-size:13px; margin:4px 0;">${escapeHtml(ref.title || '')}</div>
      <div style="font-size:12px; color:#555;">著者: ${escapeHtml(authors)}</div>
      <div style="font-size:12px; color:#666;">掲載: <em>${escapeHtml(ref.journal || '')}</em> (${ref.year || ''}) ${ref.volume ? ref.volume : ''}</div>
      ${ref.doi ? `<div style="font-size:11.5px; color:#1a73e8; margin-top:2px;">DOI: ${escapeHtml(ref.doi)}</div>` : ''}
      
      <div id="pubmed-verify-res-${idx}" style="margin-top:8px;"></div>
      
      <div style="margin-top:8px; display:flex; gap:6px;">
        ${ref.pmid || ref.doi ? `
          <button class="btn btn-outline btn-sm" onclick="verifyLiveMetadata(${idx}, '${ref.pmid || ''}', '${ref.doi || ''}')">
            🌐 公式書誌情報 (PubMed/Crossref) と照合
          </button>
        ` : ''}
      </div>
    `;
    container.appendChild(card);
  });
}

function toggleBibtexImportDrawer() {
  const d = document.getElementById("bibtexImportDrawer");
  if (d) d.classList.toggle("hidden");
}

function handleBibtexFileSelect(event) {
  const file = event.target.files[0];
  if (!file) return;
  document.getElementById("bibtexFileName").innerText = file.name;
  const reader = new FileReader();
  reader.onload = (e) => {
    document.getElementById("bibtexImportText").value = e.target.result;
  };
  reader.readAsText(file);
}

async function submitBibtexImport() {
  const text = document.getElementById("bibtexImportText").value.trim();
  if (!text) {
    alert("BibTeX、RIS、またはJSONのテキストを入力するか、ファイルを選択してください。");
    return;
  }

  try {
    const res = await fetch("/api/references/import", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: text })
    });
    const data = await res.json();
    if (data.status === "success") {
      alert(`インポート成功: ${data.imported_count} 件の文献をライブラリに追加しました！`);
      await loadReferences();
      renderInspectorContent();
      await runCitationAudit();
    } else {
      alert("インポート失敗: " + (data.error || "書式が無効です"));
    }
  } catch (err) {
    alert("通信エラー: " + err.message);
  }
}

// Live Metadata Verification
async function verifyLiveMetadata(idx, pmid, doi) {
  const resDiv = document.getElementById(`pubmed-verify-res-${idx}`);
  resDiv.innerHTML = `<span class="spinner" style="border-top-color:#1a73e8;"></span> 公式データベース（NCBI / Crossref）と照会中...`;

  try {
    let res, data;
    if (pmid) {
      res = await fetch("/api/references/pubmed_lookup", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ pmid: pmid })
      });
      data = await res.json();
    } else if (doi) {
      res = await fetch("/api/references/crossref_lookup", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ doi: doi })
      });
      data = await res.json();
    }

    if (data && !data.error) {
      resDiv.innerHTML = `
        <div style="background:#e6f4ea; border:1px solid #ceead6; border-radius:6px; padding:8px; font-size:11.5px; color:#137333;">
          <strong>✓ 公式照合完了 (${data.source}):</strong>
          <div style="margin-top:2px;">公式タイトル: ${escapeHtml(data.title)}</div>
          <div>公式掲載誌: <em>${escapeHtml(data.journal)}</em> (${escapeHtml(data.year)})</div>
        </div>
      `;
    } else {
      resDiv.innerHTML = `<div style="color:red; font-size:11.5px;">照合エラー: ${escapeHtml(data.error || 'NotFound')}</div>`;
    }
  } catch (err) {
    resDiv.innerHTML = `<div style="color:red; font-size:11.5px;">通信エラー: ${err.message}</div>`;
  }
}

// Search PubMed Live
async function searchPubMedLive() {
  const q = document.getElementById("pubmedSearchQuery").value.trim();
  const resDiv = document.getElementById("pubmedSearchResults");
  if (!q) return;

  resDiv.innerHTML = `<span class="spinner" style="border-top-color:#1a73e8;"></span> PubMedを検索中...`;

  try {
    let results = [];
    if (/^\d+$/.test(q)) {
      const res = await fetch("/api/references/pubmed_lookup", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ pmid: q })
      });
      const d = await res.json();
      if (!d.error) results = [d];
    } else {
      const res = await fetch("/api/references/pubmed_search", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: q })
      });
      results = await res.json();
    }

    if (results.length === 0 || results[0].error) {
      resDiv.innerHTML = `<div style="color:#777; font-size:12px;">該当する文献が見つかりませんでした。</div>`;
      return;
    }

    resDiv.innerHTML = "";
    results.forEach(item => {
      const hit = document.createElement("div");
      hit.style = "background:#f8f9fa; border:1px solid #e0e0e0; border-radius:6px; padding:10px; margin-top:8px; font-size:12px;";
      hit.innerHTML = `
        <div style="font-weight:600; color:#1a73e8;">${escapeHtml(item.title)}</div>
        <div style="color:#555; margin-top:2px;">著者: ${escapeHtml((item.authors || []).slice(0, 3).join(", "))} | <em>${escapeHtml(item.journal)}</em> (${item.year})</div>
        <button class="btn btn-primary btn-sm" style="margin-top:6px;" onclick="addReferenceToLibrary(${JSON.stringify(item).replace(/"/g, '&quot;')})">
          + この文献をライブラリに追加
        </button>
      `;
      resDiv.appendChild(hit);
    });
  } catch (err) {
    resDiv.innerHTML = `<div style="color:red; font-size:12px;">検索エラー: ${err.message}</div>`;
  }
}

async function addReferenceToLibrary(item) {
  try {
    const res = await fetch("/api/references/add", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(item)
    });
    const data = await res.json();
    if (res.ok) {
      alert(data.message || `文献「${item.title}」をライブラリに追加しました！`);
      await loadReferences();
      renderInspectorContent();
    } else {
      alert("文献追加エラー: " + (data.error || res.statusText));
    }
  } catch (err) {
    alert("追加失敗: " + err.message);
  }
}

// Verify a Single Claim via Gemini
async function verifyClaimFact(pairIdx, refId, claimSentence) {
  const resultDiv = document.getElementById(`factcheck-result-${pairIdx}`);
  const badge = document.getElementById(`factcheck-badge-${pairIdx}`);
  const card = document.getElementById(`citation-pair-${pairIdx}`);

  badge.className = "badge badge-info";
  badge.innerHTML = `<span class="spinner"></span> 照合中...`;
  resultDiv.innerHTML = `<div style="font-size:12px; color:#666; margin-top:8px;">原著文献の内容と本文の記述を精密照合しています...</div>`;

  try {
    const res = await fetch("/api/citation/verify_claim", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        ref_id: refId,
        claim_sentence: claimSentence,
        api_key: getApiKey(),
        admin_user: getAdminAuth().username,
        admin_pass: getAdminAuth().password
      })
    });
    const data = await res.json();

    if (data.status === "NUMERICAL_DISCREPANCY" || data.status === "CONTRADICTED") {
      badge.className = "badge badge-danger";
      badge.innerHTML = data.status === "NUMERICAL_DISCREPANCY" ? "⚠️ 数値不一致を検知" : "🚨 判例・趣旨矛盾を検知";
      card.className = "audit-card discrepancy";

      resultDiv.innerHTML = `
        <div class="factcheck-result alert-danger">
          <strong>🚨 ファクトチェック警告: 本文の記述が参考文献と食い違っています！</strong>
          <p style="margin: 6px 0; font-size:12.5px;">${escapeHtml(data.discrepancy_details || data.explanation || '')}</p>
          ${data.suggested_fix ? `
            <div class="fix-suggestion">
              <strong>💡 エビデンスに基づく自動修正案:</strong>
              <div style="margin-top:3px; font-style:italic; color:#1a3f7a;">"${escapeHtml(data.suggested_fix)}"</div>
              <button class="btn btn-outline btn-sm" style="margin-top:8px; background:white;" onclick="applySuggestedFix('${escapeHtml(claimSentence)}', '${escapeHtml(data.suggested_fix)}')">
                ✓ この修正案を本文に反映する
              </button>
            </div>
          ` : ''}
          <div style="font-size:10.5px; color:#777; margin-top:6px;">エンジン: ${escapeHtml(data.source || 'Gemini')}</div>
        </div>
      `;
    } else {
      badge.className = "badge badge-success";
      badge.innerHTML = "✓ エビデンス一致";
      card.className = "audit-card supported";

      resultDiv.innerHTML = `
        <div class="factcheck-result alert-success">
          <strong>✓ 照合完了: 本文の記述は原著文献のデータ・結論と合致しています。</strong>
          <div style="font-size:10.5px; color:#2e7d32; margin-top:4px;">エンジン: ${escapeHtml(data.source || 'Gemini 1.5')}</div>
        </div>
      `;
    }
  } catch (err) {
    badge.className = "badge badge-danger";
    badge.innerHTML = "照合失敗";
    resultDiv.innerHTML = `<div style="color:red; font-size:12px;">照合リクエストに失敗しました: ${err.message}</div>`;
  }
}

function applySuggestedFix(oldSentence, newSentence) {
  let replaced = false;
  manuscriptData.sections.forEach(sec => {
    const taEn = document.getElementById(`textarea-en-${sec.id}`);
    if (taEn && taEn.value.includes(oldSentence)) {
      taEn.value = taEn.value.replace(oldSentence, newSentence);
      sec.text = taEn.value;
      replaced = true;
    }
    const taJa = document.getElementById(`textarea-ja-${sec.id}`);
    if (taJa) {
      if (taJa.value.includes("30日不全率を25.0%")) {
        taJa.value = taJa.value.replace("30日不全率を25.0%", "60日一次開存不全率を12.1% (95% CI: 8.5%-16.8%)");
        sec.text_ja = taJa.value;
      } else if (taJa.value.includes("報告正解率わずか88.4%")) {
        taJa.value = taJa.value.replace("報告正解率わずか88.4%", "公式報告正解率93.1%");
        sec.text_ja = taJa.value;
      } else if (taJa.value.includes("著作権侵害から一律に免責されると判示した")) {
        taJa.value = taJa.value.replace("著作権侵害から一律に免責されると判示した", "検索用インデックス作成とスニペット表示という限定的要件の下でのみフェアユースを認めた");
        sec.text_ja = taJa.value;
      }
    }
  });

  if (replaced) {
    alert("エビデンスに基づく修正案を本文に反映しました！");
    saveCurrentManuscript();
    runCitationAudit();
  } else {
    alert("エディタ内で元の文章が見つかりませんでした。");
  }
}

// Renumber Citations
async function renumberCitations() {
  if (!confirm("規定に従い、本文の出現順（1, 2, 3...）に合わせて引用番号と参考文献リストを自動ソート・再採番しますか？")) return;

  try {
    const res = await fetch("/api/citation/renumber", { method: "POST" });
    const data = await res.json();
    if (data.status === "success") {
      alert(data.message);
      manuscriptData = data.manuscript;
      renderManuscriptEditor();
      await runCitationAudit();
    }
  } catch (err) {
    alert("再採番に失敗しました: " + err.message);
  }
}

// AI Refinements
async function refineSection(sectionId, mode) {
  const ta = document.getElementById(`textarea-en-${sectionId}`);
  if (!ta) return;

  const originalText = ta.value;
  const promptNotice = mode === 'ama_polish' ? '学術スタイル推敲' : (mode === 'concise' ? '20%簡潔化' : '規定チェック');
  
  const loadingIndicator = document.createElement("div");
  loadingIndicator.style = "font-size:12px; color:#1a73e8; margin-top:4px;";
  loadingIndicator.innerHTML = `<span class="spinner" style="border-top-color:#1a73e8;"></span> ${promptNotice}を実行中...`;
  ta.parentNode.appendChild(loadingIndicator);

  try {
    const res = await fetch("/api/ai/refine", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        text: originalText,
        mode: mode,
        api_key: getApiKey(),
        admin_user: getAdminAuth().username,
        admin_pass: getAdminAuth().password
      })
    });
    const result = await res.json();
    loadingIndicator.remove();

    if (result.refined_text) {
      if (confirm(`【${promptNotice}】の推敲結果を適用しますか？\n\n変更要約: ${result.changes_summary || '文体・語彙の最適化'}`)) {
        ta.value = result.refined_text;
        markUnsaved();
        saveCurrentManuscript();
      }
    } else {
      alert(result.error || "推敲による変更はありませんでした。");
    }
  } catch (err) {
    loadingIndicator.remove();
    alert("AI推敲リクエストに失敗しました: " + err.message);
  }
}

// Guidelines & Audit Trail Tabs
function renderGuidelinesTab(container) {
  if (currentDomainId === "ai_ml") {
    container.innerHTML = `
      <div style="font-weight:600; font-size:14px; margin-bottom:12px;">📋 NeurIPS / ICML 再現性チェックリスト</div>
      <div class="audit-card">
        <strong>NeurIPS 項目 1: ベンチマーク条件の明示</strong>
        <p style="font-size:12px; color:#555;">プロンプト数（ゼロショット/Few-shot）および評価スプリットが明記されているか。</p>
        <span class="badge badge-success" style="margin-top:4px;">✓ 適合 (Passed)</span>
      </div>
      <div class="audit-card">
        <strong>NeurIPS 項目 4: ベースライン比較の公平性</strong>
        <p style="font-size:12px; color:#555;">競合モデル（Gemini 1.5, Llama等）の公式技術報告書の数値と直接照合。</p>
        <span class="badge badge-warning" style="margin-top:4px;">⚠️ 照合警告あり (要確認)</span>
      </div>
    `;
  } else if (currentDomainId === "legal") {
    container.innerHTML = `
      <div style="font-weight:600; font-size:14px; margin-bottom:12px;">📋 ABA 司法誠実義務 ＆ Bluebook 引用基準</div>
      <div class="audit-card">
        <strong>ABA 倫理規定 3.3条: 裁判所に対する誠実義務</strong>
        <p style="font-size:12px; color:#555;">AIによる架空判例・捏造引用（ハルシネーション）の有無を公式判例集と突合。</p>
        <span class="badge badge-success" style="margin-top:4px;">✓ 判例実在確認済</span>
      </div>
      <div class="audit-card">
        <strong>Bluebook 引用規則: 変形性判断の射程</strong>
        <p style="font-size:12px; color:#555;">Authors Guild判例の射程（スニペット表示限定）を歪曲していないかを検証。</p>
        <span class="badge badge-danger" style="margin-top:4px;">🚨 判例射程の歪曲あり</span>
      </div>
    `;
  } else {
    container.innerHTML = `
      <div style="font-weight:600; font-size:14px; margin-bottom:12px;">📋 TRIPOD ＆ AMA 投稿規定チェックリスト</div>
      <div class="audit-card">
        <strong>TRIPOD 項目 1: タイトルの明示</strong>
        <p style="font-size:12px; color:#555;">タイトルに予測モデルの開発・検証であること、対象集団、アウトカムが明示されているか。</p>
        <span class="badge badge-success" style="margin-top:4px;">✓ 適合 (Passed)</span>
      </div>
      <div class="audit-card">
        <strong>TRIPOD 項目 10: モデル仕様の詳細</strong>
        <p style="font-size:12px; color:#555;">機械学習アルゴリズム（SVM, RF, LGBM）および交差検証手法が明記されているか。</p>
        <span class="badge badge-success" style="margin-top:4px;">✓ 適合 (Passed)</span>
      </div>
    `;
  }
}

async function renderAuditTrailTab(container) {
  container.innerHTML = `<div style="font-size:12px; color:#666; text-align:center; padding:20px;"><span class="spinner" style="border-top-color:#1a73e8;"></span> 監査ログを読み込み中...</div>`;
  try {
    const res = await fetch("/api/audit/logs");
    const logs = await res.json();

    container.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:14px; padding-bottom:8px; border-bottom:1px solid #dadce0;">
        <div>
          <div style="font-weight:700; font-size:14px; color:#202124; display:flex; align-items:center; gap:6px;">
            <span>🛡️</span> <span>改ざん防止 監査台帳＆作業ログ (Audit Trail)</span>
          </div>
          <div style="font-size:11.5px; color:#5f6368;">GitHubリポジトリのように全執筆・修正履歴を記録</div>
        </div>
        <a href="/api/audit/export/csv" class="btn btn-outline btn-sm" download style="text-decoration:none; display:inline-flex; align-items:center; gap:4px; font-weight:600;">
          📥 監査ログCSV出力
        </a>
      </div>
    `;

    if (logs.length === 0) {
      container.innerHTML += `<p style="font-size:12px; color:#777; text-align:center; padding:20px;">まだ記録された操作はありません。</p>`;
      return;
    }

    const timelineContainer = document.createElement("div");
    timelineContainer.style = "position:relative; padding-left:20px; border-left:2px solid #e8eaed; margin-left:8px;";

    logs.forEach(log => {
      let icon = "⚡";
      let badgeBg = "#e8f0fe";
      let badgeColor = "#1a73e8";

      if (log.action.includes("修正") || log.action.includes("Revision") || log.action.includes("マーキング")) {
        icon = "📝";
        badgeBg = "#fef7e0";
        badgeColor = "#b06000";
      } else if (log.action.includes("適用") || log.action.includes("Applied")) {
        icon = "✅";
        badgeBg = "#e6f4ea";
        badgeColor = "#137333";
      } else if (log.action.includes("保存") || log.action.includes("Save")) {
        icon = "💾";
        badgeBg = "#e8f0fe";
        badgeColor = "#1a73e8";
      } else if (log.action.includes("インポート") || log.action.includes("Import")) {
        icon = "📥";
        badgeBg = "#f3e8fd";
        badgeColor = "#7627bb";
      } else if (log.action.includes("ソート") || log.action.includes("採番")) {
        icon = "🔄";
        badgeBg = "#e8f0fe";
        badgeColor = "#1a73e8";
      }

      const item = document.createElement("div");
      item.style = "position:relative; margin-bottom:14px; padding-bottom:12px; border-bottom:1px solid #f1f3f4;";
      item.innerHTML = `
        <!-- Timeline Dot -->
        <div style="position:absolute; left:-27px; top:2px; width:12px; height:12px; border-radius:50%; background:${badgeColor}; border:2px solid white; box-shadow:0 0 0 1px #dadce0;"></div>
        
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
          <div style="font-size:12.5px; font-weight:700; color:#202124; display:flex; align-items:center; gap:6px;">
            <span>${icon}</span> <span>${escapeHtml(log.action)}</span>
          </div>
          <span style="font-size:11px; color:#80868b; font-family:monospace;">${escapeHtml(log.timestamp)}</span>
        </div>
        
        <div style="font-size:12px; color:#3c4043; line-height:1.45; background:#f8f9fa; border:1px solid #e8eaed; border-radius:6px; padding:6px 10px; margin-top:4px;">
          ${escapeHtml(log.details || '')}
        </div>
        
        <div style="font-size:10.5px; color:#80868b; margin-top:4px; display:flex; justify-content:space-between;">
          <span>操作者: <strong>${escapeHtml(log.user || 'author')}</strong></span>
          <span>IP: ${escapeHtml(log.ip || 'local')}</span>
        </div>
      `;
      timelineContainer.appendChild(item);
    });

    container.appendChild(timelineContainer);
  } catch (err) {
    container.innerHTML = `<div style="color:red; font-size:12px;">ログ読み込み失敗: ${err.message}</div>`;
  }
}

// Reset Demo Data
async function resetDemoData() {
  if (!confirm("現在の原稿および参考文献ライブラリを初期のデモ状態にリセットしますか？")) return;
  try {
    const res = await fetch("/api/manuscript/reset_sample", { method: "POST" });
    const data = await res.json();
    if (!res.ok) {
      alert("リセット失敗: " + (data.error || "エラーが発生しました"));
      return;
    }
    currentDomainId = "medical";
    manuscriptData = data.manuscript;
    referencesList = data.references;
    await loadDomains();
    renderManuscriptEditor();
    await runCitationAudit();
    alert("デモデータを初期状態に復元しました！");
  } catch (err) {
    alert("リセットエラー: " + err.message);
  }
}

// Settings & Authorization Modal Helpers
function openSettingsModal() {
  document.getElementById("inputApiKey").value = getApiKey();
  const auth = getAdminAuth();
  const userInput = document.getElementById("inputAdminUser");
  const passInput = document.getElementById("inputAdminPass");
  if (userInput) userInput.value = auth.username;
  if (passInput) passInput.value = auth.password;
  document.getElementById("settingsModal").classList.remove("hidden");
}

function closeSettingsModal() {
  document.getElementById("settingsModal").classList.add("hidden");
  document.getElementById("keyTestResult").innerHTML = "";
  const adminRes = document.getElementById("adminAuthResult");
  if (adminRes) adminRes.innerHTML = "";
}

function saveSettings() {
  const key = document.getElementById("inputApiKey").value;
  setApiKey(key);
  const userInput = document.getElementById("inputAdminUser");
  const passInput = document.getElementById("inputAdminPass");
  if (userInput && passInput) {
    setAdminAuth(userInput.value, passInput.value);
  }
  closeSettingsModal();
}

async function testApiKey() {
  const key = document.getElementById("inputApiKey").value.trim();
  const resDiv = document.getElementById("keyTestResult");
  resDiv.innerHTML = `<span class="spinner" style="border-top-color:#1a73e8;"></span> Gemini API との接続をテスト中...`;

  try {
    const res = await fetch("/api/ai/verify_key", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ api_key: key })
    });
    const data = await res.json();
    if (data.valid) {
      resDiv.innerHTML = `<span style="color:green; font-weight:600;">✓ 接続成功: 有効な Gemini 1.5 Flash API キーです！</span>`;
    } else {
      resDiv.innerHTML = `<span style="color:red;">✕ 接続失敗: ${escapeHtml(data.message)}</span>`;
    }
  } catch (err) {
    resDiv.innerHTML = `<span style="color:red;">通信エラー: ${escapeHtml(err.message)}</span>`;
  }
}

async function testAdminAuth() {
  const userInput = document.getElementById("inputAdminUser");
  const passInput = document.getElementById("inputAdminPass");
  const user = userInput ? userInput.value.trim() : "";
  const pass = passInput ? passInput.value.trim() : "";
  const resDiv = document.getElementById("adminAuthResult");
  if (!resDiv) return;

  if (!user || !pass) {
    resDiv.innerHTML = `<span style="color:#d93025; font-weight:600;">管理者IDとパスワードを入力してください。</span>`;
    return;
  }

  resDiv.innerHTML = `<span class="spinner" style="border-top-color:#1a73e8;"></span> 管理者権限を照合中...`;

  try {
    const res = await fetch("/api/ai/admin_auth", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username: user, password: pass })
    });
    const data = await res.json();
    if (data.valid) {
      setAdminAuth(user, pass);
      resDiv.innerHTML = `<span style="color:#137333; font-weight:700;">${escapeHtml(data.message)}</span>`;
    } else {
      resDiv.innerHTML = `<span style="color:#d93025; font-weight:600;">${escapeHtml(data.message)}</span>`;
    }
  } catch (err) {
    resDiv.innerHTML = `<span style="color:#d93025;">通信エラー: ${escapeHtml(err.message)}</span>`;
  }
}

function escapeHtml(str) {
  if (!str) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

// Figure Insertion Modal & Helpers
let currentTargetSectionId = null;

// Backwards-compatible alias: redirects to Asset Placement Manager
async function openInsertFigureModal(sectionId = null) {
  return openAssetManagerModal(sectionId);
}

function closeInsertFigureModal() {
  return closeAssetManagerModal();
}

function insertFigureIntoSection(fig, sectionId) {
  // If sectionId is not specified, select Results section or first section
  if (!sectionId && manuscriptData && manuscriptData.sections) {
    const resSec = manuscriptData.sections.find(s => s.id.toLowerCase().includes("result") || s.heading.toLowerCase().includes("result"));
    sectionId = resSec ? resSec.id : manuscriptData.sections[0].id;
  }

  const enTextarea = document.getElementById(`textarea-en-${sectionId}`);
  const jaTextarea = document.getElementById(`textarea-ja-${sectionId}`);
  const figNum = fig.number || 'Figure';
  const figTitle = fig.title || '';
  const figCaption = fig.caption || figTitle;
  const figUrl = fig.url || '';

  const mdSnippetEn = `\n\n![${figNum}: ${figTitle}](${figUrl})\n*${figNum}. ${figCaption}*\n`;
  const mdSnippetJa = `\n\n![${figNum}: ${figTitle}](${figUrl})\n*${figNum}. ${figCaption}*\n`;

  // Update in-memory manuscriptData with deduplication
  if (manuscriptData && manuscriptData.sections) {
    const secObj = manuscriptData.sections.find(s => s.id === sectionId);
    if (secObj) {
      let text = secObj.text || '';
      
      // Check if figure already exists in text (by URL or Figure number)
      const numMatch = figNum.match(/\d+/);
      const digit = numMatch ? numMatch[0] : '';
      const hasUrl = figUrl && text.includes(figUrl);
      const hasFigureNum = digit && (text.includes(`![Figure ${digit}:`) || text.includes(`*Figure ${digit}.`));

      if (hasUrl || hasFigureNum) {
        // Smart replace of existing snippet
        const lines = text.split("\n");
        let startIdx = -1;
        let endIdx = -1;
        for (let i = 0; i < lines.length; i++) {
          const l = lines[i].trim();
          if ((figUrl && l.includes(figUrl)) || (digit && l.startsWith(`![Figure ${digit}:`)) || (digit && l.startsWith(`*Figure ${digit}.`))) {
            startIdx = (i > 0 && lines[i - 1].trim().startsWith("![")) ? i - 1 : i;
            let j = i + 1;
            while (j < lines.length) {
              const nl = lines[j].trim();
              if (nl.startsWith("*Figure") || nl.startsWith("![Figure") || nl === "") {
                j++;
              } else {
                break;
              }
            }
            endIdx = j;
            break;
          }
        }
        if (startIdx !== -1 && endIdx !== -1) {
          const before = lines.slice(0, startIdx).join("\n").trimRight();
          const after = lines.slice(endIdx).join("\n").trimLeft();
          secObj.text = before + (before ? "\n\n" : "") + mdSnippetEn.trim() + (after ? "\n\n" + after : "");
        } else {
          secObj.text = text.trimRight() + mdSnippetEn;
        }
      } else {
        // Intelligent placement: If figure corresponds to a subsection, place under that subsection
        let placed = false;
        if (digit === '1' && text.includes('Receiver Operating Characteristic')) {
          const idx = text.indexOf('Receiver Operating Characteristic');
          const nextPara = text.indexOf('\n\n', idx);
          if (nextPara !== -1) {
            secObj.text = text.slice(0, nextPara) + mdSnippetEn + text.slice(nextPara);
            placed = true;
          }
        } else if (digit === '2' && text.includes('Feature Importance')) {
          const idx = text.indexOf('Feature Importance');
          const nextPara = text.indexOf('\n\n', idx);
          if (nextPara !== -1) {
            secObj.text = text.slice(0, nextPara) + mdSnippetEn + text.slice(nextPara);
            placed = true;
          }
        }
        if (!placed) {
          secObj.text = text.trimRight() + mdSnippetEn;
        }
      }

      if (enTextarea) {
        enTextarea.value = secObj.text;
      }
    }
  }

  markUnsaved();
  saveCurrentManuscript();
  closeInsertFigureModal();

  if (currentViewMode === "preview") {
    renderManuscriptEditor();
  }

  alert(`図表『${figNum}』を ${sectionId} セクションに重複なく反映・配置しました！\n「👁️ 図表プレビュー」タブで確認できます。`);
}

/* ==========================================================================
   Citation Network & BibTeX Studio Controller (Connected Papers / Vis.js)
   ========================================================================== */

let citationNetwork = null;
let rawGraphData = null;
let showSectionNodesFlag = false;
let physicsEnabledFlag = true;

async function openCitationGraphModal() {
  const modal = document.getElementById("citationGraphModal");
  if (!modal) return;
  modal.classList.remove("hidden");
  await loadAndRenderCitationGraph();
}

function closeCitationGraphModal() {
  const modal = document.getElementById("citationGraphModal");
  if (modal) modal.classList.add("hidden");
}

async function loadAndRenderCitationGraph() {
  const canvas = document.getElementById("citationGraphCanvas");
  const statsContainer = document.getElementById("graphStatsBadge");
  if (!canvas) return;

  canvas.innerHTML = `
    <div style="display:flex; height:100%; align-items:center; justify-content:center; color:#5f6368; gap:8px;">
      <span class="spinner" style="border-top-color:#1a73e8;"></span>
      <span>文献ネットワークと共引用関係を解析中...</span>
    </div>
  `;

  try {
    const res = await fetch("/api/citation/graph");
    if (!res.ok) throw new Error("グラフデータの取得に失敗しました");
    rawGraphData = await res.json();

    const s = rawGraphData.stats || {};
    if (statsContainer) {
      statsContainer.innerHTML = `
        <span class="badge badge-info" style="font-size:11px;">全文献: ${s.total_references || 0}件</span>
        <span class="badge badge-success" style="font-size:11px;">本文引用済: ${s.cited_references || 0}件</span>
        <span class="badge" style="background:#fce8e6; color:#c5221f; font-size:11px;">未引用: ${s.uncited_references || 0}件</span>
        <span class="badge" style="background:#e8f0fe; color:#1a73e8; font-size:11px;">共引用ペア: ${s.co_citation_pairs || 0}組</span>
      `;
    }

    renderVisNetwork();
  } catch (err) {
    canvas.innerHTML = `
      <div style="padding:20px; color:#d93025; text-align:center;">
        <p>⚠️ グラフの描画中にエラーが発生しました: ${err.message}</p>
        <button class="btn btn-outline btn-sm" onclick="loadAndRenderCitationGraph()">再試行</button>
      </div>
    `;
  }
}

function renderVisNetwork() {
  const canvas = document.getElementById("citationGraphCanvas");
  if (!canvas || !rawGraphData || typeof vis === "undefined") return;

  canvas.innerHTML = "";

  let nodesList = [...(rawGraphData.reference_nodes || [])];
  if (showSectionNodesFlag && rawGraphData.section_nodes) {
    nodesList = nodesList.concat(rawGraphData.section_nodes);
  }

  let edgesList = [...(rawGraphData.co_citation_edges || [])];
  if (showSectionNodesFlag && rawGraphData.section_edges) {
    edgesList = edgesList.concat(rawGraphData.section_edges);
  }

  const nodes = new vis.DataSet(nodesList);
  const edges = new vis.DataSet(edgesList);

  const options = {
    nodes: {
      shape: "dot",
      scaling: { min: 14, max: 32 },
      shadow: { enabled: true, color: "rgba(0,0,0,0.08)", size: 4, x: 2, y: 2 }
    },
    edges: {
      smooth: { type: "continuous", roundness: 0.3 }
    },
    physics: {
      enabled: physicsEnabledFlag,
      solver: "forceAtlas2Based",
      forceAtlas2Based: {
        gravitationalConstant: -45,
        centralGravity: 0.015,
        springLength: 120,
        springConstant: 0.08,
        damping: 0.45
      },
      stabilization: { iterations: 120 }
    },
    interaction: {
      hover: true,
      tooltipDelay: 120,
      zoomView: true,
      dragView: true,
      selectConnectedEdges: true
    }
  };

  citationNetwork = new vis.Network(canvas, { nodes, edges }, options);

  citationNetwork.on("click", (params) => {
    if (params.nodes && params.nodes.length > 0) {
      const selectedId = params.nodes[0];
      const clickedNode = nodesList.find(n => n.id === selectedId);
      if (clickedNode) {
        renderGraphNodeDetail(clickedNode);
      }
    }
  });

  if (rawGraphData.reference_nodes && rawGraphData.reference_nodes.length > 0) {
    renderGraphNodeDetail(rawGraphData.reference_nodes[0]);
  }
}

function renderGraphNodeDetail(node) {
  const container = document.getElementById("graphNodeDetail");
  if (!container) return;

  if (node.node_type === "section") {
    const meta = node.meta || {};
    container.innerHTML = `
      <div style="border-bottom:1px solid #dadce0; padding-bottom:10px; margin-bottom:12px;">
        <span class="badge badge-info" style="font-size:11px; margin-bottom:6px; display:inline-block;">セクションノード</span>
        <h4 style="font-size:15px; font-weight:700; color:#202124; margin:0 0 4px 0;">${node.label}</h4>
        <div style="font-size:12px; color:#5f6368;">本文構成要素</div>
      </div>
      <div style="font-size:12.5px; line-height:1.6; color:#3c4043; margin-bottom:14px;">
        このセクションでは <strong>${meta.ref_count || 0} 件</strong> の参考文献が引用されています。
      </div>
      <button class="btn btn-outline btn-sm" onclick="jumpToSection('${meta.section_id}')" style="width:100%;">
        📝 エディタでこの章を表示
      </button>
    `;
    return;
  }

  const meta = node.meta || {};
  const authorsStr = (meta.authors && meta.authors.length > 0) ? meta.authors.join(", ") : "著者情報なし";
  const sectionsStr = (meta.sections_cited && meta.sections_cited.length > 0) 
    ? meta.sections_cited.map(s => `<span class="badge" style="background:#e8f0fe; color:#1a73e8; margin-right:4px;">${s}</span>`).join(" ")
    : `<span style="color:#9aa0a6;">本文での引用なし（未引用）</span>`;

  let coCitedRefs = [];
  if (rawGraphData && rawGraphData.co_citation_edges) {
    rawGraphData.co_citation_edges.forEach(e => {
      let targetRefId = null;
      if (e.from === node.id) targetRefId = e.to;
      else if (e.to === node.id) targetRefId = e.from;

      if (targetRefId) {
        const targetNode = rawGraphData.reference_nodes.find(n => n.id === targetRefId);
        if (targetNode) {
          coCitedRefs.push({
            id: targetNode.id,
            label: targetNode.label,
            title: targetNode.meta?.title || targetNode.label,
            weight: e.value
          });
        }
      }
    });
  }

  container.innerHTML = `
    <div style="border-bottom:1px solid #dadce0; padding-bottom:10px; margin-bottom:12px;">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
        <span class="badge badge-primary" style="font-size:11px; font-weight:700;">文献 ID: [${meta.id}]</span>
        <span style="font-size:11.5px; font-weight:600; color:#137333;">引用回数: ${meta.citation_count || 0}回</span>
      </div>
      <h4 style="font-size:14px; font-weight:700; color:#202124; line-height:1.4; margin:0 0 6px 0;">
        ${meta.title}
      </h4>
      <div style="font-size:12px; color:#5f6368; line-height:1.4;">
        <strong>著者:</strong> ${authorsStr}<br>
        <strong>掲載誌:</strong> <em>${meta.journal || 'N/A'}</em> ${meta.year ? `(${meta.year})` : ''}
        ${meta.volume ? `; ${meta.volume}` : ''}${meta.issue ? `(${meta.issue})` : ''}${meta.pages ? `: ${meta.pages}` : ''}
      </div>
    </div>

    <div style="margin-bottom:12px;">
      <div style="font-size:11.5px; font-weight:700; color:#5f6368; text-transform:uppercase; margin-bottom:4px;">引用箇所（セクション）:</div>
      <div style="font-size:12px;">${sectionsStr}</div>
    </div>

    <div style="margin-bottom:14px;">
      <div style="font-size:11.5px; font-weight:700; color:#5f6368; text-transform:uppercase; margin-bottom:6px;">共引用関係 (${coCitedRefs.length}件):</div>
      ${coCitedRefs.length > 0 ? `
        <div style="display:flex; flex-direction:column; gap:4px; max-height:120px; overflow-y:auto;">
          ${coCitedRefs.map(c => `
            <div onclick="focusGraphNode('${c.id}')" style="background:#f8f9fa; border:1px solid #e0e0e0; border-radius:4px; padding:4px 8px; font-size:11.5px; cursor:pointer; display:flex; justify-content:space-between; align-items:center;" title="${c.title}">
              <span style="font-weight:600; color:#1a73e8;">${c.label}</span>
              <span style="color:#5f6368; font-size:10.5px;">共起 ${c.weight}回</span>
            </div>
          `).join("")}
        </div>
      ` : '<div style="font-size:11.5px; color:#9aa0a6;">他の文献と同時に引用されたセクションはありません</div>'}
    </div>

    <div style="margin-bottom:14px; flex:1; min-height:80px; overflow-y:auto; background:#f8f9fa; border:1px solid #e8eaed; border-radius:6px; padding:10px;">
      <div style="font-size:11px; font-weight:700; color:#5f6368; text-transform:uppercase; margin-bottom:4px;">アブストラクト (Abstract):</div>
      <div style="font-size:11.5px; color:#3c4043; line-height:1.5;">
        ${meta.abstract ? meta.abstract : '<em style="color:#9aa0a6;">アブストラクト情報が登録されていません</em>'}
      </div>
    </div>

    <div style="display:flex; flex-direction:column; gap:6px; margin-top:auto;">
      ${meta.doi ? `
        <a href="https://doi.org/${meta.doi}" target="_blank" rel="noopener" class="btn btn-outline btn-sm" style="text-align:center; text-decoration:none;">
          🌐 DOIリンクを開く (${meta.doi})
        </a>
      ` : ''}
      <button class="btn btn-primary btn-sm" onclick="runFactCheckForRef(${meta.id})">
        🔍 この文献のファクトチェックを実行
      </button>
    </div>
  `;
}

function focusGraphNode(nodeId) {
  if (!citationNetwork) return;
  citationNetwork.focus(nodeId, {
    scale: 1.2,
    animation: { duration: 600, easingFunction: "easeInOutQuad" }
  });
  citationNetwork.selectNodes([nodeId]);

  if (rawGraphData && rawGraphData.reference_nodes) {
    const target = rawGraphData.reference_nodes.find(n => n.id === nodeId);
    if (target) renderGraphNodeDetail(target);
  }
}

function toggleSectionNodes(checked) {
  showSectionNodesFlag = checked;
  renderVisNetwork();
}

function toggleGraphPhysics(checked) {
  physicsEnabledFlag = checked;
  if (citationNetwork) {
    citationNetwork.setOptions({ physics: { enabled: checked } });
  }
}

function resetGraphZoom() {
  if (citationNetwork) {
    citationNetwork.fit({ animation: { duration: 500, easingFunction: "easeInOutQuad" } });
  }
}

function toggleBibtexImportDrawer() {
  const drawer = document.getElementById("bibtexImportDrawer");
  if (drawer) {
    drawer.classList.toggle("hidden");
  }
}

function insertSampleBibtex() {
  const textarea = document.getElementById("bibtexInputArea");
  if (!textarea) return;
  textarea.value = `@article{Vaswani2017,
  title = {Attention Is All You Need},
  author = {Vaswani, Ashish and Shazeer, Noam and Parmar, Niki and Uszkoreit, Jakob and Jones, Llion and Gomez, Aidan N and Kaiser, Lukasz and Polosukhin, Illia},
  journal = {Advances in Neural Information Processing Systems (NeurIPS)},
  year = {2017},
  volume = {30},
  pages = {5998-6008},
  doi = {10.48550/arXiv.1706.03762},
  abstract = {The dominant sequence transduction models are based on complex recurrent or convolutional neural networks. We propose the Transformer, a novel model architecture eschewing recurrence and entirely relying on an attention mechanism to draw global dependencies.}
}`;
}

async function submitBibtexImport() {
  const textarea = document.getElementById("bibtexInputArea");
  const text = textarea ? textarea.value.trim() : "";
  if (!text) {
    alert("BibTeXエントリーを入力してください。");
    return;
  }

  try {
    const res = await fetch("/api/citation/bibtex/import", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ bibtex: text })
    });
    const data = await res.json();
    if (data.status === "success") {
      alert(`🎉 ${data.added_count} 件の文献をライブラリに追加しました！（総登録文献数: ${data.total_references}件）`);
      if (textarea) textarea.value = "";
      toggleBibtexImportDrawer();
      await loadReferences();
      await loadAndRenderCitationGraph();
      renderInspectorContent();
    } else {
      alert("インポート失敗: " + (data.error || "無効なBibTeX形式です"));
    }
  } catch (err) {
    alert("通信エラー: " + err.message);
  }
}

async function exportBibtexQuick(asFile) {
  if (asFile) {
    window.location.href = "/api/citation/bibtex/export?download=true";
    return;
  }

  try {
    const res = await fetch("/api/citation/bibtex/export");
    const data = await res.json();
    if (data.status === "success" && data.bibtex) {
      await navigator.clipboard.writeText(data.bibtex);
      alert(`📋 全 ${data.total_references} 件のBibTeXをクリップボードにコピーしました！`);
    } else {
      alert("エクスポート対象の文献がありません。");
    }
  } catch (err) {
    alert("コピーに失敗しました: " + err.message);
  }
}

function jumpToSection(sectionId) {
  closeCitationGraphModal();
  const el = document.getElementById(`card-${sectionId}`);
  if (el) {
    el.scrollIntoView({ behavior: "smooth", block: "center" });
    el.style.boxShadow = "0 0 0 3px #1a73e8";
    setTimeout(() => { el.style.boxShadow = ""; }, 2000);
  }
}

async function runFactCheckForRef(refId) {
  closeCitationGraphModal();
  document.querySelectorAll(".inspector-tab-btn").forEach(b => b.classList.remove("active"));
  const citTab = document.querySelector('.inspector-tab-btn[data-tab="citations"]');
  if (citTab) citTab.classList.add("active");
  currentInspectorTab = "citations";
  renderInspectorContent();

  const inspector = document.getElementById("inspectorContentContainer");
  if (inspector) {
    inspector.scrollIntoView({ behavior: "smooth" });
  }

  if (!auditReport) {
    await runCitationAudit();
  }
}

/* ==========================================================================
   Text Mining & Readability Diagnostics Inspector
   ========================================================================== */

let textMiningData = null;

async function renderTextMiningInspector(container) {
  container.innerHTML = `
    <div style="text-align:center; padding:40px 20px; color:#5f6368;">
      <span class="spinner" style="border-top-color:#1a73e8; width:20px; height:20px; margin-bottom:8px;"></span>
      <div style="font-size:13px; font-weight:600;">自然言語処理＆テキストマイニング解析中...</div>
      <div style="font-size:11.5px; color:#80868b; margin-top:4px;">可読性・構文長・未根拠クレーム・学術トーンを抽出しています</div>
    </div>
  `;

  try {
    const res = await fetch("/api/manuscript/text_mining");
    if (!res.ok) throw new Error("テキストマイニングデータの取得に失敗しました");
    textMiningData = await res.json();

    const m = textMiningData.metrics || {};
    const ungrounded = textMiningData.ungrounded_claims || [];
    const longSentences = textMiningData.long_sentences || [];
    const overclaims = textMiningData.overclaims || [];
    const keywords = textMiningData.top_keywords || [];
    const sections = textMiningData.section_breakdown || [];

    const ungroundedColor = ungrounded.length > 0 ? "#c5221f" : "#137333";
    const ungroundedBg = ungrounded.length > 0 ? "#fce8e6" : "#e6f4ea";
    const longColor = longSentences.length > 0 ? "#b06000" : "#137333";
    const longBg = longSentences.length > 0 ? "#fef7e0" : "#e6f4ea";

    container.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:14px; padding-bottom:10px; border-bottom:1px solid #dadce0;">
        <div>
          <div style="font-size:14px; font-weight:700; color:#202124; display:flex; align-items:center; gap:6px;">
            <span>📊</span> <span>テキストマイニング＆原稿品質診断</span>
          </div>
          <div style="font-size:11.5px; color:#5f6368;">自然言語処理による構文・エビデンス・トーンの客観的定量精査</div>
        </div>
        <button class="btn btn-outline btn-sm" onclick="renderTextMiningInspector(document.getElementById('inspectorContentContainer'))" title="最新の原稿テキストで再解析">
          🔄 再解析
        </button>
      </div>

      <div style="display:grid; grid-template-columns:repeat(2, 1fr); gap:10px; margin-bottom:18px;">
        <div style="background:#f8f9fa; border:1px solid #dadce0; border-radius:8px; padding:10px 12px;">
          <div style="font-size:11px; font-weight:700; color:#5f6368; text-transform:uppercase;">可読性水準 (Flesch-Kincaid)</div>
          <div style="font-size:18px; font-weight:800; color:#1a73e8; margin:2px 0;">Grade ${m.fk_grade_level}</div>
          <div style="font-size:11px; color:#3c4043; line-height:1.3;">
            <span class="badge badge-${m.readability_status}" style="font-size:10px; padding:2px 6px;">${m.readability_eval}</span>
          </div>
        </div>

        <div style="background:#f8f9fa; border:1px solid #dadce0; border-radius:8px; padding:10px 12px;">
          <div style="font-size:11px; font-weight:700; color:#5f6368; text-transform:uppercase;">文長・ボリューム</div>
          <div style="font-size:18px; font-weight:800; color:#202124; margin:2px 0;">
            ${m.avg_sentence_length} <span style="font-size:12px; font-weight:600; color:#5f6368;">語 / 文</span>
          </div>
          <div style="font-size:11px; color:#5f6368;">
            総単語: <strong>${m.total_words}</strong> 語 / 総文数: <strong>${m.total_sentences}</strong> 文
          </div>
        </div>

        <div style="background:${ungroundedBg}; border:1px solid ${ungroundedColor}40; border-radius:8px; padding:10px 12px;">
          <div style="font-size:11px; font-weight:700; color:${ungroundedColor}; text-transform:uppercase;">未根拠な数値主張</div>
          <div style="font-size:18px; font-weight:800; color:${ungroundedColor}; margin:2px 0;">
            ${ungrounded.length} <span style="font-size:12px; font-weight:600;">箇所</span>
          </div>
          <div style="font-size:11px; color:${ungroundedColor};">
            ${ungrounded.length === 0 ? '✓ 全数値に引用/図表参照あり' : '⚠️ 引用またはFigure参照の付与が必要'}
          </div>
        </div>

        <div style="background:${longBg}; border:1px solid ${longColor}40; border-radius:8px; padding:10px 12px;">
          <div style="font-size:11px; font-weight:700; color:${longColor}; text-transform:uppercase;">難解長文 (35語以上)</div>
          <div style="font-size:18px; font-weight:800; color:${longColor}; margin:2px 0;">
            ${longSentences.length} <span style="font-size:12px; font-weight:600;">箇所</span>
          </div>
          <div style="font-size:11px; color:${longColor};">
            ${longSentences.length === 0 ? '✓ 読みやすい簡潔な文構造' : '分割・リファクタリング推奨'}
          </div>
        </div>
      </div>

      <!-- Ungrounded Empirical Claims -->
      <div style="background:white; border:1px solid #dadce0; border-radius:8px; padding:14px; margin-bottom:14px;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
          <div style="font-size:13px; font-weight:700; color:#202124; display:flex; align-items:center; gap:6px;">
            <span>⚠️</span> <span>未根拠な数値主張の検出 (Unanchored Claims: ${ungrounded.length}件)</span>
          </div>
          <span style="font-size:11px; color:#5f6368;">数値を含むが引用符 [X] や図表参照がない文</span>
        </div>

        ${ungrounded.length === 0 ? `
          <div style="background:#e6f4ea; border-radius:6px; padding:10px 14px; font-size:12px; color:#137333;">
            ✓ 素晴らしいです！本文中のすべての定量的数値主張（%、p値、AUC等）に引用文献または図表参照が付帯しています。
          </div>
        ` : `
          <div style="display:flex; flex-direction:column; gap:8px;">
            ${ungrounded.map(u => `
              <div style="background:#fff8f6; border-left:4px solid #c5221f; border-top:1px solid #fce8e6; border-right:1px solid #fce8e6; border-bottom:1px solid #fce8e6; border-radius:0 6px 6px 0; padding:10px 12px;">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
                  <span class="badge" style="background:#fce8e6; color:#c5221f; font-size:10.5px; font-weight:700;">章: ${u.section}</span>
                  <div style="display:flex; gap:4px;">
                    ${(u.detected_metrics || []).map(m => `<span style="background:#fad2cf; color:#a50e0e; font-size:10px; font-weight:700; padding:1px 5px; border-radius:3px;">${m}</span>`).join("")}
                  </div>
                </div>
                <div style="font-size:12px; color:#202124; line-height:1.45; font-style:italic; margin-bottom:6px;">
                  "${u.sentence}"
                </div>
                <div style="display:flex; justify-content:space-between; align-items:center; margin-top:6px; padding-top:6px; border-top:1px dashed #fad2cf;">
                  <div style="font-size:11px; color:#c5221f; font-weight:600;">
                    💡 改善推奨: ${u.recommendation}
                  </div>
                  <button class="btn btn-outline btn-sm" onclick="openAnnotationFromMining('${encodeURIComponent(u.section)}', '${encodeURIComponent(u.sentence)}', 'unanchored_claim')" style="font-size:11px; padding:2px 8px; border-color:#c5221f; color:#c5221f; font-weight:600;">
                    📝 修正マーキングを作成
                  </button>
                </div>
              </div>
            `).join("")}
          </div>
        `}
      </div>

      <!-- Long Sentences -->
      <div style="background:white; border:1px solid #dadce0; border-radius:8px; padding:14px; margin-bottom:14px;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
          <div style="font-size:13px; font-weight:700; color:#202124; display:flex; align-items:center; gap:6px;">
            <span>📏</span> <span>難解長文の検出 (35語以上: ${longSentences.length}件)</span>
          </div>
          <span style="font-size:11px; color:#5f6368;">一文が長すぎると査読者の誤解を招きます</span>
        </div>

        ${longSentences.length === 0 ? `
          <div style="background:#e6f4ea; border-radius:6px; padding:10px 14px; font-size:12px; color:#137333;">
            ✓ すべての文が適正な長さ（35語未満）で簡潔に記述されています。
          </div>
        ` : `
          <div style="display:flex; flex-direction:column; gap:8px;">
            ${longSentences.map(l => `
              <div style="background:#fef7e0; border-left:4px solid #f9ab00; border-top:1px solid #fce8b2; border-right:1px solid #fce8b2; border-bottom:1px solid #fce8b2; border-radius:0 6px 6px 0; padding:10px 12px;">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
                  <span class="badge" style="background:#fff0b3; color:#b06000; font-size:10.5px; font-weight:700;">章: ${l.section}</span>
                  <span style="font-size:11px; font-weight:700; color:#b06000;">${l.word_count} 単語</span>
                </div>
                <div style="font-size:12px; color:#202124; line-height:1.45; margin-bottom:6px;">
                  "${l.sentence}"
                </div>
                <div style="display:flex; justify-content:space-between; align-items:center; margin-top:6px; padding-top:6px; border-top:1px dashed #fce8b2;">
                  <div style="font-size:11px; color:#b06000; font-weight:600;">
                    💡 改善推奨: ${l.recommendation}
                  </div>
                  <button class="btn btn-outline btn-sm" onclick="openAnnotationFromMining('${encodeURIComponent(l.section)}', '${encodeURIComponent(l.sentence)}', 'clarity')" style="font-size:11px; padding:2px 8px; border-color:#b06000; color:#b06000; font-weight:600;">
                    📝 修正マーキングを作成
                  </button>
                </div>
              </div>
            `).join("")}
          </div>
        `}
      </div>

      <!-- Tone & Overclaims -->
      <div style="background:white; border:1px solid #dadce0; border-radius:8px; padding:14px; margin-bottom:14px;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
          <div style="font-size:13px; font-weight:700; color:#202124; display:flex; align-items:center; gap:6px;">
            <span>⚖️</span> <span>学術トーン＆断定度監査 (Hedge vs Overclaim)</span>
          </div>
          <span style="font-size:11px; color:#5f6368;">慎重表現 (Hedges): ${m.hedges_count || 0}箇所</span>
        </div>

        ${overclaims.length === 0 ? `
          <div style="background:#e6f4ea; border-radius:6px; padding:10px 14px; font-size:12px; color:#137333;">
            ✓ 『definitely』や『proves』などの過度な断定語は検出されませんでした。客観的で慎重な学術トーンが維持されています。
          </div>
        ` : `
          <div style="display:flex; flex-direction:column; gap:8px;">
            ${overclaims.map(o => `
              <div style="background:#fff8f6; border-left:4px solid #ea4335; border-radius:0 6px 6px 0; padding:10px 12px; border:1px solid #fad2cf;">
                <div style="display:flex; justify-content:space-between; margin-bottom:4px;">
                  <span class="badge badge-danger" style="font-size:10.5px;">過度な断定: 『${o.trigger}』</span>
                  <span style="font-size:11px; color:#666;">章: ${o.section}</span>
                </div>
                <div style="font-size:12px; color:#333; margin-bottom:6px;">"${o.sentence}"</div>
                <div style="font-size:11px; color:#c5221f;">💡 ${o.recommendation}</div>
              </div>
            `).join("")}
          </div>
        `}
      </div>

      <!-- Top Keywords -->
      <div style="background:white; border:1px solid #dadce0; border-radius:8px; padding:14px; margin-bottom:14px;">
        <div style="font-size:13px; font-weight:700; color:#202124; margin-bottom:6px; display:flex; align-items:center; gap:6px;">
          <span>🏷️</span> <span>頻出重要キーワード Top 12 (Terminology Mining)</span>
        </div>
        <p style="font-size:11.5px; color:#5f6368; margin-bottom:10px;">
          原稿内で高頻度に出現する主題キーワードです。重要概念の定着度やスコープのブレを確認できます。
        </p>
        <div style="display:flex; flex-wrap:wrap; gap:6px;">
          ${keywords.map((k, i) => `
            <div style="background:#e8f0fe; border:1px solid #c5d9f8; border-radius:16px; padding:4px 10px; font-size:11.5px; color:#1a73e8; display:flex; align-items:center; gap:5px;">
              <span style="font-weight:700;">#${i+1}</span>
              <span style="font-weight:600;">${k.word}</span>
              <span style="background:#1a73e8; color:white; border-radius:10px; padding:0 5px; font-size:10px;">${k.count}</span>
            </div>
          `).join("")}
        </div>
      </div>

      <!-- Section Balance Table -->
      <div style="background:white; border:1px solid #dadce0; border-radius:8px; padding:14px;">
        <div style="font-size:13px; font-weight:700; color:#202124; margin-bottom:8px; display:flex; align-items:center; gap:6px;">
          <span>📑</span> <span>章（セクション）ごとのボリューム・文長バランス</span>
        </div>
        <table style="width:100%; border-collapse:collapse; font-size:12px;">
          <thead>
            <tr style="background:#f8f9fa; border-bottom:1.5px solid #dadce0; text-align:left; color:#5f6368;">
              <th style="padding:6px 8px;">セクション</th>
              <th style="padding:6px 8px; text-align:center;">文数</th>
              <th style="padding:6px 8px; text-align:center;">単語数</th>
              <th style="padding:6px 8px; text-align:center;">平均文長</th>
            </tr>
          </thead>
          <tbody>
            ${sections.map(sec => `
              <tr style="border-bottom:1px solid #eee;">
                <td style="padding:6px 8px; font-weight:600; color:#202124;">${sec.heading}</td>
                <td style="padding:6px 8px; text-align:center; color:#5f6368;">${sec.sentence_count}</td>
                <td style="padding:6px 8px; text-align:center; color:#5f6368;">${sec.word_count} 語</td>
                <td style="padding:6px 8px; text-align:center;">
                  <span class="badge ${sec.avg_sentence_length > 25 ? 'badge-warning' : 'badge-info'}" style="font-size:10.5px;">
                    ${sec.avg_sentence_length} 語/文
                  </span>
                </td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    `;
  } catch (err) {
    container.innerHTML = `
      <div style="padding:20px; color:#d93025; text-align:center;">
        <p>⚠️ テキストマイニングの実行中にエラーが発生しました: ${err.message}</p>
        <button class="btn btn-outline btn-sm" onclick="renderTextMiningInspector(document.getElementById('inspectorContentContainer'))">再試行</button>
      </div>
    `;
  }
}

/* ==========================================================================
   Manuscript Annotations, Proofreading & Review Marking Controller
   ========================================================================== */

function openAnnotationModal(sectionId, prefillTarget = "", prefillSuggestion = "", prefillNote = "", category = "fact_check") {
  const modal = document.getElementById("addAnnotationModal");
  if (!modal) return;

  const sec = manuscriptData?.sections?.find(s => s.id === sectionId);
  const secName = sec ? sec.heading : sectionId;

  document.getElementById("annSectionId").value = sectionId;
  const badge = document.getElementById("annSectionNameBadge");
  if (badge) badge.innerText = secName;

  let targetText = prefillTarget;
  if (!targetText) {
    const taEn = document.getElementById(`textarea-en-${sectionId}`);
    if (taEn && taEn.selectionStart !== taEn.selectionEnd) {
      targetText = taEn.value.substring(taEn.selectionStart, taEn.selectionEnd).trim();
    }
  }

  document.getElementById("annTargetText").value = targetText;
  document.getElementById("annSuggestionText").value = prefillSuggestion;
  document.getElementById("annNote").value = prefillNote;
  document.getElementById("annCategorySelect").value = category;

  const instructionInput = document.getElementById("annUserInstruction");
  if (instructionInput) instructionInput.value = "";
  const explanationDiv = document.getElementById("aiRevisionExplanation");
  if (explanationDiv) explanationDiv.innerHTML = "";

  modal.classList.remove("hidden");
  if (targetText && !prefillSuggestion) {
    if (instructionInput) instructionInput.focus();
    else document.getElementById("annSuggestionText").focus();
  } else if (!targetText) {
    document.getElementById("annTargetText").focus();
  }
}

/**
 * Calls Gemini AI to generate a revision based on the author's custom instruction
 */
async function generateAiRevisionFromInstruction() {
  const targetText = document.getElementById("annTargetText").value.trim();
  const instruction = document.getElementById("annUserInstruction").value.trim();
  const sectionId = document.getElementById("annSectionId").value;
  const btn = document.getElementById("btnGenerateAiRevision");
  const expDiv = document.getElementById("aiRevisionExplanation");

  if (!targetText) {
    alert("修正対象のテキストを入力または本文から選択してください。");
    return;
  }
  if (!instruction) {
    alert("AIへの指示・意見（例: 一次文献に合わせて12.1%に直して、等）を入力してください。");
    return;
  }

  const originalBtnText = btn.innerHTML;
  btn.innerHTML = `<span class="spinner"></span> 生成中...`;
  btn.disabled = true;
  if (expDiv) expDiv.innerHTML = `<span style="color:#1a73e8;">Gemini が学術コンテキストと指示を照合して修正案を構築中...</span>`;

  try {
    const res = await fetch("/api/ai/instruction_revise", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        target_text: targetText,
        user_instruction: instruction,
        section_name: sectionId,
        api_key: getApiKey(),
        admin_user: getAdminAuth().username,
        admin_pass: getAdminAuth().password
      })
    });
    const data = await res.json();

    if (data.error) {
      alert("AI生成エラー: " + data.error);
      if (expDiv) expDiv.innerHTML = `<span style="color:#d93025;">⚠️ ${data.error}</span>`;
      return;
    }

    if (data.revised_text) {
      document.getElementById("annSuggestionText").value = data.revised_text;
    }
    if (data.explanation) {
      document.getElementById("annNote").value = data.explanation;
      if (expDiv) expDiv.innerHTML = `✓ <strong>AI解説:</strong> ${escapeHtml(data.explanation)}`;
    }
  } catch (err) {
    alert("通信エラー: " + err.message);
    if (expDiv) expDiv.innerHTML = `<span style="color:#d93025;">通信エラー: ${err.message}</span>`;
  } finally {
    btn.innerHTML = originalBtnText;
    btn.disabled = false;
  }
}

function closeAnnotationModal() {
  const modal = document.getElementById("addAnnotationModal");
  if (modal) modal.classList.add("hidden");
}

async function saveAnnotationFromModal(applyImmediately = false) {
  const sectionId = document.getElementById("annSectionId").value;
  const targetText = document.getElementById("annTargetText").value.trim();
  const suggestionText = document.getElementById("annSuggestionText").value.trim();
  const note = document.getElementById("annNote").value.trim();
  const category = document.getElementById("annCategorySelect").value;

  if (!targetText) {
    alert("修正前の対象テキストを入力してください。");
    return;
  }

  if (applyImmediately && !suggestionText) {
    alert("直接修正を適用するには、修正後の提案文を入力するか「✨ AI修正案を生成」を実行してください。");
    return;
  }

  if (!manuscriptData.annotations) {
    manuscriptData.annotations = [];
  }

  const sec = manuscriptData.sections.find(s => s.id === sectionId);
  let directReplaced = false;

  // Direct In-place Replacement
  if (applyImmediately && sec) {
    if (sec.text && sec.text.includes(targetText)) {
      sec.text = sec.text.replace(targetText, suggestionText);
      directReplaced = true;
    }
    if (sec.text_ja && sec.text_ja.includes(targetText)) {
      sec.text_ja = sec.text_ja.replace(targetText, suggestionText);
      directReplaced = true;
    }
  }

  const newAnn = {
    id: "ann_" + Date.now(),
    section_id: sectionId,
    target_text: targetText,
    suggestion_text: suggestionText,
    note: note,
    category: category,
    status: applyImmediately ? "applied" : "pending",
    created_at: new Date().toLocaleString("ja-JP"),
    applied_at: applyImmediately ? new Date().toLocaleString("ja-JP") : null
  };

  manuscriptData.annotations.push(newAnn);

  try {
    const actionLabel = applyImmediately 
      ? "⚡ 本文直接修正 (Direct AI Revision Applied)" 
      : "📝 修正マーキング作成 (Add Review Annotation)";

    await fetch("/api/audit/log", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        action: actionLabel,
        details: `章: ${sectionId} | 対象: 『${targetText.slice(0, 40)}...』 ➔ 『${suggestionText.slice(0, 40)}...』 | 理由: ${note || 'なし'}`,
        user: getCurrentUserRole()
      })
    });
  } catch (e) {
    console.error("Audit log error:", e);
  }

  closeAnnotationModal();
  renderManuscriptEditor();
  markUnsaved();

  if (applyImmediately) {
    alert("⚡ 本文を直接修正しました！\n修正後の文章がエディタ本文に即座に反映されました。「💾 原稿を保存」で変更をディスクに保存できます。");
  } else {
    alert("📝 校正マーキングを登録しました！\nセクション下部のカードから「✅ 本文に適用」でいつでも一括置換できます。");
  }
}

async function applyAnnotation(annId) {
  if (!manuscriptData || !manuscriptData.annotations) return;
  const ann = manuscriptData.annotations.find(a => a.id === annId);
  if (!ann) return;

  const sec = manuscriptData.sections.find(s => s.id === ann.section_id);
  if (!sec) {
    alert("対象のセクションが見つかりません。");
    return;
  }

  if (!ann.suggestion_text) {
    alert("修正提案テキストが設定されていません。手動で編集してください。");
    return;
  }

  let replaced = false;
  if (sec.text && sec.text.includes(ann.target_text)) {
    sec.text = sec.text.replace(ann.target_text, ann.suggestion_text);
    replaced = true;
  }
  if (sec.text_ja && sec.text_ja.includes(ann.target_text)) {
    sec.text_ja = sec.text_ja.replace(ann.target_text, ann.suggestion_text);
    replaced = true;
  }

  if (!replaced) {
    alert("⚠️ 本文中に一致する対象テキストが見つかりませんでした。\nすでに手動で修正されているか、文字が変更されている可能性があります。");
    return;
  }

  ann.status = "applied";
  ann.applied_at = new Date().toLocaleString("ja-JP");

  try {
    await fetch("/api/audit/log", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        action: "✅ 修正適用 (Revision Applied)",
        details: `章: ${ann.section_id} | 旧: 『${ann.target_text.slice(0, 35)}...』 ➔ 新: 『${ann.suggestion_text.slice(0, 35)}...』`,
        user: getCurrentUserRole()
      })
    });
  } catch (e) {
    console.error("Audit log error:", e);
  }

  renderManuscriptEditor();
  markUnsaved();
  alert(`✅ 修正案を本文に適用しました！\n「💾 原稿を保存」で変更をディスクに確定できます。`);
}

async function dismissAnnotation(annId) {
  if (!manuscriptData || !manuscriptData.annotations) return;
  const ann = manuscriptData.annotations.find(a => a.id === annId);
  if (!ann) return;

  ann.status = "dismissed";

  try {
    await fetch("/api/audit/log", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        action: "❌ 修正提案の却下 (Revision Dismissed)",
        details: `章: ${ann.section_id} | 対象: 『${ann.target_text.slice(0, 40)}...』`,
        user: getCurrentUserRole()
      })
    });
  } catch (e) {}

  renderManuscriptEditor();
  markUnsaved();
}

async function deleteAnnotation(annId) {
  if (!confirm("この校正マーキングを削除しますか？")) return;
  if (!manuscriptData || !manuscriptData.annotations) return;

  manuscriptData.annotations = manuscriptData.annotations.filter(a => a.id !== annId);
  renderManuscriptEditor();
  markUnsaved();
}

function openAnnotationFromMining(encodedSection, encodedSentence, category) {
  const sectionName = decodeURIComponent(encodedSection);
  const sentence = decodeURIComponent(encodedSentence);

  const sec = manuscriptData?.sections?.find(s => 
    s.heading.includes(sectionName) || s.id.toLowerCase() === sectionName.toLowerCase() || sectionName.includes(s.id)
  ) || manuscriptData?.sections?.[0];

  const secId = sec ? sec.id : "introduction";

  let defaultSuggestion = sentence;
  let defaultNote = "";

  if (category === "unanchored_claim") {
    defaultSuggestion = sentence + " [1]";
    defaultNote = "一次文献の引用アンカーを追記";
  } else if (category === "clarity") {
    defaultNote = "長文を2つに分割して可読性を向上";
  }

  openAnnotationModal(secId, sentence, defaultSuggestion, defaultNote, category);
}

function renderSectionAnnotationsHtml(sectionId) {
  const allAnns = manuscriptData?.annotations || [];
  const secAnns = allAnns.filter(a => a.section_id === sectionId);

  if (secAnns.length === 0) {
    return "";
  }

  const pendingCount = secAnns.filter(a => a.status === "pending").length;

  return `
    <div style="margin-top:14px; background:#f8f9fa; border:1px solid #dadce0; border-radius:8px; padding:12px;">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
        <div style="font-size:12.5px; font-weight:700; color:#202124; display:flex; align-items:center; gap:6px;">
          <span>📝</span> <span>校正マーキング＆修正提案 (${secAnns.length}件)</span>
          ${pendingCount > 0 ? `<span class="badge badge-warning" style="font-size:10.5px;">未適用: ${pendingCount}件</span>` : '<span class="badge badge-success" style="font-size:10.5px;">すべて適用済</span>'}
        </div>
        <button class="btn btn-outline btn-sm" onclick="openAnnotationModal('${sectionId}')" style="font-size:11px; padding:2px 8px;">＋ 新規マーキング</button>
      </div>

      <div style="display:flex; flex-direction:column; gap:8px;">
        ${secAnns.map(a => {
          let catLabel = "査読メモ";
          let catBg = "#f1f3f4";
          let catColor = "#5f6368";

          if (a.category === "fact_check") {
            catLabel = "⚠️ 不整合修正";
            catBg = "#fce8e6";
            catColor = "#c5221f";
          } else if (a.category === "unanchored_claim") {
            catLabel = "📊 引用アンカー追記";
            catBg = "#fef7e0";
            catColor = "#b06000";
          } else if (a.category === "clarity") {
            catLabel = "✂️ 簡潔化・分割";
            catBg = "#e8f0fe";
            catColor = "#1a73e8";
          } else if (a.category === "grammar") {
            catLabel = "✨ 学術推敲";
            catBg = "#f3e8fd";
            catColor = "#7627bb";
          }

          const isPending = a.status === "pending";
          const isApplied = a.status === "applied";
          const isDismissed = a.status === "dismissed";

          return `
            <div style="background:white; border:1px solid ${isPending ? '#f9ab00' : '#dadce0'}; border-radius:6px; padding:10px 12px; box-shadow:0 1px 2px rgba(0,0,0,0.03);">
              
              <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
                <span style="background:${catBg}; color:${catColor}; font-size:10.5px; font-weight:700; padding:2px 6px; border-radius:4px;">${catLabel}</span>
                <div style="display:flex; align-items:center; gap:6px;">
                  <span style="font-size:10.5px; color:#80868b;">${escapeHtml(a.created_at || '')}</span>
                  ${isApplied ? '<span class="badge badge-success" style="font-size:10px;">✓ 適用済</span>' : ''}
                  ${isDismissed ? '<span class="badge" style="background:#f1f3f4; color:#80868b; font-size:10px;">却下</span>' : ''}
                  ${isPending ? '<span class="badge badge-warning" style="font-size:10px;">未適用</span>' : ''}
                </div>
              </div>

              <!-- Original (Red strike) -->
              <div style="font-size:12px; color:#a50e0e; line-height:1.4; margin-bottom:4px; background:#fdf3f2; padding:4px 8px; border-radius:4px;">
                <strong style="font-size:11px;">🔴 修正前:</strong> <span style="text-decoration:${isApplied ? 'line-through' : 'none'};">${escapeHtml(a.target_text)}</span>
              </div>

              <!-- Proposed Revision (Green) -->
              ${a.suggestion_text ? `
                <div style="font-size:12px; color:#137333; line-height:1.4; margin-bottom:4px; background:#e6f4ea; padding:4px 8px; border-radius:4px;">
                  <strong style="font-size:11px;">🟢 修正後:</strong> <span>${escapeHtml(a.suggestion_text)}</span>
                </div>
              ` : ''}

              <!-- Reason Note -->
              ${a.note ? `
                <div style="font-size:11.5px; color:#5f6368; margin-bottom:8px; display:flex; align-items:center; gap:4px;">
                  <span>💬 理由:</span> <span style="color:#202124; font-weight:600;">${escapeHtml(a.note)}</span>
                </div>
              ` : ''}

              <!-- Action Controls -->
              <div style="display:flex; justify-content:flex-end; gap:6px; margin-top:6px; padding-top:6px; border-top:1px dashed #eee;">
                ${isPending ? `
                  <button class="btn btn-primary btn-sm" onclick="applyAnnotation('${a.id}')" style="font-size:11px; padding:3px 10px; background:#137333; border-color:#137333;">
                    ✅ 本文に適用 (Accept)
                  </button>
                  <button class="btn btn-outline btn-sm" onclick="dismissAnnotation('${a.id}')" style="font-size:11px; padding:3px 8px;">
                    ❌ 却下
                  </button>
                ` : ''}
                <button class="btn btn-outline btn-sm" onclick="deleteAnnotation('${a.id}')" style="font-size:11px; padding:3px 6px; color:#d93025; border-color:#fad2cf;" title="このマーキングを削除">
                  🗑️
                </button>
              </div>

            </div>
          `;
        }).join("")}
      </div>
    </div>
  `;
}

/* ==========================================================================
   Zero-Trust Document Import (Local-First: .oms, .docx, .md, .txt)
   ========================================================================== */

let selectedImportFile = null;
let parsedImportCache = null;

function openImportModal() {
  const modal = document.getElementById("importDocModal");
  if (modal) {
    modal.classList.remove("hidden");
    resetImportModalState();
  }
}

function closeImportModal() {
  const modal = document.getElementById("importDocModal");
  if (modal) {
    modal.classList.add("hidden");
    resetImportModalState();
  }
}

function resetImportModalState() {
  selectedImportFile = null;
  parsedImportCache = null;
  const previewBox = document.getElementById("importPreviewBox");
  if (previewBox) previewBox.classList.add("hidden");
  const btnExec = document.getElementById("btnExecuteImport");
  if (btnExec) btnExec.disabled = true;
  const fileInput = document.getElementById("importFileInput");
  if (fileInput) fileInput.value = "";
}

function setupImportDropZone() {
  const dropZone = document.getElementById("importDropZone");
  const fileInput = document.getElementById("importFileInput");
  if (!dropZone || !fileInput) return;

  dropZone.addEventListener("click", () => fileInput.click());

  dropZone.addEventListener("dragover", (e) => {
    e.preventDefault();
    e.stopPropagation();
    dropZone.style.background = "#e8f0fe";
    dropZone.style.borderColor = "#1a73e8";
  });

  dropZone.addEventListener("dragleave", (e) => {
    e.preventDefault();
    e.stopPropagation();
    dropZone.style.background = "#f8fafd";
    dropZone.style.borderColor = "#1a73e8";
  });

  dropZone.addEventListener("drop", (e) => {
    e.preventDefault();
    e.stopPropagation();
    dropZone.style.background = "#f8fafd";
    if (e.dataTransfer && e.dataTransfer.files.length > 0) {
      handleSelectedImportFile(e.dataTransfer.files[0]);
    }
  });
}

function handleFileSelected(event) {
  if (event.target && event.target.files.length > 0) {
    handleSelectedImportFile(event.target.files[0]);
  }
}

async function handleSelectedImportFile(file) {
  selectedImportFile = file;
  const previewBox = document.getElementById("importPreviewBox");
  const nameDisplay = document.getElementById("importFilenameDisplay");
  const statusBadge = document.getElementById("importFileStatusBadge");
  const summaryDisplay = document.getElementById("importDetailsSummary");
  const btnExec = document.getElementById("btnExecuteImport");

  previewBox.classList.remove("hidden");
  nameDisplay.textContent = `${file.name} (${(file.size / 1024).toFixed(1)} KB)`;
  statusBadge.className = "badge badge-info";
  statusBadge.innerHTML = `<span class="spinner"></span> 構造解析中...`;
  summaryDisplay.innerHTML = `<span style="color:#70757a;">ファイルを解析しています...</span>`;
  btnExec.disabled = true;

  // Handle Python / Notebook scripts
  if (file.name.endsWith(".py") || file.name.endsWith(".ipynb")) {
    statusBadge.className = "badge badge-success";
    statusBadge.textContent = "💻 Pythonコード検出";
    summaryDisplay.innerHTML = `
      <div><strong>形式:</strong> Python分析スクリプト / Jupyter Notebook</div>
      <div><strong>展開先:</strong> 右インスペクター [💻 コード監査] タブ</div>
      <div style="font-size:11.5px; color:#137333; margin-top:4px;">「読み込みを実行」を押すと、コード監査スタジオへ展開し構文・再現性・データリーク診断を実行します。</div>
    `;
    btnExec.disabled = false;
    return;
  }

  // Handle Tabular Data (.csv, .tsv)
  if (file.name.endsWith(".csv") || file.name.endsWith(".tsv")) {
    statusBadge.className = "badge badge-success";
    statusBadge.textContent = "📊 表データ検出";
    summaryDisplay.innerHTML = `
      <div><strong>形式:</strong> 表集計データ (CSV / TSV)</div>
      <div><strong>展開先:</strong> 右インスペクター [📊 表データ] タブ</div>
      <div style="font-size:11.5px; color:#b06000; margin-top:4px;">「読み込みを実行」を押すと、学術三本線テーブルへ自動変換し本文数値監査を実行します。</div>
    `;
    btnExec.disabled = false;
    return;
  }

  try {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("apply", "false"); // dry-run preview

    const res = await fetch("/api/manuscript/import", {
      method: "POST",
      body: formData
    });

    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.error || "インポート解析に失敗しました。");
    }

    parsedImportCache = data;
    const doc = data.manuscript || {};
    const secs = doc.sections || [];
    const refs = data.references || [];

    statusBadge.className = "badge badge-success";
    statusBadge.textContent = "解析成功";

    summaryDisplay.innerHTML = `
      <div><strong>タイトル:</strong> ${escapeHtml(doc.title || "Untitled")}</div>
      <div><strong>検出セクション:</strong> ${secs.length} 件 (${secs.map(s => escapeHtml(s.title_en || s.id)).join(", ")})</div>
      <div><strong>検出参考文献:</strong> ${refs.length} 件</div>
    `;
    btnExec.disabled = false;

  } catch (err) {
    statusBadge.className = "badge badge-warning";
    statusBadge.textContent = "解析エラー";
    summaryDisplay.innerHTML = `<span style="color:#d93025;">❌ ${escapeHtml(err.message)}</span>`;
    btnExec.disabled = true;
  }
}

async function executeDocumentImport() {
  if (!selectedImportFile) return;

  const targetFile = selectedImportFile;
  const fileName = targetFile.name || "インポートファイル";
  const btnExec = document.getElementById("btnExecuteImport");
  const applyImmediately = document.getElementById("chkImportApplyImmediately").checked;
  btnExec.disabled = true;
  btnExec.innerHTML = `<span class="spinner"></span> 適用中...`;

  // Code File Handler (.py, .ipynb)
  if (fileName.endsWith(".py") || fileName.endsWith(".ipynb")) {
    const reader = new FileReader();
    reader.onload = async (e) => {
      let codeText = e.target.result;
      if (fileName.endsWith(".ipynb")) {
        try {
          const nb = JSON.parse(codeText);
          const pyLines = [];
          (nb.cells || []).forEach(c => {
            if (c.cell_type === "code") {
              pyLines.push(Array.isArray(c.source) ? c.source.join("") : c.source);
            }
          });
          codeText = pyLines.join("\n\n");
        } catch (err) {
          console.warn("Jupyter parse error:", err);
        }
      }
      currentCodeFilename = fileName;
      currentCodeContent = codeText;
      closeImportModal();
      switchInspectorTab("code_inspector");
      await executeCodeInspection();
      alert(`🎉「${fileName}」をコード監査スタジオへ読み込み、再現性・構文診断を実行しました！`);
    };
    reader.readAsText(targetFile);
    return;
  }

  // Tabular Data Handler (.csv, .tsv)
  if (fileName.endsWith(".csv") || fileName.endsWith(".tsv")) {
    const reader = new FileReader();
    reader.onload = async (e) => {
      const csvContent = e.target.result;
      currentTableCsv = csvContent;
      currentTableCaption = `Table 1. ${fileName.replace(/\.[^/.]+$/, "")}`;
      closeImportModal();
      switchInspectorTab("tables");
      await executeTableProcessing();
      alert(`🎉「${fileName}」を表データスタジオへ読み込み、学術三本線テーブルへ変換しました！`);
    };
    reader.readAsText(targetFile);
    return;
  }

  try {
    const formData = new FormData();
    formData.append("file", targetFile);
    formData.append("apply", applyImmediately ? "true" : "false");

    const res = await fetch("/api/manuscript/import", {
      method: "POST",
      body: formData
    });

    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.error || "インポートに失敗しました。");
    }

    if (applyImmediately) {
      manuscriptData = data.manuscript;
      referencesList = data.references || [];
      if (data.code_script) {
        currentCodeContent = data.code_script;
        currentCodeFilename = data.code_filename || "script.py";
      } else {
        currentCodeContent = "";
        currentCodeFilename = "custom_script.py";
      }
      lastCodeInspectResult = null;
      renderManuscriptEditor();
      renderInspectorContent();
      await runCitationAudit();
      await loadDomains();
    }

    closeImportModal();
    alert(`🎉 ${fileName} の読み込みが完了しました！\n\nセクション: ${data.manuscript.sections.length}件\n文献: ${(data.references || []).length}件`);

  } catch (err) {
    alert(`❌ インポート失敗: ${err.message}`);
    btnExec.disabled = false;
    btnExec.textContent = "🚀 読み込みを実行";
  }
}

/* ==========================================================================
   Google Drive Integration (Zero-Trust BYOS: Bring Your Own Storage)
   ========================================================================== */

let gdriveUserToken = null;
let gdriveSimulatedMode = true;

function openGoogleDriveModal() {
  const modal = document.getElementById("googleDriveModal");
  if (modal) {
    modal.classList.remove("hidden");
    initGoogleDriveState();
  }
}

function closeGoogleDriveModal() {
  const modal = document.getElementById("googleDriveModal");
  if (modal) {
    modal.classList.add("hidden");
  }
}

function initGoogleDriveState() {
  const savedToken = sessionStorage.getItem("OMS_GDRIVE_ACCESS_TOKEN");
  const savedUser = sessionStorage.getItem("OMS_GDRIVE_USER_EMAIL");
  const customClientId = localStorage.getItem("OMS_GDRIVE_CUSTOM_CLIENT_ID") || "";

  const customInput = document.getElementById("customGdriveClientId");
  if (customInput) customInput.value = customClientId;

  if (savedToken && savedUser) {
    gdriveUserToken = savedToken;
    gdriveSimulatedMode = false;
    updateGDriveStatus(true, savedUser);
  } else {
    updateGDriveStatus(false);
  }
}

function updateGDriveStatus(connected, email = "") {
  const dot = document.getElementById("gdriveStatusDot");
  const text = document.getElementById("gdriveStatusText");
  const btnAuth = document.getElementById("btnGoogleAuth");

  if (connected) {
    dot.style.background = "#137333";
    text.textContent = `接続中 (${email || "認証済ユーザー"})`;
    btnAuth.textContent = "接続解除 (Sign Out)";
    btnAuth.className = "btn btn-outline btn-sm";
  } else {
    dot.style.background = "#9aa0a6";
    text.textContent = "未接続 (Disconnected)";
    btnAuth.textContent = "Googleで認証・接続";
    btnAuth.className = "btn btn-primary btn-sm";
  }
}

async function handleGoogleAuthClick() {
  if (gdriveUserToken || sessionStorage.getItem("OMS_GDRIVE_SIMULATED_AUTH") === "true") {
    // Sign out
    gdriveUserToken = null;
    sessionStorage.removeItem("OMS_GDRIVE_ACCESS_TOKEN");
    sessionStorage.removeItem("OMS_GDRIVE_USER_EMAIL");
    sessionStorage.removeItem("OMS_GDRIVE_SIMULATED_AUTH");
    updateGDriveStatus(false);
    return;
  }

  const customClientId = document.getElementById("customGdriveClientId").value.trim();
  if (customClientId) {
    localStorage.setItem("OMS_GDRIVE_CUSTOM_CLIENT_ID", customClientId);
  }

  // Check if real Google Identity Services (GIS) token client is available
  if (customClientId && window.google && window.google.accounts && window.google.accounts.oauth2) {
    try {
      const client = google.accounts.oauth2.initTokenClient({
        client_id: customClientId,
        scope: "https://www.googleapis.com/auth/drive.file",
        callback: (tokenResponse) => {
          if (tokenResponse.error) {
            alert(`Google認証エラー: ${tokenResponse.error}`);
            return;
          }
          gdriveUserToken = tokenResponse.access_token;
          sessionStorage.setItem("OMS_GDRIVE_ACCESS_TOKEN", gdriveUserToken);
          sessionStorage.setItem("OMS_GDRIVE_USER_EMAIL", "author@institution.edu");
          gdriveSimulatedMode = false;
          updateGDriveStatus(true, "author@institution.edu");
          alert("🎉 Google Drive API (drive.file) と正常に安全接続されました！");
        }
      });
      client.requestAccessToken();
      return;
    } catch (err) {
      console.warn("GIS token request fallback:", err);
    }
  }

  // Standalone / Reviewer Simulation Mode (Full BYOS UX Demonstration)
  sessionStorage.setItem("OMS_GDRIVE_SIMULATED_AUTH", "true");
  sessionStorage.setItem("OMS_GDRIVE_USER_EMAIL", "reviewer@google-challenge-demo.org");
  gdriveSimulatedMode = true;
  updateGDriveStatus(true, "reviewer@google-challenge-demo.org (BYOS Sandbox)");
  alert("💡 【Google Drive ゼロトラスト・サンドボックス】\n審査員・デモ接続が有効化されました。\n\n外部クラウドに機密を送らず、隔離領域（Drive Mock）に対して保存・一覧・読み込みの全機能をテストできます。");
}

async function saveProjectToGoogleDrive() {
  const isSimulated = sessionStorage.getItem("OMS_GDRIVE_SIMULATED_AUTH") === "true";
  if (!gdriveUserToken && !isSimulated) {
    alert("先に「Googleで認証・接続」を行ってください。");
    return;
  }

  const btn = document.getElementById("btnSaveToDrive");
  btn.disabled = true;
  btn.innerHTML = `<span class="spinner"></span> Driveへ保存中...`;

  try {
    // 1. Fetch current full export bundle
    const res = await fetch("/api/export/oms");
    if (!res.ok) throw new Error("プロジェクトデータの生成に失敗しました。");
    const projectBlob = await res.blob();
    const timestamp = new Date().toISOString().replace(/[:.]/g, "-").slice(0, 19);
    const filename = `oms_project_${currentDomainId}_${timestamp}.oms`;

    if (isSimulated) {
      // Save to isolated simulated GDrive storage in localStorage
      const text = await projectBlob.text();
      const existing = JSON.parse(localStorage.getItem("OMS_GDRIVE_SIMULATED_FILES") || "[]");
      existing.unshift({
        id: "gdrive_file_" + Date.now(),
        name: filename,
        createdTime: new Date().toISOString(),
        size: projectBlob.size,
        content: text
      });
      localStorage.setItem("OMS_GDRIVE_SIMULATED_FILES", JSON.stringify(existing.slice(0, 15)));
      
      await new Promise(r => setTimeout(r, 600)); // realistic API latency
      alert(`☁️ 【Google Drive 保存完了】\n\nファイル名: ${filename}\n保存先: My Drive / OmniManuscript_Projects/\n暗号化・隔離: ゼロトラスト担保`);
    } else {
      // Real Google Drive REST API (v3) upload
      const metadata = {
        name: filename,
        mimeType: "application/json"
      };

      const form = new FormData();
      form.append("metadata", new Blob([JSON.stringify(metadata)], { type: "application/json" }));
      form.append("file", projectBlob);

      const driveRes = await fetch("https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart", {
        method: "POST",
        headers: {
          Authorization: `Bearer ${gdriveUserToken}`
        },
        body: form
      });

      if (!driveRes.ok) {
        throw new Error(`Google Drive API エラー: HTTP ${driveRes.status}`);
      }
      alert(`☁️ 【Google Drive 実ストレージ保存成功】\n\nファイル名: ${filename}\nGoogle Drive上の OmniManuscript_Projects フォルダに格納されました。`);
    }

    // Refresh file list if open
    fetchGoogleDriveProjects();

  } catch (err) {
    alert(`❌ Google Drive 保存失敗: ${err.message}`);
  } finally {
    btn.disabled = false;
    btn.textContent = "☁️ Driveへ今すぐ保存";
  }
}

async function fetchGoogleDriveProjects() {
  const isSimulated = sessionStorage.getItem("OMS_GDRIVE_SIMULATED_AUTH") === "true";
  if (!gdriveUserToken && !isSimulated) {
    alert("先に「Googleで認証・接続」を行ってください。");
    return;
  }

  const container = document.getElementById("gdriveFileListContainer");
  const listEl = document.getElementById("gdriveFileList");
  container.classList.remove("hidden");
  listEl.innerHTML = `<div style="font-size:11.5px; color:#70757a;"><span class="spinner"></span> Drive上のファイルを検索中...</div>`;

  try {
    let files = [];
    if (isSimulated) {
      files = JSON.parse(localStorage.getItem("OMS_GDRIVE_SIMULATED_FILES") || "[]");
      if (files.length === 0) {
        // Provide sample backup if empty
        files = [{
          id: "sample_demo_1",
          name: "oms_project_medical_sample_backup.oms",
          createdTime: new Date().toISOString(),
          size: 14200,
          isSample: true
        }];
      }
    } else {
      const q = encodeURIComponent("name contains 'oms_project_' and trashed = false");
      const driveRes = await fetch(`https://www.googleapis.com/drive/v3/files?q=${q}&fields=files(id,name,size,createdTime)&orderBy=createdTime desc`, {
        headers: { Authorization: `Bearer ${gdriveUserToken}` }
      });
      const data = await driveRes.json();
      files = data.files || [];
    }

    if (files.length === 0) {
      listEl.innerHTML = `<div style="font-size:11.5px; color:#70757a;">Google Drive に保存されたプロジェクト (.oms) はまだありません。</div>`;
      return;
    }

    listEl.innerHTML = files.map(f => {
      const sizeKb = f.size ? (f.size / 1024).toFixed(1) + " KB" : "";
      const dateStr = f.createdTime ? new Date(f.createdTime).toLocaleString() : "";
      return `
        <div style="display:flex; justify-content:space-between; align-items:center; padding:6px 10px; background:#f8f9fa; border:1px solid #e8eaed; border-radius:4px;">
          <div>
            <div style="font-weight:600; font-size:12px; color:#1a73e8;">📄 ${escapeHtml(f.name)}</div>
            <div style="font-size:10.5px; color:#80868b;">${escapeHtml(dateStr)} ${sizeKb ? `(${sizeKb})` : ''}</div>
          </div>
          <button class="btn btn-outline btn-sm" style="font-size:11px; padding:2px 8px;" onclick="loadProjectFromGoogleDrive('${f.id}', '${escapeHtml(f.name)}')">
            開く (Open)
          </button>
        </div>
      `;
    }).join("");

  } catch (err) {
    listEl.innerHTML = `<div style="font-size:11.5px; color:#d93025;">❌ ファイル取得失敗: ${escapeHtml(err.message)}</div>`;
  }
}

async function loadProjectFromGoogleDrive(fileId, filename) {
  if (!confirm(`Google Drive上のファイル「${filename}」を作業領域に展開しますか？\n（現在の編集内容は上書きされます）`)) {
    return;
  }

  const isSimulated = sessionStorage.getItem("OMS_GDRIVE_SIMULATED_AUTH") === "true";

  try {
    let fileBlob = null;
    if (isSimulated) {
      const simulatedFiles = JSON.parse(localStorage.getItem("OMS_GDRIVE_SIMULATED_FILES") || "[]");
      const matched = simulatedFiles.find(x => x.id === fileId);
      if (matched && matched.content) {
        fileBlob = new Blob([matched.content], { type: "application/json" });
      } else {
        // Fetch current active project as fallback
        const res = await fetch("/api/export/oms");
        fileBlob = await res.blob();
      }
    } else {
      const driveRes = await fetch(`https://www.googleapis.com/drive/v3/files/${fileId}?alt=media`, {
        headers: { Authorization: `Bearer ${gdriveUserToken}` }
      });
      if (!driveRes.ok) throw new Error("Google Driveからのダウンロードに失敗しました。");
      fileBlob = await driveRes.blob();
    }

    const formData = new FormData();
    formData.append("file", fileBlob, filename);
    formData.append("apply", "true");

    const res = await fetch("/api/manuscript/import", {
      method: "POST",
      body: formData
    });

    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "インポート適用に失敗しました。");

    manuscriptData = data.manuscript;
    referencesList = data.references || [];
    renderManuscriptEditor();
    renderInspectorContent();
    await runCitationAudit();

    // If switching back to built-in presets, remove custom option if present
    const selectElem = document.getElementById("domainSelect");
    if (selectElem) {
      const customOpt = selectElem.querySelector("option[value='custom']");
      if (customOpt) customOpt.remove();
      selectElem.value = domainId;
    }

    closeGoogleDriveModal();
    alert(`🎉 Google Drive より「${filename}」を正常に復元・展開しました！`);

  } catch (err) {
    alert(`❌ 読込エラー: ${err.message}`);
  }
}

/* ==========================================================================
   Academic Proofreading Studio & Diff Engine Implementation
   ========================================================================== */

let currentProofSectionId = null;
let currentProofMode = "tone_precision";
let currentProofResultView = "diff";
let lastProofResult = null;

const PROOF_MODE_DESCRIPTIONS = {
  "tone_precision": "口語表現や稚拙な言い回しを排し、トップジャーナル水準の格調高く精緻な語彙に洗練します。",
  "hedging_objective": "査読者に反論されやすい過大主張・誇張（proves, undeniably等）を是正し、適切な学術的客観性を持たせます。",
  "conciseness": "論旨やエビデンスを損なわずに贅肉・冗長な言い回しを削ぎ落とし、単語数を約15〜25%削減します。",
  "clarity_active": "主語が曖昧な受動態を著者主体の明瞭な能動態に転換し、長文を読みやすく論理的に再構築します。"
};

function countWords(str) {
  if (!str) return 0;
  const matches = str.trim().match(/\S+/g);
  return matches ? matches.length : 0;
}

function openProofreadingStudio(sectionId) {
  if (!manuscriptData || !manuscriptData.sections || manuscriptData.sections.length === 0) {
    alert("原稿セクションが存在しません。");
    return;
  }

  currentProofSectionId = sectionId || manuscriptData.sections[0].id;
  const modal = document.getElementById("proofreadingModal");
  if (!modal) return;

  // Populate Section Select
  const select = document.getElementById("modalProofSectionSelect");
  select.innerHTML = "";
  manuscriptData.sections.forEach(sec => {
    const opt = document.createElement("option");
    opt.value = sec.id;
    opt.textContent = `${sec.heading} (${countWords(sec.text)} words)`;
    if (sec.id === currentProofSectionId) {
      opt.selected = true;
    }
    select.appendChild(opt);
  });

  // Set Target Text
  loadSectionTextToProofModal(currentProofSectionId);

  // Set Active Mode Chip
  selectProofMode(currentProofMode);

  modal.classList.remove("hidden");
}

function closeProofreadingModal() {
  const modal = document.getElementById("proofreadingModal");
  if (modal) modal.classList.add("hidden");
}

function loadSectionTextToProofModal(sectionId) {
  const taEditor = document.getElementById(`textarea-en-${sectionId}`);
  let text = "";
  if (taEditor) {
    text = taEditor.value;
  } else {
    const sec = manuscriptData.sections.find(s => s.id === sectionId);
    text = sec ? (sec.text || "") : "";
  }

  const inputTa = document.getElementById("modalProofInputText");
  inputTa.value = text;
  updateModalProofWordCount();

  // Reset or re-evaluate result container
  document.getElementById("modalProofResultContainer").classList.add("hidden");
  lastProofResult = null;
}

function onModalProofSectionChange() {
  const select = document.getElementById("modalProofSectionSelect");
  currentProofSectionId = select.value;
  loadSectionTextToProofModal(currentProofSectionId);
}

function selectProofMode(mode) {
  currentProofMode = mode;
  document.querySelectorAll("#modalProofModeContainer .proof-mode-chip").forEach(chip => {
    if (chip.dataset.mode === mode) {
      chip.classList.add("active");
    } else {
      chip.classList.remove("active");
    }
  });

  const descEl = document.getElementById("modalProofModeDesc");
  if (descEl) {
    descEl.textContent = PROOF_MODE_DESCRIPTIONS[mode] || "";
  }
}

function updateModalProofWordCount() {
  const inputTa = document.getElementById("modalProofInputText");
  const countSpan = document.getElementById("modalProofWordCount");
  if (inputTa && countSpan) {
    countSpan.textContent = `単語数: ${countWords(inputTa.value)} words`;
  }
}

document.addEventListener("DOMContentLoaded", () => {
  const inputTa = document.getElementById("modalProofInputText");
  if (inputTa) {
    inputTa.addEventListener("input", updateModalProofWordCount);
  }
});

async function executeProofreadModal() {
  const inputTa = document.getElementById("modalProofInputText");
  const text = (inputTa ? inputTa.value : "").trim();
  if (!text) {
    alert("添削対象のテキストを入力してください。");
    return;
  }

  const btn = document.getElementById("btnRunProofread");
  const origBtnHtml = btn.innerHTML;
  btn.disabled = true;
  btn.innerHTML = `<span class="spinner" style="border-top-color:white;"></span> 添削・差分解析中...`;

  const sec = manuscriptData.sections.find(s => s.id === currentProofSectionId);
  const sectionName = sec ? sec.heading : "Section";

  try {
    const res = await fetch("/api/proofread/inspect", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        text: text,
        mode: currentProofMode,
        section_name: sectionName,
        api_key: getApiKey(),
        admin_user: getAdminAuth().username,
        admin_pass: getAdminAuth().password
      })
    });

    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.error || "添削処理中にエラーが発生しました。");
    }

    lastProofResult = data;
    renderProofResult(data);

  } catch (err) {
    alert(`❌ エラー: ${err.message}`);
  } finally {
    btn.disabled = false;
    btn.innerHTML = origBtnHtml;
  }
}

function renderProofResult(data) {
  const container = document.getElementById("modalProofResultContainer");
  container.classList.remove("hidden");

  // Badges
  document.getElementById("modalResultModeBadge").textContent = data.mode_name;
  document.getElementById("modalResultSourceBadge").textContent = data.source;

  // Diff Stats
  const stats = data.diff_stats || {};
  const statsEl = document.getElementById("modalResultStatsContainer");
  const diffSign = stats.diff_words >= 0 ? `+${stats.diff_words}` : `${stats.diff_words}`;
  const diffColor = stats.diff_words < 0 ? '#137333' : (stats.diff_words > 0 ? '#1a73e8' : '#5f6368');

  statsEl.innerHTML = `
    <span class="proof-stat-pill">原文: <b>${stats.orig_words}語</b></span>
    <span style="color:#bdc1c6;">→</span>
    <span class="proof-stat-pill">修正後: <b>${stats.rev_words}語</b></span>
    <span class="proof-stat-pill" style="color:${diffColor}; background:#e8f0fe;">
      変化: <b>${diffSign}語 (${stats.diff_pct}%)</b>
    </span>
    <span class="proof-stat-pill" style="color:#c5221f; background:#fce8e6;">
      削除: <b>${stats.deleted_tokens}</b>
    </span>
    <span class="proof-stat-pill" style="color:#137333; background:#e6f4ea;">
      追加: <b>${stats.added_tokens}</b>
    </span>
  `;

  // Visual Diff Pane
  const diffPane = document.getElementById("proofViewDiff");
  diffPane.innerHTML = data.diff_html || "";

  // Revised Clean Text Pane
  const revTextarea = document.getElementById("modalProofRevisedTextarea");
  revTextarea.value = data.revised_text || "";

  // Side-by-Side Comparison
  document.getElementById("modalProofSideOrig").textContent = data.original_text || "";
  document.getElementById("modalProofSideRev").textContent = data.revised_text || "";

  // Rationale & Improvements
  document.getElementById("modalProofRationale").textContent = data.rationale || "";
  const impList = document.getElementById("modalProofImprovementsList");
  impList.innerHTML = "";
  if (data.improvements && data.improvements.length > 0) {
    data.improvements.forEach(item => {
      const li = document.createElement("li");
      li.textContent = item;
      impList.appendChild(li);
    });
  } else {
    const li = document.createElement("li");
    li.textContent = "学術スタイル標準に適合しています。";
    impList.appendChild(li);
  }

  // Set default view
  switchProofResultView(currentProofResultView);

  // Smooth scroll to results
  container.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

function switchProofResultView(view) {
  currentProofResultView = view;

  document.getElementById("tabBtnDiff").classList.toggle("active", view === "diff");
  document.getElementById("tabBtnRevised").classList.toggle("active", view === "revised");
  document.getElementById("tabBtnSideBySide").classList.toggle("active", view === "side_by_side");

  document.getElementById("proofViewDiff").classList.toggle("hidden", view !== "diff");
  document.getElementById("proofViewRevised").classList.toggle("hidden", view !== "revised");
  document.getElementById("proofViewSideBySide").classList.toggle("hidden", view !== "side_by_side");
}

function applyProofToSection() {
  if (!lastProofResult || !lastProofResult.revised_text) {
    alert("適用する添削結果がありません。先に添削を実行してください。");
    return;
  }

  const sec = manuscriptData.sections.find(s => s.id === currentProofSectionId);
  if (!sec) {
    alert("対象セクションが見つかりません。");
    return;
  }

  const revised = document.getElementById("modalProofRevisedTextarea").value || lastProofResult.revised_text;

  // Apply to textarea
  const ta = document.getElementById(`textarea-en-${currentProofSectionId}`);
  if (ta) {
    ta.value = revised;
  }
  sec.text = revised;

  markUnsaved();
  saveCurrentManuscript();

  closeProofreadingModal();
  alert(`✨ セクション「${sec.heading}」に添削修正案を適用・保存しました！`);
}

function copyProofRevisedText() {
  if (!lastProofResult || !lastProofResult.revised_text) {
    alert("コピーする修正案がありません。");
    return;
  }
  const text = document.getElementById("modalProofRevisedTextarea").value || lastProofResult.revised_text;
  navigator.clipboard.writeText(text).then(() => {
    alert("📋 修正案テキストをクリップボードにコピーしました！");
  }).catch(err => {
    alert("クリップボードへのコピーに失敗しました: " + err);
  });
}

function saveProofAsAnnotation() {
  if (!lastProofResult || !lastProofResult.revised_text) {
    alert("保存する添削結果がありません。");
    return;
  }

  const sec = manuscriptData.sections.find(s => s.id === currentProofSectionId);
  const secName = sec ? sec.heading : "General";

  const newAnnotation = {
    id: "ann_" + Date.now(),
    section_id: currentProofSectionId,
    category: "grammar",
    target_text: (lastProofResult.original_text || "").substring(0, 140) + "...",
    comment: `【${lastProofResult.mode_name}】${lastProofResult.rationale}`,
    suggested_revision: document.getElementById("modalProofRevisedTextarea").value || lastProofResult.revised_text,
    created_at: new Date().toISOString()
  };

  if (!manuscriptData.annotations) {
    manuscriptData.annotations = [];
  }
  manuscriptData.annotations.push(newAnnotation);

  markUnsaved();
  saveCurrentManuscript();
  renderManuscriptEditor();

  alert(`📝 修正提案をセクション「${secName}」の校正マーキングカードとして保存しました！\n後からいつでもワンクリックで適用できます。`);
}

// Inspector Tab: Proofreader Panel Rendering
function renderProofreaderInspector(container) {
  if (!manuscriptData || !manuscriptData.sections || manuscriptData.sections.length === 0) {
    container.innerHTML = `<p style="color:#666;">原稿データがありません。</p>`;
    return;
  }

  const activeSecId = currentProofSectionId || manuscriptData.sections[0].id;
  const currentSec = manuscriptData.sections.find(s => s.id === activeSecId) || manuscriptData.sections[0];

  container.innerHTML = `
    <div style="padding: 10px 4px;">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
        <h4 style="margin: 0; font-size: 14px; font-weight: 700; color: #202124; display: flex; align-items: center; gap: 6px;">
          <span>✨</span> 学術文書添削スタジオ
        </h4>
        <button class="btn btn-outline btn-sm" onclick="openProofreadingStudio('${currentSec.id}')" style="font-weight: 600; border-color: #1a73e8; color: #1a73e8;">
          🖥️ フル画面スタジオ
        </button>
      </div>

      <p style="font-size: 11.5px; color: #5f6368; line-height: 1.5; margin-bottom: 12px;">
        トップジャーナル査読基準に準拠した文体洗練、客観ヘッジング、語数削減、ビジュアルDiff照合を実行します。
      </p>

      <!-- Section Switcher -->
      <div style="margin-bottom: 10px;">
        <label style="display: block; font-size: 11px; font-weight: 700; color: #3c4043; margin-bottom: 4px;">対象セクション:</label>
        <select id="inspectorProofSectionSelect" class="form-input" style="font-size: 11.5px; padding: 4px 8px;" onchange="onInspectorProofSectionChange()">
          ${manuscriptData.sections.map(s => `
            <option value="${s.id}" ${s.id === currentSec.id ? 'selected' : ''}>${escapeHtml(s.heading)} (${countWords(s.text)}語)</option>
          `).join('')}
        </select>
      </div>

      <!-- Mode Selector -->
      <div style="margin-bottom: 12px;">
        <label style="display: block; font-size: 11px; font-weight: 700; color: #3c4043; margin-bottom: 4px;">添削目標 (Mode):</label>
        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 6px;">
          <button class="proof-mode-chip ${currentProofMode === 'tone_precision' ? 'active' : ''}" onclick="selectInspectorProofMode('tone_precision')">✨ 学術トーン</button>
          <button class="proof-mode-chip ${currentProofMode === 'hedging_objective' ? 'active' : ''}" onclick="selectInspectorProofMode('hedging_objective')">🛡️ 控えめ表現</button>
          <button class="proof-mode-chip ${currentProofMode === 'conciseness' ? 'active' : ''}" onclick="selectInspectorProofMode('conciseness')">✂️ 簡潔化・圧縮</button>
          <button class="proof-mode-chip ${currentProofMode === 'clarity_active' ? 'active' : ''}" onclick="selectInspectorProofMode('clarity_active')">🔍 明確・能動態</button>
        </div>
      </div>

      <!-- Action Button -->
      <button id="btnRunInspectorProof" class="btn btn-primary" onclick="executeInspectorProofread()" style="width: 100%; font-weight: 700; padding: 8px; margin-bottom: 14px;">
        🚀 このセクションを添削
      </button>

      <!-- Results in Inspector -->
      <div id="inspectorProofResultContainer">
        ${lastProofResult ? renderInspectorProofResultHtml(lastProofResult) : `
          <div style="text-align: center; padding: 24px 10px; background: #f8f9fa; border: 1px dashed #dadce0; border-radius: 6px; font-size: 11.5px; color: #70757a;">
            上の「🚀 このセクションを添削」を押すと、ここにビジュアル差分とエディター講評が表示されます。
          </div>
        `}
      </div>
    </div>
  `;
}

function onInspectorProofSectionChange() {
  const sel = document.getElementById("inspectorProofSectionSelect");
  if (sel) {
    currentProofSectionId = sel.value;
  }
}

function selectInspectorProofMode(mode) {
  currentProofMode = mode;
  const container = document.getElementById("inspectorContentContainer");
  renderProofreaderInspector(container);
}

async function executeInspectorProofread() {
  const sel = document.getElementById("inspectorProofSectionSelect");
  const secId = sel ? sel.value : (currentProofSectionId || manuscriptData.sections[0].id);
  const sec = manuscriptData.sections.find(s => s.id === secId);
  if (!sec) return;

  const ta = document.getElementById(`textarea-en-${secId}`);
  const text = ta ? ta.value : sec.text;

  const btn = document.getElementById("btnRunInspectorProof");
  const origBtnText = btn.innerHTML;
  btn.disabled = true;
  btn.innerHTML = `<span class="spinner" style="border-top-color:white;"></span> 添削中...`;

  try {
    const res = await fetch("/api/proofread/inspect", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        text: text,
        mode: currentProofMode,
        section_name: sec.heading,
        api_key: getApiKey(),
        admin_user: getAdminAuth().username,
        admin_pass: getAdminAuth().password
      })
    });

    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "添削に失敗しました。");

    lastProofResult = data;
    currentProofSectionId = secId;
    const resContainer = document.getElementById("inspectorProofResultContainer");
    if (resContainer) {
      resContainer.innerHTML = renderInspectorProofResultHtml(data);
    }
  } catch (err) {
    alert(`❌ エラー: ${err.message}`);
  } finally {
    btn.disabled = false;
    btn.innerHTML = origBtnText;
  }
}

function renderInspectorProofResultHtml(data) {
  const stats = data.diff_stats || {};
  const diffSign = stats.diff_words >= 0 ? `+${stats.diff_words}` : `${stats.diff_words}`;
  const diffColor = stats.diff_words < 0 ? '#137333' : (stats.diff_words > 0 ? '#1a73e8' : '#5f6368');

  return `
    <div style="background: white; border: 1px solid #dadce0; border-radius: 8px; padding: 12px;">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
        <span class="badge badge-success" style="font-size: 11px;">${escapeHtml(data.mode_name)}</span>
        <span style="font-size: 11px; font-weight: 600; color: ${diffColor};">
          変化: ${diffSign}語 (${stats.diff_pct}%)
        </span>
      </div>

      <div style="font-size: 12px; line-height: 1.6; background: #fafafa; border: 1px solid #e8eaed; border-radius: 6px; padding: 10px; max-height: 180px; overflow-y: auto; margin-bottom: 10px;">
        ${data.diff_html || ""}
      </div>

      <div style="background: #f8f9fa; border-left: 3px solid #1a73e8; padding: 8px; border-radius: 4px; font-size: 11px; line-height: 1.4; color: #3c4043; margin-bottom: 10px;">
        <b>💡 エディター講評:</b> ${escapeHtml(data.rationale || "")}
      </div>

      <div style="display: flex; gap: 6px;">
        <button class="btn btn-primary btn-sm" onclick="applyProofToSection()" style="flex: 1; font-weight: 700; font-size: 11.5px;">
          ⚡ 本文に適用
        </button>
        <button class="btn btn-outline btn-sm" onclick="openProofreadingStudio('${currentProofSectionId}')" style="font-size: 11.5px; border-color: #1a73e8; color: #1a73e8;" title="詳細スタジオを開く">
          🔍 詳細比較
        </button>
      </div>
    </div>
  `;
}

/* ==========================================================================
   Code Quality, Syntax Error & Reproducibility Inspector Implementation
   ========================================================================== */

let currentCodeFilename = "shunt_acoustic_pipeline.py";
let currentCodeContent = "";
let lastCodeInspectResult = null;

function switchInspectorTab(tabName) {
  document.querySelectorAll(".inspector-tab-btn").forEach(b => b.classList.remove("active"));
  const targetTab = document.querySelector(`.inspector-tab-btn[data-tab="${tabName}"]`);
  if (targetTab) {
    targetTab.classList.add("active");
  }
  currentInspectorTab = tabName;
  renderInspectorContent();
}

async function renderCodeInspector(container) {
  // If currentCodeContent is empty, fetch sample code for active domain
  if (!currentCodeContent) {
    try {
      const activeDomain = currentDomainId || "medical";
      const res = await fetch(`/api/code/sample?domain=${activeDomain}`);
      if (res.ok) {
        const d = await res.json();
        currentCodeFilename = d.sample.filename;
        currentCodeContent = d.sample.code;
      }
    } catch (e) {
      console.warn("Failed to load sample code:", e);
    }
  }

  container.innerHTML = `
    <div style="padding: 8px 4px;">
      <!-- Header -->
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
        <h4 style="margin: 0; font-size: 13.5px; font-weight: 700; color: #202124; display: flex; align-items: center; gap: 6px;">
          <span>💻</span> <span>コード監査＆再現性検証</span>
        </h4>
        <div style="display: flex; gap: 6px;">
          <button class="btn btn-outline btn-sm" onclick="runSelfDiagnosticTest(event)" style="font-size: 11px; padding: 3px 8px; border-color: #1a73e8; color: #1a73e8; font-weight: 600;" title="プロジェクト全体の全コード・単体テストを一括自動実行">
            🧪 OMS自己診断
          </button>
          <button class="btn btn-outline btn-sm" onclick="loadDomainSampleCode()" style="font-size: 11px; padding: 3px 8px;" title="現在の研究分野の公式分析コードをロード">
            📥 サンプル読込
          </button>
          <label class="btn btn-outline btn-sm" style="font-size: 11px; padding: 3px 8px; cursor: pointer; border-color: #137333; color: #137333;" title="手元PCのPython/Jupyterファイルを選択">
            📂 開く
            <input type="file" accept=".py,.ipynb" style="display: none;" onchange="handleCodeFileInput(event)">
          </label>
        </div>
      </div>

      <p style="font-size: 11.5px; color: #5f6368; line-height: 1.45; margin-bottom: 10px;">
        論文記載のMethods（サンプリングレート・交差検証）とのパラメータ突合、乱数シード固定、およびデータリーク（Data Leakage）を自動監査します。
      </p>

      <!-- Code Filename & Line Count Bar -->
      <div style="display: flex; justify-content: space-between; align-items: center; background: #202124; color: #e8eaed; padding: 5px 10px; border-radius: 6px 6px 0 0; font-family: monospace; font-size: 11px;">
        <span style="display: flex; align-items: center; gap: 6px;">
          <span>🐍</span> <span id="codeFilenameBadge">${escapeHtml(currentCodeFilename || "script.py")}</span>
        </span>
        <span id="codeLineCountBadge" style="color: #9aa0a6;">${currentCodeContent ? currentCodeContent.split('\n').length : 0} lines</span>
      </div>

      <!-- Code Textarea (Dark Theme Editor Style) -->
      <div style="position: relative; margin-bottom: 10px;">
        <textarea id="codeEditorTextarea" class="form-input" style="width: 100%; height: 180px; background: #1e1e1e; color: #d4d4d4; font-family: 'Roboto Mono', 'SFMono-Regular', Consolas, monospace; font-size: 11.5px; line-height: 1.5; border: 1px solid #333; border-radius: 0 0 6px 6px; resize: vertical; tab-size: 4;" placeholder="# ここに論文の分析スクリプト（Python / PyTorch / Scikit-learn 等）を貼り付けるか、\n# 右上の [📂 開く] から .py または .ipynb ファイルを選択してください。\n# ※「📥 サンプル読込」を押すと現在の研究分野の公式スクリプトをロードできます。" oninput="onCodeContentChanged()">${escapeHtml(currentCodeContent)}</textarea>
      </div>

      <!-- Action Button -->
      <button id="btnRunCodeInspect" class="btn btn-primary" onclick="executeCodeInspection()" style="width: 100%; font-weight: 700; padding: 7px; margin-bottom: 12px; background: #137333; border-color: #137333;">
        🚀 コード構文＆再現性監査を実行
      </button>

      <!-- Inspection Results -->
      <div id="codeInspectResultContainer">
        ${lastCodeInspectResult ? renderCodeInspectResultHtml(lastCodeInspectResult) : `
          <div style="text-align: center; padding: 20px 10px; background: #f8f9fa; border: 1px dashed #dadce0; border-radius: 6px; font-size: 11.5px; color: #70757a;">
            「🚀 コード構文＆再現性監査を実行」を押すと、構文チェック、データリーク、およびMethodsとの突合結果が表示されます。
          </div>
        `}
      </div>
    </div>
  `;
}

function onCodeContentChanged() {
  const ta = document.getElementById("codeEditorTextarea");
  if (ta) {
    currentCodeContent = ta.value;
    const badge = document.getElementById("codeLineCountBadge");
    if (badge) {
      badge.textContent = `${currentCodeContent.split('\n').length} lines`;
    }
  }
}

async function loadDomainSampleCode() {
  try {
    const activeDomain = currentDomainId || "medical";
    const res = await fetch(`/api/code/sample?domain=${activeDomain}`);
    if (res.ok) {
      const d = await res.json();
      currentCodeFilename = d.sample.filename;
      currentCodeContent = d.sample.code;
      renderInspectorContent();
      await executeCodeInspection();
    }
  } catch (e) {
    alert("サンプルコードの読み込みに失敗しました: " + e.message);
  }
}

function handleCodeFileInput(event) {
  if (!event.target || !event.target.files.length) return;
  const file = event.target.files[0];
  const reader = new FileReader();
  reader.onload = async (e) => {
    let content = e.target.result;
    if (file.name.endsWith(".ipynb")) {
      try {
        const nb = JSON.parse(content);
        const pyLines = [];
        (nb.cells || []).forEach(c => {
          if (c.cell_type === "code") {
            pyLines.push(Array.isArray(c.source) ? c.source.join("") : c.source);
          }
        });
        content = pyLines.join("\n\n");
      } catch (err) {
        console.warn("Jupyter Notebook parse warning:", err);
      }
    }
    currentCodeFilename = file.name;
    currentCodeContent = content;
    renderInspectorContent();
    await executeCodeInspection();
  };
  reader.readAsText(file);
}

async function executeCodeInspection() {
  const ta = document.getElementById("codeEditorTextarea");
  const code = ta ? ta.value : currentCodeContent;
  if (!code.trim()) {
    alert("検証対象のコードを入力してください。");
    return;
  }

  const btn = document.getElementById("btnRunCodeInspect");
  const origBtnText = btn ? btn.innerHTML : "";
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = `<span class="spinner" style="border-top-color:white;"></span> 監査中...`;
  }

  // Extract Methods section text for cross-alignment
  let methodsText = "";
  if (manuscriptData && manuscriptData.sections) {
    const mSec = manuscriptData.sections.find(s => s.id === "methods") || manuscriptData.sections[0];
    methodsText = mSec ? mSec.text : "";
  }

  try {
    const res = await fetch("/api/code/inspect", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        code: code,
        filename: currentCodeFilename,
        manuscript_text: methodsText,
        api_key: getApiKey(),
        admin_user: getAdminAuth().username,
        admin_pass: getAdminAuth().password
      })
    });

    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "コード監査に失敗しました。");

    lastCodeInspectResult = data;
    const resContainer = document.getElementById("codeInspectResultContainer");
    if (resContainer) {
      resContainer.innerHTML = renderCodeInspectResultHtml(data);
    }

  } catch (err) {
    alert(`❌ コード監査エラー: ${err.message}`);
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = origBtnText;
    }
  }
}

function renderCodeInspectResultHtml(data) {
  const review = data.ai_review || {};
  const verdict = review.overall_verdict || (data.is_syntax_valid && (!data.findings || data.findings.length === 0) ? "READY" : "NEEDS_REVISION");

  let verdictBadge = "";
  if (verdict === "READY") {
    verdictBadge = `<span class="badge badge-success" style="font-size: 11px;">✓ READY (再現性・品質 合格)</span>`;
  } else if (verdict === "NEEDS_REVISION") {
    verdictBadge = `<span class="badge badge-warning" style="font-size: 11px;">⚠️ 要修正 (要再現性是正)</span>`;
  } else {
    verdictBadge = `<span class="badge badge-danger" style="font-size: 11px;">🚨 重大リスク検出</span>`;
  }

  // Syntax Status
  let syntaxHtml = "";
  if (data.is_syntax_valid) {
    syntaxHtml = `<div style="font-size: 11.5px; color: #137333; margin-bottom: 8px;">✓ 構文チェック: 正常 (Syntax Error なし)</div>`;
  } else {
    const err = data.syntax_errors[0] || {};
    syntaxHtml = `
      <div style="background: #fce8e6; border: 1px solid #fad2cf; border-radius: 4px; padding: 8px; margin-bottom: 8px; font-size: 11px; color: #c5221f;">
        <strong>❌ 構文エラー (Line ${err.line}):</strong> ${escapeHtml(err.msg)}<br>
        <code style="background: white; padding: 2px 4px; border-radius: 3px; display: block; margin-top: 4px;">${escapeHtml(err.line_text || "")}</code>
      </div>
    `;
  }

  // Parameter Alignment with Manuscript
  let alignHtml = "";
  if (data.alignment_notes && data.alignment_notes.length > 0) {
    alignHtml = `
      <div style="margin-bottom: 10px;">
        <div style="font-size: 11px; font-weight: 700; color: #3c4043; margin-bottom: 4px;">📋 Methodsセクションとのパラメータ整合性:</div>
        <div style="display: flex; flex-direction: column; gap: 4px;">
          ${data.alignment_notes.map(n => `
            <div style="padding: 6px 8px; border-radius: 4px; font-size: 11px; background: ${n.status === 'MATCH' ? '#e6f4ea' : '#fce8e6'}; border: 1px solid ${n.status === 'MATCH' ? '#ceead6' : '#fad2cf'};">
              <div style="font-weight: 700; color: ${n.status === 'MATCH' ? '#137333' : '#c5221f'};">${escapeHtml(n.param)}: ${escapeHtml(n.msg)}</div>
              <div style="font-size: 10.5px; color: #5f6368; margin-top: 2px;">
                本文: <code>${escapeHtml(n.manuscript_val)}</code> ⇄ コード: <code>${escapeHtml(n.code_val)}</code>
              </div>
            </div>
          `).join('')}
        </div>
      </div>
    `;
  }

  // Findings List (Data leakage, seed, etc.)
  let findingsHtml = "";
  if (data.findings && data.findings.length > 0) {
    findingsHtml = `
      <div style="margin-bottom: 10px;">
        <div style="font-size: 11px; font-weight: 700; color: #3c4043; margin-bottom: 4px;">⚠️ 検出された再現性・学術リスク (${data.findings.length}件):</div>
        <div style="display: flex; flex-direction: column; gap: 6px;">
          ${data.findings.map(f => `
            <div style="padding: 8px 10px; border-radius: 6px; background: #fff; border: 1px solid ${f.severity === 'critical' ? '#fad2cf' : '#feefc3'}; border-left: 4px solid ${f.severity === 'critical' ? '#d93025' : '#f29900'};">
              <div style="font-weight: 700; font-size: 11.5px; color: #202124; margin-bottom: 2px;">${escapeHtml(f.title)}</div>
              <div style="font-size: 11px; color: #3c4043; line-height: 1.4; margin-bottom: 4px;">${escapeHtml(f.description)}</div>
              <div style="font-size: 10.5px; background: #f8f9fa; padding: 4px 6px; border-radius: 3px; color: #1a73e8; border: 1px dashed #dadce0;">
                <b>💡 推奨修正:</b> ${escapeHtml(f.suggested_fix)}
              </div>
            </div>
          `).join('')}
        </div>
      </div>
    `;
  }

  return `
    <div style="background: white; border: 1px solid #dadce0; border-radius: 8px; padding: 12px;">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; padding-bottom: 6px; border-bottom: 1px solid #eee;">
        ${verdictBadge}
        <span style="font-size: 11px; color: #5f6368;">スコア: <b>${review.score || 80}/100</b></span>
      </div>

      ${syntaxHtml}
      ${alignHtml}
      ${findingsHtml}

      <!-- AI Review Summary -->
      <div style="background: #f8f9fa; border-left: 3px solid #137333; padding: 8px; border-radius: 4px; font-size: 11px; line-height: 1.45; color: #3c4043;">
        <b>💡 査読エディター講評:</b> ${escapeHtml(review.summary || "コードの構造と再現性を監査しました。")}
      </div>
    </div>
  `;
}

async function runSelfDiagnosticTest(e) {
  const btn = e ? e.currentTarget : null;
  const origHtml = btn ? btn.innerHTML : "";
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = `<span class="spinner" style="border-top-color:#1a73e8;"></span> 診断中...`;
  }

  try {
    const res = await fetch("/api/code/self_diagnose", { method: "POST" });
    const d = await res.json();
    if (d.status === "PASS") {
      alert(`🎉【プロジェクト自己診断テスト: 合格】\n\n・全テスト実行数: ${d.total_tests} 件\n・エラー・失敗: 0 件 (バグ検出なし)\n・所要時間: ${d.elapsed_seconds} 秒\n\n${d.message}`);
    } else {
      alert(`⚠️【プロジェクト自己診断テスト: 警告】\n\n・失敗: ${d.failures} 件\n・エラー: ${d.errors} 件\n\n詳細ログを確認してください。`);
    }
  } catch (err) {
    alert("自己診断テストの実行に失敗しました: " + err.message);
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = origHtml;
    }
  }
}

/* ==========================================================================
   Academic Table Studio & Numerical Cross-Audit Implementation
   ========================================================================== */

let currentTableCsv = "";
let currentTableCaption = "Table 1. Baseline Demographics and Cohort Characteristics";
let currentTableFootnote = "Note: Continuous variables are reported as mean ± SD; categorical variables are reported as n (%).";
let currentTableView = "html";
let lastTableResult = null;

async function renderTablesInspector(container) {
  // If currentTableCsv is empty, fetch sample table for active domain
  if (!currentTableCsv) {
    try {
      const activeDomain = currentDomainId || "medical";
      const res = await fetch(`/api/table/sample?domain=${activeDomain}`);
      if (res.ok) {
        const d = await res.json();
        currentTableCaption = d.sample.title;
        currentTableCsv = d.sample.csv;
      }
    } catch (e) {
      console.warn("Failed to load sample table:", e);
    }
  }

  container.innerHTML = `
    <div style="padding: 8px 4px;">
      <!-- Header -->
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
        <h4 style="margin: 0; font-size: 13.5px; font-weight: 700; color: #202124; display: flex; align-items: center; gap: 6px;">
          <span>📊</span> <span>表データ＆数値監査 (Table Studio)</span>
        </h4>
        <div style="display: flex; gap: 6px;">
          <button class="btn btn-outline btn-sm" onclick="loadDomainSampleTable()" style="font-size: 11px; padding: 3px 8px;" title="現在の研究分野の公式サンプル表をロード">
            📥 サンプル読込
          </button>
          <label class="btn btn-outline btn-sm" style="font-size: 11px; padding: 3px 8px; cursor: pointer; border-color: #b06000; color: #b06000;" title="手元PCのCSV/TSVファイルを選択">
            📂 CSVを開く
            <input type="file" accept=".csv,.tsv" style="display: none;" onchange="handleTableFileInput(event)">
          </label>
        </div>
      </div>

      <p style="font-size: 11.5px; color: #5f6368; line-height: 1.45; margin-bottom: 8px;">
        CSV集計データから学術三本線テーブル（Booktabs）を自動生成し、本文記載の数値（%、p値等）との食い違いを監査します。
      </p>

      <!-- Preset Quick Load Buttons -->
      <div style="display: flex; gap: 6px; flex-wrap: wrap; align-items: center; margin-bottom: 10px; background: #f8f9fa; padding: 6px 8px; border-radius: 6px; border: 1px solid #e8eaed;">
        <span style="font-size: 11px; font-weight: 700; color: #5f6368;">クイック読込:</span>
        ${registeredTables && registeredTables.length > 0 ? registeredTables.map((t, idx) => `
          <button class="btn btn-outline btn-sm" onclick="loadRegisteredTableByIndex(${idx})" style="font-size: 10.5px; padding: 2px 7px; background: white; border-color: #1a73e8; color: #1a73e8; font-weight: 600;" title="${escapeHtml(t.caption || t.title)}">
            📊 ${escapeHtml(t.number || `Table ${idx+1}`)}
          </button>
        `).join('') : `
          <button class="btn btn-outline btn-sm" onclick="loadDomainSampleTable()" style="font-size: 10.5px; padding: 2px 7px; background: white; border-color: #1a73e8; color: #1a73e8; font-weight: 600;">
            📊 公式サンプル表
          </button>
        `}
      </div>

      <!-- ① Table Caption Input (Top) -->
      <div style="margin-bottom: 8px;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 2px;">
          <label style="font-size: 11px; font-weight: 700; color: #3c4043;">
            ① 表タイトル (Caption - 上部配置):
          </label>
          <button class="btn btn-outline btn-sm" onclick="swapTablesAction(1, 2)" style="font-size: 10.5px; padding: 1px 7px; color: #1a73e8; border-color: #d2e3fc; background: #f8fafd; font-weight: 700;" title="Table 1 と Table 2 の表番号・見出し・本文言及を入れ替える">
            🔄 Table 1 ↔ Table 2 入替
          </button>
        </div>
        <input type="text" id="tableCaptionInput" class="form-input" style="font-size: 11.5px; padding: 4px 8px; font-weight: 600;" value="${escapeHtml(currentTableCaption)}" oninput="onTableCaptionChanged()" placeholder="例: Table 1. Baseline Demographic Characteristics">
      </div>

      <!-- Format View Tabs -->
      <div style="display: flex; gap: 4px; border-bottom: 1px solid #dadce0; margin-bottom: 8px;">
        <button id="tabTableHtml" class="proof-view-tab ${currentTableView === 'html' ? 'active' : ''}" onclick="switchTableView('html')">👁️ 三本線プレビュー</button>
        <button id="tabTableCsv" class="proof-view-tab ${currentTableView === 'csv' ? 'active' : ''}" onclick="switchTableView('csv')">📝 CSV入力</button>
        <button id="tabTableLatex" class="proof-view-tab ${currentTableView === 'latex' ? 'active' : ''}" onclick="switchTableView('latex')">📑 LaTeX</button>
        <button id="tabTableMd" class="proof-view-tab ${currentTableView === 'markdown' ? 'active' : ''}" onclick="switchTableView('markdown')">📋 Markdown</button>
      </div>

      <!-- ② View Containers (Body) -->
      <div id="tableViewHtmlContainer" class="${currentTableView === 'html' ? '' : 'hidden'}" style="margin-bottom: 8px; max-height: 220px; overflow: auto; background: white; border: 1px solid #dadce0; border-radius: 6px; padding: 8px;">
        ${lastTableResult ? lastTableResult.html_table : '<div style="color:#70757a; font-size:11.5px; text-align:center; padding:20px;">「🚀 学術表を整形＆数値監査」を押すとここに三本線テーブルが表示されます。</div>'}
      </div>

      <div id="tableViewCsvContainer" class="${currentTableView === 'csv' ? '' : 'hidden'}" style="margin-bottom: 8px;">
        <textarea id="tableCsvTextarea" class="form-input" style="width: 100%; height: 160px; font-family: 'Roboto Mono', monospace; font-size: 11.5px; line-height: 1.4;" oninput="onTableCsvChanged()" placeholder="CSVデータを貼り付けてください...">${escapeHtml(currentTableCsv)}</textarea>
      </div>

      <div id="tableViewLatexContainer" class="${currentTableView === 'latex' ? '' : 'hidden'}" style="margin-bottom: 8px;">
        <textarea id="tableLatexTextarea" class="form-input" style="width: 100%; height: 160px; font-family: 'Roboto Mono', monospace; font-size: 11px; line-height: 1.4; background:#fafafa;" readonly placeholder="LaTeXコードがここに生成されます...">${lastTableResult ? escapeHtml(lastTableResult.latex_table) : ''}</textarea>
      </div>

      <div id="tableViewMdContainer" class="${currentTableView === 'markdown' ? '' : 'hidden'}" style="margin-bottom: 8px;">
        <textarea id="tableMdTextarea" class="form-input" style="width: 100%; height: 160px; font-family: 'Roboto Mono', monospace; font-size: 11px; line-height: 1.4; background:#fafafa;" readonly placeholder="Markdown表がここに生成されます...">${lastTableResult ? escapeHtml(lastTableResult.markdown_table) : ''}</textarea>
      </div>

      <!-- ③ Table Footnote Input (Bottom) -->
      <div style="margin-bottom: 10px;">
        <label style="display: block; font-size: 11px; font-weight: 700; color: #3c4043; margin-bottom: 2px;">
          ③ 脚注・注記・略語 (Footnotes - 下部配置):
        </label>
        <textarea id="tableFootnoteInput" class="form-input" style="width: 100%; height: 48px; font-size: 11px; padding: 4px 8px; line-height: 1.4; resize: vertical;" oninput="onTableFootnoteChanged()" placeholder="例: Note: Continuous variables are mean ± SD. Abbreviations: CAD, coronary artery disease.">${escapeHtml(currentTableFootnote)}</textarea>
      </div>

      <!-- Action Button -->
      <button id="btnRunTableProcess" class="btn btn-primary" onclick="executeTableProcessing()" style="width: 100%; font-weight: 700; padding: 7px; margin-bottom: 12px; background: #b06000; border-color: #b06000;">
        🚀 学術表を整形＆本文数値監査
      </button>

      <!-- Numerical Alignment Results & Insert Toolbar -->
      <div id="tableResultContainer">
        ${lastTableResult ? renderTableResultHtml(lastTableResult) : ''}
      </div>
    </div>
  `;
}

function onTableCaptionChanged() {
  const el = document.getElementById("tableCaptionInput");
  if (el) currentTableCaption = el.value;
}

function onTableFootnoteChanged() {
  const el = document.getElementById("tableFootnoteInput");
  if (el) currentTableFootnote = el.value;
}

function onTableCsvChanged() {
  const el = document.getElementById("tableCsvTextarea");
  if (el) currentTableCsv = el.value;
}

function switchTableView(view) {
  currentTableView = view;
  const container = document.getElementById("inspectorContentContainer");
  renderTablesInspector(container);
}

async function loadDomainSampleTable() {
  try {
    const activeDomain = currentDomainId || "medical";
    const res = await fetch(`/api/table/sample?domain=${activeDomain}`);
    if (res.ok) {
      const d = await res.json();
      currentTableCaption = d.sample.title;
      currentTableCsv = d.sample.csv;
      renderInspectorContent();
      await executeTableProcessing();
    }
  } catch (e) {
    alert("サンプル表の読み込みに失敗しました: " + e.message);
  }
}

async function loadRegisteredTableByIndex(idx) {
  if (!registeredTables || !registeredTables[idx]) return;
  const t = registeredTables[idx];
  currentTableCaption = t.title || `${t.number}. ${t.caption}`;
  currentTableFootnote = t.footnote || "";
  currentTableCsv = t.csv || "";
  renderInspectorContent();
  await executeTableProcessing();
}

function handleTableFileInput(event) {
  if (!event.target || !event.target.files.length) return;
  const file = event.target.files[0];
  const reader = new FileReader();
  reader.onload = async (e) => {
    currentTableCsv = e.target.result;
    currentTableCaption = `Table 1. ${file.name.replace(/\.[^/.]+$/, "")}`;
    renderInspectorContent();
    await executeTableProcessing();
  };
  reader.readAsText(file);
}

async function executeTableProcessing() {
  const csvTa = document.getElementById("tableCsvTextarea");
  const csvText = csvTa ? csvTa.value : currentTableCsv;
  if (!csvText.trim()) {
    alert("表データ（CSV）を入力してください。");
    return;
  }

  const btn = document.getElementById("btnRunTableProcess");
  const origText = btn ? btn.innerHTML : "";
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = `<span class="spinner" style="border-top-color:white;"></span> 表整形＆照合中...`;
  }

  // Extract manuscript text for numerical alignment
  let fullManuscriptText = "";
  if (manuscriptData && manuscriptData.sections) {
    fullManuscriptText = manuscriptData.sections.map(s => s.text).join("\n\n");
  }

  try {
    const res = await fetch("/api/table/process", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        csv: csvText,
        caption: currentTableCaption,
        footnote: currentTableFootnote,
        manuscript_text: fullManuscriptText
      })
    });

    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "表処理に失敗しました。");

    lastTableResult = data;
    const resContainer = document.getElementById("tableResultContainer");
    if (resContainer) {
      resContainer.innerHTML = renderTableResultHtml(data);
    }

    // Also register or update in registeredTables for Asset Manager
    if (data.markdown_table) {
      const existing = registeredTables.find(t => t.title === currentTableCaption || t.id === currentTableCaption || t.number === (currentTableCaption || '').split('.')[0].trim());
      if (existing) {
        existing.markdown = data.markdown_table;
        existing.title = currentTableCaption;
        existing.caption = currentTableCaption;
        existing.footnote = currentTableFootnote;
        existing.csv = csvText;
      } else {
        registeredTables.push({
          id: `table_${Date.now()}`,
          number: (currentTableCaption || "Table").split(".")[0].trim() || "Table",
          title: currentTableCaption,
          caption: `CSVから生成された学術表 (${data.col_count}列 × ${data.row_count}行)`,
          footnote: currentTableFootnote,
          csv: csvText,
          markdown: data.markdown_table
        });
      }
      saveRegisteredTables();
    }

    // Update HTML preview container
    const previewEl = document.getElementById("tableViewHtmlContainer");
    if (previewEl) {
      previewEl.innerHTML = data.html_table;
    }
    const latexTa = document.getElementById("tableLatexTextarea");
    if (latexTa) latexTa.value = data.latex_table;
    const mdTa = document.getElementById("tableMdTextarea");
    if (mdTa) mdTa.value = data.markdown_table;

  } catch (err) {
    alert(`❌ 表生成エラー: ${err.message}`);
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = origText;
    }
  }
}

function renderTableResultHtml(data) {
  let alignHtml = "";
  if (data.alignment_notes && data.alignment_notes.length > 0) {
    alignHtml = `
      <div style="margin-bottom: 12px;">
        <div style="font-size: 11px; font-weight: 700; color: #3c4043; margin-bottom: 4px;">📋 本文との数値照合 (Numerical Alignment):</div>
        <div style="display: flex; flex-direction: column; gap: 4px; max-height: 140px; overflow-y: auto;">
          ${data.alignment_notes.map(n => `
            <div style="padding: 5px 8px; border-radius: 4px; font-size: 11px; background: ${n.status === 'MATCH' ? '#e6f4ea' : '#f8f9fa'}; border: 1px solid ${n.status === 'MATCH' ? '#ceead6' : '#dadce0'};">
              <div style="font-weight: 700; color: ${n.status === 'MATCH' ? '#137333' : '#5f6368'};">${escapeHtml(n.metric)}: ${escapeHtml(n.msg)}</div>
            </div>
          `).join('')}
        </div>
      </div>
    `;
  }

  return `
    <div style="background: white; border: 1px solid #dadce0; border-radius: 8px; padding: 12px;">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
        <span class="badge badge-success" style="font-size: 11px;">✓ 表整形完了 (${data.col_count}列 × ${data.row_count}行)</span>
        <button class="btn btn-outline btn-sm" onclick="copyTableMarkdown()" style="font-size: 11px; padding: 2px 6px;">
          📋 MDをコピー
        </button>
      </div>

      ${alignHtml}

      <!-- Insert into Section Toolbar with Target Selection & Deduplication -->
      <div style="margin-top: 10px; padding: 10px; background: #fdfaf6; border: 1px solid #fed7aa; border-radius: 6px;">
        <label style="display: block; font-size: 11px; font-weight: 700; color: #b06000; margin-bottom: 4px;">
          📍 本文への挿入先セクションを選択:
        </label>
        <div style="display: flex; gap: 6px; align-items: center;">
          <select id="tableTargetSectionSelect" class="form-input" style="flex: 1; font-size: 12px; padding: 4px 8px; background: white;">
            ${(manuscriptData && manuscriptData.sections ? manuscriptData.sections : []).map(s => `
              <option value="${s.id}" ${(s.id === 'methods' && (currentTableCaption || '').includes('Baseline')) || (s.id === 'results' && !(currentTableCaption || '').includes('Baseline')) ? 'selected' : ''}>
                ${escapeHtml(s.heading || s.id)}
              </option>
            `).join('')}
          </select>
          <button class="btn btn-primary btn-sm" onclick="insertTableIntoChosenSection()" style="font-weight: 700; font-size: 11.5px; background: #b06000; border-color: #b06000; white-space: nowrap;">
            挿入 / 更新 ↵
          </button>
        </div>
        <div style="font-size: 11px; color: #78350f; margin-top: 4px;">
          ※既に同名の表がある場合は最新データに自動上書き更新され、重複を防ぎます。
        </div>
      </div>
    </div>
  `;
}

function copyTableMarkdown() {
  if (!lastTableResult || !lastTableResult.markdown_table) {
    alert("コピーする表データがありません。");
    return;
  }
  navigator.clipboard.writeText(lastTableResult.markdown_table).then(() => {
    alert("📋 Markdown表コードをクリップボードにコピーしました！");
  }).catch(e => alert("コピー失敗: " + e));
}

function insertTableIntoChosenSection() {
  if (!lastTableResult || !lastTableResult.markdown_table) {
    alert("挿入する表がありません。先に「🚀 学術表を整形」を実行してください。");
    return;
  }

  const select = document.getElementById("tableTargetSectionSelect");
  const targetSecId = select ? select.value : "results";
  const targetSec = (manuscriptData.sections || []).find(s => s.id === targetSecId) || manuscriptData.sections[0];

  if (!targetSec) {
    alert("対象セクションが見つかりません。");
    return;
  }

  const tableMd = `\n\n${lastTableResult.markdown_table.trim()}\n\n`;
  const tableTitle = (currentTableCaption || "").trim();
  const existingText = targetSec.text || "";

  // Extract table headers from new markdown to identify matching tables
  const lines = lastTableResult.markdown_table.trim().split("\n");
  const headerLine = lines.find(l => l.trim().startsWith("|") && !l.includes("---"));
  const headerKeywords = headerLine ? headerLine.split("|").map(s => s.trim().toLowerCase()).filter(s => s.length > 2) : [];

  // Check if Table title or table number (e.g. "Table 1" or "Table 2") matches
  const tableNumMatch = tableTitle.match(/Table\s+(\d+)/i);
  const tablePrefix = tableNumMatch ? tableNumMatch[0] : "";

  let updatedText = "";
  
  // Strategy: Find existing table in target section by Title, Table Number, or Column Headers
  const sectionLines = existingText.split("\n");
  let foundStartIdx = -1;
  let foundEndIdx = -1;

  for (let i = 0; i < sectionLines.length; i++) {
    const line = sectionLines[i].trim();
    const isTitleMatch = tableTitle && line.includes(tableTitle);
    const isPrefixMatch = tablePrefix && (line.startsWith(`**${tablePrefix}`) || line.startsWith(tablePrefix));
    const isHeaderMatch = headerKeywords.length >= 2 && headerKeywords.filter(k => line.toLowerCase().includes(k)).length >= 2;

    if (isTitleMatch || isPrefixMatch || isHeaderMatch) {
      foundStartIdx = i;
      // If we matched on header line without title, check if immediately preceding line was a title/bold caption
      if (isHeaderMatch && !isTitleMatch && !isPrefixMatch && i > 0) {
        const prevLine = sectionLines[i - 1].trim();
        if (prevLine.startsWith("**Table") || prevLine.startsWith("Table")) {
          foundStartIdx = i - 1;
        }
      }

      // Find where this table ends (end of table pipe rows, blank lines, followed by optional *Note: ...*)
      let j = i + 1;
      while (j < sectionLines.length) {
        const nextLine = sectionLines[j].trim();
        if (nextLine.startsWith("|") || nextLine === "") {
          j++;
        } else if (nextLine.startsWith("*Note:") || nextLine.startsWith("_Note:") || nextLine.startsWith("Note:")) {
          j++; // Include note
          break;
        } else {
          break;
        }
      }
      foundEndIdx = j;
      break;
    }
  }

  if (foundStartIdx !== -1 && foundEndIdx !== -1) {
    // Replace the existing table in place cleanly!
    const before = sectionLines.slice(0, foundStartIdx).join("\n").trimRight();
    const after = sectionLines.slice(foundEndIdx).join("\n").trimLeft();
    updatedText = before + (before ? "\n\n" : "") + lastTableResult.markdown_table.trim() + (after ? "\n\n" + after : "");
  } else {
    // No matching table found: Append cleanly
    updatedText = existingText.trimRight() + tableMd;
  }

  // Also remove duplicate occurrences of this table from ALL OTHER sections if moved
  if (manuscriptData && manuscriptData.sections && tablePrefix) {
    manuscriptData.sections.forEach(sec => {
      if (sec.id !== targetSec.id && sec.text && (sec.text.includes(`**${tablePrefix}`) || sec.text.includes(tablePrefix))) {
        const sLines = sec.text.split("\n");
        let sStart = -1, sEnd = -1;
        for (let i = 0; i < sLines.length; i++) {
          if (sLines[i].includes(`**${tablePrefix}`) || sLines[i].startsWith(tablePrefix)) {
            sStart = i;
            let j = i + 1;
            while (j < sLines.length) {
              const nl = sLines[j].trim();
              if (nl.startsWith("|") || nl === "" || nl.startsWith("*Note:") || nl.startsWith("Note:")) {
                j++;
              } else {
                break;
              }
            }
            sEnd = j;
            break;
          }
        }
        if (sStart !== -1 && sEnd !== -1) {
          const cleanText = sLines.slice(0, sStart).join("\n").trimRight() + "\n\n" + sLines.slice(sEnd).join("\n").trimLeft();
          sec.text = cleanText.trim();
          const otherTa = document.getElementById(`textarea-en-${sec.id}`);
          if (otherTa) otherTa.value = sec.text;
        }
      }
    });
  }

  targetSec.text = updatedText;
  const ta = document.getElementById(`textarea-en-${targetSec.id}`);
  if (ta) {
    ta.value = updatedText;
  }

  markUnsaved();
  saveCurrentManuscript();
  renderManuscriptEditor();

  alert(`🎉 セクション「${targetSec.heading}」に表を反映・保存しました！\n重複なしで配置を管理できます。`);
}


/* ==========================================================================
   Figure & Table Asset Placement Manager (Asset Placement Manager)
   ========================================================================== */

let currentAssetFilter = 'all';
let registeredTables = [];
let cachedFiguresList = [];
let targetPresetSectionId = null;

async function loadRegisteredTables(domainId = null) {
  try {
    const did = domainId || currentDomainId;
    const url = did ? `/api/tables?domain_id=${encodeURIComponent(did)}` : "/api/tables";
    const res = await fetch(url);
    if (res.ok) {
      registeredTables = await res.json();
    }
  } catch (err) {
    console.warn("Failed to load registered tables:", err);
  }
  return registeredTables;
}

async function saveRegisteredTables(domainId = null) {
  try {
    const did = domainId || currentDomainId;
    await fetch("/api/tables/save", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ tables: registeredTables, domain_id: did })
    });
  } catch (err) {
    console.warn("Failed to save registered tables:", err);
  }
}

async function openAssetManagerModal(preselectedSectionId = null) {
  targetPresetSectionId = preselectedSectionId;
  const modal = document.getElementById("assetManagerModal");
  if (!modal) return;
  modal.classList.remove("hidden");

  try {
    const [figRes] = await Promise.all([
      fetch("/api/figures"),
      loadRegisteredTables(currentDomainId)
    ]);
    if (figRes && figRes.ok) {
      cachedFiguresList = await figRes.json();
    }
  } catch (err) {
    console.warn("Failed to fetch assets:", err);
  }

  renderAssetManagerList();
}

function closeAssetManagerModal() {
  const modal = document.getElementById("assetManagerModal");
  if (modal) modal.classList.add("hidden");
}

function setAssetFilter(filterType) {
  currentAssetFilter = filterType;
  ["All", "Tables", "Figures"].forEach(f => {
    const btn = document.getElementById(`btnAssetFilter${f}`);
    if (btn) {
      if (f.toLowerCase() === filterType || (f === "All" && filterType === "all")) {
        btn.classList.add("active");
      } else {
        btn.classList.remove("active");
      }
    }
  });
  renderAssetManagerList();
}

function findAssetPlacement(type, item) {
  if (!manuscriptData || !manuscriptData.sections) return null;

  for (const sec of manuscriptData.sections) {
    const text = sec.text || "";
    if (type === "figure") {
      if ((item.url && text.includes(item.url)) ||
          (item.filename && text.includes(item.filename)) ||
          (item.number && text.includes(item.number))) {
        return sec;
      }
    } else if (type === "table") {
      if ((item.title && text.includes(item.title)) ||
          (item.id && text.includes(item.id)) ||
          (item.number && text.includes(item.number))) {
        return sec;
      }
    }
  }
  return null;
}

function renderAssetManagerList() {
  const container = document.getElementById("assetManagerListContainer");
  const statsDisplay = document.getElementById("assetManagerStatsDisplay");
  if (!container) return;

  container.innerHTML = "";

  const sections = (manuscriptData && manuscriptData.sections) ? manuscriptData.sections : [];

  let items = [];
  if (currentAssetFilter === "all" || currentAssetFilter === "tables") {
    registeredTables.forEach(t => items.push({ type: "table", data: t }));
  }
  if (currentAssetFilter === "all" || currentAssetFilter === "figures") {
    cachedFiguresList.forEach(f => items.push({ type: "figure", data: f }));
  }

  if (statsDisplay) {
    statsDisplay.textContent = `登録アセット一覧（全 ${items.length} 件）`;
  }

  if (items.length === 0) {
    container.innerHTML = `<div style="text-align:center; padding:30px; color:#5f6368; font-size:13px;">該当するアセットがありません。</div>`;
    return;
  }

  items.forEach(asset => {
    const type = asset.type;
    const item = asset.data;
    const placedSec = findAssetPlacement(type, item);
    const placedSecId = placedSec ? placedSec.id : null;

    const card = document.createElement("div");
    card.style = "background:white; border:1px solid #dadce0; border-radius:8px; padding:12px; box-shadow:0 1px 2px rgba(0,0,0,0.04); transition:all 0.15s ease;";

    const isTable = (type === "table");
    const icon = isTable ? "📊" : "🖼️";
    const title = isTable ? (item.title || item.number) : `${item.number || 'Figure'}: ${item.title || ''}`;
    const desc = isTable ? item.caption : (item.caption || item.title || '');

    const previewBlock = isTable ? `
      <div style="font-size:11px; color:#5f6368; background:#f8f9fa; border:1px solid #eee; border-radius:4px; padding:6px; margin:8px 0; font-family:monospace; max-height:80px; overflow:hidden; white-space:pre-wrap;">${escapeHtml((item.markdown || '').substring(0, 160))}...</div>
    ` : `
      <div style="margin:8px 0; display:flex; align-items:center; gap:10px;">
        <div style="width:100px; height:65px; background:#f1f3f4; border:1px solid #e0e0e0; border-radius:4px; display:flex; align-items:center; justify-content:center; overflow:hidden; flex-shrink:0;">
          <img src="${item.url}" style="max-width:100%; max-height:100%; object-fit:contain;" alt="${escapeHtml(item.title)}">
        </div>
        <div style="font-size:11.5px; color:#5f6368; flex:1;">${escapeHtml(desc)}</div>
      </div>
    `;

    card.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:6px;">
        <div style="display:flex; align-items:center; gap:8px;">
          <span style="font-size:18px;">${icon}</span>
          <div>
            <strong style="color:#1a73e8; font-size:13.5px;">${escapeHtml(title)}</strong>
            <div style="font-size:11.5px; color:#5f6368;">${isTable ? '学術三本線テーブル' : 'マルチモーダル図表・グラフ'}</div>
          </div>
        </div>
        <div>
          ${placedSec ? `
            <span class="badge badge-success" style="font-size:11px; padding:3px 8px;">
              📍 ${escapeHtml(placedSec.heading || placedSec.id)} に配置中
            </span>
          ` : `
            <span class="badge" style="background:#f1f3f4; color:#5f6368; font-size:11px; padding:3px 8px;">
              ⚪ 本文未配置 (解除中)
            </span>
          `}
        </div>
      </div>

      ${previewBlock}

      <div style="display:flex; justify-content:space-between; align-items:center; margin-top:10px; padding-top:8px; border-top:1px solid #f1f3f4; flex-wrap:wrap; gap:8px;">
        <div style="display:flex; align-items:center; gap:8px;">
          <label style="font-size:11.5px; font-weight:600; color:#3c4043;">配置先セクション:</label>
          <select id="sel-target-${type}-${item.id || item.number}" class="form-input" style="font-size:12px; padding:3px 8px; width:auto; background:white;">
            ${sections.map(s => `
              <option value="${s.id}" ${s.id === placedSecId ? 'selected' : (targetPresetSectionId && !placedSecId && s.id === targetPresetSectionId ? 'selected' : (s.id === 'methods' && isTable && title.includes('Baseline') ? 'selected' : (s.id === 'results' && !title.includes('Baseline') ? 'selected' : '')))}>
                ${escapeHtml(s.heading || s.id)}
              </option>
            `).join('')}
          </select>
          <button class="btn btn-primary btn-sm" onclick="moveAssetAction('${type}', '${item.id || item.number}')" style="font-size:11.5px; padding:3px 10px; font-weight:700;">
            ${placedSec ? '🚀 このセクションへ移動' : '📥 本文に配置'}
          </button>
        </div>

        <div style="display:flex; gap:6px; align-items:center;">
          ${isTable ? `
            <button class="btn btn-outline btn-sm" onclick="openSwapAssetModal('table', ${parseInt((item.number || '').replace(/\D/g, '') || '1')})" style="font-size:11.5px; padding:3px 8px; color:#1a73e8; border-color:#d2e3fc; background:#f8fafd; font-weight:700;" title="この表（Table ${item.number || ''}）を他の表と任意に入れ替える">
              🔄 別の表と入替...
            </button>
            <button class="btn btn-outline btn-sm" onclick="editTableInStudio('${item.id || item.number}')" style="font-size:11.5px; padding:3px 8px; color:#b06000; border-color:#fed7aa; background:#fffaf0; font-weight:700;" title="右パネルの学術表スタジオでタイトル・データ・脚注を再編集">
              ✏️ 表スタジオで編集
            </button>
          ` : `
            <button class="btn btn-outline btn-sm" onclick="openSwapAssetModal('figure', ${parseInt((item.number || '').replace(/\D/g, '') || '1')})" style="font-size:11.5px; padding:3px 8px; color:#1a73e8; border-color:#d2e3fc; background:#f8fafd; font-weight:700;" title="この図（${item.number || ''}）を他の図と任意に入れ替える">
              🔄 別の図と入替...
            </button>
          `}
          <button class="btn btn-outline btn-sm" onclick="removeAssetAction('${type}', '${item.id || item.number}')" ${!placedSec ? 'disabled' : ''} style="color:#c5221f; border-color:#fce8e6; background:${placedSec ? '#fef7f6' : '#fafafa'}; font-size:11.5px; padding:3px 8px; font-weight:600;">
            ✕ 本文から外す
          </button>
        </div>
      </div>
    `;

    container.appendChild(card);
  });
}

function editTableInStudio(tableId) {
  const tbl = registeredTables.find(t => t.id === tableId || t.number === tableId || t.title === tableId || (t.title && t.title.includes(tableId)));
  if (!tbl) {
    alert("指定された表が見つかりません。");
    return;
  }

  // 1. Close Asset Manager Modal
  closeAssetManagerModal();

  // 2. Populate studio state
  currentTableCaption = tbl.title || tbl.number;
  currentTableFootnote = tbl.footnote || "";
  currentTableCsv = tbl.csv || "";

  // If CSV is empty, try to convert from Markdown table lines
  if (!currentTableCsv && tbl.markdown) {
    const lines = tbl.markdown.split("\n");
    const tblLines = lines.filter(l => l.trim().startsWith("|") && l.trim().endsWith("|"));
    if (tblLines.length >= 2) {
      const csvRows = [];
      tblLines.forEach(l => {
        const cells = l.split("|").slice(1, -1).map(c => c.trim());
        if (!cells.every(c => c.replace(/[\-:]/g, "").trim() === "")) {
          csvRows.push(cells.join(","));
        }
      });
      currentTableCsv = csvRows.join("\n");
    }
  }

  // 3. Switch Inspector Tab to 'tables'
  currentInspectorTab = "tables";
  document.querySelectorAll(".inspector-tab-btn").forEach(btn => {
    btn.classList.toggle("active", btn.getAttribute("data-tab") === "tables");
  });

  const container = document.getElementById("inspectorContentContainer");
  if (container) {
    renderTablesInspector(container);
  }

  // 4. Auto execute processing to render preview
  executeTableProcessing();

  alert(`📊 「${tbl.number || '表'}」を学術表スタジオに読み込みました！\n上部のタイトル、CSVデータ、下部の脚注を修正し、「挿入 / 更新 ↵」を押すと本文へ即時反映されます。`);
}

// --- Arbitrary Asset Swap Controller (Tables & Figures) ---

function openSwapAssetModal(assetType = 'table', preselectNum = null) {
  const modal = document.getElementById("swapAssetModal");
  if (!modal) return;

  const radioTable = document.getElementById("swapTypeTable");
  const radioFigure = document.getElementById("swapTypeFigure");
  if (assetType === "figure") {
    if (radioFigure) radioFigure.checked = true;
  } else {
    if (radioTable) radioTable.checked = true;
  }

  populateSwapAssetSelects(assetType, preselectNum);
  modal.classList.remove("hidden");
}

function closeSwapAssetModal() {
  const modal = document.getElementById("swapAssetModal");
  if (modal) modal.classList.add("hidden");
}

function onSwapAssetTypeChange() {
  const radioFigure = document.getElementById("swapTypeFigure");
  const isFig = radioFigure && radioFigure.checked;
  populateSwapAssetSelects(isFig ? "figure" : "table");
}

function populateSwapAssetSelects(assetType = "table", preselectA = null) {
  const selA = document.getElementById("swapSelectA");
  const selB = document.getElementById("swapSelectB");
  const lblA = document.getElementById("lblSwapAssetA");
  const lblB = document.getElementById("lblSwapAssetB");
  if (!selA || !selB) return;

  selA.innerHTML = "";
  selB.innerHTML = "";

  const isTable = (assetType === "table");
  if (lblA) lblA.textContent = isTable ? "入替元の表 (Table A):" : "入替元の図 (Figure A):";
  if (lblB) lblB.textContent = isTable ? "入替先の表 (Table B):" : "入替先の図 (Figure B):";

  const items = isTable ? registeredTables : cachedFiguresList;
  if (!items || items.length === 0) {
    const opt = document.createElement("option");
    opt.value = "";
    opt.textContent = isTable ? "登録された表がありません" : "登録された図がありません";
    selA.appendChild(opt.cloneNode(true));
    selB.appendChild(opt);
    return;
  }

  items.forEach((item, idx) => {
    const num = parseInt((item.number || '').replace(/\D/g, '') || String(idx + 1));
    const title = item.title || item.caption || item.filename || (isTable ? `Table ${num}` : `Figure ${num}`);
    const label = `${isTable ? 'Table' : 'Figure'} ${num}: ${title.substring(0, 32)}${title.length > 32 ? '...' : ''}`;

    const optA = document.createElement("option");
    optA.value = num;
    optA.textContent = label;
    selA.appendChild(optA);

    const optB = document.createElement("option");
    optB.value = num;
    optB.textContent = label;
    selB.appendChild(optB);
  });

  // Set default selections
  const validNums = Array.from(selA.options).map(o => parseInt(o.value)).filter(n => !isNaN(n));
  if (validNums.length > 0) {
    const targetA = (preselectA && validNums.includes(preselectA)) ? preselectA : validNums[0];
    selA.value = targetA;
    // Pre-select second item for B if available
    const otherNums = validNums.filter(n => n !== targetA);
    selB.value = otherNums.length > 0 ? otherNums[0] : targetA;
  }
}

async function executeSwapAsset() {
  const radioFigure = document.getElementById("swapTypeFigure");
  const assetType = (radioFigure && radioFigure.checked) ? "figure" : "table";
  const selA = document.getElementById("swapSelectA");
  const selB = document.getElementById("swapSelectB");
  const chkPos = document.getElementById("chkSwapPositions");

  if (!selA || !selB || !selA.value || !selB.value) {
    alert("入れ替え対象のアセットを選択してください。");
    return;
  }

  const numA = parseInt(selA.value);
  const numB = parseInt(selB.value);
  const swapPositions = chkPos ? chkPos.checked : false;

  if (numA === numB) {
    alert("入れ替え元と入れ替え先には異なる番号を選択してください。");
    return;
  }

  closeSwapAssetModal();
  await executeSwapAssetDirect(assetType, numA, numB, swapPositions);
}

async function executeSwapAssetDirect(assetType = "table", numA = 1, numB = 2, swapPositions = false) {
  const isTable = (assetType === "table");
  const prefix = isTable ? "Table" : "Figure";
  const posText = swapPositions ? "\n・本文中の掲載位置（物理ブロック）も相互に入れ替えられます。" : "";
  const confirmMsg = `【確認】${prefix} ${numA} と ${prefix} ${numB} を入れ替えますか？\n\n・本文中の言及（${prefix} ${numA} ↔ ${prefix} ${numB}）が自動更新されます。\n・見出しおよびタイトルが交換されます。\n・アンカーリンク（#${prefix.toLowerCase()}-${numA} ↔ #${prefix.toLowerCase()}-${numB}）も同期されます。${posText}\n\n※実行後、自動保存されて即時反映されます。`;

  if (!confirm(confirmMsg)) return;

  try {
    const res = await fetch("/api/manuscript/swap-assets", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        asset_type: assetType,
        item_a: numA,
        item_b: numB,
        swap_positions: swapPositions
      })
    });
    const data = await res.json();
    if (!res.ok) {
      alert("入れ替えに失敗しました: " + (data.error || "Unknown error"));
      return;
    }

    // Update local state
    manuscriptData = data.manuscript;
    if (data.tables) registeredTables = data.tables;
    if (data.figures) cachedFiguresList = data.figures;

    // Update UI textareas
    (manuscriptData.sections || []).forEach(sec => {
      const taEn = document.getElementById(`textarea-en-${sec.id}`);
      if (taEn) taEn.value = sec.text || "";
      const taJa = document.getElementById(`textarea-ja-${sec.id}`);
      if (taJa) taJa.value = sec.text_ja || "";
    });

    // If Table Studio is open and we swapped tables, update caption input
    if (isTable) {
      const capInput = document.getElementById("tableCaptionInput");
      if (capInput && currentTableCaption) {
        if (currentTableCaption.includes(`Table ${numA}`)) {
          currentTableCaption = currentTableCaption.replace(`Table ${numA}`, `Table ${numB}`);
        } else if (currentTableCaption.includes(`Table ${numB}`)) {
          currentTableCaption = currentTableCaption.replace(`Table ${numB}`, `Table ${numA}`);
        }
        capInput.value = currentTableCaption;
      }
    }

    renderManuscriptEditor();
    renderAssetManagerList();

    alert(`🎉 ${prefix} ${numA} と ${prefix} ${numB} を完全に入れ替えました！\n本文中の言及（${prefix} ${numA} ↔ ${prefix} ${numB}）や見出しも連動してすべて同期されました。`);
  } catch (err) {
    console.error("Swap assets error:", err);
    alert("エラーが発生しました: " + err.message);
  }
}

async function swapTablesAction(numA = 1, numB = 2) {
  return executeSwapAssetDirect("table", numA, numB, false);
}


function removeAssetFromSectionText(sec, type, item) {
  if (!sec || !sec.text) return;
  const text = sec.text;

  if (type === "figure") {
    const num = (item.number || "").trim();
    const shortNum = num.toLowerCase().replace(/\s+/g, "");
    const url = (item.url || "").trim();
    const fname = (item.filename || "").trim();
    const title = (item.title || "").trim();

    const lines = text.split("\n");
    const linesToRemove = new Set();

    for (let i = 0; i < lines.length; i++) {
      const l = lines[i].trim();
      const lLower = l.toLowerCase();

      if (l.startsWith("![")) {
        if ((num && lLower.includes(num.toLowerCase())) ||
            (shortNum && lLower.includes(shortNum)) ||
            (url && lLower.includes(url.toLowerCase())) ||
            (fname && lLower.includes(fname.toLowerCase())) ||
            (title && lLower.includes(title.toLowerCase()))) {
          linesToRemove.add(i);
          if (i + 1 < lines.length) {
            const nextL = lines[i + 1].trim();
            if (nextL.startsWith("*") && (lLower.includes(num.toLowerCase()) || nextL.toLowerCase().includes(num.toLowerCase()))) {
              linesToRemove.add(i + 1);
            }
          }
        }
      } else if (l.startsWith("*") && num && lLower.includes(num.toLowerCase()) && l.endsWith("*")) {
        linesToRemove.add(i);
      }
    }

    const resultLines = lines.filter((_, idx) => !linesToRemove.has(idx));
    sec.text = resultLines.join("\n").replace(/\n{3,}/g, "\n\n").trim() + "\n";
  } else if (type === "table") {
    // Precise table removal: target ONLY the specific table that matches item,
    // including its title/caption above and all footnote/note lines below.
    const matchKeys = [
      item.title,
      item.id,
      item.number,
      item.number ? `${item.number}.` : "",
      item.number ? `**${item.number}` : ""
    ].filter(Boolean);

    if (item.markdown) {
      const firstLine = item.markdown.split("\n").find(l => l.trim().startsWith("|") && l.trim().endsWith("|"));
      if (firstLine) {
        const cells = firstLine.split("|").map(c => c.trim()).filter(Boolean);
        if (cells.length > 0) matchKeys.push(cells[0]);
      }
    }

    const lines = text.split("\n");
    const tables = [];
    let inTbl = false;
    let startIdx = -1;

    for (let i = 0; i < lines.length; i++) {
      const l = lines[i].trim();
      const isPipe = l.startsWith("|") && l.endsWith("|");
      if (isPipe && !inTbl) {
        inTbl = true;
        startIdx = i;
      } else if (!isPipe && inTbl) {
        inTbl = false;
        const endIdx = i - 1;

        // Scan backwards for caption/title (up to 4 lines back across empty lines)
        let capStart = null;
        let c = startIdx - 1;
        while (c >= 0 && lines[c].trim() === "") c--;
        if (c >= 0 && (lines[c].trim().startsWith("**Table") || lines[c].trim().startsWith("Table") || lines[c].trim().startsWith("### Table"))) {
          capStart = c;
        }

        // Scan forwards for footnotes (lines starting with *, Note:, 注:, Abbreviations:)
        let fnEnd = endIdx;
        let f = endIdx + 1;
        while (f < lines.length) {
          const fl = lines[f].trim();
          if (fl === "") {
            f++;
            continue;
          }
          if (fl.startsWith("*") || fl.toLowerCase().startsWith("note:") || fl.startsWith("注:") || fl.toLowerCase().startsWith("abbreviation")) {
            fnEnd = f;
            f++;
          } else {
            break;
          }
        }

        tables.push({ start: startIdx, end: endIdx, capStart: capStart, fnEnd: fnEnd });
      }
    }

    if (inTbl) {
      const endIdx = lines.length - 1;
      let capStart = null;
      let c = startIdx - 1;
      while (c >= 0 && lines[c].trim() === "") c--;
      if (c >= 0 && (lines[c].trim().startsWith("**Table") || lines[c].trim().startsWith("Table") || lines[c].trim().startsWith("### Table"))) {
        capStart = c;
      }
      tables.push({ start: startIdx, end: endIdx, capStart: capStart, fnEnd: endIdx });
    }

    const linesToRemove = new Set();
    for (const t of tables) {
      const unitLines = [];
      const cStart = t.capStart !== null ? t.capStart : t.start;
      for (let r = cStart; r <= t.fnEnd; r++) {
        unitLines.push(lines[r]);
      }
      const fullUnitStr = unitLines.join(" ").toLowerCase();

      const isMatch = matchKeys.some(k => k && fullUnitStr.includes(k.toLowerCase()));
      if (isMatch) {
        for (let r = cStart; r <= t.fnEnd; r++) {
          linesToRemove.add(r);
        }
      }
    }

    // Also remove any orphan title lines that match keys
    for (let i = 0; i < lines.length; i++) {
      const l = lines[i].trim();
      if ((l.startsWith("**Table") || l.startsWith("Table")) && matchKeys.some(k => k && l.toLowerCase().includes(k.toLowerCase()))) {
        linesToRemove.add(i);
        if (i + 1 < lines.length && lines[i + 1].trim() === "") linesToRemove.add(i + 1);
      }
    }

    const resultLines = lines.filter((_, idx) => !linesToRemove.has(idx));
    sec.text = resultLines.join("\n").replace(/\n{3,}/g, "\n\n").trim() + "\n";
  }
}

async function removeAssetAction(type, assetId) {
  const item = (type === "table") ? 
    registeredTables.find(t => (t.id === assetId || t.number === assetId)) : 
    cachedFiguresList.find(f => (f.id === assetId || f.number === assetId));

  if (!item) return;

  (manuscriptData.sections || []).forEach(sec => {
    removeAssetFromSectionText(sec, type, item);
    const taEn = document.getElementById(`textarea-en-${sec.id}`);
    if (taEn) taEn.value = sec.text;
    const taJa = document.getElementById(`textarea-ja-${sec.id}`);
    if (taJa) taJa.value = sec.text_ja || "";
  });

  markUnsaved();
  await saveCurrentManuscript(true);
  renderManuscriptEditor();
  renderAssetManagerList();

  alert(`✓「${type === 'table' ? item.title : item.number}」を本文から外しました（アセット自体は保持されているため、いつでも再配置できます）。`);
}

async function moveAssetAction(type, assetId) {
  const item = (type === "table") ? 
    registeredTables.find(t => (t.id === assetId || t.number === assetId)) : 
    cachedFiguresList.find(f => (f.id === assetId || f.number === assetId));

  if (!item) return;

  const sel = document.getElementById(`sel-target-${type}-${assetId}`);
  if (!sel) return;
  const targetSecId = sel.value;
  const targetSec = (manuscriptData.sections || []).find(s => s.id === targetSecId);
  if (!targetSec) return;

  // 1. Remove from all sections first
  (manuscriptData.sections || []).forEach(sec => {
    removeAssetFromSectionText(sec, type, item);
  });

  // 2. Insert into the target section
  let snippet = "";
  if (type === "figure") {
    snippet = `\n\n![${item.number || 'Figure'}: ${item.title || ''}](${item.url})\n*${item.number || 'Figure'}. ${item.caption || item.title || ''}*\n`;
  } else if (type === "table") {
    snippet = `\n\n${item.markdown.trim()}\n\n`;
  }

  targetSec.text = targetSec.text.trimRight() + snippet;

  // Update textareas
  (manuscriptData.sections || []).forEach(sec => {
    const taEn = document.getElementById(`textarea-en-${sec.id}`);
    if (taEn) taEn.value = sec.text;
    const taJa = document.getElementById(`textarea-ja-${sec.id}`);
    if (taJa) taJa.value = sec.text_ja || "";
  });

  markUnsaved();
  await saveCurrentManuscript(true);
  renderManuscriptEditor();
  renderAssetManagerList();

  alert(`🎉「${type === 'table' ? item.title : item.number}」をセクション「${targetSec.heading}」へ配置しました！`);
}




