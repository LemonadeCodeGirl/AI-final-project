"""Service for storing conversation memory locally."""
import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional


class MemoryService:
    """Manages local storage of conversation history."""
    
    def __init__(self, storage_path: Path):
        self.storage_path = storage_path
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_file_exists()
    
    def _ensure_file_exists(self):
        """Create the storage file if it doesn't exist."""
        if not self.storage_path.exists():
            with open(self.storage_path, 'w') as f:
                json.dump({"conversations": []}, f, indent=2)
    
    def add_conversation(
        self,
        file_id: str,
        prompt: str,
        image_path: str,
        gemini_response: str,
        cnn_prediction: Optional[str] = None,
        metadata: Optional[Dict] = None
    ) -> Dict:
        """Add a new conversation entry to memory."""
        conversation = {
            "id": file_id,
            "timestamp": datetime.now().isoformat(),
            "prompt": prompt,
            "image_path": str(image_path),
            "gemini_response": gemini_response,
            "cnn_prediction": cnn_prediction,
            "metadata": metadata or {}
        }
        
        # Load existing conversations
        try:
            with open(self.storage_path, 'r') as f:
                data = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            data = {"conversations": []}
        
        # Add new conversation
        data["conversations"].append(conversation)
        
        # Keep only last 1000 conversations to prevent file from growing too large
        if len(data["conversations"]) > 1000:
            data["conversations"] = data["conversations"][-1000:]
        
        # Save back to file
        with open(self.storage_path, 'w') as f:
            json.dump(data, f, indent=2)
        
        return conversation
    
    def get_conversation_history(self, limit: int = 50) -> List[Dict]:
        """Get recent conversation history."""
        try:
            with open(self.storage_path, 'r') as f:
                data = json.load(f)
            conversations = data.get("conversations", [])
            return conversations[-limit:] if limit else conversations
        except (FileNotFoundError, json.JSONDecodeError):
            return []
    
    def get_conversation_by_id(self, file_id: str) -> Optional[Dict]:
        """Get a specific conversation by file ID."""
        try:
            with open(self.storage_path, 'r') as f:
                data = json.load(f)
            conversations = data.get("conversations", [])
            for conv in conversations:
                if conv.get("id") == file_id:
                    return conv
            return None
        except (FileNotFoundError, json.JSONDecodeError):
            return None
    
    def clear_all_conversations(self) -> bool:
        """Clear all conversation history."""
        try:
            with open(self.storage_path, 'w') as f:
                json.dump({"conversations": []}, f, indent=2)
            return True
        except Exception:
            return False

