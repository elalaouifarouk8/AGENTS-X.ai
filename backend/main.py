import os
import shutil
from typing import Optional, Dict, Any, List
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

from agent import UnifiedAgent
from tools import WORKSPACE, list_files
from memory import (
    get_all_memories,
    delete_memory,
    save_chat_message,
    get_chat_history,
    get_sessions
)

load_dotenv()

app = FastAPI(title="NEXUS Unified AI Agent API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    session_id: str = "default"
    message: str
    api_key: Optional[str] = None
    model: str = "gemini-2.5-flash"
    attached_files: Optional[List[str]] = None
    approved_action: Optional[Dict[str, Any]] = None

@app.post("/api/chat")
async def chat_endpoint(req: ChatRequest):
    try:
        history = get_chat_history(req.session_id)
        if not req.approved_action:
            save_chat_message(req.session_id, "user", req.message)

        agent = UnifiedAgent(api_key=req.api_key, model_name=req.model)
        result = agent.run(
            user_message=req.message,
            history=history,
            attached_files=req.attached_files,
            approved_action=req.approved_action
        )

        if result["status"] == "completed":
            save_chat_message(
                req.session_id,
                "assistant",
                result["reply"],
                result["activity_log"]
            )

        return result
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent Error: {str(e)}")

@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...)):
    safe_name = os.path.basename(file.filename)
    dest = os.path.join(WORKSPACE, safe_name)
    with open(dest, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    return {"filename": safe_name, "message": "File uploaded to agent workspace."}

@app.get("/api/workspace")
async def workspace_files():
    return {"files": list_files()}

@app.get("/api/memories")
async def list_memories():
    return {"memories": get_all_memories()}

@app.delete("/api/memories/{memory_id}")
async def remove_memory(memory_id: int):
    success = delete_memory(memory_id)
    if not success:
        raise HTTPException(status_code=404, detail="Memory not found")
    return {"deleted": True}

@app.get("/api/history/{session_id}")
async def session_history(session_id: str):
    return {"messages": get_chat_history(session_id)}

@app.get("/api/sessions")
async def all_sessions():
    return {"sessions": get_sessions()}
