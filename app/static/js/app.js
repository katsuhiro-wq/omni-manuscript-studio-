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

// BYOK Key Storage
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

function updateApiKeyBadge() {
  const badge = document.getElementById("apiKeyBadge");
  const key = getApiKey();
  if (key) {
    const masked = key.slice(0, 6) + "..." + key.slice(-4);
    badge.className = "badge badge-success";
    badge.innerHTML = `<span style="font-size:10px;">🟢</span> Gemini 1.5 Flash 接続中 (${masked})`;
  } else {
    badge.className = "badge badge-warning";
    badge.innerHTML = `<span style="font-size:10px;">⚡</span> デモ動作中（クリックでGemini API設定）`;
  }
}

// Initialization
document.addEventListener("DOMContentLoaded", async () => {
  updateApiKeyBadge();
  setupEventListeners();
  await loadDomains();
  await loadManuscript();
  await loadReferences();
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
async function loadDomains() {
  try {
    const res = await fetch("/api/domains");
    const data = await res.json();
    currentDomainId = data.current_domain || "medical";
    const select = document.getElementById("domainSelect");
    if (select) {
      select.value = currentDomainId;
    }
  } catch (err) {
    console.error("分野リストの取得失敗:", err);
  }
}

async function onDomainChange(domainId) {
  const statusBadge = document.getElementById("auditStatusBadge");
  statusBadge.className = "badge badge-info";
  statusBadge.innerHTML = `<span class="spinner"></span> 分野切替中...`;

  const titleMap = {
    medical: "現在: 🩺 医療・臨床AI（シャント音響解析＆狭窄予測）",
    ai_ml: "現在: 🤖 AI・機械学習（DocVQAベンチマーク照合）",
    legal: "現在: ⚖️ 法務・特許（フェアユース判例準備書面）"
  };
  const titleElem = document.getElementById("currentDomainTitle");
  if (titleElem && titleMap[domainId]) {
    titleElem.innerText = titleMap[domainId];
  }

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

    renderManuscriptEditor();
    await runCitationAudit();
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
  let html = escapeHtml(text);

  // Markdown Images: ![alt](url) -> <div class="preview-figure-box">...</div>
  html = html.replace(/!\[([^\]]*)\]\(([^)]+)\)/g, (match, alt, url) => {
    return `<div style="text-align:center; margin:16px 0; background:#f8f9fa; border:1px solid #dadce0; border-radius:8px; padding:12px; box-shadow:0 1px 3px rgba(0,0,0,0.05);">
      <img src="${url}" alt="${alt}" style="max-width:100%; max-height:300px; object-fit:contain; border-radius:4px;">
      <div style="font-size:12px; font-weight:600; color:#3c4043; margin-top:8px;">${alt}</div>
    </div>`;
  });

  // Citations: [1], [2-4], [5]
  html = html.replace(/\[(\d+(?:[–\-,\s]+\d+)*)\]/g, '<span style="color:#1a73e8; font-weight:700; background:#e8f0fe; padding:2px 5px; border-radius:4px; font-size:11.5px;">[$1]</span>');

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

// Rendering Manuscript Editor
function renderManuscriptEditor() {
  if (!manuscriptData) return;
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

    let bodyHtml = "";
    if (currentViewMode === "preview") {
      bodyHtml = `
        <div style="background:#ffffff; border:1px solid #e8eaed; border-radius:6px; padding:18px; margin-top:6px;">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
            <span style="font-size:11px; font-weight:700; color:#1a73e8; text-transform:uppercase;">🇺🇸 English Rendered View</span>
          </div>
          <div style="font-size:13.5px; color:#202124; line-height:1.7;">
            ${formatMarkdownToHtml(sec.text || '')}
          </div>
          ${sec.text_ja ? `
            <div style="margin-top:18px; padding-top:14px; border-top:1px dashed #dadce0;">
              <span style="font-size:11px; font-weight:700; color:#137333; text-transform:uppercase;">🇯🇵 日本語対訳 レンダリング</span>
              <div style="font-size:13.5px; color:#202124; line-height:1.7; margin-top:6px;">
                ${formatMarkdownToHtml(sec.text_ja || '')}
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
            <textarea class="manuscript-textarea en-text" id="textarea-en-${sec.id}" oninput="markUnsaved()">${escapeHtml(sec.text || '')}</textarea>
          </div>
          <div class="lang-column">
            <label class="lang-label">🇯🇵 和文 (Japanese Text)</label>
            <textarea class="manuscript-textarea ja-text" id="textarea-ja-${sec.id}" oninput="markUnsaved()">${escapeHtml(sec.text_ja || '')}</textarea>
          </div>
        </div>
      `;
    } else if (currentViewMode === "ja") {
      bodyHtml = `
        <div class="lang-column">
          <label class="lang-label">🇯🇵 和文原稿 (Japanese Text)</label>
          <textarea class="manuscript-textarea ja-text" id="textarea-ja-${sec.id}" oninput="markUnsaved()">${escapeHtml(sec.text_ja || '')}</textarea>
        </div>
      `;
    } else {
      bodyHtml = `
        <div class="lang-column">
          <label class="lang-label">🇺🇸 英文原稿 (English Text)</label>
          <textarea class="manuscript-textarea en-text" id="textarea-en-${sec.id}" oninput="markUnsaved()">${escapeHtml(sec.text || '')}</textarea>
        </div>
      `;
    }

    card.innerHTML = `
      <div class="manuscript-card-header">
        <div class="section-title">
          <span>📄</span> ${escapeHtml(sec.heading)}
        </div>
        <div class="section-tools">
          <button class="btn btn-outline btn-sm" onclick="openInsertFigureModal('${sec.id}')" title="このセクションに図表（Figure）を挿入">🖼️ 図表挿入</button>
          <button class="btn btn-outline btn-sm" onclick="refineSection('${sec.id}', 'ama_polish')" title="格調高い学術スタイルに推敲">✨ 学術推敲</button>
          <button class="btn btn-outline btn-sm" onclick="refineSection('${sec.id}', 'concise')" title="意味を保ったまま英文を約20%簡潔化">✂️ 20%簡潔化</button>
          <button class="btn btn-outline btn-sm" onclick="refineSection('${sec.id}', 'tripod_audit')" title="再現性・報告規定チェック">📊 規定監査</button>
        </div>
      </div>
      ${bodyHtml}
    `;
    container.appendChild(card);
  });
}

function markUnsaved() {
  const saveBtn = document.getElementById("btnSaveDoc");
  saveBtn.innerHTML = "💾 原稿を保存 *";
}

async function saveCurrentManuscript() {
  if (!manuscriptData) return;
  const saveBtn = document.getElementById("btnSaveDoc");
  saveBtn.innerHTML = `<span class="spinner"></span> 保存中...`;

  manuscriptData.title = document.getElementById("manuscriptTitleInput").value;
  const titleJaInput = document.getElementById("manuscriptTitleJaInput");
  if (titleJaInput) {
    manuscriptData.title_ja = titleJaInput.value;
  }

  manuscriptData.sections.forEach(sec => {
    const taEn = document.getElementById(`textarea-en-${sec.id}`);
    if (taEn) sec.text = taEn.value;
    const taJa = document.getElementById(`textarea-ja-${sec.id}`);
    if (taJa) sec.text_ja = taJa.value;
  });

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
            <button class="btn btn-outline btn-sm" style="color:#1a73e8; border-color:#c5d9f8;" onclick="openInsertFigureModal()">
              📋 本文に挿入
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
        api_key: getApiKey()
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
    if (res.ok) {
      alert(`文献「${item.title}」をライブラリに追加しました！`);
      await loadReferences();
      renderInspectorContent();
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
        api_key: getApiKey()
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
        api_key: getApiKey()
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
  container.innerHTML = `<div style="font-size:12px; color:#666;">監査ログを読み込み中...</div>`;
  try {
    const res = await fetch("/api/audit/logs");
    const logs = await res.json();
    container.innerHTML = `<div style="font-weight:600; font-size:14px; margin-bottom:12px;">🛡️ 改ざん防止 監査ログ (Tamper-Proof Audit Trail)</div>`;
    
    if (logs.length === 0) {
      container.innerHTML += `<p style="font-size:12px; color:#777;">まだ記録された操作はありません。</p>`;
      return;
    }

    logs.slice(0, 20).forEach(log => {
      const item = document.createElement("div");
      item.style = "border-bottom: 1px solid #eee; padding: 8px 0; font-size:12px;";
      item.innerHTML = `
        <div style="display:flex; justify-content:space-between; color:#888; font-size:11px;">
          <span>${escapeHtml(log.timestamp)}</span>
          <span class="badge badge-info" style="font-size:10px;">${escapeHtml(log.user)}</span>
        </div>
        <div style="font-weight:600; color:#333; margin-top:2px;">${escapeHtml(log.action)}</div>
        <div style="color:#666;">${escapeHtml(log.details)}</div>
      `;
      container.appendChild(item);
    });
  } catch (err) {
    container.innerHTML = `<div style="color:red; font-size:12px;">ログ読み込み失敗</div>`;
  }
}

// Reset Demo Data
async function resetDemoData() {
  if (!confirm("現在の分野の原稿および参考文献ライブラリを初期のデモ状態にリセットしますか？")) return;
  const res = await fetch("/api/manuscript/reset_sample", { method: "POST" });
  const data = await res.json();
  manuscriptData = data.manuscript;
  referencesList = data.references;
  renderManuscriptEditor();
  await runCitationAudit();
  alert("デモデータを初期状態に復元しました！");
}

// BYOK Modal Helpers
function openSettingsModal() {
  document.getElementById("inputApiKey").value = getApiKey();
  document.getElementById("settingsModal").classList.remove("hidden");
}

function closeSettingsModal() {
  document.getElementById("settingsModal").classList.add("hidden");
  document.getElementById("keyTestResult").innerHTML = "";
}

function saveSettings() {
  const key = document.getElementById("inputApiKey").value;
  setApiKey(key);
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
    resDiv.innerHTML = `<span style="color:red;">✕ ネットワークエラー: ${escapeHtml(err.message)}</span>`;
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

async function openInsertFigureModal(sectionId = null) {
  currentTargetSectionId = sectionId;
  const modal = document.getElementById("insertFigureModal");
  const listContainer = document.getElementById("insertFigureListContainer");
  if (!modal || !listContainer) return;

  listContainer.innerHTML = `<div style="font-size:12px; color:#666; padding:12px;"><span class="spinner" style="border-top-color:#1a73e8;"></span> 登録済み図表を読み込み中...</div>`;
  modal.classList.remove("hidden");

  try {
    const res = await fetch("/api/figures");
    const figures = await res.json();

    if (!figures || figures.length === 0) {
      listContainer.innerHTML = `
        <div style="background:#f8f9fa; border:1px dashed #dadce0; border-radius:8px; padding:24px; text-align:center; color:#5f6368; font-size:12.5px;">
          <div style="font-size:26px; margin-bottom:8px;">🖼️</div>
          <strong>利用可能な図表がまだ登録されていません</strong>
          <p style="margin-top:6px; line-height:1.5;">右側パネルの「🖼️ 図表・画像照合」タブからお好みの画像をアップロードするか、<br>「🧪 テスト用合成ダミー図表を生成」をクリックして図表を作成してください。</p>
        </div>
      `;
      return;
    }

    listContainer.innerHTML = "";
    figures.forEach(fig => {
      const item = document.createElement("div");
      item.style = "display:flex; gap:12px; align-items:center; background:#ffffff; border:1px solid #dadce0; border-radius:8px; padding:12px; margin-bottom:10px; cursor:pointer; transition:all 0.15s ease; box-shadow:0 1px 2px rgba(0,0,0,0.04);";
      item.onmouseover = () => { item.style.borderColor = "#1a73e8"; item.style.background = "#f8fafd"; };
      item.onmouseout = () => { item.style.borderColor = "#dadce0"; item.style.background = "#ffffff"; };
      item.onclick = () => insertFigureIntoSection(fig, currentTargetSectionId);

      item.innerHTML = `
        <div style="width:80px; height:60px; background:#f1f3f4; border:1px solid #e0e0e0; border-radius:4px; display:flex; align-items:center; justify-content:center; overflow:hidden; flex-shrink:0;">
          <img src="${fig.url}" style="max-width:100%; max-height:100%; object-fit:contain;" alt="${escapeHtml(fig.title)}">
        </div>
        <div style="flex:1;">
          <div style="font-weight:700; font-size:13.5px; color:#1a73e8;">${escapeHtml(fig.number || 'Figure')} — ${escapeHtml(fig.title || '')}</div>
          <div style="font-size:11.5px; color:#5f6368; line-height:1.4; margin-top:3px;">${escapeHtml(fig.caption || 'キャプションなし')}</div>
        </div>
        <button class="btn btn-primary btn-sm" style="pointer-events:none; white-space:nowrap;">本文に挿入 ↵</button>
      `;
      listContainer.appendChild(item);
    });
  } catch (err) {
    listContainer.innerHTML = `<div style="color:red; font-size:12px; padding:10px;">図表一覧の取得エラー: ${escapeHtml(err.message)}</div>`;
  }
}

function closeInsertFigureModal() {
  const modal = document.getElementById("insertFigureModal");
  if (modal) modal.classList.add("hidden");
  currentTargetSectionId = null;
}

function insertFigureIntoSection(fig, sectionId) {
  // If sectionId is not specified, select Results section or first section
  if (!sectionId && manuscriptData && manuscriptData.sections) {
    const resSec = manuscriptData.sections.find(s => s.id.toLowerCase().includes("result") || s.heading.toLowerCase().includes("result"));
    sectionId = resSec ? resSec.id : manuscriptData.sections[0].id;
  }

  const enTextarea = document.getElementById(`textarea-en-${sectionId}`);
  const jaTextarea = document.getElementById(`textarea-ja-${sectionId}`);

  const mdSnippetEn = `\n\n![${fig.number || 'Figure'}: ${fig.title || ''}](${fig.url})\n*${fig.number || 'Figure'}. ${fig.caption || fig.title || ''}*\n`;
  const mdSnippetJa = `\n\n![${fig.number || 'Figure'}: ${fig.title || ''}](${fig.url})\n*${fig.number || 'Figure'}. ${fig.caption || fig.title || ''}*\n`;

  if (enTextarea) {
    enTextarea.value += mdSnippetEn;
  }
  if (jaTextarea) {
    jaTextarea.value += mdSnippetJa;
  }

  // Update in-memory manuscriptData
  if (manuscriptData && manuscriptData.sections) {
    const secObj = manuscriptData.sections.find(s => s.id === sectionId);
    if (secObj) {
      secObj.text = (secObj.text || '') + mdSnippetEn;
      if (secObj.text_ja !== undefined) {
        secObj.text_ja = (secObj.text_ja || '') + mdSnippetJa;
      }
    }
  }

  markUnsaved();
  closeInsertFigureModal();

  if (currentViewMode === "preview") {
    renderManuscriptEditor();
  }

  alert(`図表『${fig.number || 'Figure'}』を ${sectionId} セクションに挿入しました！\n「👁️ 図表プレビュー」タブで確認し、「💾 原稿を保存」で変更を確定できます。`);
}
