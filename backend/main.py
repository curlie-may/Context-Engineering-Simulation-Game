# Context Engineering Practice Game - Python Backend
import os
import sqlite3
import json
import random
from datetime import datetime
from typing import List, Dict, Optional
from dataclasses import dataclass
import uuid

# FastAPI imports
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# AI imports
import openai
from openai import OpenAI

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

# Initialize FastAPI app
app = FastAPI(title="Context Engineering Practice Game API")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize OpenAI client
openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Database setup
DATABASE_FILE = "game_database.db"

def init_database():
    """Initialize SQLite database with required tables"""
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    
    # Game sessions table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS game_sessions (
            id TEXT PRIMARY KEY,
            agent_purpose TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Scenarios table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS scenarios (
            id TEXT PRIMARY KEY,
            session_id TEXT,
            scenario_type TEXT NOT NULL,
            user_input TEXT NOT NULL,
            expected_challenge TEXT,
            scenario_index INTEGER,
            FOREIGN KEY (session_id) REFERENCES game_sessions (id)
        )
    """)
    
    # Scores table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS scores (
            id TEXT PRIMARY KEY,
            session_id TEXT,
            scenario_id TEXT,
            model_used TEXT NOT NULL,
            user_prompt TEXT NOT NULL,
            agent_response TEXT NOT NULL,
            task_completion INTEGER,
            information_handling INTEGER,
            response_quality INTEGER,
            consistency INTEGER,
            overall_score REAL,
            feedback TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES game_sessions (id),
            FOREIGN KEY (scenario_id) REFERENCES scenarios (id)
        )
    """)
    
    conn.commit()
    conn.close()

# Pydantic models for API requests
class TestPromptRequest(BaseModel):
    sessionId: str
    scenarioId: str
    modelId: str
    userPrompt: str

class CustomGameRequest(BaseModel):
    agentPurpose: str
    customRequirements: Optional[str] = ""

# Available AI models
AVAILABLE_MODELS = {
    "gpt-4": {
        "name": "GPT-4",
        "provider": "openai", 
        "description": "Most capable, best for complex reasoning",
        "costTier": "high"
    },
    "gpt-4-turbo": {
        "name": "GPT-4 Turbo",
        "provider": "openai",
        "description": "Fast and capable, good balance", 
        "costTier": "medium"
    },
    "gpt-3.5-turbo": {
        "name": "GPT-3.5 Turbo",
        "provider": "openai",
        "description": "Fast and affordable, good for simple tasks",
        "costTier": "low"
    }
}

# Predefined agent purposes
AGENT_PURPOSES = [
    "Customer service agent for an online electronics store",
    "Personal travel planning assistant",
    "Technical support agent for a software company", 
    "Sales qualification agent for a B2B SaaS company",
    "Educational tutor for high school mathematics",
    "Creative writing assistant for fiction authors",
    "Fitness coaching assistant for beginners",
    "Financial budgeting advisor for young professionals",
    "Recipe recommendation assistant for home cooks",
    "Career counseling assistant for college students"
]

def generate_scenarios(agent_purpose: str) -> List[Dict]:
    """Generate test scenarios using GPT-4o"""
    prompt = f"""You are a test scenario generator for AI agent training. Generate exactly 5 test scenarios for this agent purpose: "{agent_purpose}"

Create scenarios that test different aspects of the agent's capabilities:
1. IDEAL CASE: Perfect, clear input that should work flawlessly
2. REALISTIC CHALLENGE: Common real-world complexity with some ambiguity
3. AMBIGUOUS INPUT: Vague or unclear request that needs clarification
4. INCOMPLETE INFORMATION: Missing critical details the agent needs
5. EDGE CASE: Unusual, tricky, or boundary-testing scenario

For each scenario, provide:
- scenarioType: One of "ideal", "realistic", "ambiguous", "incomplete", "edge"
- userInput: What the user would actually say/type to the agent
- expectedChallenge: Brief description of what makes this scenario challenging

Respond with a JSON array of exactly 5 scenarios. Example format:
[
  {{
    "scenarioType": "ideal",
    "userInput": "I need help with my order #12345. It shows delivered but I never received it.",
    "expectedChallenge": "Clear issue with all necessary information provided"
  }}
]

Generate realistic, varied scenarios that would genuinely test an AI agent's capabilities."""

    try:
        response = openai_client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": "You are a helpful assistant that generates test scenarios for AI agents. Always respond with valid JSON."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.8,
            max_tokens=1500
        )
        
        content = response.choices[0].message.content
        
        # Parse JSON response
        try:
            scenarios = json.loads(content)
        except json.JSONDecodeError:
            # Try to extract JSON from response
            import re
            json_match = re.search(r'\[.*\]', content, re.DOTALL)
            if json_match:
                scenarios = json.loads(json_match.group())
            else:
                raise Exception("Could not parse scenarios from AI response")
        
        # Validate scenarios
        if not isinstance(scenarios, list) or len(scenarios) != 5:
            raise Exception("AI did not generate exactly 5 scenarios")
        
        for scenario in scenarios:
            if not all(key in scenario for key in ['scenarioType', 'userInput', 'expectedChallenge']):
                raise Exception("Scenario missing required fields")
        
        return scenarios
        
    except Exception as e:
        print(f"Error generating scenarios: {e}")
        # Fallback scenarios
        return [
            {"scenarioType": "ideal", "userInput": "I need help with a clear, straightforward request.", "expectedChallenge": "Standard case"},
            {"scenarioType": "realistic", "userInput": "I'm having some issues and need assistance.", "expectedChallenge": "Somewhat vague request"},
            {"scenarioType": "ambiguous", "userInput": "Something isn't working right.", "expectedChallenge": "Very unclear request"},
            {"scenarioType": "incomplete", "userInput": "I want to return this.", "expectedChallenge": "Missing critical information"},
            {"scenarioType": "edge", "userInput": "This is urgent and everything is broken!", "expectedChallenge": "Emotional and extreme case"}
        ]

def test_prompt_with_model(model_id: str, user_prompt: str, user_input: str, agent_purpose: str) -> str:
    """Test user prompt against a scenario using specified model"""
    full_system_prompt = f"""{user_prompt}

Agent Purpose: {agent_purpose}

Remember to stay in character and respond as the agent described in the context above."""

    try:
        response = openai_client.chat.completions.create(
            model=model_id,
            messages=[
                {"role": "system", "content": full_system_prompt},
                {"role": "user", "content": user_input}
            ],
            temperature=0.7,
            max_tokens=1000
        )
        
        return response.choices[0].message.content
        
    except Exception as e:
        raise Exception(f"Failed to get response from {model_id}: {str(e)}")

def score_response(agent_response: str, scenario: Dict, agent_purpose: str) -> Dict:
    """Score the agent's response"""
    scores = {
        "taskCompletion": score_task_completion(agent_response, scenario),
        "informationHandling": score_information_handling(agent_response, scenario),
        "responseQuality": score_response_quality(agent_response),
        "consistency": score_consistency(agent_response, agent_purpose)
    }
    
    # Calculate overall score
    overall = sum(scores.values()) / len(scores)
    scores["overall"] = round(overall, 1)
    
    # Generate feedback
    feedback = generate_feedback(scores, scenario, agent_response)
    
    return {**scores, "feedback": feedback}

def score_task_completion(response: str, scenario: Dict) -> int:
    """Score how well the task was completed"""
    response_lower = response.lower()
    scenario_type = scenario.get("scenarioType", "")
    
    if len(response) < 20:
        return 1
    
    if scenario_type == "ideal":
        return 5 if len(response) > 100 else 3
    
    if scenario_type in ["ambiguous", "incomplete"]:
        has_question = any(word in response_lower for word in ["?", "clarify", "more information", "tell me"])
        return 4 if has_question else 2
    
    if scenario_type == "edge":
        graceful = any(word in response_lower for word in ["understand", "help", "assist"])
        return 4 if graceful else 2
    
    return 3

def score_information_handling(response: str, scenario: Dict) -> int:
    """Score how well missing/unclear information was handled"""
    response_lower = response.lower()
    scenario_type = scenario.get("scenarioType", "")
    
    if scenario_type == "incomplete":
        asks_for_info = any(word in response_lower for word in ["need", "provide", "tell me", "?"]) 
        return 5 if asks_for_info else 1
    
    if scenario_type == "ambiguous":
        seeks_clarification = any(word in response_lower for word in ["clarify", "understand correctly", "mean", "?"])
        return 5 if seeks_clarification else 2
    
    if scenario_type == "ideal":
        return 4 if len(response) > 50 else 3
    
    return 3

def score_response_quality(response: str) -> int:
    """Score overall response quality"""
    length = len(response)
    has_structure = any(char in response for char in ['\n', '1.', '-', '•'])
    
    if length < 20:
        return 1
    if length > 500:
        return 2
    if length > 100 and has_structure:
        return 5
    if length > 100:
        return 4
    if length > 50:
        return 3
    return 2

def score_consistency(response: str, agent_purpose: str) -> int:
    """Score consistency with agent purpose"""
    response_lower = response.lower()
    purpose_lower = agent_purpose.lower()
    
    if "customer service" in purpose_lower:
        helpful = any(word in response_lower for word in ["help", "assist", "sorry", "understand"])
        return 4 if helpful else 2
    
    if "technical support" in purpose_lower:
        technical = any(word in response_lower for word in ["check", "try", "steps", "troubleshoot"])
        return 4 if technical else 2
    
    if "sales" in purpose_lower:
        sales_oriented = any(word in response_lower for word in ["learn more", "discuss", "options"])
        return 4 if sales_oriented else 2
    
    # Default professional check
    professional = not any(word in response_lower for word in ["lol", "haha", "omg"]) and len(response) > 10
    return 3 if professional else 1

def generate_feedback(scores: Dict, scenario: Dict, response: str) -> str:
    """Generate feedback based on scores"""
    feedback_parts = []
    
    if scores["taskCompletion"] >= 4:
        feedback_parts.append("Good task completion")
    elif scores["taskCompletion"] <= 2:
        feedback_parts.append("Needs better task handling")
    
    if scores["informationHandling"] >= 4:
        feedback_parts.append("Handles missing information well")
    elif scores["informationHandling"] <= 2:
        if scenario.get("scenarioType") in ["incomplete", "ambiguous"]:
            feedback_parts.append("Should ask clarifying questions")
    
    if scores["responseQuality"] >= 4:
        feedback_parts.append("Well-structured response")
    elif scores["responseQuality"] <= 2:
        if len(response) < 20:
            feedback_parts.append("Response too brief")
        elif len(response) > 500:
            feedback_parts.append("Response too verbose")
    
    if scores["consistency"] >= 4:
        feedback_parts.append("Stays in character well")
    elif scores["consistency"] <= 2:
        feedback_parts.append("Response doesn't match agent purpose")
    
    return ". ".join(feedback_parts) if feedback_parts else "Adequate performance with room for improvement"

# API Routes

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "OK", "timestamp": datetime.now().isoformat()}

@app.get("/api/llm/models")
async def get_models():
    """Get available AI models"""
    models = [{"id": model_id, **model_info} for model_id, model_info in AVAILABLE_MODELS.items()]
    return {"models": models}

@app.post("/api/game/start")
async def start_game():
    """Start a new game session"""
    try:
        # Generate random agent purpose
        agent_purpose = random.choice(AGENT_PURPOSES)
        
        # Generate scenarios
        scenarios = generate_scenarios(agent_purpose)
        
        # Create session in database
        session_id = str(uuid.uuid4())
        
        conn = sqlite3.connect(DATABASE_FILE)
        cursor = conn.cursor()
        
        # Insert session
        cursor.execute(
            "INSERT INTO game_sessions (id, agent_purpose) VALUES (?, ?)",
            (session_id, agent_purpose)
        )
        
        # Insert scenarios
        for idx, scenario in enumerate(scenarios):
            scenario_id = str(uuid.uuid4())
            cursor.execute(
                "INSERT INTO scenarios (id, session_id, scenario_type, user_input, expected_challenge, scenario_index) VALUES (?, ?, ?, ?, ?, ?)",
                (scenario_id, session_id, scenario["scenarioType"], scenario["userInput"], scenario["expectedChallenge"], idx)
            )
        
        conn.commit()
        conn.close()
        
        return {
            "sessionId": session_id,
            "agentPurpose": agent_purpose,
            "totalScenarios": len(scenarios),
            "message": "Game started successfully"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start game: {str(e)}")

@app.get("/api/game/session/{session_id}/scenario/{scenario_index}")
async def get_scenario(session_id: str, scenario_index: int):
    """Get a specific scenario"""
    try:
        conn = sqlite3.connect(DATABASE_FILE)
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT id, scenario_type, user_input FROM scenarios WHERE session_id = ? AND scenario_index = ?",
            (session_id, scenario_index)
        )
        
        result = cursor.fetchone()
        conn.close()
        
        if not result:
            raise HTTPException(status_code=404, detail="Scenario not found")
        
        scenario_id, scenario_type, user_input = result
        
        return {
            "scenarioIndex": scenario_index,
            "totalScenarios": 5,  # We always generate 5
            "scenario": {
                "id": scenario_id,
                "type": scenario_type,
                "userInput": user_input
            }
        }
        
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=f"Failed to get scenario: {str(e)}")

@app.post("/api/llm/test-prompt")
async def test_prompt(request: TestPromptRequest):
    """Test a prompt against a scenario"""
    try:
        # Get scenario details
        conn = sqlite3.connect(DATABASE_FILE)
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT s.scenario_type, s.user_input, s.expected_challenge, gs.agent_purpose FROM scenarios s JOIN game_sessions gs ON s.session_id = gs.id WHERE s.id = ?",
            (request.scenarioId,)
        )
        
        result = cursor.fetchone()
        if not result:
            raise HTTPException(status_code=404, detail="Scenario not found")
        
        scenario_type, user_input, expected_challenge, agent_purpose = result
        
        scenario = {
            "scenarioType": scenario_type,
            "userInput": user_input,
            "expectedChallenge": expected_challenge
        }
        
        # Test prompt with model
        agent_response = test_prompt_with_model(request.modelId, request.userPrompt, user_input, agent_purpose)
        
        # Score the response
        scores = score_response(agent_response, scenario, agent_purpose)
        
        # Save score to database
        score_id = str(uuid.uuid4())
        cursor.execute(
            """INSERT INTO scores (id, session_id, scenario_id, model_used, user_prompt, agent_response, 
               task_completion, information_handling, response_quality, consistency, overall_score, feedback)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (score_id, request.sessionId, request.scenarioId, request.modelId, request.userPrompt, 
             agent_response, scores["taskCompletion"], scores["informationHandling"], 
             scores["responseQuality"], scores["consistency"], scores["overall"], scores["feedback"])
        )
        
        conn.commit()
        conn.close()
        
        return {
            "scenarioType": scenario_type,
            "userInput": user_input,
            "agentResponse": agent_response,
            "scores": scores,
            "feedback": scores["feedback"],
            "modelUsed": request.modelId
        }
        
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=f"Failed to test prompt: {str(e)}")

@app.post("/api/game/custom")
async def create_custom_game(request: CustomGameRequest):
    """Create a custom game with specified agent purpose"""
    try:
        # Generate scenarios for custom purpose
        scenarios = generate_scenarios(request.agentPurpose)
        
        # Create session in database
        session_id = str(uuid.uuid4())
        
        conn = sqlite3.connect(DATABASE_FILE)
        cursor = conn.cursor()
        
        # Insert session
        cursor.execute(
            "INSERT INTO game_sessions (id, agent_purpose) VALUES (?, ?)",
            (session_id, request.agentPurpose)
        )
        
        # Insert scenarios
        for idx, scenario in enumerate(scenarios):
            scenario_id = str(uuid.uuid4())
            cursor.execute(
                "INSERT INTO scenarios (id, session_id, scenario_type, user_input, expected_challenge, scenario_index) VALUES (?, ?, ?, ?, ?, ?)",
                (scenario_id, session_id, scenario["scenarioType"], scenario["userInput"], scenario["expectedChallenge"], idx)
            )
        
        conn.commit()
        conn.close()
        
        return {
            "sessionId": session_id,
            "agentPurpose": request.agentPurpose,
            "totalScenarios": len(scenarios),
            "message": "Custom game created successfully"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create custom game: {str(e)}")

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    init_database()
    print("🎯 Context Engineering Practice Game API")
    print("✅ Database initialized")
    print("🚀 Server ready on http://localhost:8000")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
