from uuid import uuid4

class ConversationMemory:
    def __init__(self, max_turns: int=6):
        self.conversations = {}
        self.max_turns = max_turns

    def create_conversation(self) -> str:
        conversation_id = str(uuid4())
        self.conversations[conversation_id] = []
        return conversation_id

    def get_history(self, conversation_id: str) -> list[dict]:
        return self.conversations.get(conversation_id, [])

    def add_turn(self, conversation_id: str, question: str, answer: str):
        if conversation_id not in self.conversations:
            self.conversations[conversation_id] = []

        history = self.conversations[conversation_id]

        history.append({
            "role": "user",
            "content": question
        })

        history.append({
            "role": "assistant",
            "content": answer
        })

        # Retain only the most recent conversation turns.
        self.conversations[conversation_id] = (history[-self.max_turns*2:])


memory = ConversationMemory(max_turns=6)