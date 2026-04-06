// ARIA - Adaptive Remote Intelligence Agent
// JavaScript interface for phone automation

class ARIA {
    constructor() {
        this.mode = 'PHONE'; // PHONE or AGENT
        this.focusHours = false;
        this.bedtimeMode = false;
        this.vipContacts = [];
        this.privateContacts = [];
        this.privateThreads = [];
        this.sessionLog = [];
        
        this.init();
    }

    init() {
        console.log('ARIA: Initializing Adaptive Remote Intelligence Agent');
        this.loadSettings();
        this.setupEventListeners();
    }

    // Core System Methods
    switchMode(mode) {
        if (mode === 'AGENT' || mode === 'PHONE') {
            this.mode = mode;
            this.logAction(`Switched to ${mode} Mode`);
            this.updateUI();
            return `ARIA: Switched to ${mode} Mode`;
        }
        return 'ARIA: Invalid mode. Use "AGENT" or "PHONE"';
    }

    logAction(action) {
        const timestamp = new Date().toLocaleTimeString();
        this.sessionLog.push(`${timestamp}: ${action}`);
        console.log(`ARIA LOG: ${action}`);
    }

    // Message Management
    async screenMessage(message) {
        const classification = this.classifyMessage(message);
        
        if (classification === 'urgent' && this.isVIPContact(message.sender)) {
            this.notifyUser(message, 'urgent');
        } else if (classification === 'personal') {
            this.addToSummary(message);
        } else if (classification === 'spam') {
            this.logAction(`Blocked spam from ${message.sender}`);
        } else {
            this.addToSummary(message);
        }

        return classification;
    }

    classifyMessage(message) {
        const urgentKeywords = ['urgent', 'emergency', 'help', 'now', 'immediately'];
        const spamKeywords = ['offer', 'free', 'win', 'click', 'subscribe'];
        
        const content = message.content.toLowerCase();
        
        if (this.isVIPContact(message.sender)) return 'urgent';
        if (urgentKeywords.some(keyword => content.includes(keyword))) return 'urgent';
        if (spamKeywords.some(keyword => content.includes(keyword))) return 'spam';
        if (this.privateThreads.includes(message.thread)) return 'personal';
        
        return 'promo';
    }

    isVIPContact(contact) {
        return this.vipContacts.includes(contact);
    }

    notifyUser(message, priority) {
        if (this.mode === 'AGENT' && !this.focusHours) {
            this.sendNotification(message);
        } else if (this.mode === 'PHONE') {
            this.logAction(`Notification sent for ${priority} message from ${message.sender}`);
        }
    }

    addToSummary(message) {
        this.logAction(`Added message from ${message.sender} to summary`);
    }

    // Call Management
    async screenCall(call) {
        if (this.mode === 'PHONE') {
            return this.handlePhoneModeCall(call);
        } else {
            return this.handleAgentModeCall(call);
        }
    }

    handlePhoneModeCall(call) {
        if (this.isVIPContact(call.number)) {
            this.logAction(`Allowing call from VIP: ${call.number}`);
            return 'allow';
        } else {
            this.logAction(`Screening call from ${call.number}`);
            return 'screen';
        }
    }

    handleAgentModeCall(call) {
        if (this.focusHours || this.bedtimeMode) {
            this.sendToVoicemail(call);
            return 'voicemail';
        }
        
        if (this.isPrivateContact(call.number)) {
            this.logAction(`Blocking private contact: ${call.number}`);
            return 'block';
        }

        this.answerCall(call);
        return 'answered';
    }

    answerCall(call) {
        this.logAction(`Answering call from ${call.number}`);
        // Simulate asking who's calling
        setTimeout(() => {
            this.logAction(`"Who is calling?" - ${call.number}`);
        }, 1000);
    }

    sendToVoicemail(call) {
        this.logAction(`Sending ${call.number} to voicemail`);
    }

    // App Management
    openApp(appName) {
        this.logAction(`Opening app: ${appName}`);
        // In real implementation, this would use platform-specific APIs
        return `ARIA: Opening ${appName}`;
    }

    runRoutine(routineName) {
        const routines = {
            'morning': ['calendar', 'weather', 'news'],
            'evening': ['messages', 'calendar', 'music'],
            'work': ['email', 'calendar', 'notes']
        };

        if (routines[routineName]) {
            routines[routineName].forEach(app => this.openApp(app));
            this.logAction(`Executed ${routineName} routine`);
            return `ARIA: Executed ${routineName} routine`;
        }
        
        return `ARIA: Unknown routine: ${routineName}`;
    }

    // Notification Management
    filterNotifications(notifications) {
        const filtered = {
            tier1: [],
            tier2: [],
            tier3: []
        };

        notifications.forEach(notification => {
            if (this.isVIPContact(notification.app)) {
                filtered.tier1.push(notification);
            } else if (this.isKnownApp(notification.app)) {
                filtered.tier2.push(notification);
            } else {
                filtered.tier3.push(notification);
            }
        });

        return filtered;
    }

    isKnownApp(app) {
        const knownApps = ['com.whatsapp', 'com.facebook.orca', 'com.instagram.android'];
        return knownApps.includes(app);
    }

    // Settings Management
    setFocusHours(start, end) {
        this.focusHours = true;
        this.logAction(`Focus hours set: ${start} - ${end}`);
        return `ARIA: Focus hours set from ${start} to ${end}`;
    }

    setBedtimeMode(start, end) {
        this.bedtimeMode = true;
        this.logAction(`Bedtime mode set: ${start} - ${end}`);
        return `ARIA: Bedtime mode set from ${start} to ${end}`;
    }

    addVIPContact(contact) {
        this.vipContacts.push(contact);
        this.logAction(`Added VIP contact: ${contact}`);
        return `ARIA: Added ${contact} to VIP list`;
    }

    addPrivateContact(contact) {
        this.privateContacts.push(contact);
        this.logAction(`Added private contact: ${contact}`);
        return `ARIA: Added ${contact} to private list`;
    }

    // Ghost Mode
    enableGhostMode() {
        this.mode = 'GHOST';
        this.focusHours = true;
        this.bedtimeMode = true;
        this.logAction('Ghost mode enabled');
        return 'ARIA: Ghost mode enabled - Phone appears inactive';
    }

    disableGhostMode() {
        this.mode = 'PHONE';
        this.focusHours = false;
        this.bedtimeMode = false;
        this.logAction('Ghost mode disabled');
        return 'ARIA: Ghost mode disabled';
    }

    // Utility Methods
    loadSettings() {
        // Load from localStorage or default settings
        const savedSettings = localStorage.getItem('aria-settings');
        if (savedSettings) {
            const settings = JSON.parse(savedSettings);
            this.vipContacts = settings.vipContacts || [];
            this.privateContacts = settings.privateContacts || [];
            this.privateThreads = settings.privateThreads || [];
        }
    }

    saveSettings() {
        const settings = {
            vipContacts: this.vipContacts,
            privateContacts: this.privateContacts,
            privateThreads: this.privateThreads
        };
        localStorage.setItem('aria-settings', JSON.stringify(settings));
    }

    getSessionSummary() {
        return {
            mode: this.mode,
            sessionLog: this.sessionLog,
            vipContacts: this.vipContacts,
            privateContacts: this.privateContacts
        };
    }

    // UI Updates (for web interface)
    updateUI() {
        const modeDisplay = document.getElementById('mode-display');
        if (modeDisplay) {
            modeDisplay.textContent = `Current Mode: ${this.mode}`;
            modeDisplay.className = `mode-${this.mode.toLowerCase()}`;
        }
    }

    setupEventListeners() {
        // For web interface interactions
        if (typeof document !== 'undefined') {
            document.addEventListener('DOMContentLoaded', () => {
                this.updateUI();
            });
        }
    }
}

// Export for use in different environments
if (typeof module !== 'undefined' && module.exports) {
    module.exports = ARIA;
}

// Global instance for web usage
window.ARIA = ARIA;