"""ARIA Client - Python API Wrapper for ARIA Phone Agent"""

import requests
from typing import Optional, List, Dict, Any
from dataclasses import dataclass
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("aria_client")


@dataclass
class Contact:
    id: int
    name: str
    phone: str
    category: str
    notes: str
    created_at: str


@dataclass
class Call:
    id: int
    call_sid: str
    caller_number: str
    caller_name: str
    known_contact: bool
    blocked: bool
    emergency: bool
    spam: bool
    status: str
    started_at: str
    ended_at: Optional[str]
    transcript: str
    ai_summary: str
    ai_last_reply: str
    recording_url: str


@dataclass
class Message:
    id: int
    message_sid: str
    sender_number: str
    sender_name: str
    direction: str
    body: str
    ai_reply: str
    classification: str
    blocked: bool
    emergency: bool
    created_at: str


@dataclass
class Settings:
    agent_enabled: bool
    agent_name: str
    user_name: str
    owner_phone: str
    mode: str
    language: str
    block_unknown_callers: bool
    block_unknown_sms: bool
    auto_reply_sms: bool
    save_recordings: bool
    screen_calls: bool


class AriaClient:
    """Python client for ARIA Phone Agent API"""

    def __init__(
        self,
        base_url: str = "http://localhost:5000",
        timeout: int = 30,
        verify_ssl: bool = True,
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.verify = verify_ssl

    def _request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict] = None,
        params: Optional[Dict] = None,
    ) -> Dict[str, Any]:
        url = f"{self.base_url}{endpoint}"
        try:
            response = self.session.request(
                method=method, url=url, json=data, params=params, timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.ConnectionError:
            raise AriaConnectionError(f"Cannot connect to ARIA at {self.base_url}")
        except requests.exceptions.HTTPError as e:
            raise AriaAPIError(f"API error: {e}")
        except requests.exceptions.RequestException as e:
            raise AriaError(f"Request failed: {e}")

    def health_check(self) -> bool:
        """Check if ARIA server is running"""
        try:
            return self._request("GET", "/health")["status"] == "ok"
        except AriaConnectionError:
            return False

    def get_status(self) -> Dict[str, Any]:
        """Get agent status and stats"""
        return self._request("GET", "/api/status")

    def get_dashboard(self) -> Dict[str, Any]:
        """Get full dashboard data"""
        return self._request("GET", "/api/dashboard")

    def toggle_agent(self, enabled: bool) -> Dict[str, Any]:
        """Enable or disable the agent"""
        return self._request("POST", "/api/toggle-agent", {"enabled": enabled})

    def get_settings(self) -> Settings:
        """Get current settings"""
        data = self._request("GET", "/api/settings")
        return Settings(
            agent_enabled=data.get("agent_enabled", False),
            agent_name=data.get("agent_name", "ARIA"),
            user_name=data.get("user_name", "User"),
            owner_phone=data.get("owner_phone", ""),
            mode=data.get("mode", "OFFLINE"),
            language=data.get("language", "en-US"),
            block_unknown_callers=data.get("block_unknown_callers", True),
            block_unknown_sms=data.get("block_unknown_sms", True),
            auto_reply_sms=data.get("auto_reply_sms", True),
            save_recordings=data.get("save_recordings", True),
            screen_calls=data.get("screen_calls", True),
        )

    def update_settings(self, **kwargs) -> Settings:
        """Update settings"""
        return self._request("POST", "/api/settings", kwargs)

    def get_contacts(self) -> List[Contact]:
        """Get all contacts"""
        data = self._request("GET", "/api/contacts")
        return [
            Contact(
                id=c["id"],
                name=c["name"],
                phone=c["phone"],
                category=c.get("category", "known"),
                notes=c.get("notes", ""),
                created_at=c["created_at"],
            )
            for c in data
        ]

    def add_contact(
        self, name: str, phone: str, category: str = "known", notes: str = ""
    ) -> Dict[str, Any]:
        """Add a new contact"""
        return self._request(
            "POST",
            "/api/contacts",
            {"name": name, "phone": phone, "category": category, "notes": notes},
        )

    def delete_contact(self, contact_id: int) -> Dict[str, Any]:
        """Delete a contact"""
        return self._request("DELETE", f"/api/contacts/{contact_id}")

    def get_calls(self, limit: int = 50) -> List[Call]:
        """Get recent calls"""
        data = self._request("GET", "/api/calls")
        return [
            Call(
                id=call["id"],
                call_sid=call.get("call_sid", ""),
                caller_number=call["caller_number"],
                caller_name=call.get("caller_name", ""),
                known_contact=bool(call.get("known_contact")),
                blocked=bool(call.get("blocked")),
                emergency=bool(call.get("emergency")),
                spam=bool(call.get("spam")),
                status=call.get("status", "received"),
                started_at=call["started_at"],
                ended_at=call.get("ended_at"),
                transcript=call.get("transcript", ""),
                ai_summary=call.get("ai_summary", ""),
                ai_last_reply=call.get("ai_last_reply", ""),
                recording_url=call.get("recording_url", ""),
            )
            for call in data
        ]

    def get_messages(self, limit: int = 50) -> List[Message]:
        """Get recent messages"""
        data = self._request("GET", "/api/messages")
        return [
            Message(
                id=msg["id"],
                message_sid=msg.get("message_sid", ""),
                sender_number=msg["sender_number"],
                sender_name=msg.get("sender_name", ""),
                direction=msg.get("direction", "incoming"),
                body=msg["body"],
                ai_reply=msg.get("ai_reply", ""),
                classification=msg.get("classification", "unknown"),
                blocked=bool(msg.get("blocked")),
                emergency=bool(msg.get("emergency")),
                created_at=msg["created_at"],
            )
            for msg in data
        ]

    def get_events(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get recent events"""
        return self._request("GET", "/api/events")

    def test_ai(
        self, message: str, interaction_type: str = "command"
    ) -> Dict[str, Any]:
        """Test the AI with a message"""
        return self._request(
            "POST", "/api/test-ai", {"message": message, "type": interaction_type}
        )

    def send_command(self, command: str) -> Dict[str, Any]:
        """Send a command to the agent"""
        return self._request("POST", "/api/chat", {"message": command})

    def shortcut_toggle(self, enabled: Optional[bool] = None) -> Dict[str, Any]:
        """Toggle agent via shortcut endpoint"""
        data = {"enabled": enabled} if enabled is not None else {}
        return self._request("POST", "/api/shortcut/toggle", data)

    def shortcut_command(self, command: str) -> Dict[str, Any]:
        """Send command via shortcut endpoint"""
        return self._request("POST", "/api/shortcut/command", {"command": command})

    def get_shortcut_status(self) -> Dict[str, Any]:
        """Get status via shortcut endpoint"""
        return self._request("GET", "/api/shortcut/status")

    def get_webhook_urls(self) -> Dict[str, str]:
        """Get webhook URLs for phone integration"""
        return self._request("GET", "/api/status")["webhooks"]

    def export_calls_csv(self, filepath: str) -> None:
        """Export calls to CSV file"""
        import csv

        calls = self.get_calls(limit=1000)
        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(
                [
                    "ID",
                    "Caller Number",
                    "Caller Name",
                    "Status",
                    "Started At",
                    "Ended At",
                    "AI Summary",
                    "Blocked",
                    "Emergency",
                ]
            )
            for call in calls:
                writer.writerow(
                    [
                        call.id,
                        call.caller_number,
                        call.caller_name,
                        call.status,
                        call.started_at,
                        call.ended_at or "",
                        call.ai_summary,
                        call.blocked,
                        call.emergency,
                    ]
                )
        logger.info(f"Exported {len(calls)} calls to {filepath}")

    def export_messages_csv(self, filepath: str) -> None:
        """Export messages to CSV file"""
        import csv

        messages = self.get_messages(limit=1000)
        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(
                [
                    "ID",
                    "Sender Number",
                    "Sender Name",
                    "Direction",
                    "Body",
                    "AI Reply",
                    "Classification",
                    "Blocked",
                    "Emergency",
                    "Created At",
                ]
            )
            for msg in messages:
                writer.writerow(
                    [
                        msg.id,
                        msg.sender_number,
                        msg.sender_name,
                        msg.direction,
                        msg.body,
                        msg.ai_reply,
                        msg.classification,
                        msg.blocked,
                        msg.emergency,
                        msg.created_at,
                    ]
                )
        logger.info(f"Exported {len(messages)} messages to {filepath}")

    def __repr__(self):
        return f"AriaClient(base_url='{self.base_url}')"


class AriaError(Exception):
    """Base exception for ARIA client"""

    pass


class AriaConnectionError(AriaError):
    """Cannot connect to ARIA server"""

    pass


class AriaAPIError(AriaError):
    """API error occurred"""

    pass
