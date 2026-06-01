from __future__ import annotations

import requests


class RetailAssistantClient:
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")

    def list_conversations(self) -> list[dict]:
        response = requests.get(f"{self.base_url}/conversations", timeout=10)
        response.raise_for_status()
        return response.json()["conversations"]

    def create_conversation(self, title: str | None = None) -> dict:
        response = requests.post(f"{self.base_url}/conversations", json={"title": title}, timeout=10)
        response.raise_for_status()
        return response.json()

    def get_conversation(self, conversation_id: str) -> dict:
        response = requests.get(f"{self.base_url}/conversations/{conversation_id}", timeout=10)
        response.raise_for_status()
        return response.json()

    def send_message(self, conversation_id: str, message: str) -> dict:
        response = requests.post(
            f"{self.base_url}/conversations/{conversation_id}/messages",
            json={"message": message},
            timeout=120,
        )
        response.raise_for_status()
        return response.json()
