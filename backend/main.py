import os, sys, json, asyncio
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional, Dict, Any

sys.path.insert(0, os.path.dirname(__file__))
from game.game_engine import GameEngine

app = FastAPI(title="Richup AI")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# ─── Global state ──────────────────────────────────────────────────────────────
engine: Optional[GameEngine] = None
# Maps player_name → session_token for human players
human_sessions: Dict[str, str] = {}   # player_name → token
# Maps token → player_name
token_player:   Dict[str, str] = {}   # token → player_name

# ─── WebSocket broadcast manager ──────────────────────────────────────────────
class WSManager:
    def __init__(self):
        self.connections: List[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.connections.append(ws)

    def disconnect(self, ws: WebSocket):
        if ws in self.connections:
            self.connections.remove(ws)

    async def broadcast(self, data: dict):
        dead = []
        for ws in self.connections:
            try:
                await ws.send_json(data)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)

ws_manager = WSManager()

async def broadcast_state():
    """Broadcast current game state to all WebSocket clients."""
    if engine:
        state = engine.get_full_state()
        state["human_players"] = list(human_sessions.keys())
        await ws_manager.broadcast(state)

# ─── WebSocket endpoint ────────────────────────────────────────────────────────
@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws_manager.connect(ws)
    # Immediately send current state
    if engine:
        state = engine.get_full_state()
        state["human_players"] = list(human_sessions.keys())
        await ws.send_json(state)
    else:
        await ws.send_json({"phase": "no_game", "human_players": []})
    try:
        while True:
            # Keep alive — clients don't send data through WS
            await ws.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(ws)

# ─── Request models ────────────────────────────────────────────────────────────
class PlayerCfg(BaseModel):
    name: str
    model_id: str
    color: Optional[str] = None
    avatar: Optional[str] = None

class NewGameReq(BaseModel):
    players: List[PlayerCfg] = [
        PlayerCfg(name="Llama",    model_id="llama3",      color="#ff5722", avatar="🦙"),
        PlayerCfg(name="DeepSeek", model_id="deepseek-r1", color="#2196f3", avatar="🤖"),
        PlayerCfg(name="Qwen",     model_id="qwen2.5",     color="#4caf50", avatar="🐉"),
        PlayerCfg(name="Mistral",  model_id="mistral-7b",  color="#9c27b0", avatar="🌪️"),
    ]
    starting_cash: int = 1500
    settings: Optional[Dict[str, Any]] = None

class JoinReq(BaseModel):
    player_name: str
    token: str          # generated client-side (UUID stored in localStorage)

class BuyPassReq(BaseModel):
    player_name: str
    token: str

class EndTurnReq(BaseModel):
    player_name: str
    token: str

class TradeCreateReq(BaseModel):
    from_player: str
    to_player: str
    offer_cash: int = 0
    offer_props: List[int] = []
    want_cash: int = 0
    want_props: List[int] = []

class TradeRespondReq(BaseModel):
    trade_id: str
    response: str

class ChatReq(BaseModel):
    player_name: str
    message: str

# ─── Helper ────────────────────────────────────────────────────────────────────
def current_state_with_humans():
    if not engine:
        return {"phase": "no_game", "human_players": []}
    s = engine.get_full_state()
    s["human_players"] = list(human_sessions.keys())
    return s

# ─── Endpoints ─────────────────────────────────────────────────────────────────

@app.post("/api/new-game")
async def new_game(req: NewGameReq):
    global engine, human_sessions, token_player
    cfgs = [{"name": p.name, "model_id": p.model_id,
              "color": p.color, "avatar": p.avatar} for p in req.players]
    engine = GameEngine(cfgs, req.settings, req.starting_cash)
    human_sessions = {}
    token_player   = {}
    state = current_state_with_humans()
    await ws_manager.broadcast(state)
    return state

@app.post("/api/join")
async def join_game(req: JoinReq):
    """Claim a player slot as a human."""
    if not engine:
        raise HTTPException(400, "No game yet")
    # Validate player name exists
    names = [p.name for p in engine.players]
    if req.player_name not in names:
        raise HTTPException(400, f"Player '{req.player_name}' not found")
    # Check not already taken by another token
    existing = human_sessions.get(req.player_name)
    if existing and existing != req.token:
        raise HTTPException(409, f"'{req.player_name}' is already taken by another player")
    human_sessions[req.player_name] = req.token
    token_player[req.token]         = req.player_name
    state = current_state_with_humans()
    await ws_manager.broadcast(state)
    return state

@app.post("/api/leave")
async def leave_game(req: JoinReq):
    """Release a player slot."""
    if human_sessions.get(req.player_name) == req.token:
        del human_sessions[req.player_name]
        token_player.pop(req.token, None)
    state = current_state_with_humans()
    await ws_manager.broadcast(state)
    return state

@app.post("/api/start-game")
async def start_game():
    if not engine:
        raise HTTPException(400, "No game")
    engine.start_game()
    state = current_state_with_humans()
    await ws_manager.broadcast(state)
    return state

@app.post("/api/roll-dice")
async def roll_dice(req: Optional[BuyPassReq] = None):
    if not engine:
        raise HTTPException(400, "No game")
    # Validate turn ownership if human
    if req:
        cur = engine.players[engine.current_player_idx].name
        if human_sessions.get(cur) and human_sessions[cur] != req.token:
            raise HTTPException(403, "Not your turn")
    state = engine.roll_dice()
    state["human_players"] = list(human_sessions.keys())
    await ws_manager.broadcast(state)
    return state

@app.post("/api/buy-property")
async def buy_property(req: BuyPassReq):
    if not engine:
        raise HTTPException(400, "No game")
    state = engine.buy_property(req.player_name)
    state["human_players"] = list(human_sessions.keys())
    await ws_manager.broadcast(state)
    return state

@app.post("/api/pass-property")
async def pass_property(req: BuyPassReq):
    if not engine:
        raise HTTPException(400, "No game")
    state = engine.pass_property(req.player_name)
    state["human_players"] = list(human_sessions.keys())
    await ws_manager.broadcast(state)
    return state

@app.post("/api/end-turn")
async def end_turn(req: Optional[EndTurnReq] = None):
    if not engine:
        raise HTTPException(400, "No game")
    state = engine.end_turn()
    state["human_players"] = list(human_sessions.keys())
    await ws_manager.broadcast(state)
    return state

@app.post("/api/create-trade")
async def create_trade(req: TradeCreateReq):
    if not engine:
        raise HTTPException(400, "No game")
    state = engine.create_trade(req.from_player, req.to_player,
                                req.offer_cash, req.offer_props,
                                req.want_cash, req.want_props)
    state["human_players"] = list(human_sessions.keys())
    await ws_manager.broadcast(state)
    return state

@app.post("/api/respond-trade")
async def respond_trade(req: TradeRespondReq):
    if not engine:
        raise HTTPException(400, "No game")
    state = engine.respond_trade(req.trade_id, req.response)
    state["human_players"] = list(human_sessions.keys())
    await ws_manager.broadcast(state)
    return state

@app.post("/api/chat")
async def chat(req: ChatReq):
    if not engine:
        raise HTTPException(400, "No game")
    engine.add_chat(req.player_name, req.message)
    state = current_state_with_humans()
    await ws_manager.broadcast(state)
    return state

@app.get("/api/state")
def get_state():
    return current_state_with_humans()

@app.post("/api/reset")
async def reset():
    global engine, human_sessions, token_player
    engine         = None
    human_sessions = {}
    token_player   = {}
    await ws_manager.broadcast({"phase": "no_game", "human_players": []})
    return {"status": "reset"}

# ─── Serve frontend ─────────────────────────────────────────────────────────────
FRONTEND = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.isdir(FRONTEND):
    app.mount("/static", StaticFiles(directory=FRONTEND), name="static")

    @app.get("/")
    def index():
        return FileResponse(os.path.join(FRONTEND, "index.html"))

    @app.get("/{path:path}")
    def serve(path: str):
        fp = os.path.join(FRONTEND, path)
        return FileResponse(fp) if os.path.isfile(fp) else FileResponse(os.path.join(FRONTEND, "index.html"))
