// ui.js - SmartShield AI UI Manager

let isCollapsed = false;

function createPanel() {
    if (document.getElementById("smartshield-panel")) return;

    // 1. Create the main side panel
    const panel = document.createElement("div");
    panel.id = "smartshield-panel";
    panel.className = "hide";

    // Add HTML skeleton
    panel.innerHTML = `
        <div class="smartshield-header">
            <div class="smartshield-header-title">
                <span class="shield-icon">🛡</span>
                <span>SmartShield AI</span>
            </div>
            <div style="display: flex; align-items: center; gap: 8px;">
                <select id="smartshield-lang-select" class="smartshield-lang-select" style="font-size: 11px; padding: 2px 4px; border-radius: 4px; border: 1px solid #ccc; background: white; outline: none; cursor: pointer; font-family: sans-serif;">
                    <option value="en">EN 🇬🇧</option>
                    <option value="es">ES 🇪🇸</option>
                    <option value="fr">FR 🇫🇷</option>
                    <option value="de">DE 🇩🇪</option>
                    <option value="hi">HI 🇮🇳</option>
                    <option value="zh">ZH 🇨🇳</option>
                    <option value="ja">JA 🇯🇵</option>
                </select>
                <button id="smartshield-collapse-btn" class="smartshield-icon-btn" title="Collapse Panel">✕</button>
            </div>
        </div>
        <div id="smartshield-content" class="smartshield-scroll-content">
            <div class="smartshield-empty-state">
                <div class="shield-pulse">🛡</div>
                <p>Waiting for an email to be opened...</p>
                <span class="smartshield-subtitle">SmartShield will automatically analyze emails as you read them.</span>
            </div>
        </div>
    `;

    document.body.appendChild(panel);

    // 2. Create the floating action button (FAB) for toggle
    const fab = document.createElement("div");
    fab.id = "smartshield-fab";
    fab.className = "smartshield-fab-hidden";
    fab.innerHTML = `🛡<span class="fab-tooltip">SmartShield AI</span>`;
    document.body.appendChild(fab);

    // 3. Attach event listeners
    document.getElementById("smartshield-collapse-btn").addEventListener("click", () => {
        setPanelCollapsed(true);
    });

    let isFabDragging = false;
    let fabMoved = false;
    let fabStartX, fabStartY;
    let fabStartLeft, fabStartTop;
    
    fab.addEventListener("mousedown", (e) => {
        isFabDragging = true;
        fabMoved = false;
        fabStartX = e.clientX;
        fabStartY = e.clientY;
        
        const rect = fab.getBoundingClientRect();
        fabStartLeft = rect.left;
        fabStartTop = rect.top;
        
        fab.style.transition = "none";
        fab.style.right = "auto";
        fab.style.left = `${fabStartLeft}px`;
        fab.style.top = `${fabStartTop}px`;
        fab.style.bottom = "auto";
        
        document.addEventListener("mousemove", onFabMouseMove);
        document.addEventListener("mouseup", onFabMouseUp);
        
        e.preventDefault();
    });
    
    function onFabMouseMove(e) {
        if (!isFabDragging) return;
        const dx = e.clientX - fabStartX;
        const dy = e.clientY - fabStartY;
        
        if (Math.abs(dx) > 5 || Math.abs(dy) > 5) {
            fabMoved = true;
        }
        
        let newLeft = fabStartLeft + dx;
        let newTop = fabStartTop + dy;
        
        const rect = fab.getBoundingClientRect();
        const maxLeft = window.innerWidth - rect.width;
        const maxTop = window.innerHeight - rect.height;
        
        newLeft = Math.max(0, Math.min(newLeft, maxLeft));
        newTop = Math.max(0, Math.min(newTop, maxTop));
        
        fab.style.left = `${newLeft}px`;
        fab.style.top = `${newTop}px`;
    }
    
    function onFabMouseUp() {
        if (!isFabDragging) return;
        isFabDragging = false;
        fab.style.transition = "transform 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275), opacity 0.3s ease, background 0.2s";
        
        document.removeEventListener("mousemove", onFabMouseMove);
        document.removeEventListener("mouseup", onFabMouseUp);
    }

    fab.addEventListener("click", () => {
        if (!fabMoved) {
            setPanelCollapsed(false);
        }
    });

    document.getElementById("smartshield-lang-select").addEventListener("change", async (e) => {
        await handleTranslation(e.target.value);
    });

    // 4. Make the panel draggable by its header
    const header = panel.querySelector(".smartshield-header");
    header.style.cursor = "grab";
    
    let isDragging = false;
    let startX, startY;
    let startLeft, startTop;
    
    header.addEventListener("mousedown", (e) => {
        // Do not drag if clicking select dropdown or buttons
        if (e.target.closest("select") || e.target.closest("button")) return;
        
        isDragging = true;
        header.style.cursor = "grabbing";
        
        const rect = panel.getBoundingClientRect();
        startX = e.clientX;
        startY = e.clientY;
        startLeft = rect.left;
        startTop = rect.top;
        
        // Remove transitions temporarily to make movement smooth
        panel.style.transition = "none";
        
        // Convert to absolute left/top coordinates
        panel.style.right = "auto";
        panel.style.left = `${startLeft}px`;
        panel.style.top = `${startTop}px`;
        panel.style.bottom = "auto";
        panel.style.maxHeight = "none";
        panel.style.height = `${rect.height}px`;
        
        document.addEventListener("mousemove", onMouseMove);
        document.addEventListener("mouseup", onMouseUp);
        
        e.preventDefault();
    });
    
    function onMouseMove(e) {
        if (!isDragging) return;
        const dx = e.clientX - startX;
        const dy = e.clientY - startY;
        
        let newLeft = startLeft + dx;
        let newTop = startTop + dy;
        
        // Boundaries checks (keep panel within the browser view)
        const rect = panel.getBoundingClientRect();
        const maxLeft = window.innerWidth - rect.width;
        const maxTop = window.innerHeight - 60; // Keep at least the header visible
        
        newLeft = Math.max(0, Math.min(newLeft, maxLeft));
        newTop = Math.max(0, Math.min(newTop, maxTop));
        
        panel.style.left = `${newLeft}px`;
        panel.style.top = `${newTop}px`;
    }
    
    function onMouseUp() {
        if (!isDragging) return;
        isDragging = false;
        header.style.cursor = "grab";
        panel.style.transition = "";
        
        document.removeEventListener("mousemove", onMouseMove);
        document.removeEventListener("mouseup", onMouseUp);
    }
}

function setPanelCollapsed(collapsed) {
    isCollapsed = collapsed;
    const panel = document.getElementById("smartshield-panel");
    const fab = document.getElementById("smartshield-fab");
    
    if (!panel || !fab) return;

    if (collapsed) {
        panel.classList.add("collapsed");
        fab.classList.remove("smartshield-fab-hidden");
        fab.classList.add("smartshield-fab-visible");
    } else {
        panel.classList.remove("collapsed");
        fab.classList.remove("smartshield-fab-visible");
        fab.classList.add("smartshield-fab-hidden");
        showPanel(); // Ensure show class is active
    }
    
    // Save preference to local storage
    chrome.storage.local.set({ panelCollapsed: collapsed }).catch(err => console.log(err));
}

// Read saved preference on start
chrome.storage.local.get("panelCollapsed").then(res => {
    if (res.panelCollapsed !== undefined) {
        // Delay slightly to let elements render
        setTimeout(() => setPanelCollapsed(res.panelCollapsed), 500);
    }
}).catch(err => console.log(err));

function showPanel() {
    const panel = document.getElementById("smartshield-panel");
    if (!panel) return;
    panel.classList.remove("hide");
    panel.classList.add("show");
    
    if (isCollapsed) {
        panel.classList.add("collapsed");
    }
}

function hidePanel() {
    const panel = document.getElementById("smartshield-panel");
    if (!panel) return;
    panel.classList.remove("show");
    panel.classList.add("hide");
}

function updateLoading(email) {
    createPanel();
    showPanel();

    const content = document.getElementById("smartshield-content");
    if (!content) return;

    content.innerHTML = `
        <div class="smartshield-loading-container">
            <div class="smartshield-spinner">
                <div class="spinner-ring"></div>
                <div class="spinner-shield">🛡</div>
            </div>
            <h3 class="loading-title">Analyzing Email Safety</h3>
            <p id="scan-status" class="loading-status">Reading contents...</p>
            
            <div class="progress">
                <div id="progressBar" class="progress-bar"></div>
            </div>
        </div>
        
        <div class="smartshield-divider"></div>
        
        <div class="smartshield-email-meta">
            <div class="meta-item">
                <span class="meta-label">Subject</span>
                <span class="meta-value">${escapeHtml(email.subject)}</span>
            </div>
            <div class="meta-item">
                <span class="meta-label">Sender</span>
                <span class="meta-value">${escapeHtml(email.sender)}</span>
            </div>
        </div>
    `;

    animateProgress();
}

function escapeHtml(unsafe) {
    if (!unsafe) return "";
    return unsafe
         .replace(/&/g, "&amp;")
         .replace(/</g, "&lt;")
         .replace(/>/g, "&gt;")
         .replace(/"/g, "&quot;")
         .replace(/'/g, "&#039;");
}

function updateResult(email, result) {
    createPanel();
    showPanel();

    const content = document.getElementById("smartshield-content");
    if (!content) return;

    // Determine colors & icons based on Risk level
    let riskColor = "#188038"; // Low (Green)
    let riskBackground = "rgba(24, 128, 56, 0.1)";
    let riskIcon = "🟢";
    let riskPulsingClass = "pulse-green";

    if (result.risk === "Medium") {
        riskColor = "#e67e22"; // Orange
        riskBackground = "rgba(230, 126, 34, 0.1)";
        riskIcon = "🟡";
        riskPulsingClass = "pulse-orange";
    } else if (result.risk === "High") {
        riskColor = "#d93025"; // Red
        riskBackground = "rgba(217, 48, 37, 0.1)";
        riskIcon = "🔴";
        riskPulsingClass = "pulse-red";
    } else if (result.risk === "Critical") {
        riskColor = "#8e44ad"; // Purple
        riskBackground = "rgba(142, 68, 173, 0.1)";
        riskIcon = "👿";
        riskPulsingClass = "pulse-purple";
    }

    // Build lists for detailed analysis
    let reasonsHtml = "";
    if (result.reasons && result.reasons.length > 0) {
        reasonsHtml = result.reasons.map(reason => `
            <li class="reason-item">
                <span class="reason-icon">⚠️</span>
                <span class="reason-text">${escapeHtml(reason)}</span>
            </li>
        `).join("");
    } else {
        reasonsHtml = `
            <li class="reason-item success">
                <span class="reason-icon">✓</span>
                <span class="reason-text">No security issues detected.</span>
            </li>
        `;
    }

    // URLs scanned section
    let urlDetailsHtml = "";
    if (result.url_analysis && result.url_analysis.suspicious_count > 0) {
        urlDetailsHtml = `
            <div class="analysis-section warning">
                <div class="section-title">🔗 Flagged Links (${result.url_analysis.suspicious_count})</div>
                <div class="section-body">
                    ${result.url_analysis.suspicious_urls.map(item => `
                        <div class="flagged-item">
                            <span class="flagged-url" title="${escapeHtml(item.url)}">${escapeHtml(item.domain || "Unknown Domain")}</span>
                            <ul class="flagged-reasons">
                                ${item.reasons.map(r => `<li>${escapeHtml(r)}</li>`).join("")}
                            </ul>
                        </div>
                    `).join("")}
                </div>
            </div>
        `;
    }

    // Attachments scanned section
    let attachmentDetailsHtml = "";
    if (result.attachment_analysis && result.attachment_analysis.suspicious_count > 0) {
        attachmentDetailsHtml = `
            <div class="analysis-section alert">
                <div class="section-title">📁 Suspicious Attachments (${result.attachment_analysis.suspicious_count})</div>
                <div class="section-body">
                    ${result.attachment_analysis.suspicious_attachments.map(filename => `
                        <div class="flagged-item">
                            <span class="flagged-filename">⚠️ ${escapeHtml(filename)}</span>
                            <span class="flagged-warning">Dangerous file extension detected</span>
                        </div>
                    `).join("")}
                </div>
            </div>
        `;
    }

    // Render results
    content.innerHTML = `
        <!-- Risk Dashboard -->
        <div class="dashboard-card" style="background: ${riskBackground}; border-color: ${riskColor}44">
            <div class="risk-badge-container">
                <div class="risk-pulsing-dot ${riskPulsingClass}"></div>
                <span id="smartshield-risk-badge" class="risk-title" style="color: ${riskColor}">Risk: ${result.risk}</span>
            </div>
            
            <div class="meter-container">
                <div class="meter-bar">
                    <div class="meter-fill" style="width: ${result.confidence}%; background: ${riskColor}"></div>
                </div>
                <div class="meter-labels">
                    <span>Confidence Score</span>
                    <span>${result.confidence}%</span>
                </div>
            </div>
        </div>

        <!-- Threat Type & Consequences -->
        ${result.prediction === "Spam" ? `
        <div class="consequence-card">
            <div id="smartshield-assessment-header" class="consequence-header">🚨 Threat Assessment</div>
            <div class="consequence-body">
                <p style="margin: 0 0 6px 0; font-size: 12px;"><strong>Type:</strong> <span id="smartshield-consequence-type" class="consequence-type" style="color: #d93025; font-weight: 600;">${escapeHtml(result.spam_type)}</span></p>
                <p style="margin: 0; line-height: 1.4; color: #3c4043; font-size: 12px;"><strong>Consequence:</strong> <span id="smartshield-consequence-text">${escapeHtml(result.consequences)}</span></p>
            </div>
        </div>
        ` : ""}

        <!-- Smart Summary -->
        <div class="card-section">
            <h4 id="smartshield-summary-header" class="card-section-title">Smart Summary</h4>
            <p id="smartshield-summary-text" style="margin: 0; line-height: 1.4; color: #202124; font-size: 13px;">
                ${escapeHtml(result.summary)}
            </p>
        </div>

        <!-- Security Reasons -->
        <div class="card-section">
            <h4 id="smartshield-scan-header" class="card-section-title">Scan Analysis</h4>
            <ul id="smartshield-reasons-list" class="reasons-list">
                ${reasonsHtml}
            </ul>
        </div>

        <!-- Detailed Scans -->
        ${urlDetailsHtml}
        ${attachmentDetailsHtml}

        <!-- Email Details -->
        <div class="card-section info-section">
            <h4 id="smartshield-meta-header" class="card-section-title">Email Metadata</h4>
            <div class="smartshield-email-meta">
                <div class="meta-item">
                    <span id="smartshield-subject-label" class="meta-label">Subject</span>
                    <span class="meta-value">${escapeHtml(email.subject)}</span>
                </div>
                <div class="meta-item">
                    <span id="smartshield-sender-label" class="meta-label">Sender</span>
                    <span class="meta-value sender-email-value" title="${escapeHtml(result.sender_analysis?.email || email.sender)}">
                        ${escapeHtml(result.sender_analysis?.email || email.sender)}
                    </span>
                    ${result.sender_analysis?.is_spoofing ? `
                        <span id="smartshield-spoofer-badge" class="typo-warning-badge">⚠️ Spoofer Alert</span>
                    ` : ""}
                </div>
            </div>
        </div>
    `;

    // Cache current result for translations
    window.smartshieldActiveData = { email, result };

    // Synchronize language selection if a translation is already active
    if (savedLang !== "en") {
        setTimeout(() => handleTranslation(savedLang), 50);
    }
}

function animateProgress() {
    const bar = document.getElementById("progressBar");
    const status = document.getElementById("scan-status");

    const steps = [
        "Reading headers...",
        "Validating sender reputation...",
        "Scanning embedded URLs...",
        "Checking attachments...",
        "Running AI spam model...",
        "Finalizing assessment..."
    ];

    let width = 0;
    let step = 0;

    const timer = setInterval(() => {
        width += 2;
        if (bar) {
            bar.style.width = width + "%";
        }

        if (width % 16 === 0 && step < steps.length) {
            if (status) {
                status.innerHTML = `<span class="step-check">✓</span> ` + steps[step];
            }
            step++;
        }

        if (width >= 100) {
            clearInterval(timer);
        }
    }, 20);
}

// ==========================================
// Translation Engine
// ==========================================
let savedLang = "en";

async function handleTranslation(targetLang) {
    savedLang = targetLang;
    
    // Keep select dropdown in sync
    const langSelect = document.getElementById("smartshield-lang-select");
    if (langSelect) langSelect.value = targetLang;

    if (!window.smartshieldActiveData) return;

    const { result } = window.smartshieldActiveData;

    const summaryTextEl = document.getElementById("smartshield-summary-text");
    const consequenceTypeEl = document.getElementById("smartshield-consequence-type");
    const consequenceTextEl = document.getElementById("smartshield-consequence-text");
    const reasonsListEl = document.getElementById("smartshield-reasons-list");
    const riskBadgeEl = document.getElementById("smartshield-risk-badge");

    // Translate structural headers
    translateLabels(targetLang);

    if (targetLang === "en") {
        // Restore English defaults
        if (summaryTextEl) summaryTextEl.innerText = result.summary;
        if (consequenceTypeEl) consequenceTypeEl.innerText = result.spam_type;
        if (consequenceTextEl) consequenceTextEl.innerText = result.consequences;
        if (riskBadgeEl) riskBadgeEl.innerText = `Risk: ${result.risk}`;
        if (reasonsListEl) {
            reasonsListEl.innerHTML = result.reasons && result.reasons.length > 0
                ? result.reasons.map(r => `
                    <li class="reason-item">
                        <span class="reason-icon">⚠️</span>
                        <span class="reason-text">${escapeHtml(r)}</span>
                    </li>
                `).join("")
                : `
                    <li class="reason-item success">
                        <span class="reason-icon">✓</span>
                        <span class="reason-text">No security issues detected.</span>
                    </li>
                `;
        }
        return;
    }

    // Set loading placeholder states
    if (summaryTextEl) summaryTextEl.innerText = "...";
    if (consequenceTypeEl) consequenceTypeEl.innerText = "...";
    if (consequenceTextEl) consequenceTextEl.innerText = "...";
    if (reasonsListEl) reasonsListEl.innerHTML = `<li style="font-size:12px;color:#666;">Translating detail scan...</li>`;

    // Fetch translations
    const [tSummary, tType, tConsequences, tRisk] = await Promise.all([
        translateText(result.summary, targetLang),
        translateText(result.spam_type, targetLang),
        translateText(result.consequences, targetLang),
        translateText(result.risk, targetLang)
    ]);

    // Apply translations
    if (summaryTextEl) summaryTextEl.innerText = tSummary;
    if (consequenceTypeEl) consequenceTypeEl.innerText = tType;
    if (consequenceTextEl) consequenceTextEl.innerText = tConsequences;
    if (riskBadgeEl) {
        const riskIcons = { "Low": "🟢", "Medium": "🟡", "High": "🔴", "Critical": "👿" };
        const icon = riskIcons[result.risk] || "⚠️";
        riskBadgeEl.innerText = `${tRisk}: ${icon} ${result.risk}`;
    }

    // Translate safety reasons list
    if (result.reasons && result.reasons.length > 0) {
        const tReasons = await Promise.all(
            result.reasons.map(r => translateText(r, targetLang))
        );
        if (reasonsListEl) {
            reasonsListEl.innerHTML = tReasons.map(r => `
                <li class="reason-item">
                    <span class="reason-icon">⚠️</span>
                    <span class="reason-text">${escapeHtml(r)}</span>
                </li>
            `).join("");
        }
    } else {
        const tNoIssues = await translateText("No security issues detected.", targetLang);
        if (reasonsListEl) {
            reasonsListEl.innerHTML = `
                <li class="reason-item success">
                    <span class="reason-icon">✓</span>
                    <span class="reason-text">${escapeHtml(tNoIssues)}</span>
                </li>
            `;
        }
    }
}

async function translateText(text, targetLang) {
    if (!text || targetLang === "en") return text;
    try {
        const url = `https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=${targetLang}&dt=t&q=${encodeURIComponent(text)}`;
        const res = await fetch(url);
        if (!res.ok) throw new Error("Translation failed");
        const data = await res.json();
        return data[0].map(s => s[0]).join("");
    } catch (e) {
        console.error("Translation helper error:", e);
        return text;
    }
}

function translateLabels(targetLang) {
    const labels = {
        "smartshield-summary-header": "Smart Summary",
        "smartshield-scan-header": "Scan Analysis",
        "smartshield-meta-header": "Email Metadata",
        "smartshield-subject-label": "Subject",
        "smartshield-sender-label": "Sender",
        "smartshield-assessment-header": "🚨 Threat Assessment"
    };

    if (targetLang === "en") {
        for (const [id, text] of Object.entries(labels)) {
            const el = document.getElementById(id);
            if (el) el.innerText = text;
        }
        return;
    }

    for (const [id, text] of Object.entries(labels)) {
        const el = document.getElementById(id);
        if (el) {
            translateText(text, targetLang).then(tText => {
                const liveEl = document.getElementById(id);
                if (liveEl) liveEl.innerText = tText;
            }).catch(err => console.log(err));
        }
    }
}