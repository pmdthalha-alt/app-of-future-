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
            throw new Error(data.error || 'Request failed');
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
        this.recognition.lang = 'en-US';
        this.recognition.onresult = (event) => {
            const transcript = event.results[0][0].transcript;
            document.getElementById('iphone-command-input').value = transcript;
        };
    }

    async refresh() {
        try {
            const [dashboard, shortcutStatus] = await Promise.all([
                this.fetchJson('/api/dashboard'),
                this.fetchJson('/api/shortcut/status'),
            ]);

            this.render(dashboard, shortcutStatus);
            this.setConnected(true);
        } catch (error) {
            this.setConnected(false);
            document.getElementById('iphone-status-summary').textContent = error.message;
        }
    }

    render(dashboard, shortcutStatus) {
        const settings = dashboard.settings;
        const baseUrl = settings.public_base_url || window.location.origin;

        document.getElementById('iphone-agent-enabled').checked = !!settings.agent_enabled;
        document.getElementById('iphone-agent-chip').textContent = settings.agent_enabled ? 'ON' : 'OFF';
        document.getElementById('iphone-status-summary').textContent = shortcutStatus.summary_text;

        document.getElementById('iphone-shortcut-status').textContent = `${baseUrl}/api/shortcut/status`;
        document.getElementById('iphone-shortcut-toggle').textContent = `${baseUrl}/api/shortcut/toggle`;
        document.getElementById('iphone-shortcut-command').textContent = `${baseUrl}/api/shortcut/command`;

        this.renderCalls(dashboard.calls.slice(0, 5));
        this.renderMessages(dashboard.messages.slice(0, 5));
    }

    renderCalls(calls) {
        const container = document.getElementById('iphone-calls');
        if (!calls.length) {
            container.innerHTML = '<div class="empty-state">No calls yet.</div>';
            return;
        }

        container.innerHTML = calls.map((call) => `
            <div class="list-item vertical">
                <div class="list-title-row">
                    <strong>${this.escape(call.caller_name || call.caller_number)}</strong>
                    <span class="pill ${call.blocked ? 'pill-danger' : 'pill-soft'}">${this.escape(call.status || 'received')}</span>
                </div>
                <div class="meta">${this.escape(call.caller_number)} • ${this.escape(call.started_at || '')}</div>
                <div class="body-text">${this.escape((call.ai_summary || call.transcript || '').slice(0, 220) || 'No summary saved yet.')}</div>
            </div>
        `).join('');
    }

    renderMessages(messages) {
        const container = document.getElementById('iphone-messages');
        if (!messages.length) {
            container.innerHTML = '<div class="empty-state">No messages yet.</div>';
            return;
        }

        container.innerHTML = messages.map((message) => `
            <div class="list-item vertical">
                <div class="list-title-row">
                    <strong>${this.escape(message.sender_name || message.sender_number)}</strong>
                    <span class="pill ${message.blocked ? 'pill-danger' : 'pill-soft'}">${this.escape(message.classification || 'unknown')}</span>
                </div>
                <div class="meta">${this.escape(message.sender_number)} • ${this.escape(message.created_at || '')}</div>
                <div class="body-text">${this.escape((message.ai_reply || message.body || '').slice(0, 220))}</div>
            </div>
        `).join('');
    }

    async toggle() {
        const enabled = document.getElementById('iphone-agent-enabled').checked;
        await this.fetchJson('/api/shortcut/toggle', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ enabled }),
        });
        await this.refresh();
    }

    async sendCommand() {
        const command = document.getElementById('iphone-command-input').value.trim();
        if (!command) {
            return;
        }

        const data = await this.fetchJson('/api/shortcut/command', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ command }),
        });

        const result = data.result || {};
        document.getElementById('iphone-reply').textContent = result.reply || data.reply || '-';
        document.getElementById('iphone-action').textContent = result.action || '-';
        document.getElementById('iphone-summary').textContent = result.summary || '-';
        await this.refresh();
    }

    quick(text) {
        document.getElementById('iphone-command-input').value = text;
        this.sendCommand();
    }

    startVoice() {
        if (!this.recognition) {
            document.getElementById('iphone-summary').textContent = 'Voice input is not supported in this browser.';
            return;
        }
        this.recognition.start();
    }

    setConnected(connected) {
        const connDot = document.getElementById('conn-dot');
        const connText = document.getElementById('conn-text');
        const statusDot = document.getElementById('status-dot');
        const modeText = document.getElementById('mode-text');
        connDot.style.backgroundColor = connected ? '#00ff88' : '#ff6b6b';
        connText.textContent = connected ? 'CONNECTED' : 'DISCONNECTED';
        connText.style.color = connected ? '#00ff88' : '#ff6b6b';
        statusDot.style.backgroundColor = connected ? '#32d6b5' : '#ff6b6b';
        modeText.textContent = 'IPHONE MODE';
    }

    escape(value) {
        return String(value)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }
}

document.addEventListener('DOMContentLoaded', () => {
    window.ariaIphoneApp = new AriaIphoneApp();
});

window.refreshIphoneView = () => window.ariaIphoneApp?.refresh();
window.toggleIphoneAgent = () => window.ariaIphoneApp?.toggle();
window.sendIphoneCommand = () => window.ariaIphoneApp?.sendCommand();
window.iphoneQuick = (text) => window.ariaIphoneApp?.quick(text);
window.startIphoneVoice = () => window.ariaIphoneApp?.startVoice();
