import json
import asyncio
import random
import logging

class UserMessage:
    def __init__(self, text: str):
        self.text = text


class LlmChat:
    """
    Lightweight local emulator for Emergent LLM client.
    Mimics `.with_model()` and `.send_message()` so backend runs without real package.
    """

    def __init__(self, api_key: str, session_id: str = None, system_message: str = None):
        self.api_key = api_key
        self.session_id = session_id
        self.system_message = system_message
        self.provider = "emergent"
        self.model = "gpt-4o-mini"

    def with_model(self, provider: str, model: str):
        self.provider = provider
        self.model = model
        return self

    async def send_message(self, user_message: UserMessage):
        """
        Simulates an async LLM call — returns realistic JSON so your backend runs end-to-end.
        """
        # simulate latency
        await asyncio.sleep(random.uniform(0.5, 1.5))

        fake_response = {
            "overall_severity": random.randint(10, 90),
            "psychological_risk": random.randint(5, 80),
            "risk_level": random.choice(["Low", "Moderate", "High", "Critical"]),
            "detected_patterns": random.sample(
                ["Cyberbullying", "Gaslighting", "Insults", "Manipulation", "Slang Usage"], k=random.randint(1, 3)
            ),
            "critical_phrases": ["sample phrase 1", "sample phrase 2"],
            "manipulation_tactics": random.sample(["Control", "Isolation", "Deception"], k=random.randint(0, 2)),
            "summary": "Simulated Emergent LLM analysis for testing purposes.",
            "recommendations": [
                "Monitor conversation behavior regularly.",
                "Encourage positive engagement.",
            ],
        }

        return json.dumps(fake_response)
