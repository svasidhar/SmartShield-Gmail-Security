// gmail.js - SmartShield Gmail DOM Extractor

async function extractEmail() {
    // 1. Attempt to find the active expanded message container
    const messageContainers = document.querySelectorAll(".adn, .gE");
    let activeContainer = null;
    
    for (const container of messageContainers) {
        const bodyEl = container.querySelector(".a3s");
        // Verify container is visible/expanded
        if (bodyEl && (bodyEl.offsetWidth > 0 || bodyEl.offsetHeight > 0 || bodyEl.getClientRects().length > 0)) {
            activeContainer = container;
            break;
        }
    }
    
    const subjectEl = document.querySelector("h2.hP");
    let senderEl = null;
    let bodyEl = null;
    let attachmentEls = [];
    
    // Use active container context if found, otherwise fall back to global selectors
    if (activeContainer) {
        senderEl = activeContainer.querySelector("span[email]") || activeContainer.querySelector("span.gD");
        bodyEl = activeContainer.querySelector("div.a3s");
        attachmentEls = activeContainer.querySelectorAll(".aKz");
    } else {
        senderEl = document.querySelector("span[email]") || document.querySelector("span.gD");
        bodyEl = document.querySelector("div.a3s");
        attachmentEls = document.querySelectorAll(".aKz");
    }
    
    if (!subjectEl || !senderEl || !bodyEl) {
        return null;
    }
    
    const subject = subjectEl.innerText.trim();
    // Prefer the email attribute, fallback to innerText
    const sender = senderEl.getAttribute("email") || senderEl.innerText.trim();
    const body = bodyEl.innerText.trim();
    
    // Generate a robust unique ID based on the content itself
    const compositeId = `${subject.substring(0, 40)}_${sender}_${body.length}`;
    
    // Check if Gmail's blue checkmark (BIMI verification) is present in the header
    let isVerifiedByGmail = false;
    if (activeContainer) {
        const potentialBadges = activeContainer.querySelectorAll(
            '[aria-label*="verified" i], [title*="verified" i], ' +
            '[aria-label*="verif" i], [title*="verif" i], ' +
            '[aria-label*="domain and logo" i], [aria-label*="logo" i]'
        );
        for (const badge of potentialBadges) {
            // Verify badge is in the header area, not inside the body content
            if (!badge.closest('.a3s')) {
                isVerifiedByGmail = true;
                break;
            }
        }
    }
    
    // Extract unique links from body
    const links = Array.from(bodyEl.querySelectorAll("a"))
        .map(a => a.href)
        .filter(href => href && (href.startsWith("http://") || href.startsWith("https://")));
    const uniqueLinks = [...new Set(links)];
    
    // Extract unique attachment filenames
    const attachments = Array.from(attachmentEls)
        .map(el => el.innerText.trim())
        .filter(name => name && name.length > 0);
    const uniqueAttachments = [...new Set(attachments)];
    
    // Extract inline images from body and convert to base64 for OCR scanning
    const imgEls = bodyEl.querySelectorAll("img");
    const imagePromises = Array.from(imgEls).map(async (img) => {
        // Skip small tracking pixels, spacers, or emojis
        const width = img.width || img.naturalWidth || 0;
        const height = img.height || img.naturalHeight || 0;
        if (width > 0 && width < 30) return null;
        if (height > 0 && height < 30) return null;
        
        const src = img.src;
        if (!src) return null;
        
        // Already base64 encoded
        if (src.startsWith("data:image/")) {
            return src;
        }
        
        // Attempt to fetch and convert to base64
        try {
            const res = await fetch(src);
            const blob = await res.blob();
            return new Promise((resolve) => {
                const reader = new FileReader();
                reader.onloadend = () => resolve(reader.result);
                reader.onerror = () => resolve(null);
                reader.readAsDataURL(blob);
            });
        } catch (e) {
            console.error("SmartShield: Failed to fetch inline image for OCR:", src, e);
            return null;
        }
    });
    
    const base64Images = (await Promise.all(imagePromises)).filter(Boolean);
        
    return {
        id: compositeId,
        subject,
        sender,
        body,
        links: uniqueLinks,
        attachments: uniqueAttachments,
        is_verified_by_gmail: isVerifiedByGmail,
        images: base64Images
    };
}