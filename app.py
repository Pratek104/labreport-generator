"""
Lab Report Generator - FastAPI Backend
Provides API endpoints for document generation and management.
"""

import os
import json
import re
import uuid
from io import BytesIO
from pathlib import Path
from typing import Optional, List, Union
from dotenv import load_dotenv

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from groq import Groq
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI(
    title="Lab Report Generator",
    description="AI-powered lab report generation with live preview",
    version="2.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create necessary directories
STATIC_DIR = Path("static")
OUTPUT_DIR = Path("output")
STATIC_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

# In-memory document storage (session-based)
documents = {}


# --- Pydantic Models ---
class TopicRequest(BaseModel):
    topic: str
    session_id: Optional[str] = None


class EditContentRequest(BaseModel):
    session_id: str
    topic_index: int
    field: str  # 'topic', 'objective', 'theory', 'implementation', 'conclusion', 'output_image'
    value: Union[str, list]


class TopicData(BaseModel):
    topic: str
    objective: List[str]
    theory: str
    implementation: str
    conclusion: str
    output_image: Optional[str] = None


class SessionData:
    def __init__(self):
        self.topics: List[dict] = []
        self.document: Optional[Document] = None


# --- Groq AI Integration ---
def get_groq_client():
    """Get Groq client with API key from environment."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="GROQ_API_KEY not configured in .env")
    return Groq(api_key=api_key)


def generate_content(prompt: str) -> dict:
    """Generate lab report content using Groq AI."""
    client = get_groq_client()
    
    system_prompt = """You are a professional lab report generator. Generate a comprehensive lab report in JSON format.

Your response MUST be a valid JSON object with the following structure:
{
    "topic": "The main topic/title of the lab report",
    "objective": ["List of objectives as an array of strings"],
    "theory": "Detailed theoretical background with proper explanations",
    "implementation": "Well-formatted, multi-line code with proper indentation",
    "conclusion": "A comprehensive conclusion summarizing the lab work"
}

IMPORTANT:
- The 'implementation' field should contain properly formatted code with clear comments
- Use proper indentation and line breaks in the code
- Make the theory section educational and detailed
- Provide multiple clear objectives as an array
- Keep the response as valid JSON only, no additional text"""

    full_response = ""
    
    completion = client.chat.completions.create(
        model="moonshotai/kimi-k2-instruct-0905",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
        temperature=0.6,
        max_completion_tokens=4096,
        top_p=1,
        stream=True,
        stop=None,
    )

    for chunk in completion:
        content = chunk.choices[0].delta.content or ""
        full_response += content

    # Parse JSON response
    try:
        json_match = re.search(r'\{[\s\S]*\}', full_response)
        if json_match:
            data = json.loads(json_match.group())
        else:
            data = json.loads(full_response)
        return data
    except json.JSONDecodeError:
        return {
            "topic": prompt,
            "objective": ["Unable to parse AI response"],
            "theory": full_response,
            "implementation": "",
            "conclusion": "Please try again.",
        }


def create_document(topics: List[dict]) -> Document:
    """Create a Word document from topics data."""
    doc = Document()

    # Set margins (Top=0.75, Bottom=1, Left/Right=0.625)
    for section in doc.sections:
        section.top_margin = Inches(0.75)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(0.625)
        section.right_margin = Inches(0.625)

    def add_header(text: str):
        p = doc.add_paragraph(text.upper())
        run = p.runs[0]
        run.font.size = Pt(16)
        run.bold = True
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT

    def add_subheader(text: str):
        p = doc.add_paragraph(text)
        run = p.runs[0]
        run.font.size = Pt(14)
        run.bold = True
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT

    def add_paragraph(text: str):
        p = doc.add_paragraph(text)
        run = p.runs[0]
        run.font.size = Pt(12)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT

    def add_code(text: str):
        p = doc.add_paragraph(text)
        run = p.runs[0]
        run.font.size = Pt(11)
        run.font.name = "Consolas"
        run.italic = True
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT

    for i, topic_data in enumerate(topics):
        # Add page break for subsequent topics
        if i > 0:
            doc.add_page_break()

        add_header(f"TOPIC: {topic_data.get('topic', 'Lab Report')}")

        add_subheader("1. OBJECTIVE")
        objectives = topic_data.get("objective", [])
        if isinstance(objectives, list):
            for obj in objectives:
                obj_para = doc.add_paragraph(style="List Bullet")
                run = obj_para.add_run(obj)
                run.font.size = Pt(12)
        else:
            add_paragraph(str(objectives))

        add_subheader("2. THEORY")
        add_paragraph(topic_data.get("theory", ""))

        add_subheader("3. IMPLEMENTATION")
        implementation = topic_data.get("implementation", "")
        if isinstance(implementation, str):
            implementation = implementation.replace("\\n", "\n")
        add_code(implementation)

        add_subheader("4. OUTPUT")
        output_image = topic_data.get("output_image")
        if output_image and os.path.exists(output_image):
            doc.add_picture(output_image, width=Inches(5))
        else:
            add_paragraph("[Screenshot will be added here]")

        add_subheader("5. CONCLUSION")
        add_paragraph(topic_data.get("conclusion", ""))

    return doc


# --- API Endpoints ---
@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the main HTML page."""
    index_path = STATIC_DIR / "index.html"
    if index_path.exists():
        with open(index_path, "r", encoding="utf-8") as f:
            return f.read()
    return HTMLResponse("<h1>Lab Report Generator</h1><p>Static files not found.</p>")


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "message": "API is running"}


@app.post("/api/generate")
async def generate_topic(request: TopicRequest):
    """Generate content for a single topic."""
    try:
        # Generate or use existing session
        session_id = request.session_id or str(uuid.uuid4())
        
        if session_id not in documents:
            documents[session_id] = SessionData()
        
        # Generate content using AI
        content = generate_content(request.topic)
        content["output_image"] = None
        
        # Add to session
        documents[session_id].topics.append(content)
        
        return {
            "success": True,
            "session_id": session_id,
            "topic_index": len(documents[session_id].topics) - 1,
            "content": content,
            "total_topics": len(documents[session_id].topics)
        }
    except Exception as e:
        print(f"Error in generate_topic: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/session/{session_id}")
async def get_session(session_id: str):
    """Get all topics in a session."""
    if session_id not in documents:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = documents[session_id]
    return {
        "session_id": session_id,
        "topics": session.topics,
        "total_topics": len(session.topics)
    }


@app.put("/api/edit")
async def edit_content(request: EditContentRequest):
    """Edit content of a specific topic."""
    if request.session_id not in documents:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = documents[request.session_id]
    
    if request.topic_index >= len(session.topics):
        raise HTTPException(status_code=404, detail="Topic not found")
    
    # Update the field
    session.topics[request.topic_index][request.field] = request.value
    
    return {
        "success": True,
        "content": session.topics[request.topic_index]
    }


@app.get("/api/download/docx/{session_id}")
async def download_docx(session_id: str):
    """Download the document as DOCX."""
    if session_id not in documents:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = documents[session_id]
    
    if not session.topics:
        raise HTTPException(status_code=400, detail="No topics in document")
    
    # Create document
    doc = create_document(session.topics)
    
    # Save to bytes
    buffer = BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    
    filename = f"lab_report_{session_id[:8]}.docx"
    
    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@app.get("/api/download/pdf/{session_id}")
async def download_pdf(session_id: str):
    """Download the document as PDF."""
    if session_id not in documents:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = documents[session_id]
    
    if not session.topics:
        raise HTTPException(status_code=400, detail="No topics in document")
    
    # Create DOCX first
    doc = create_document(session.topics)
    
    # Save DOCX temporarily
    docx_path = OUTPUT_DIR / f"temp_{session_id}.docx"
    pdf_path = OUTPUT_DIR / f"temp_{session_id}.pdf"
    
    doc.save(str(docx_path))
    
    try:
        # Try to convert to PDF
        from docx2pdf import convert
        convert(str(docx_path), str(pdf_path))
        
        if pdf_path.exists():
            return FileResponse(
                path=str(pdf_path),
                media_type="application/pdf",
                filename=f"lab_report_{session_id[:8]}.pdf"
            )
    except Exception as e:
        # If PDF conversion fails, return DOCX with message
        raise HTTPException(
            status_code=500, 
            detail=f"PDF conversion failed: {str(e)}. Please download as DOCX instead."
        )
    finally:
        # Cleanup temp files
        if docx_path.exists():
            docx_path.unlink()


@app.delete("/api/session/{session_id}")
async def delete_session(session_id: str):
    """Delete a session and its data."""
    if session_id in documents:
        del documents[session_id]
    return {"success": True}


@app.post("/api/new-session")
async def new_session():
    """Create a new empty session."""
    session_id = str(uuid.uuid4())
    documents[session_id] = SessionData()
    return {"session_id": session_id}


# Mount static files AFTER all API routes
app.mount("/static", StaticFiles(directory="static"), name="static")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
