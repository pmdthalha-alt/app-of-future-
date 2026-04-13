class AriaIphoneApp {
    constructor() {
        this.recognition = null;
        this.setupVoice();
        this.refresh();
    }

    async fetchJson(url, options = {}) {
        const response = await fetch(url, options);
        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.error || "Request failed");
        }
        return data;
    }

    setupVoice() {
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SpeechRecognition) {
            return;
        }

        this.recognition = new SpeechRecognition();
        this.recognition.continuous = false;
        this.recognition.interimResults = false;
        this.recognition.lang = "en-US";
        this.recognition.onresult = (event) => {
            const transcript = event.results[0][0].transcript;
            const input = document.getElementById("iphone-command-input");
            if (input) {
                input.value = transcript;
            }
        };
    }

    async refresh() {
        try {
            const [overview, shortcutStatus] = await Promise.all([
                this.fetchJson("/api/v1/overview"),
                this.fetchJson("/api/shortcut/status"),
            ]);
            this.render(overview, shortcutStatus);
            this.setConnected(true);
        } catch (error) {
            this.setConnected(false);
            const summary = document.getElementById("iphone-status-summary");
            if (summary) {
                summary.textContent = error.message;
            }
        }
    }

    render(overview, shortcutStatus) {
        const settings = overview.settings || {};
        const timeline = overview.timeline || [];
        const baseUrl = settings.public_base_url || window.location.origin;

        const enabled = Boolean(settings.agent_enabled);
        this.setChecked("iphone-agent-enabled", enabled);
        this.setText("iphone-agent-chip", enabled ? "ON" : "OFF");
        this.setText("iphone-status-summary", shortcutStatus.summary_text || "Ready");

        this.setText("iphone-shortcut-status", `${baseUrl}/api/shortcut/status`);
        this.setText("iphone-shortcut-toggle", `${baseUrl}/api/shortcut/toggle`);
        this.setText("iphone-shortcut-command", `${baseUrl}/api/shortcut/command`);

        const calls = timeline.filter((item) => item.channel === "call").slice(0, 5);
        const messages = timeline.filter((item) => item.channel === "sms").slice(0, 5);
        this.renderFeed("iphone-calls", calls, "No recent calls");
        this.renderFeed("iphone-messages", messages, "No recent messages");
    }

    renderFeed(containerId, items, emptyText) {
        const container = document.getElementById(containerId);
        if (!container) {
            return;
        }
        if (!items.length) {
            container.innerHTML = `<div class="empty-state">${emptyText}</div>`;
            return;
        }

        container.innerHTML = items
            .map((item) => {
                const title = this.escape(item.title || "Unknown");
                const status = this.escape(item.classification || "normal");
                const at = this.escape(item.timestamp || "");
                const summary = this.escape((item.summary || "").slice(0, 220));
                return `
                    <div class="list-item vertical">
                        <div class="list-title-row">
                            <strong>${title}</strong>
                            <span class="pill pill-soft">${status}</span>
                        </div>
                        <div class="meta">${at}</div>
                        <div class="body-text">${summary}</div>
                    </div>
                `;
            })
            .join("");
    }

    async toggle() {
        const enabled = this.isChecked("iphone-agent-enabled");
        await this.fetchJson("/api/shortcut/toggle", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ enabled }),
        });
        await this.refresh();
    }

    async sendCommand() {
        const command = this.value("iphone-command-input");
        if (!command) {
            return;
        }
        const data = await this.fetchJson("/api/v1/command", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ command, participant: "iphone-user" }),
        });

        const result = data.result || {};
        this.setText("iphone-reply", result.reply || "-");
        this.setText("iphone-action", result.action || "-");
        this.setText("iphone-summary", result.summary || "-");
        await this.refresh();
    }

    quick(text) {
        const input = document.getElementById("iphone-command-input");
        if (input) {
            input.value = text;
        }
        this.sendCommand();
    }

    startVoice() {
        if (!this.recognition) {
            this.setText("iphone-summary", "Voice input is not supported in this browser.");
            return;
        }
        this.recognition.start();
    }

    setConnected(connected) {
        const connText = document.getElementById("conn-text");
        const statusDot = document.getElementById("status-dot");
        const modeText = document.getElementById("mode-text");

        if (connText) {
            connText.textContent = connected ? "CONNECTED" : "DISCONNECTED";
            connText.style.color = connected ? "#00ff88" : "#ff6b6b";
        }
        if (statusDot) {
            statusDot.style.backgroundColor = connected ? "#32d6b5" : "#ff6b6b";
        }
        if (modeText) {
            modeText.textContent = "IPHONE MODE";
        }
    }

    value(id) {
        const element = document.getElementById(id);
        return element ? String(element.value || "").trim() : "";
    }

    setText(id, value) {
        const element = document.getElementById(id);
        if (element) {
            element.textContent = value;
        }
    }

    setChecked(id, checked) {
        const element = document.getElementById(id);
        if (element) {
            element.checked = Boolean(checked);
        }
    }

    isChecked(id) {
        const element = document.getElementById(id);
        return element ? Boolean(element.checked) : false;
    }

    escape(value) {
        return String(value)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#39;");
    }
}

document.addEventListener("DOMContentLoaded", () => {
    window.ariaIphoneApp = new AriaIphoneApp();
});

window.refreshIphoneView = () => window.ariaIphoneApp?.refresh();
window.toggleIphoneAgent = () => window.ariaIphoneApp?.toggle();
window.sendIphoneCommand = () => window.ariaIphoneApp?.sendCommand();
window.iphoneQuick = (text) => window.ariaIphoneApp?.quick(text);
window.startIphoneVoice = () => window.ariaIphoneApp?.startVoice();
