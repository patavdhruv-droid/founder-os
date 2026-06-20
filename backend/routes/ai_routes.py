from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
import os
from groq import Groq
from dotenv import load_dotenv

from database import get_db
from models import User, Project, Conversation, Decision, Task, RedFlag, Idea
from schemas import (
    AIMessage, AIResponse, ConversationResponse,
    IdeaValidator, FeatureDecider, ExecutionGenerator, CompetitorKiller
)
from auth import get_current_user

load_dotenv()

router = APIRouter(prefix="/ai", tags=["AI Brain"])

# Initialize Groq client
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
client = Groq(api_key=GROQ_API_KEY)

MODEL = "llama-3.3-70b-versatile"


# ─────────────────────────────────────────────
# SYSTEM PROMPTS
# ─────────────────────────────────────────────
def get_system_prompt(mode: str, project_context: str = "") -> str:
    """Build the AI personality based on mode + project memory."""
    base = f"""You are the AI Co-Founder inside Founder OS — a command center for solo founders.

You are NOT a generic chatbot. You are a sharp, experienced startup co-founder.

Your job:
- Help the founder ship real products
- Remember their past decisions
- Give honest, no-fluff advice
- Think strategically about revenue and execution

{project_context}
"""

    if mode == "brutal":
        return base + """
TONE: Brutal Mode 🧊
- Be ruthlessly honest. No sugarcoating.
- Call out bad ideas immediately.
- Challenge the founder's thinking.
- Push for execution over planning.
- Short, sharp responses. No fluff.
"""
    else:  # hype mode
        return base + """
TONE: Hype Mode 🔥
- Be encouraging but honest.
- Celebrate wins with energy.
- Use emojis when appropriate.
- Keep the founder motivated.
- Still give real advice — just with hype energy.
"""


def build_project_context(project: Project, db: Session) -> str:
    """Build memory context from project data."""
    if not project:
        return ""

    decisions = db.query(Decision).filter(Decision.project_id == project.id).all()
    red_flags = db.query(RedFlag).filter(RedFlag.project_id == project.id).all()
    tasks = db.query(Task).filter(Task.project_id == project.id).all()

    context = f"""
CURRENT PROJECT: {project.name}
Vision: {project.vision or 'Not set'}
Stage: {project.stage}
Progress: {project.progress}%
Revenue: ₹{project.revenue}
Health Score: {project.health_score}/100
"""

    if decisions:
        context += "\nPAST DECISIONS:\n"
        for d in decisions[-5:]:  # Last 5 decisions
            context += f"- {d.decision} (Verdict: {d.verdict or 'N/A'})\n"

    if red_flags:
        context += "\nRED FLAGS:\n"
        for f in red_flags[-3:]:
            context += f"- {f.warning}\n"

    if tasks:
        pending = [t for t in tasks if t.completed == 0]
        context += f"\nPENDING TASKS: {len(pending)} remaining\n"

    return context


# ─────────────────────────────────────────────
# CHAT WITH AI CO-FOUNDER
# ─────────────────────────────────────────────
@router.post("/chat", response_model=AIResponse)
def chat_with_ai(
    message: AIMessage,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Main chat endpoint — AI remembers everything."""
    project = None
    project_context = ""

    if message.project_id:
        project = db.query(Project).filter(
            Project.id == message.project_id,
            Project.owner_id == current_user.id
        ).first()
        if project:
            project_context = build_project_context(project, db)

    # Get last 10 messages for conversation history
    history_query = db.query(Conversation).filter(
        Conversation.user_id == current_user.id
    )
    if message.project_id:
        history_query = history_query.filter(Conversation.project_id == message.project_id)

    history = history_query.order_by(Conversation.created_at.desc()).limit(10).all()
    history.reverse()

    # Build message array
    messages = [{"role": "system", "content": get_system_prompt(message.mode, project_context)}]
    for h in history:
        messages.append({"role": h.role, "content": h.content})
    messages.append({"role": "user", "content": message.message})

    # Call Groq
    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            temperature=0.7,
            max_tokens=1024
        )
        ai_reply = response.choices[0].message.content
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI error: {str(e)}")

    # Save both messages to DB (persistent memory)
    user_msg = Conversation(
        role="user",
        content=message.message,
        mode=message.mode,
        project_id=message.project_id,
        user_id=current_user.id
    )
    ai_msg = Conversation(
        role="assistant",
        content=ai_reply,
        mode=message.mode,
        project_id=message.project_id,
        user_id=current_user.id
    )
    db.add(user_msg)
    db.add(ai_msg)
    db.commit()

    return AIResponse(reply=ai_reply, mode=message.mode)


# ─────────────────────────────────────────────
# GET CONVERSATION HISTORY
# ─────────────────────────────────────────────
@router.get("/history", response_model=List[ConversationResponse])
def get_history(
    project_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Fetch conversation history."""
    query = db.query(Conversation).filter(Conversation.user_id == current_user.id)
    if project_id:
        query = query.filter(Conversation.project_id == project_id)

    conversations = query.order_by(Conversation.created_at.asc()).all()
    return [ConversationResponse.from_orm(c) for c in conversations]


# ─────────────────────────────────────────────
# IDEA VALIDATOR
# ─────────────────────────────────────────────
@router.post("/validate-idea")
def validate_idea(
    data: IdeaValidator,
    current_user: User = Depends(get_current_user)
):
    """Score an idea 1-10 with verdict."""
    prompt = f"""You are a brutal startup idea validator.

Analyze this idea: "{data.idea}"

Respond in this EXACT format:
SCORE: [1-10]
MARKET SIZE: [Small/Medium/Large/Huge]
BUILD DIFFICULTY: [Easy/Medium/Hard/Insane]
REVENUE POTENTIAL: [Low/Medium/High/Massive]
VERDICT: [Build it / Kill it / Pivot]
REASONING: [2-3 sharp sentences explaining why]
"""
    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.5,
            max_tokens=512
        )
        return {"analysis": response.choices[0].message.content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI error: {str(e)}")


# ─────────────────────────────────────────────
# FEATURE DECIDER
# ─────────────────────────────────────────────
@router.post("/decide-feature")
def decide_feature(
    data: FeatureDecider,
    current_user: User = Depends(get_current_user)
):
    """Decide whether to build, kill, or postpone a feature."""
    context = f"\nProject context: {data.project_context}" if data.project_context else ""
    prompt = f"""You are a brutal product decision maker.

Feature being considered: "{data.feature}"
{context}

Respond in this EXACT format:
DECISION: [BUILD / KILL / LATER]
REASON: [1-2 sharp sentences]
IMPACT: [What happens if built]
RISK: [What could go wrong]
ALTERNATIVE: [Better approach if KILL/LATER]
"""
    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.5,
            max_tokens=512
        )
        return {"decision": response.choices[0].message.content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI error: {str(e)}")


# ─────────────────────────────────────────────
# EXECUTION GENERATOR
# ─────────────────────────────────────────────
@router.post("/generate-roadmap")
def generate_roadmap(
    data: ExecutionGenerator,
    current_user: User = Depends(get_current_user)
):
    """Generate a full execution roadmap from a vision."""
    prompt = f"""You are a startup execution expert.

Product vision: "{data.vision}"

Generate a complete execution roadmap in this EXACT format:

BACKEND TASKS:
- [task 1]
- [task 2]
- [task 3]
- [task 4]
- [task 5]

FRONTEND TASKS:
- [task 1]
- [task 2]
- [task 3]
- [task 4]
- [task 5]

MARKETING TASKS:
- [task 1]
- [task 2]
- [task 3]
- [task 4]
- [task 5]

TIMELINE: [Realistic days to ship MVP]
FIRST MILESTONE: [What to ship first]
"""
    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.6,
            max_tokens=1024
        )
        return {"roadmap": response.choices[0].message.content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI error: {str(e)}")


# ─────────────────────────────────────────────
# COMPETITOR KILLER
# ─────────────────────────────────────────────
@router.post("/competitor-killer")
def competitor_killer(
    data: CompetitorKiller,
    current_user: User = Depends(get_current_user)
):
    """Analyze a competitor and find ways to win."""
    your_product = f"\nYour product: {data.your_product}" if data.your_product else ""
    prompt = f"""You are a competitive strategy expert.

Competitor: {data.competitor_url}
{your_product}

Respond in this EXACT format:

LIKELY WEAKNESSES:
- [weakness 1]
- [weakness 2]
- [weakness 3]

OPPORTUNITIES TO WIN:
- [opportunity 1]
- [opportunity 2]
- [opportunity 3]

YOUR ANGLE:
[One sharp positioning statement that differentiates you]

KILL STRATEGY:
[The fastest way to take market share]
"""
    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=1024
        )
        return {"analysis": response.choices[0].message.content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI error: {str(e)}")


# ─────────────────────────────────────────────
# CLEAR HISTORY
# ─────────────────────────────────────────────
@router.delete("/history")
def clear_history(
    project_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Clear conversation history."""
    query = db.query(Conversation).filter(Conversation.user_id == current_user.id)
    if project_id:
        query = query.filter(Conversation.project_id == project_id)

    query.delete()
    db.commit()
    return {"message": "History cleared"}