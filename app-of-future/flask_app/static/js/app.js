class PersonalAssistantApp {
    constructor() {
        this.recognition = null;
        this.isListening = false;
        this.currentTranscript = "";
        this.synth = window.speechSynthesis || null;

        this.bindEvents();
        this.setupSpeechRecognition();
        this.setupVoices();
        this.loadAll();

        setInterval(() => this.loadAll(false), 30000);
    }

    bindEvents() {
        this.on("refresh-btn", "click", () => this.loadAll(true));
        this.on("send-voice-btn", "click", () => this.sendVoiceCommand());
        this.on("listen-btn", "click", () => this.startListening());
        this.on("stop-listen-btn", "click", () => this.stopListening());
        this.on("send-command-btn", "click", () => this.sendTypedCommand());
        this.on("process-inbox-btn", "click", () => this.processInboxEvent());
        this.on("save-personality-btn", "click", () => this.savePersonality());
        this.on("save-decision-btn", "click", () => this.saveDecisionEngine());
        this.on("save-settings-btn", "click", () => this.saveCoreSettings());
        this.on("toggle-agent-btn", "click", () => this.applyAgentToggle());
        this.on("load-memory-btn", "click", () => this.loadMemory());
        this.on("add-contact-btn", "click", () => this.addContact());

        const contactList = document.getElementById("contact-list");
        if (contactList) {
            contactList.addEventListener("click", (event) => {
                const button = event.target.closest("button[data-delete-contact]");
                if (!button) {
                    return;
                }
                const id = Number(button.getAttribute("data-delete-contact"));
                if (id) {
                    this.deleteContact(id);
                }
            });
        }

        document.querySelectorAll(".quick-action").forEach((button) => {
            button.addEventListener("click", async () => {
                const command = button.getAttribute("data-command") || "";
                if (!command) {
                    return;
                }
                const input = document.getElementById("command-input");
                if (input) {
                    input.value = command;
                }
                await this.sendTypedCommand();
            });
        });
    }

    on(id, event, handler) {
        const element = document.getElementById(id);
        if (element) {
            element.addEventListener(event, handler);
        }
    }

    async loadAll(showStatus = true) {
        try {
            const [overview, events, contacts] = await Promise.all([
                this.fetchJson("/api/v1/overview"),
                this.fetchJson("/api/events"),
                this.fetchJson("/api/v1/contacts"),
            ]);

            this.renderOverview(overview);
            this.renderEvents(events);
            this.renderContacts(contacts.contacts || []);

            if (showStatus) {
                this.setStatus("Dashboard synced.");
            }
        } catch (error) {
            this.setStatus(`Load failed: ${error.message}`);
        }
    }

    renderOverview(payload) {
        if (!payload || !payload.ok) {
            return;
        }
        const settings = payload.settings || {};
        const stats = payload.stats || {};

        this.setText("calls-total", stats.calls_total ?? 0);
        this.setText("messages-total", stats.messages_total ?? 0);
        this.setText("emails-total", stats.emails_total ?? 0);
        this.setText("memory-total", stats.memory_total ?? 0);
        this.setText(
            "blocked-total",
            (stats.blocked_calls ?? 0) + (stats.blocked_messages ?? 0) + (stats.blocked_emails ?? 0),
        );
        this.setText("emergencies-total", stats.emergencies ?? 0);

        this.updateAgentChip(Boolean(settings.agent_enabled));
        this.setChecked("agent-enabled", Boolean(settings.agent_enabled));
        this.setInput("user-name", settings.user_name || "");
        this.setInput("agent-name", settings.agent_name || "");
        this.setInput("owner-phone", settings.owner_phone || "");
        this.setInput("public-base-url", settings.public_base_url || "");
        this.setInput("mode", settings.mode || "PHONE_MODE");

        const personality = settings.personality_profile || {};
        this.setInput("personality-tone", personality.tone || "casual");
        this.setChecked("personality-concise", Boolean(personality.concise));
        this.setChecked("personality-slang", Boolean(personality.allow_slang));
        this.setChecked("personality-avoid-robotic", Boolean(personality.avoid_robotic));
        this.setInput("personality-notes", personality.style_notes || "");

        const decision = settings.decision_engine || {};
        this.setChecked("decision-auto-chat", Boolean(decision.auto_reply_chat));
        this.setChecked("decision-auto-sms", Boolean(decision.auto_reply_sms));
        this.setChecked("decision-auto-email", Boolean(decision.auto_reply_email));
        this.setChecked("decision-auto-call", Boolean(decision.auto_reply_call));
        this.setChecked("decision-notify-urgent", Boolean(decision.urgent_always_notify));
        this.setChecked("decision-human-override", Boolean(decision.human_override_on_urgent));

        this.renderTimeline(payload.timeline || []);
        this.loadMemory();
    }

    renderTimeline(entries) {
        const container = document.getElementById("timeline-list");
        if (!container) {
            return;
        }
        if (!entries.length) {
            container.innerHTML = "<p class='hint'>No communication events yet.</p>";
            return;
        }

        container.innerHTML = entries
            .slice(0, 60)
            .map((entry) => {
                const channel = this.escape((entry.channel || "system").toUpperCase());
                const title = this.escape(entry.title || "Untitled");
                const summary = this.escape(entry.summary || "");
                const timestamp = this.escape(entry.timestamp || "-");
                return `
                    <article class="timeline-item">
                        <div class="timeline-head">
                            <span class="timeline-channel">${channel}</span>
                            <span class="timeline-time">${timestamp}</span>
                        </div>
                        <p class="timeline-title">${title}</p>
                        <p class="timeline-summary">${summary}</p>
                    </article>
                `;
            })
            .join("");
    }

    async loadMemory() {
        const participant = this.value("memory-participant");
        const channel = this.value("memory-channel");
        const limit = this.value("memory-limit") || "80";
        const query = new URLSearchParams();
        query.set("limit", limit);
        if (participant) {
            query.set("participant", participant);
        }
        if (channel) {
            query.set("channel", channel);
        }

        try {
            const data = await this.fetchJson(`/api/v1/memory?${query.toString()}`);
            const container = document.getElementById("memory-list");
            if (!container) {
                return;
            }
            const items = data.items || [];
            if (!items.length) {
                container.innerHTML = "<p class='hint'>No memory entries yet.</p>";
                return;
            }
            container.innerHTML = items
                .map((item) => {
                    const channelLabel = this.escape((item.channel || "chat").toUpperCase());
                    const direction = this.escape(item.direction || "incoming");
                    const participantLabel = this.escape(item.participant || "unknown");
                    const content = this.escape((item.content || "").slice(0, 220));
                    const timestamp = this.escape(item.created_at || "-");
                    return `
                        <article class="timeline-item">
                            <div class="timeline-head">
                                <span class="timeline-channel">${channelLabel} ${direction}</span>
                                <span class="timeline-time">${timestamp}</span>
                            </div>
                            <p class="timeline-title">${participantLabel}</p>
                            <p class="timeline-summary">${content}</p>
                        </article>
                    `;
                })
                .join("");
        } catch (error) {
            this.setStatus(`Memory load failed: ${error.message}`);
        }
    }

    renderEvents(events) {
        const container = document.getElementById("events-list");
        if (!container) {
            return;
        }
        if (!events.length) {
            container.innerHTML = "<p class='hint'>No events yet.</p>";
            return;
        }

        container.innerHTML = events
            .slice(0, 40)
            .map((event) => {
                const level = this.escape(event.level || "info");
                const type = this.escape(event.event_type || "event");
                const message = this.escape(event.message || "");
                const at = this.escape(event.created_at || "-");
                return `
                    <div class="event ${level}">
                        <small>[${at}] ${type}</small>
                        <div>${message}</div>
                    </div>
                `;
            })
            .join("");
    }

    renderContacts(contacts) {
        const container = document.getElementById("contact-list");
        if (!container) {
            return;
        }
        if (!contacts.length) {
            container.innerHTML = "<p class='hint'>No contacts saved.</p>";
            return;
        }

        container.innerHTML = contacts
            .map((contact) => {
                const name = this.escape(contact.name || "");
                const phone = this.escape(contact.phone || "");
                const category = this.escape(contact.category || "known");
                return `
                    <div class="list-item">
                        <div>
                            <strong>${name}</strong>
                            <div class="hint">${phone} - ${category}</div>
                        </div>
                        <button class="btn btn-ghost" data-delete-contact="${contact.id}">Delete</button>
                    </div>
                `;
            })
            .join("");
    }

    async saveCoreSettings() {
        const payload = {
            agent_enabled: this.checked("agent-enabled"),
            user_name: this.value("user-name"),
            agent_name: this.value("agent-name"),
            owner_phone: this.value("owner-phone"),
            public_base_url: this.value("public-base-url"),
            mode: this.value("mode"),
        };
        try {
            await this.fetchJson("/api/v1/settings", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload),
            });
            this.setStatus("Core settings saved.");
            await this.loadAll(false);
        } catch (error) {
            this.setStatus(`Save settings failed: ${error.message}`);
        }
    }

    async applyAgentToggle() {
        try {
            await this.fetchJson("/api/toggle-agent", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ enabled: this.checked("agent-enabled") }),
            });
            this.setStatus(`Agent ${this.checked("agent-enabled") ? "enabled" : "disabled"}.`);
            await this.loadAll(false);
        } catch (error) {
            this.setStatus(`Toggle failed: ${error.message}`);
        }
    }

    async savePersonality() {
        const payload = {
            tone: this.value("personality-tone"),
            concise: this.checked("personality-concise"),
            allow_slang: this.checked("personality-slang"),
            avoid_robotic: this.checked("personality-avoid-robotic"),
            style_notes: this.value("personality-notes"),
        };
        try {
            await this.fetchJson("/api/v1/personality", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload),
            });
            this.setStatus("Personality profile saved.");
            await this.loadAll(false);
        } catch (error) {
            this.setStatus(`Save personality failed: ${error.message}`);
        }
    }

    async saveDecisionEngine() {
        const payload = {
            auto_reply_chat: this.checked("decision-auto-chat"),
            auto_reply_sms: this.checked("decision-auto-sms"),
            auto_reply_email: this.checked("decision-auto-email"),
            auto_reply_call: this.checked("decision-auto-call"),
            urgent_always_notify: this.checked("decision-notify-urgent"),
            human_override_on_urgent: this.checked("decision-human-override"),
        };
        try {
            await this.fetchJson("/api/v1/decision-engine", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload),
            });
            this.setStatus("Decision engine saved.");
            await this.loadAll(false);
        } catch (error) {
            this.setStatus(`Save decision engine failed: ${error.message}`);
        }
    }

    async sendTypedCommand() {
        const message = this.value("command-input");
        if (!message) {
            return;
        }
        const channel = this.value("command-channel") || "command";
        try {
            let result;
            if (channel === "command" || channel === "chat") {
                const data = await this.fetchJson("/api/v1/command", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ command: message, participant: "owner" }),
                });
                result = data.result || {};
            } else {
                const data = await this.fetchJson("/api/v1/inbox", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        channel,
                        participant: "test-user",
                        content: message,
                        subject: "manual_test",
                    }),
                });
                result = data.result || {};
            }

            this.renderAssistantResult(result);
            this.setInput("command-input", "");
            if (this.checked("auto-speak-toggle")) {
                this.speak(result.reply || "");
            }
            await this.loadAll(false);
        } catch (error) {
            this.setStatus(`Command failed: ${error.message}`);
        }
    }

    async sendVoiceCommand() {
        const message = this.value("voice-input");
        if (!message) {
            this.setStatus("Voice/command text is empty.");
            return;
        }
        try {
            const data = await this.fetchJson("/api/v1/command", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ command: message, participant: "owner" }),
            });
            const result = data.result || {};
            this.renderAssistantResult(result);
            if (this.checked("auto-speak-toggle")) {
                this.speak(result.reply || "");
            }
            await this.loadAll(false);
        } catch (error) {
            this.setStatus(`Voice command failed: ${error.message}`);
        }
    }

    async processInboxEvent() {
        const payload = {
            channel: this.value("ingest-channel") || "chat",
            participant: this.value("ingest-participant"),
            sender_name: this.value("ingest-sender-name"),
            subject: this.value("ingest-subject"),
            content: this.value("ingest-content"),
        };
        if (!payload.participant || !payload.content) {
            this.setStatus("Participant and content are required.");
            return;
        }
        try {
            const data = await this.fetchJson("/api/v1/inbox", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload),
            });
            this.renderAssistantResult(data.result || {});
            this.setStatus("Incoming event processed.");
            await this.loadAll(false);
        } catch (error) {
            this.setStatus(`Inbox processing failed: ${error.message}`);
        }
    }

    async addContact() {
        const payload = {
            name: this.value("contact-name"),
            phone: this.value("contact-phone"),
            category: this.value("contact-category") || "known",
        };
        if (!payload.name || !payload.phone) {
            this.setStatus("Contact name and phone are required.");
            return;
        }
        try {
            await this.fetchJson("/api/v1/contacts", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload),
            });
            this.setInput("contact-name", "");
            this.setInput("contact-phone", "");
            this.setStatus("Contact saved.");
            await this.loadAll(false);
        } catch (error) {
            this.setStatus(`Add contact failed: ${error.message}`);
        }
    }

    async deleteContact(id) {
        try {
            await this.fetchJson(`/api/v1/contacts/${id}`, { method: "DELETE" });
            this.setStatus("Contact deleted.");
            await this.loadAll(false);
        } catch (error) {
            this.setStatus(`Delete contact failed: ${error.message}`);
        }
    }

    renderAssistantResult(result) {
        this.setText("assistant-reply", result.reply || "No reply.");
        this.setText("assistant-action", `action: ${result.action || "-"}`);
        this.setText("assistant-classification", `classification: ${result.classification || "-"}`);
    }

    setupSpeechRecognition() {
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SpeechRecognition) {
            this.setStatus("Speech recognition unavailable in this browser.");
            return;
        }
        this.recognition = new SpeechRecognition();
        this.recognition.continuous = true;
        this.recognition.interimResults = true;
        this.recognition.lang = "en-US";

        this.recognition.onstart = () => {
            this.isListening = true;
            this.setStatus("Listening...");
        };

        this.recognition.onend = () => {
            this.isListening = false;
            this.setStatus("Mic stopped.");
        };

        this.recognition.onerror = (event) => {
            this.isListening = false;
            this.setStatus(`Speech error: ${event.error}`);
        };

        this.recognition.onresult = (event) => {
            let interim = "";
            for (let i = event.resultIndex; i < event.results.length; i += 1) {
                const text = event.results[i][0].transcript;
                if (event.results[i].isFinal) {
                    this.currentTranscript += ` ${text}`;
                } else {
                    interim += ` ${text}`;
                }
            }
            this.setInput("voice-input", `${this.currentTranscript} ${interim}`.trim());
        };
    }

    startListening() {
        if (!this.recognition) {
            this.setStatus("Speech recognition not available.");
            return;
        }
        this.currentTranscript = "";
        if (!this.isListening) {
            this.recognition.start();
        }
    }

    stopListening() {
        if (this.recognition && this.isListening) {
            this.recognition.stop();
        }
    }

    setupVoices() {
        if (!this.synth) {
            return;
        }
        const select = document.getElementById("speech-voice");
        if (!select) {
            return;
        }
        const load = () => {
            const voices = this.synth.getVoices();
            select.innerHTML = "";
            const preferred = voices.filter((voice) => voice.lang.toLowerCase().startsWith("en"));
            const list = preferred.length ? preferred : voices;
            list.forEach((voice) => {
                const option = document.createElement("option");
                option.value = voice.name;
                option.textContent = `${voice.name} (${voice.lang})`;
                select.appendChild(option);
            });
        };
        load();
        this.synth.onvoiceschanged = load;
    }

    speak(text) {
        if (!this.synth || !text) {
            return;
        }
        const utterance = new SpeechSynthesisUtterance(text);
        const selectedVoice = this.value("speech-voice");
        const voices = this.synth.getVoices();
        const voice = voices.find((item) => item.name === selectedVoice);
        if (voice) {
            utterance.voice = voice;
        }
        utterance.rate = Number(this.value("speech-rate") || "1");
        this.synth.cancel();
        this.synth.speak(utterance);
    }

    updateAgentChip(enabled) {
        const chip = document.getElementById("agent-chip");
        if (!chip) {
            return;
        }
        chip.textContent = enabled ? "Agent ON" : "Agent OFF";
        chip.className = enabled ? "chip chip-on" : "chip chip-off";
    }

    setStatus(message) {
        this.setText("speech-status", message);
    }

    async fetchJson(url, options = {}) {
        const response = await fetch(url, options);
        const isJson = response.headers.get("content-type")?.includes("application/json");
        const body = isJson ? await response.json() : {};
        if (!response.ok) {
            throw new Error(body.error || `HTTP ${response.status}`);
        }
        return body;
    }

    value(id) {
        const element = document.getElementById(id);
        return element ? String(element.value || "").trim() : "";
    }

    checked(id) {
        const element = document.getElementById(id);
        return element ? Boolean(element.checked) : false;
    }

    setInput(id, value) {
        const element = document.getElementById(id);
        if (element) {
            element.value = value;
        }
    }

    setChecked(id, checked) {
        const element = document.getElementById(id);
        if (element) {
            element.checked = Boolean(checked);
        }
    }

    setText(id, value) {
        const element = document.getElementById(id);
        if (element) {
            element.textContent = value;
        }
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
    window.personalAssistantApp = new PersonalAssistantApp();
});
