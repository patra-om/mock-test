from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any
import logging

# Import your tools
from tools.syllabus_tool import get_syllabus
from tools.question_tool import generate_question
from tools.feedback_tool import get_student_weaknesses

logger = logging.getLogger(__name__)
app = FastAPI(title="Pymock MCP Server")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
)

# MCP Protocol: Tools Manifest
@app.get("/.well-known/mcp.json")
async def mcp_manifest():
    return {
        "name": "pymock-tools",
        "version": "1.0.0",
        "tools": [
            {
                "name": "get_syllabus",
                "description": "Fetch syllabus and topic weights for an exam type",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "exam_type": {"type": "string"}
                    },
                    "required": ["exam_type"]
                }
            },
            {
                "name": "generate_question",
                "description": "Generate a single exam question based on topic and difficulty",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "topic": {"type": "string"},
                        "difficulty": {"type": "string", "enum": ["easy", "medium", "hard"]}
                    },
                    "required": ["topic", "difficulty"]
                }
            },
            {
                "name": "get_student_weaknesses",
                "description": "Get topic-wise performance heatmap for a student",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "student_id": {"type": "string"}
                    },
                    "required": ["student_id"]
                }
            }
        ]
    }

# MCP Protocol: Tool Execution Endpoint
class ToolCall(BaseModel):
    name: str
    arguments: Dict[str, Any]

class ToolRequest(BaseModel):
    tools: List[ToolCall]

@app.post("/tools")
async def execute_tools(request: ToolRequest):
    results = []
    for call in request.tools:
        try:
            if call.name == "get_syllabus":
                result = get_syllabus(call.arguments["exam_type"])
            elif call.name == "generate_question":
                result = generate_question(call.arguments["topic"], call.arguments["difficulty"])
            elif call.name == "get_student_weaknesses":
                result = get_student_weaknesses(call.arguments["student_id"])
            else:
                result = {"error": f"Tool {call.name} not found"}

            results.append({
                "role": "tool",
                "name": call.name,
                "content": json.dumps(result)
            })
        except Exception as e:
            logger.error(f"Tool {call.name} failed: {e}")
            results.append({
                "role": "tool",
                "name": call.name,
                "content": json.dumps({"error": str(e)})
            })

    return {"tool_results": results}

@app.get("/health")
def health():
    return {"status": "ok"}