# app/routes/uploads.py
from traceback import print_exception
import uuid
from pathlib import Path
from flask import (
    Blueprint,
    current_app,
    request,
    jsonify,
    url_for,
    send_from_directory,
    abort,
)
from werkzeug.utils import secure_filename
from PIL import Image
import torch
from torchvision import transforms
import torch.nn as nn
import google.generativeai as genai
import os
from dotenv import load_dotenv
from app.services.memory_service import MemoryService

# Load environment variables
load_dotenv()

# Initialize Gemini API
api_key = os.getenv("GOOGLE_API_KEY")
if api_key:
    genai.configure(api_key=api_key)
else:
    print("Warning: GOOGLE_API_KEY not found in environment variables")

bp = Blueprint("uploads", __name__)

# Initialize memory service
_memory_service = None


def _get_memory_service() -> MemoryService:
    """Get or create the memory service instance."""
    global _memory_service
    if _memory_service is None:
        # Store memory in a 'memory' directory in the project root
        memory_path = Path(__file__).parent.parent.parent / "memory" / "conversations.json"
        _memory_service = MemoryService(memory_path)
    return _memory_service

ALLOWED_EXT = {"png", "jpg", "jpeg", "webp", "gif"}

# Global model cache - loaded once and reused
_model_cache = None
_transform_cache = None


def _get_model():
    """Load and cache the model - only loads once."""
    global _model_cache, _transform_cache
    
    if _model_cache is None:
        weights_path = Path(__file__).parent.parent.parent / "tool_cnn_weights.pth"
        if not weights_path.exists():
            raise FileNotFoundError("Model weights file not found")
        
        _model_cache = SimpleCNN()
        _model_cache.load_state_dict(torch.load(str(weights_path), map_location='cpu'))
        _model_cache.eval()
        
        # Cache the transform too
        _transform_cache = transforms.Compose([
            transforms.Resize((48, 48)),
            transforms.ToTensor(),
        ])
    
    return _model_cache, _transform_cache


def _allowed_file(fname: str) -> bool:
    return "." in fname and fname.rsplit(".", 1)[1].lower() in ALLOWED_EXT


class SimpleCNN(nn.Module):
    def __init__(self):
        super(SimpleCNN, self).__init__()
        # Convolutional layers
        self.conv1 = nn.Conv2d(3, 16, 3, padding=1)
        self.conv2 = nn.Conv2d(16, 32, 3, padding=1)
        self.pool = nn.MaxPool2d(2, 2)
        # Fully connected layers
        self.fc1 = nn.Linear(32 * 12 * 12, 128)  # 48x48 input -> two 2x2 poolings
        self.fc2 = nn.Linear(128, 26)  # 26 tool classes

    def forward(self, x):
        x = self.pool(torch.relu(self.conv1(x)))
        x = self.pool(torch.relu(self.conv2(x)))
        x = x.view(-1, 32 * 12 * 12)
        x = torch.relu(self.fc1(x))
        x = self.fc2(x)
        return x

@bp.post("/api/conversation")
def send_conversation():
    """
    Send a conversation to the AI.
    """
    data = request.json or {}
    message = (data.get("message") or "").strip()
    if not message:
        return jsonify({"ok": False, "message": "No message provided"}), 400

    gemini_response = None

    try:
        # Get conversation history for context
        memory_service = _get_memory_service()
        history = memory_service.get_conversation_history(limit=5)
        
        # Build context from history
        context_parts = []
        if history:
            context_parts.append("Previous conversations:")
            for conv in history[-3:]:  # Last 3 conversations
                if conv.get("prompt") and conv.get("gemini_response"):
                    context_parts.append(f"Q: {conv['prompt']}")
                    context_parts.append(f"A: {conv['gemini_response']}")
        
        gemini_model = None
        model_names = ['gemini-2.5-pro', 'gemini-pro-vision', 'gemini-pro']
        
        for model_name in model_names:
            try:
                gemini_model = genai.GenerativeModel(model_name)
                # Test if model works by checking if it can be instantiated
                break
            except Exception:
                continue
        
        if gemini_model is None:
            raise Exception("No working Gemini model found. Please check your API key and available models.")
        
        seperator = ","
        allContext = seperator.join([str(item) for item in context_parts])
        response = gemini_model.generate_content(
            [
                "Previous context: " + allContext
                + " Latest Message: " + message
            ]
        )

        gemini_response = response.text

        # Store this text-only conversation in memory (conversations.json)
        file_id = uuid.uuid4().hex
        memory_service.add_conversation(
            file_id=file_id,
            prompt=message,
            image_path="",
            gemini_response=gemini_response or "",
            cnn_prediction=None,
            metadata={
                "source": "text_conversation",
            },
        )

        return jsonify({"ok": True, "message": gemini_response, "id": file_id}), 200
    
    except Exception as e:
        print(f"Error sending conversation: {str(e)}")
        return jsonify({"ok": False, "message": str(e)}), 500

@bp.post("/api/upload")
def upload_image():
    """
    Upload an image file.
    ---
    tags:
      - Uploads
    consumes:
      - multipart/form-data
    parameters:
      - in: formData
        name: file
        type: file
        required: true
        description: Image file (png, jpg, jpeg, webp, gif). Max 10 MB.
      - in: formData
        name: material_name
        type: string
        required: false
        description: Optional label/description for the upload.
    responses:
      201:
        description: File uploaded successfully
        schema:
          type: object
          properties:
            ok: { type: boolean, example: true }
            file_id: { type: string, example: "a1b2c3..." }
            original_filename: { type: string, example: "photo.jpg" }
            stored_filename: { type: string, example: "a1b2c3.jpg" }
            url: { type: string, example:
            "http://localhost:5000/uploads/demo.jpg" }
            material_name: { type: string, example: "sample" }
      400:
        description: Bad request (missing file / invalid image)
      415:
        description: Unsupported media type
    """
    if "file" not in request.files:
        return jsonify({"ok": False, "error": "Missing file field"}), 400

    f = request.files["file"]
    if not f or f.filename == "":
        return jsonify({"ok": False, "error": "Empty filename"}), 400

    if not _allowed_file(f.filename):
        return jsonify({"ok": False, "error": "Unsupported file type"}), 415

    original = secure_filename(f.filename)
    ext = original.rsplit(".", 1)[1].lower()
    file_id = uuid.uuid4().hex
    stored_name = f"{file_id}.{ext}"

    upload_dir: Path = current_app.config["UPLOAD_DIR"]
    stored_path = upload_dir / stored_name
    
    # Ensure upload directory exists
    upload_dir.mkdir(parents=True, exist_ok=True)
    
    f.save(str(stored_path))

    # Verify the image is valid
    try:
        with Image.open(stored_path) as im:
            im.verify()
    except Exception:
        stored_path.unlink(missing_ok=True)
        return jsonify({"ok": False, "error": "Invalid image file"}), 400

    material_name = (request.form.get("material_name") or "").strip()
    file_url = url_for("uploads.uploaded_file", filename=stored_name, _external=True)

    # print("===================")

    # print(file_id + " \n" + original + " \n" + stored_name + " \n" + file_url + " \n" + material_name)

    # print("===================")

    # Load and run the CNN model for tool detection (uses cached model)
    try:
        cnn_model, transform = _get_model()
    except FileNotFoundError:
        return jsonify({"ok": False, "error": "Model weights file not found"}), 500
    except Exception as e:
        return jsonify({"ok": False, "error": f"Model loading error: {str(e)}"}), 500

    # --- Load and preprocess image for CNN ---
    try:
        pil_image = Image.open(stored_path)
        # Convert to RGB if needed (handles RGBA, P, etc.)
        if pil_image.mode != 'RGB':
            pil_image = pil_image.convert('RGB')
        # Create tensor for CNN
        cnn_image_tensor = transform(pil_image).unsqueeze(0)  # Add batch dimension
    except Exception as e:
        return jsonify({"ok": False, "error": f"Image processing error: {str(e)}"}), 400

    # --- Run CNN inference ---
    try:
        with torch.no_grad():
            output = cnn_model(cnn_image_tensor)
            predicted_class = torch.argmax(output, dim=1).item()
    except Exception as e:
        return jsonify({"ok": False, "error": f"Inference error: {str(e)}"}), 500

    # Get CNN prediction text
    cnn_prediction_map = {
        0: "paint roller", #Donem
        1: "hammer", #Done
        2: "screwdriver",
        3: "pliers",
        4: "rope",
        5: "screw driver",
        6: "tool box",
        7: "wrench"
    }
    cnn_prediction = cnn_prediction_map.get(predicted_class, "unknown tool")
    cnn_response = f"I think this is a {cnn_prediction}."

    # Process with Gemini API if prompt is provided and API key is available
    gemini_response = None
    if material_name and api_key:
        try:
            # Get conversation history for context
            memory_service = _get_memory_service()
            history = memory_service.get_conversation_history(limit=5)
            
            # Build context from history
            context_parts = []
            if history:
                context_parts.append("Previous conversations:")
                for conv in history[-3:]:  # Last 3 conversations
                    if conv.get("prompt") and conv.get("gemini_response"):
                        context_parts.append(f"Q: {conv['prompt']}")
                        context_parts.append(f"A: {conv['gemini_response']}")
            
            # Add current CNN prediction to context
            context_parts.append(f"\nCurrent image analysis: {cnn_response}")
            
            # Create the prompt with context
            full_prompt = "\n".join(context_parts) + f"\n\nUser question: {material_name}"
            
            # Initialize Gemini model - try different model names
            gemini_model = None
            model_names = ['gemini-2.5-pro', 'gemini-pro-vision', 'gemini-pro']
            
            for model_name in model_names:
                try:
                    gemini_model = genai.GenerativeModel(model_name)
                    # Test if model works by checking if it can be instantiated
                    break
                except Exception:
                    continue
            
            if gemini_model is None:
                raise Exception("No working Gemini model found. Please check your API key and available models.")
            
            # IMPORTANT: We intentionally do NOT send the image to the AI for privacy/security reasons.
            # Only the CNN prediction (text description) and user prompt are sent.
            response = gemini_model.generate_content(
                [
                    full_prompt,
                    cnn_prediction + " is what the image is."
                ]
            )
            gemini_response = response.text
        except Exception as e:
            # Fall back to CNN response if Gemini fails
            gemini_response = None
    
    # Use Gemini response if available, otherwise use CNN response
    final_response = gemini_response if gemini_response else cnn_response
    
    # Store in memory
    try:
        memory_service = _get_memory_service()
        memory_service.add_conversation(
            file_id=file_id,
            prompt=material_name or "Image uploaded without prompt",
            image_path=stored_path,
            gemini_response=gemini_response or "",
            cnn_prediction=cnn_prediction,
            metadata={
                "original_filename": original,
                "stored_filename": stored_name,
                "url": file_url,
                "predicted_class": predicted_class
            }
        )
    except Exception as e:
        # Continue even if memory storage fails
        pass

    return (
        jsonify(
            {
                "ok": True,
                "file_id": file_id,
                "original_filename": original,
                "stored_filename": stored_name,
                "url": file_url,
                "material_name": material_name,
                "chat_response": final_response,
                "cnn_prediction": cnn_prediction,
                "gemini_response": gemini_response,
                "predicted_tool_class": predicted_class,
            }
        ),
        201,
    )


@bp.get("/api/files/<string:file_id>")
def get_file_by_id(file_id: str):
    """
    Simple dev-time lookup by ID (no DB).
    Scans UPLOAD_DIR for a file matching file_id.* and serves it.
    will be replaced with DB lookup in prod.
    """
    upload_dir: Path = current_app.config["UPLOAD_DIR"]
    for p in upload_dir.glob(f"{file_id}.*"):
        return send_from_directory(upload_dir, p.name)
    abort(404)


@bp.get("/uploads/<path:filename>")
def uploaded_file(filename: str):
    """Serve stored file by filename (used by the /api/upload response URL)."""
    upload_dir: Path = current_app.config["UPLOAD_DIR"]
    return send_from_directory(upload_dir, filename)


@bp.get("/api/memory")
def get_memory():
    """
    Get conversation history from memory.
    ---
    tags:
      - Memory
    parameters:
      - in: query
        name: limit
        type: integer
        required: false
        description: Number of recent conversations to return (default: 50)
    responses:
      200:
        description: Conversation history
    """
    limit = request.args.get('limit', 50, type=int)
    try:
        memory_service = _get_memory_service()
        history = memory_service.get_conversation_history(limit=limit)
        return jsonify({
            "ok": True,
            "count": len(history),
            "conversations": history
        })
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@bp.get("/api/memory/<string:file_id>")
def get_conversation(file_id: str):
    """
    Get a specific conversation by file ID.
    ---
    tags:
      - Memory
    parameters:
      - in: path
        name: file_id
        type: string
        required: true
        description: File ID of the conversation
    responses:
      200:
        description: Conversation found
      404:
        description: Conversation not found
    """
    try:
        memory_service = _get_memory_service()
        conversation = memory_service.get_conversation_by_id(file_id)
        if conversation:
            return jsonify({"ok": True, "conversation": conversation})
        else:
            return jsonify({"ok": False, "error": "Conversation not found"}), 404
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@bp.delete("/api/memory")
def clear_memory():
    """
    Clear all conversation history.
    ---
    tags:
      - Memory
    responses:
      200:
        description: All conversations cleared successfully
      500:
        description: Error clearing conversations
    """
    try:
        memory_service = _get_memory_service()
        success = memory_service.clear_all_conversations()
        if success:
            return jsonify({"ok": True, "message": "All conversations cleared"})
        else:
            return jsonify({"ok": False, "error": "Failed to clear conversations"}), 500
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500
