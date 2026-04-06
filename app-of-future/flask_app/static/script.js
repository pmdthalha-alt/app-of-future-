// ARIA Flask App - Frontend JavaScript Logic

class ARIAInterface {
    constructor() {
        this.currentMode = 'PHONE_MODE';
        this.isProcessing = false;
        this.recognition = null;
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.updateModeDisplay();
        this.loadVoiceRecognition();
        this.startStatusUpdates();
        this.testBackendConnection();
    }

    setupEventListeners() {
        // Command input
        const input = document.getElementById('command-input');
        input.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                this.sendCommand();
            }
        });

        // Voice input button
        document.addEventListener('keydown', (e) => {
            if (e.ctrlKey && e.key.toLowerCase() === 'v') {
                e.preventDefault();
                this.toggleVoiceInput();
            }
        });
    }

    async testBackendConnection() {
        try {
            const response = await fetch('/api/data');
            const data = await response.json();
            
            this.addLogEntry('system', `Backend connected: ${data.message}`);
            this.updateStatus('backend-status', 'CONNECTED');
            this.updateConnectionStatus(true);
        } catch (error) {
            this.addLogEntry('system', `Backend connection failed: ${error.message}`);
            this.updateStatus('backend-status', 'DISCONNECTED');
            this.updateConnectionStatus(false);
        }
    }

    async sendCommand() {
        if (this.isProcessing) return;

        const input = document.getElementById('command-input');
        const message = input.value.trim();

        if (!message) return;

        this.isProcessing = true;
        this.addLogEntry('user', message);
        input.value = '';
        this.setProcessingState(true);

        try {
            const response = await fetch('/ask', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ message: message })
            });

            const data = await response.json();

            if (data.success) {
                this.handleAIResponse(data.response);
            } else {
                this.addLogEntry('system', `Error: ${data.error}`);
            }
        } catch (error) {
            this.addLogEntry('system', `Network Error: ${error.message}`);
        } finally {
            this.isProcessing = false;
            this.setProcessingState(false);
        }
    }

    handleAIResponse(response) {
        // Update mode if changed
        if (response.mode && response.mode !== this.currentMode) {
            this.currentMode = response.mode;
            this.updateModeDisplay();
        }

        // Add AI response to log
        this.addLogEntry('ai', response.spoken_reply);

        // Handle action
        if (response.action && response.action !== 'None') {
            this.addLogEntry('action', `Executing: ${response.action}`);
            this.executeAction(response.action, response.details);
        }

        // Update status
        this.updateStatus('last-action', response.action || 'No action');
    }

    addLogEntry(type, message) {
        const logContainer = document.getElementById('terminal-log');
        const entry = document.createElement('div');
        entry.className = `log-entry ${type}`;
        
        const timestamp = new Date().toLocaleTimeString();
        entry.innerHTML = `
            <span class="timestamp">[${timestamp}]</span>
            <span class="message">${message}</span>
        `;

        logContainer.appendChild(entry);
        logContainer.scrollTop = logContainer.scrollHeight;
    }

    updateModeDisplay() {
        const modeText = document.getElementById('mode-text');
        const statusDot = document.getElementById('status-dot');

        modeText.textContent = this.currentMode;
        
        if (this.currentMode === 'AGENT_MODE') {
            statusDot.style.backgroundColor = '#ffd166';
            statusDot.style.boxShadow = '0 0 10px #ffd166';
            document.body.classList.add('agent-mode');
            document.body.classList.remove('phone-mode');
        } else {
            statusDot.style.backgroundColor = '#00ff88';
            statusDot.style.boxShadow = '0 0 10px #00ff88';
            document.body.classList.add('phone-mode');
            document.body.classList.remove('agent-mode');
        }
    }

    updateConnectionStatus(connected) {
        const connDot = document.getElementById('conn-dot');
        const connText = document.getElementById('conn-text');

        if (connected) {
            connDot.style.backgroundColor = '#00ff88';
            connDot.style.boxShadow = '0 0 10px #00ff88';
            connText.textContent = 'CONNECTED';
            connText.style.color = '#00ff88';
        } else {
            connDot.style.backgroundColor = '#ff6b6b';
            connDot.style.boxShadow = '0 0 10px #ff6b6b';
            connText.textContent = 'DISCONNECTED';
            connText.style.color = '#ff6b6b';
        }
    }

    setProcessingState(processing) {
        const input = document.getElementById('command-input');
        const sendBtn = document.querySelector('.send-btn');
        
        if (processing) {
            input.classList.add('processing');
            sendBtn.classList.add('processing');
            sendBtn.textContent = 'PROCESSING...';
        } else {
            input.classList.remove('processing');
            sendBtn.classList.remove('processing');
            sendBtn.textContent = 'SEND';
        }
    }

    loadVoiceRecognition() {
        if ('SpeechRecognition' in window || 'webkitSpeechRecognition' in window) {
            const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
            this.recognition = new SpeechRecognition();
            this.recognition.continuous = false;
            this.recognition.interimResults = false;
            this.recognition.lang = 'en-US';

            this.recognition.onresult = (event) => {
                const transcript = event.results[0][0].transcript;
                document.getElementById('command-input').value = transcript;
                this.sendCommand();
            };

            this.recognition.onend = () => {
                this.toggleVoiceButton(false);
            };

            this.recognition.onerror = (event) => {
                this.addLogEntry('system', `Voice Error: ${event.error}`);
                this.toggleVoiceButton(false);
            };
        } else {
            this.addLogEntry('system', 'Voice recognition not supported in this browser');
            document.getElementById('voice-btn').disabled = true;
        }
    }

    toggleVoiceInput() {
        if (!this.recognition) return;

        const isActive = document.getElementById('voice-btn').classList.contains('active');
        
        if (isActive) {
            this.recognition.stop();
        } else {
            this.recognition.start();
            this.toggleVoiceButton(true);
        }
    }

    toggleVoiceButton(active) {
        const btn = document.getElementById('voice-btn');
        const micIcon = btn.querySelector('.mic-icon');
        
        if (active) {
            btn.classList.add('active');
            btn.style.borderColor = '#ffd166';
            btn.style.background = 'rgba(255, 209, 102, 0.1)';
            micIcon.style.color = '#ffd166';
            micIcon.textContent = '🔴';
        } else {
            btn.classList.remove('active');
            btn.style.borderColor = '';
            btn.style.background = '';
            micIcon.style.color = '';
            micIcon.textContent = '🎤';
        }
    }

    toggleMode() {
        const newMode = this.currentMode === 'PHONE_MODE' ? 'AGENT_MODE' : 'PHONE_MODE';
        this.currentMode = newMode;
        this.updateModeDisplay();
        this.addLogEntry('system', `Switched to ${newMode}`);
    }

    quickAction(action) {
        document.getElementById('command-input').value = action;
        this.sendCommand();
    }

    executeAction(action, details) {
        // This would trigger the webhook to your phone automation
        this.addLogEntry('action', `Webhook triggered: ${action}`);
        
        // Visual feedback
        const statusItem = document.querySelector('.status-item:last-child');
        statusItem.classList.add('border-warning');
        setTimeout(() => statusItem.classList.remove('border-warning'), 1000);
    }

    clearLog() {
        const logContainer = document.getElementById('terminal-log');
        logContainer.innerHTML = '';
        this.addLogEntry('system', 'Log cleared');
    }

    saveLog() {
        const logContainer = document.getElementById('terminal-log');
        const logContent = logContainer.innerText;
        const blob = new Blob([logContent], { type: 'text/plain' });
        const url = URL.createObjectURL(blob);
        
        const a = document.createElement('a');
        a.href = url;
        a.download = `aria_log_${new Date().toISOString().slice(0, 19).replace(/:/g, '-')}.txt`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
        
        this.addLogEntry('system', 'Log saved to file');
    }

    updateStatus(key, value) {
        const element = document.getElementById(key);
        if (element) {
            element.textContent = value;
        }
    }

    startStatusUpdates() {
        // Simulate status updates
        setInterval(() => {
            const responseTime = Math.floor(Math.random() * 500) + 100;
            const memoryUsage = Math.floor(Math.random() * 30) + 20;
            
            this.updateStatus('response-time', `${responseTime} ms`);
            this.updateStatus('memory-usage', `${memoryUsage}%`);
        }, 2000);
    }
}

// Initialize ARIA interface when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.aria = new ARIAInterface();
});

// Keyboard shortcuts
document.addEventListener('keydown', (e) => {
    // Ctrl + Enter to send command
    if (e.ctrlKey && e.key === 'Enter') {
        e.preventDefault();
        window.aria.sendCommand();
    }
    
    // Ctrl + M to toggle mode
    if (e.ctrlKey && e.key.toLowerCase() === 'm') {
        e.preventDefault();
        window.aria.toggleMode();
    }
    
    // Ctrl + L to clear log
    if (e.ctrlKey && e.key.toLowerCase() === 'l') {
        e.preventDefault();
        window.aria.clearLog();
    }
});

// Add some CSS-in-JS for dynamic styles
const style = document.createElement('style');
style.textContent = `
    .agent-mode {
        --accent-color: #ffd166;
        --accent-glow: #ffd16633;
    }
    
    .phone-mode {
        --accent-color: #00f2ff;
        --accent-glow: #00f2ff33;
    }
    
    .processing {
        border-color: #ffd166 !important;
        box-shadow: 0 0 10px #ffd166 !important;
        background: rgba(255, 209, 102, 0.1) !important;
    }
    
    .active {
        animation: pulse 1s infinite;
    }
`;
document.head.appendChild(style);