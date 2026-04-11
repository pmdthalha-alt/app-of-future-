/**
 * ARIA - Mohammed's Personal AI Agent
 * JavaScript for Dashboard
 * 100% FREE • No Twilio • No Monthly Fees
 */

class AriaDashboard {
    constructor() {
        this.recognition = null;
        
        // Initialize voice recognition if available
        if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
            const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
            this.recognition = new SpeechRecognition();
            this.recognition.continuous = false;
            this.recognition.interimResults = false;
            
            this.recognition.onresult = (event) => {
                const transcript = event.results[0][0].transcript;
                document.getElementById('command-input').value = transcript;
            };
        }

        this.initializeApp();
        this.setupEventListeners();
        this.loadInitialData();
        
        // Auto-refresh every 30 seconds
        setInterval(() => this.refreshDashboard(), 30000);
    }

    /**
     * Initialize the application
     */
    initializeApp() {
        console.log('ARIA Dashboard Initializing...');
        
        // Set initial status
        this.updateAgentStatus(false);
        this.updateSystemStatus('online');
    }

    /**
     * Setup all event listeners
     */
    setupEventListeners() {
        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            if (e.ctrlKey && e.key === 'Enter') {
                this.sendCommand();
            }
        });
    }

    /**
     * Load initial dashboard data
     */
    async loadInitialData() {
        try {
            await Promise.all([
                this.refreshDashboard(),
            ]);
        } catch (error) {
            this.logLocal('error', 'Failed to load initial data');
        }
    }

    /**
     * Refresh all dashboard data
     */
    async refreshDashboard(force = false) {
        try {
            const [settings, stats, contacts, calls, messages, events, webhooks] = await Promise.all([
                this.fetchJson('/api/settings'),
                this.fetchJson('/api/stats'),
                this.fetchJson('/api/contacts'),
                this.fetchJson('/api/calls'),
                this.fetchJson('/api/messages'),
                this.fetchJson('/api/events'),
                this.fetchJson('/api/webhooks'),
            ]);

            this.renderSettings(settings);
            this.renderStats(stats);
            this.renderContacts(contacts);
            this.renderCalls(calls);
            this.renderMessages(messages);
            this.renderEvents(events);
            this.renderWebhooks(webhooks);

        } catch (error) {
            this.logLocal('error', 'Refresh failed: ' + error.message);
        }
    }

    renderSettings(settings) {
        document.getElementById('agent-enabled').checked = !!settings.agent_enabled;
        document.getElementById('user-name').value = settings.user_name || '';
        document.getElementById('agent-name').value = settings.agent_name || '';
        document.getElementById('owner-phone').value = settings.owner_phone || '';
        document.getElementById('twilio-voice').value = settings.twilio_voice || 'alice';
        document.getElementById('public-base-url').value = settings.public_base_url || '';
        document.getElementById('lm-studio-url').value = settings.lm_studio_url || '';
        document.getElementById('lm-studio-model').value = settings.lm_studio_model || '';
        document.getElementById('mode').value = settings.mode || 'PHONE_MODE';
        document.getElementById('block-unknown-callers').checked = !!settings.block_unknown_callers;
        document.getElementById('block-unknown-sms').checked = !!settings.block_unknown_sms;
        document.getElementById('auto-reply-sms').checked = !!settings.auto_reply_sms;
        document.getElementById('save-recordings').checked = !!settings.save_recordings;
    }

    renderStats(stats) {
        document.getElementById('backend-status').textContent = stats.backend_online ? 'Online' : 'Offline';
        document.getElementById('lm-status').textContent = stats.lm_connected ? 'Connected' : 'Disconnected';
        document.getElementById('twilio-status').textContent = stats.twilio_configured ? 'Configured' : 'Not Configured';
        document.getElementById('calls-total').textContent = stats.calls_total || 0;
        document.getElementById('messages-total').textContent = stats.messages_total || 0;
        document.getElementById('blocked-total').textContent = stats.blocked_total || 0;
    }

    renderContacts(contacts) {
        const container = document.getElementById('contact-list');
        if (!contacts.length) {
            container.innerHTML = '<div class="empty-state">No contacts saved yet.</div>';
            return;
        }

        container.innerHTML = contacts.map((contact) => `
            <div class="list-item">
                <div>
                    <strong>${this.escapeHtml(contact.name)}</strong>
                    <div class="meta">${this.escapeHtml(contact.phone)} • ${this.escapeHtml(contact.category)}</div>
                </div>
                <button class="danger-btn" onclick="deleteContact(${contact.id})">Delete</button>
            </div>
        `).join('');
    }

    renderCalls(calls) {
        const container = document.getElementById('call-list');
        if (!calls.length) {
            container.innerHTML = '<div class="empty-state">No calls saved yet.</div>';
            return;
        }

        container.innerHTML = calls.map((call) => `
            <div class="list-item vertical">
                <div class="list-title-row">
                    <strong>${this.escapeHtml(call.caller_name || call.caller_number)}</strong>
                    <span class="pill ${call.blocked ? 'pill-danger' : 'pill-soft'}">${this.escapeHtml(call.status || 'received')}</span>
                </div>
                <div class="meta">${this.escapeHtml(call.caller_number)} • ${this.escapeHtml(call.started_at || '')}</div>
                <div class="body-text">${this.escapeHtml(call.transcript || 'No transcript yet.')}</div>
                ${call.recording_url ? `<a class="linkish" href="${call.recording_url}" target="_blank" rel="noreferrer">Open recording</a>` : ''}
            </div>
        `).join('');
    }

    renderMessages(messages) {
        const container = document.getElementById('message-list');
        if (!messages.length) {
            container.innerHTML = '<div class="empty-state">No messages saved yet.</div>';
            return;
        }

        container.innerHTML = messages.map((message) => `
            <div class="list-item vertical">
                <div class="list-title-row">
                    <strong>${this.escapeHtml(message.sender_name || message.sender_number)}</strong>
                    <span class="pill ${message.blocked ? 'pill-danger' : 'pill-soft'}">${this.escapeHtml(message.classification || 'unknown')}</span>
                </div>
                <div class="meta">${this.escapeHtml(message.sender_number)} • ${this.escapeHtml(message.created_at || '')}</div>
                <div class="body-text">${this.escapeHtml(message.body || '')}</div>
                ${message.ai_reply ? `<div class="reply-text">ARIA: ${this.escapeHtml(message.ai_reply)}</div>` : ''}
            </div>
        `).join('');
    }

    renderEvents(events) {
        const container = document.getElementById('terminal-log');
        if (!events.length) {
            container.innerHTML = '<div class="empty-state">No activity yet.</div>';
            return;
        }

        container.innerHTML = events.map((event) => `
            <div class="log-entry ${this.eventClass(event.level)}">
                <span class="timestamp">[${this.escapeHtml(event.created_at)}]</span>
                <span class="message">${this.escapeHtml(event.message)}</span>
            </div>
        `).join('');
    }

    renderWebhooks(webhooks) {
        document.getElementById('webhook-call').textContent = webhooks.incoming_call || '(set Public base URL first)';
        document.getElementById('webhook-sms').textContent = webhooks.incoming_sms || '(set Public base URL first)';
        document.getElementById('webhook-status').textContent = webhooks.call_status || '(set Public base URL first)';
    }

    async saveSettings() {
        const payload = {
            agent_enabled: document.getElementById('agent-enabled').checked,
            user_name: document.getElementById('user-name').value.trim(),
            agent_name: document.getElementById('agent-name').value.trim(),
            owner_phone: document.getElementById('owner-phone').value.trim(),
            twilio_voice: document.getElementById('twilio-voice').value.trim(),
            public_base_url: document.getElementById('public-base-url').value.trim(),
            lm_studio_url: document.getElementById('lm-studio-url').value.trim(),
            lm_studio_model: document.getElementById('lm-studio-model').value.trim(),
            mode: document.getElementById('mode').value.trim(),
            block_unknown_callers: document.getElementById('block-unknown-callers').checked,
            block_unknown_sms: document.getElementById('block-unknown-sms').checked,
            auto_reply_sms: document.getElementById('auto-reply-sms').checked,
            save_recordings: document.getElementById('save-recordings').checked,
        };

        try {
            await this.fetchJson('/api/settings', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload),
            });
            this.logLocal('system', 'Settings saved');
            await this.refreshDashboard(true);
        } catch (error) {
            this.logLocal('error', error.message);
        }
    }

    async toggleAgent() {
        const enabled = document.getElementById('agent-enabled').checked;
        try {
            await this.fetchJson('/api/toggle-agent', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ enabled }),
            });
            this.logLocal('action', `Agent turned ${enabled ? 'on' : 'off'}`);
            await this.refreshDashboard(true);
        } catch (error) {
            this.logLocal('error', error.message);
        }
    }

    async stopAria() {
        if (!confirm('🛑 Stop ARIA agent? Server will shutdown gracefully.')) return;
        try {
            await fetch('/shutdown', { method: 'POST' });
            this.logLocal('action', 'ARIA stopped - page will reload');
            setTimeout(() => location.reload(), 2000);
        } catch (error) {
            this.logLocal('error', 'Stop failed: ' + error.message);
        }
    }

    async addContact() {
        const payload = {
            name: document.getElementById('contact-name').value.trim(),
            phone: document.getElementById('contact-phone').value.trim(),
            category: document.getElementById('contact-category').value,
        };

        try {
            await this.fetchJson('/api/contacts', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload),
            });
            document.getElementById('contact-name').value = '';
            document.getElementById('contact-phone').value = '';
            this.logLocal('system', 'Contact saved');
            await this.refreshDashboard(true);
        } catch (error) {
            this.logLocal('error', error.message);
        }
    }

    async deleteContact(contactId) {
        try {
            await this.fetchJson(`/api/contacts/${contactId}`, { method: 'DELETE' });
            this.logLocal('action', `Deleted contact #${contactId}`);
            await this.refreshDashboard(true);
        } catch (error) {
            this.logLocal('error', error.message);
        }
    }

    async sendCommand() {
        const message = document.getElementById('command-input').value.trim();
        const type = document.getElementById('test-type').value;
        if (!message) {
            return;
        }

        try {
            const data = await this.fetchJson('/api/test-ai', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message, type }),
            });
            this.renderAiResult(data.result);
            this.logLocal('user', `Ran ${type} test: ${message}`);
            await this.refreshDashboard(true);
        } catch (error) {
            this.logLocal('error', error.message);
        }
    }

    renderAiResult(result) {
        document.getElementById('ai-reply').textContent = result.reply || '-';
        document.getElementById('ai-action').textContent = result.action || '-';
        document.getElementById('ai-summary').textContent = result.summary || '-';
        document.getElementById('ai-classification').textContent = result.classification || '-';
        document.getElementById('ai-provider').textContent = result.provider || '-';
    }

    quickAction(text) {
        document.getElementById('command-input').value = text;
        document.getElementById('test-type').value = 'command';
        this.sendCommand();
    }

    setTestTypeAndRun(type, text) {
        document.getElementById('test-type').value = type;
        document.getElementById('command-input').value = text;
        this.sendCommand();
    }

    toggleVoiceInput() {
        if (!this.recognition) {
            this.logLocal('error', 'Voice recognition is not supported in this browser');
            return;
        }
        this.recognition.start();
    }

    clearLog() {
        document.getElementById('terminal-log').innerHTML = '';
    }

    saveLog() {
        const content = document.getElementById('terminal-log').innerText;
        const blob = new Blob([content], { type: 'text/plain' });
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = `aria-log-${new Date().toISOString().replace(/[:.]/g, '-')}.txt`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        URL.revokeObjectURL(url);
    }

    logLocal(type, message) {
        const container = document.getElementById('terminal-log');
        const entry = document.createElement('div');
        entry.className = `log-entry ${type}`;
        entry.innerHTML = `<span class="timestamp">[${new Date().toISOString()}]</span><span class="message">${this.escapeHtml(message)}</span>`;
        container.prepend(entry);
    }

    eventClass(level) {
        if (level === 'warning') return 'action';
        if (level === 'error') return 'error';
        return 'system';
    }

    escapeHtml(value) {
        return String(value)
            .replace(/&/g, '&')
            .replace(/</g, '<')
            .replace(/>/g, '>')
            .replace(/"/g, '"')
            .replace(/'/g, '&#39;');
    }

    async fetchJson(url, options = {}) {
        const response = await fetch(url, options);
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        return response.json();
    }

    updateAgentStatus(enabled) {
        const chip = document.getElementById('agent-state-chip');
        chip.textContent = enabled ? 'ON' : 'OFF';
        chip.className = enabled ? 'panel-badge success' : 'panel-badge';
    }

    updateSystemStatus(status) {
        // System status update handler
    }
}

document.addEventListener('DOMContentLoaded', () => {
    window.ariaApp = new AriaDashboard();
});

// Global function mappings
window.refreshDashboard = () => window.ariaApp?.refreshDashboard();
window.saveSettings = () => window.ariaApp?.saveSettings();
window.toggleAgent = () => window.ariaApp?.toggleAgent();
window.addContact = () => window.ariaApp?.addContact();
window.deleteContact = (contactId) => window.ariaApp?.deleteContact(contactId);
window.sendCommand = () => window.ariaApp?.sendCommand();
window.quickAction = (text) => window.ariaApp?.quickAction(text);
window.setTestTypeAndRun = (type, text) => window.ariaApp?.setTestTypeAndRun(type, text);
window.toggleVoiceInput = () => window.ariaApp?.toggleVoiceInput();
window.clearLog = () => window.ariaApp?.clearLog();
window.saveLog = () => window.ariaApp?.saveLog();