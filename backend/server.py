from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone
from emergentintegrations.llm.chat import LlmChat, UserMessage

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app
app = FastAPI(title="Smart Deutsch - German Learning Platform")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Pydantic Models
class UserProfile(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    level: str = "beginner"  # beginner, intermediate, advanced
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    total_conversations: int = 0
    points: int = 0

class UserProfileCreate(BaseModel):
    name: str
    level: str = "beginner"

class ChatSession(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    session_type: str  # conversation, call_training, pronunciation
    scenario: Optional[str] = None  # restaurant, job_interview, customer_service
    level: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: str = "active"  # active, completed
    messages_count: int = 0

class ChatSessionCreate(BaseModel):
    user_id: str
    session_type: str
    scenario: Optional[str] = None
    level: str = "beginner"

class ChatMessage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str
    user_id: str
    content: str
    is_user: bool
    feedback: Optional[Dict[str, Any]] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ChatMessageCreate(BaseModel):
    session_id: str
    user_id: str
    content: str

class GermanChatResponse(BaseModel):
    response: str
    feedback: Optional[Dict[str, Any]] = None
    suggestions: List[str] = []

def prepare_for_mongo(data):
    """Convert datetime objects to ISO strings for MongoDB storage"""
    if isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, datetime):
                data[key] = value.isoformat()
    return data

def parse_from_mongo(item):
    """Convert ISO strings back to datetime objects"""
    if isinstance(item, dict):
        for key, value in item.items():
            if isinstance(value, str) and key in ['created_at', 'timestamp']:
                try:
                    item[key] = datetime.fromisoformat(value.replace('Z', '+00:00'))
                except:
                    pass
    return item

# User Management Endpoints
@api_router.post("/users", response_model=UserProfile)
async def create_user(user_data: UserProfileCreate):
    """Create a new user profile"""
    user_dict = user_data.dict()
    user_obj = UserProfile(**user_dict)
    user_mongo = prepare_for_mongo(user_obj.dict())
    await db.users.insert_one(user_mongo)
    return user_obj

@api_router.get("/users", response_model=List[UserProfile])
async def get_users():
    """Get all users"""
    users = await db.users.find().to_list(1000)
    return [UserProfile(**parse_from_mongo(user)) for user in users]

@api_router.get("/users/{user_id}", response_model=UserProfile)
async def get_user(user_id: str):
    """Get a specific user"""
    user = await db.users.find_one({"id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return UserProfile(**parse_from_mongo(user))

# Chat Session Management
@api_router.post("/sessions", response_model=ChatSession)
async def create_chat_session(session_data: ChatSessionCreate):
    """Create a new chat session"""
    session_dict = session_data.dict()
    session_obj = ChatSession(**session_dict)
    session_mongo = prepare_for_mongo(session_obj.dict())
    await db.chat_sessions.insert_one(session_mongo)
    return session_obj

@api_router.get("/users/{user_id}/sessions", response_model=List[ChatSession])
async def get_user_sessions(user_id: str):
    """Get all sessions for a user"""
    sessions = await db.chat_sessions.find({"user_id": user_id}).to_list(1000)
    return [ChatSession(**parse_from_mongo(session)) for session in sessions]

# German Conversation AI Endpoint
@api_router.post("/chat", response_model=GermanChatResponse)
async def chat_with_ai(message_data: ChatMessageCreate):
    """Main chat endpoint for German conversation"""
    try:
        # Get session details
        session = await db.chat_sessions.find_one({"id": message_data.session_id})
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        session_obj = ChatSession(**parse_from_mongo(session))
        
        # Create system message based on session type and scenario
        system_message = create_system_message(session_obj.session_type, session_obj.scenario, session_obj.level)
        
        # Initialize LLM Chat
        api_key = os.environ.get('EMERGENT_LLM_KEY')
        if not api_key:
            raise HTTPException(status_code=500, detail="LLM API key not configured")
            
        chat = LlmChat(
            api_key=api_key,
            session_id=message_data.session_id,
            system_message=system_message
        ).with_model("openai", "gpt-4o-mini")
        
        # Send user message
        user_message = UserMessage(text=message_data.content)
        ai_response = await chat.send_message(user_message)
        
        # Store user message
        user_msg = ChatMessage(
            session_id=message_data.session_id,
            user_id=message_data.user_id,
            content=message_data.content,
            is_user=True
        )
        user_msg_mongo = prepare_for_mongo(user_msg.dict())
        await db.chat_messages.insert_one(user_msg_mongo)
        
        # Analyze message for feedback
        feedback = analyze_german_text(message_data.content, session_obj.level)
        
        # Store AI response
        ai_msg = ChatMessage(
            session_id=message_data.session_id,
            user_id=message_data.user_id,
            content=ai_response,
            is_user=False,
            feedback=feedback
        )
        ai_msg_mongo = prepare_for_mongo(ai_msg.dict())
        await db.chat_messages.insert_one(ai_msg_mongo)
        
        # Update session message count
        await db.chat_sessions.update_one(
            {"id": message_data.session_id},
            {"$inc": {"messages_count": 2}}
        )
        
        return GermanChatResponse(
            response=ai_response,
            feedback=feedback,
            suggestions=generate_suggestions(message_data.content, session_obj.level)
        )
        
    except Exception as e:
        logging.error(f"Chat error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Chat error: {str(e)}")

def create_system_message(session_type: str, scenario: Optional[str], level: str) -> str:
    """Create appropriate system message for the AI"""
    base_german_instruction = """Du bist ein fortgeschrittener Deutschlehrer und Gesprächspartner. Deine Aufgabe ist es, auf Deutsch zu antworten und den Benutzer beim Deutschlernen zu unterstützen."""
    
    level_instructions = {
        "beginner": "Verwende einfache Wörter und kurze Sätze. Erläutere schwierige Begriffe.",
        "intermediate": "Verwende ein mittleres Sprachniveau mit gelegentlichen komplexeren Strukturen.",
        "advanced": "Verwende fortgeschrittene Grammatik und Wortschatz. Sei natürlich und fließend."
    }
    
    scenario_instructions = {
        "restaurant": "Du arbeitest in einem deutschen Restaurant. Hilf dem Kunden bei der Bestellung und beantworte Fragen zur Speisekarte.",
        "job_interview": "Du führst ein Vorstellungsgespräch auf Deutsch. Stelle relevante Fragen und bewerte die Antworten konstruktiv.",
        "customer_service": "Du arbeitest im Kundenservice. Hilf bei Problemen und Anfragen professionell und freundlich.",
        "phone_call": "Führe ein Telefongespräch auf Deutsch. Sei natürlich und hilfsbereit."
    }
    
    if session_type == "call_training" and scenario:
        return f"{base_german_instruction} {level_instructions.get(level, '')} SZENARIO: {scenario_instructions.get(scenario, '')} Antworte immer auf Deutsch und gib am Ende hilfreiche Tipps."
    else:
        return f"{base_german_instruction} {level_instructions.get(level, '')} Führe ein natürliches Gespräch auf Deutsch und hilf beim Lernen."

def analyze_german_text(text: str, level: str) -> Dict[str, Any]:
    """Analyze German text for learning feedback"""
    # Basic analysis - can be enhanced with more sophisticated NLP
    feedback = {
        "length": len(text.split()),
        "complexity": "basic" if len(text.split()) < 5 else "intermediate" if len(text.split()) < 15 else "advanced",
        "suggestions": []
    }
    
    # Add level-appropriate suggestions
    if level == "beginner" and len(text.split()) > 10:
        feedback["suggestions"].append("Versuche kürzere Sätze für bessere Klarheit.")
    elif level == "advanced" and len(text.split()) < 5:
        feedback["suggestions"].append("Du kannst komplexere Sätze verwenden.")
        
    return feedback

def generate_suggestions(text: str, level: str) -> List[str]:
    """Generate learning suggestions based on user input"""
    suggestions = []
    
    if level == "beginner":
        suggestions = [
            "Übe täglich 10 Minuten Konversation",
            "Lerne neue Vokabeln in Kontexten",
            "Höre deutsche Musik oder Podcasts"
        ]
    elif level == "intermediate":
        suggestions = [
            "Verwende mehr Konnektoren wie 'jedoch', 'außerdem'",
            "Übe Konjunktiv II für höfliche Aussagen",
            "Schaue deutsche Nachrichten oder Filme"
        ]
    else:
        suggestions = [
            "Verwende idiomatische Ausdrücke",
            "Übe Diskussionen über komplexe Themen",
            "Lese deutsche Literatur oder Fachzeitschriften"
        ]
    
    return suggestions[:3]  # Return max 3 suggestions

@api_router.get("/sessions/{session_id}/messages", response_model=List[ChatMessage])
async def get_session_messages(session_id: str):
    """Get all messages for a session"""
    messages = await db.chat_messages.find({"session_id": session_id}).sort("timestamp", 1).to_list(1000)
    return [ChatMessage(**parse_from_mongo(msg)) for msg in messages]

# Learning Scenarios Endpoint
@api_router.get("/scenarios")
async def get_learning_scenarios():
    """Get available learning scenarios"""
    return {
        "conversation": {
            "name": "Freies Gespräch",
            "description": "Natürliche Unterhaltung auf Deutsch"
        },
        "call_training": {
            "scenarios": {
                "restaurant": {
                    "name": "Restaurant",
                    "description": "Essen bestellen und Gespräche im Restaurant"
                },
                "job_interview": {
                    "name": "Vorstellungsgespräch",
                    "description": "Bewerbungsgespräch auf Deutsch führen"
                },
                "customer_service": {
                    "name": "Kundenservice",
                    "description": "Kundenservice-Gespräche professionell führen"
                },
                "phone_call": {
                    "name": "Telefonat",
                    "description": "Allgemeine Telefongespräche auf Deutsch"
                }
            }
        }
    }

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()