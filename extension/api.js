// api.js - SmartShield API Client

async function analyzeEmail(email) {
    try {
        const response = await fetch("http://127.0.0.1:8000/predict", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                id: email.id,
                subject: email.subject,
                sender: email.sender,
                body: email.body,
                links: email.links,
                attachments: email.attachments,
                is_verified_by_gmail: email.is_verified_by_gmail,
                images: email.images
            })
        });
        
        if (!response.ok) {
            throw new Error(`Server returned status code: ${response.status}`);
        }
        
        const result = await response.json();
        return result;
    } catch (error) {
        console.error("🛡 SmartShield AI API Error:", error);
        // Graceful error fallback
        return {
            prediction: "Error",
            confidence: 0,
            risk: "Unknown",
            reasons: ["SmartShield backend offline or unreachable.", "Please ensure the FastAPI backend is running locally."],
            sender_analysis: { email: email.sender, domain: "", is_spoofing: false, reasons: [] },
            url_analysis: { total_links: email.links.length, suspicious_count: 0, reasons: [] },
            attachment_analysis: { total_attachments: email.attachments.length, suspicious_count: 0, reasons: [] }
        };
    }
}