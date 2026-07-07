console.log("🛡 SmartShield Started");

createPanel();

let currentEmailId = null;
let timer = null;

const observer = new MutationObserver(() => {
    clearTimeout(timer);

    timer = setTimeout(async () => {
        const email = await extractEmail();

        // If no email is currently open, hide the panel and reset cache
        if (!email) {
            hidePanel();
            currentEmailId = null;
            
            // Clear any lingering blurs
            const existingOverlay = document.getElementById("smartshield-blur-overlay");
            if (existingOverlay) existingOverlay.remove();
            
            document.querySelectorAll(".a3s").forEach(el => {
                el.style.filter = "none";
                el.style.pointerEvents = "auto";
                el.style.userSelect = "auto";
            });
            return;
        }

        // Avoid re-scanning the same email unless it changes
        if (email.id === currentEmailId) {
            return;
        }

        currentEmailId = email.id;
        console.log("📧 Analyzing new email:", email.id);

        // Reset blur and overlays before performing a new scan
        const existingOverlay = document.getElementById("smartshield-blur-overlay");
        if (existingOverlay) existingOverlay.remove();
        
        document.querySelectorAll(".a3s").forEach(el => {
            el.style.filter = "none";
            el.style.pointerEvents = "auto";
            el.style.userSelect = "auto";
        });

        // Show the scanning loading UI
        updateLoading(email);

        // Fetch from backend while ensuring a fast 300ms minimum loader feedback
        try {
            const [result] = await Promise.all([
                analyzeEmail(email),
                new Promise(resolve => setTimeout(resolve, 300))
            ]);
            
            updateResult(email, result);
            
            // Apply the blur shield ONLY for high-severity threats (High or Critical risk levels)
            const isHighRiskSpam = result.prediction === "Spam" && (result.risk === "High" || result.risk === "Critical");
            
            if (isHighRiskSpam) {
                const messageContainers = document.querySelectorAll(".adn, .gE");
                let activeBody = null;
                for (const container of messageContainers) {
                    const bodyEl = container.querySelector(".a3s");
                    if (bodyEl && (bodyEl.offsetWidth > 0 || bodyEl.offsetHeight > 0)) {
                        activeBody = bodyEl;
                        break;
                    }
                }
                
                if (activeBody) {
                    // Apply blur to email contents
                    activeBody.style.filter = "blur(12px)";
                    activeBody.style.pointerEvents = "none";
                    activeBody.style.userSelect = "none";
                    
                    // Create and inject the SmartShield warning overlay card
                    const overlay = document.createElement("div");
                    overlay.id = "smartshield-blur-overlay";
                    overlay.style.position = "absolute";
                    overlay.style.top = "0";
                    overlay.style.left = "0";
                    overlay.style.width = "100%";
                    overlay.style.height = "100%";
                    overlay.style.minHeight = "180px";
                    overlay.style.display = "flex";
                    overlay.style.flexDirection = "column";
                    overlay.style.alignItems = "center";
                    overlay.style.justifyContent = "center";
                    overlay.style.background = "rgba(15, 23, 42, 0.4)";
                    overlay.style.backdropFilter = "blur(4px)";
                    overlay.style.borderRadius = "12px";
                    overlay.style.zIndex = "999";
                    overlay.style.pointerEvents = "auto";
                    overlay.style.color = "#ffffff";
                    overlay.style.fontFamily = "'Outfit', sans-serif";
                    overlay.style.textAlign = "center";
                    overlay.style.padding = "20px";
                    overlay.style.boxSizing = "border-box";
                    
                    overlay.innerHTML = `
                        <div style="background: rgba(15, 23, 42, 0.95); border: 1px solid rgba(239, 68, 68, 0.3); border-radius: 16px; padding: 24px; max-width: 450px; box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.3);">
                            <div style="font-size: 32px; margin-bottom: 12px;">⚠️</div>
                            <h3 style="margin: 0 0 8px 0; color: #ef4444; font-size: 18px; font-weight: 700;">Content Blurred by SmartShield AI</h3>
                            <p style="margin: 0 0 16px 0; color: #94a3b8; font-size: 13px; line-height: 1.5;">This email contains dangerous spam words or security threats. Content has been blurred to disable clicks.</p>
                            <button id="smartshield-unblur-btn" style="background: #ef4444; color: #ffffff; border: none; padding: 8px 16px; font-size: 13px; font-weight: 600; border-radius: 6px; cursor: pointer; transition: background 0.2s;">Reveal Email Content</button>
                        </div>
                    `;
                    
                    activeBody.parentElement.style.position = "relative";
                    activeBody.parentElement.appendChild(overlay);
                    
                    const unblurBtn = overlay.querySelector("#smartshield-unblur-btn");
                    unblurBtn.addEventListener("click", () => {
                        activeBody.style.filter = "none";
                        activeBody.style.pointerEvents = "auto";
                        activeBody.style.userSelect = "auto";
                        overlay.remove();
                    });
                    unblurBtn.style.transition = "background 0.2s";
                    unblurBtn.addEventListener("mouseenter", () => {
                        unblurBtn.style.background = "#dc2626";
                    });
                    unblurBtn.addEventListener("mouseleave", () => {
                        unblurBtn.style.background = "#ef4444";
                    });
                }
            }
        } catch (err) {
            console.error("SmartShield run error:", err);
        }
    }, 200); // 200ms debounce for quick detection
});

observer.observe(document.body, {
    childList: true,
    subtree: true
});