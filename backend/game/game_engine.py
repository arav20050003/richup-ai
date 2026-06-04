import random, json, os, uuid
from typing import List, Dict, Any, Optional
from game.board import Board, GROUP_MEMBERS, AIRPORT_POSITIONS, UTILITY_POSITIONS
from game.player import Player, PLAYER_COLORS, PLAYER_AVATARS
from game.dice import roll_dice

TREASURE_CARDS = [
    ("Bank pays you dividend of $50!", 50),
    ("You won a beauty contest! Collect $100", 100),
    ("Tax refund! Receive $75", 75),
    ("Collect $150 from your investments", 150),
    ("Inheritance! Collect $200", 200),
    ("Bank error in your favour! Collect $100", 100),
    ("Life insurance matures. Collect $80", 80),
    ("Receive $120 salary bonus", 120),
]

SURPRISE_CARDS = [
    ("Advance to Start! Collect $200", "go_start"),
    ("Go to Prison!", "go_prison"),
    ("Pay speeding fine of $50", "pay_50"),
    ("Pay school fees of $100", "pay_100"),
    ("Advance to nearest Airport!", "go_airport"),
    ("Collect $40 from each player!", "collect_40"),
    ("Luxury tax! Pay $75", "pay_75"),
    ("Receive $50 for repairs", "receive_50"),
]

class GameEngine:
    def __init__(self, player_configs: List[Dict], settings: Dict = None, starting_cash: int = 1500):
        self.board  = Board()
        self.settings = settings or {
            "max_players": 4, "private_room": False, "allow_bots": True,
            "double_rent": False, "vacation_cash": False, "auction": False,
            "no_rent_in_prison": True, "mortgage": True, "even_build": True,
            "starting_cash": starting_cash, "randomize_order": True,
        }
        self.players: List[Player] = []
        for i, cfg in enumerate(player_configs):
            color  = cfg.get("color",  PLAYER_COLORS[i % len(PLAYER_COLORS)])
            avatar = cfg.get("avatar", PLAYER_AVATARS[i % len(PLAYER_AVATARS)])
            p = Player(cfg["name"], cfg["model_id"], color, avatar,
                       self.settings["starting_cash"], is_host=(i == 0))
            self.players.append(p)

        if self.settings.get("randomize_order"):
            random.shuffle(self.players)
            self.players[0].is_host = True

        # ─── Phase / turn state ───
        self.phase               = "lobby"    # lobby | playing | game_over
        self.turn                = 0
        self.current_player_idx  = 0
        self.current_player_action = "roll"   # roll | buy_decision | end_turn
        self.dice                = [1, 1]
        self.last_roll           = 2
        self.pending_buy_pos     = None       # position awaiting buy/pass decision
        self.pending_trades: List[Dict] = []
        self.vacation_pool       = 0
        self.game_over           = False
        self.winner              = None
        self.events: List[str]   = []         # last 10 events shown below dice
        self.chat_messages: List[Dict] = []

        # Card decks
        self.treasure_deck = list(TREASURE_CARDS) * 2
        self.surprise_deck = list(SURPRISE_CARDS) * 2
        random.shuffle(self.treasure_deck)
        random.shuffle(self.surprise_deck)

    # ─────────────────────────────────────────────────────────────
    # Public API methods (called by FastAPI endpoints)
    # ─────────────────────────────────────────────────────────────

    def start_game(self):
        """Transition from lobby → playing."""
        self.phase = "playing"
        self.turn  = 0
        self.current_player_idx   = 0
        self.current_player_action = "roll"
        self._add_event("Game started! Randomized player order. Good luck! 🎲")

    def roll_dice(self) -> Dict:
        """Roll dice for current player. Returns state."""
        if self.phase != "playing" or self.current_player_action != "roll":
            return self._err("Not your turn to roll")
        player = self._cur()
        self.turn += 1

        if player.in_prison:
            return self._handle_prison_roll(player)

        d1, d2, total, is_double = roll_dice()
        self.dice      = [d1, d2]
        self.last_roll = total
        dbl_txt = " 🎯 DOUBLES!" if is_double else ""
        self._add_event(f"{player.name} rolled {d1}+{d2}={total}{dbl_txt}")

        if is_double:
            player.double_count += 1
            if player.double_count >= 3:
                self._add_event(f"{player.name} rolled 3 consecutive doubles — GO TO PRISON!")
                self._send_to_prison(player)
                self.current_player_action = "end_turn"
                return self.get_full_state()
        else:
            player.double_count = 0

        passed = player.move(total)
        if passed:
            self._add_event(f"⭐ {player.name} passed Start! Collected $200")

        space = self.board.get_space(player.position)
        result = self._handle_landing(player, space, total)

        # If buy decision needed, freeze here
        if self.current_player_action == "buy_decision":
            return self.get_full_state()

        # Otherwise allow end_turn
        if not is_double:
            self.current_player_action = "end_turn"
        else:
            # Doubles → roll again
            self.current_player_action = "roll"
            self._add_event(f"{player.name} gets to roll again (doubles!)")

        return self.get_full_state()

    def _handle_prison_roll(self, player: Player) -> Dict:
        player.prison_turns += 1
        d1, d2, total, is_double = roll_dice()
        self.dice = [d1, d2]
        self.last_roll = total
        self._add_event(f"{player.name} rolled {d1}+{d2}={total} in prison")
        if is_double:
            player.in_prison    = False
            player.prison_turns = 0
            player.double_count = 0
            self._add_event(f"{player.name} rolled doubles and escaped prison!")
            player.move(total)
            space = self.board.get_space(player.position)
            self._handle_landing(player, space, total)
        elif player.prison_turns >= 3:
            player.cash        -= 50
            player.in_prison    = False
            player.prison_turns = 0
            self._add_event(f"{player.name} paid $50 bail after 3 turns")
            player.move(total)
            space = self.board.get_space(player.position)
            self._handle_landing(player, space, total)
        else:
            self._add_event(f"{player.name} stays in prison ({player.prison_turns}/3 turns)")
        if self.current_player_action != "buy_decision":
            self.current_player_action = "end_turn"
        return self.get_full_state()

    def buy_property(self, player_name: str) -> Dict:
        if self.current_player_action != "buy_decision":
            return self._err("No pending buy decision")
        player = self._cur()
        if player.name != player_name:
            return self._err("Not your turn")
        pos   = self.pending_buy_pos
        space = self.board.get_space(pos)
        price = space.get("price", 0)
        if player.cash < price:
            return self._err("Not enough cash")
        player.buy_property(pos, price)
        self._add_event(f"🏠 {player.name} BOUGHT {space['name']} for ${price}!")
        self.pending_buy_pos       = None
        self.current_player_action = "end_turn"
        return self.get_full_state()

    def pass_property(self, player_name: str) -> Dict:
        if self.current_player_action != "buy_decision":
            return self._err("No pending buy decision")
        space = self.board.get_space(self.pending_buy_pos)
        self._add_event(f"{self._cur().name} passed on {space['name']}")
        self.pending_buy_pos       = None
        self.current_player_action = "end_turn"
        return self.get_full_state()

    def end_turn(self) -> Dict:
        if self.phase != "playing" or self.current_player_action != "end_turn":
            return self._err("Cannot end turn now")
        self.current_player_idx    = (self.current_player_idx + 1) % len(self.players)
        # skip bankrupt players
        safety = 0
        while self.players[self.current_player_idx].is_bankrupt and safety < len(self.players):
            self.current_player_idx = (self.current_player_idx + 1) % len(self.players)
            safety += 1
        self.current_player_action = "roll"
        self._add_event(f"--- {self._cur().name}'s turn ---")
        return self.get_full_state()

    def create_trade(self, from_name: str, to_name: str,
                     offer_cash: int, offer_props: List[int],
                     want_cash: int, want_props: List[int]) -> Dict:
        trade = {
            "id": str(uuid.uuid4())[:8],
            "from": from_name,
            "to": to_name,
            "offer_cash": offer_cash,
            "offer_props": offer_props,
            "want_cash": want_cash,
            "want_props": want_props,
            "status": "pending",
        }
        self.pending_trades.append(trade)
        self._add_event(f"💱 {from_name} proposed a trade to {to_name}")
        return self.get_full_state()

    def respond_trade(self, trade_id: str, response: str) -> Dict:
        trade = next((t for t in self.pending_trades if t["id"] == trade_id), None)
        if not trade:
            return self._err("Trade not found")
        if response == "accept":
            giver  = next(p for p in self.players if p.name == trade["from"])
            taker  = next(p for p in self.players if p.name == trade["to"])
            # Exchange cash
            giver.cash -= trade["offer_cash"]
            taker.cash += trade["offer_cash"]
            taker.cash -= trade["want_cash"]
            giver.cash += trade["want_cash"]
            # Exchange properties
            for pos in trade["offer_props"]:
                if pos in giver.properties:
                    giver.properties.remove(pos)
                    taker.properties.append(pos)
            for pos in trade["want_props"]:
                if pos in taker.properties:
                    taker.properties.remove(pos)
                    giver.properties.append(pos)
            trade["status"] = "accepted"
            self._add_event(f"✅ {taker.name} ACCEPTED trade from {giver.name}")
        else:
            trade["status"] = "rejected"
            self._add_event(f"❌ {trade['to']} rejected trade from {trade['from']}")
        return self.get_full_state()

    def add_chat(self, player_name: str, message: str):
        self.chat_messages.append({"player": player_name, "msg": message})
        if len(self.chat_messages) > 50:
            self.chat_messages = self.chat_messages[-50:]

    # ─────────────────────────────────────────────────────────────
    # Internal helpers
    # ─────────────────────────────────────────────────────────────

    def _cur(self) -> Player:
        return self.players[self.current_player_idx]

    def _add_event(self, msg: str):
        self.events.append(msg)
        if len(self.events) > 20:
            self.events = self.events[-20:]

    def _send_to_prison(self, player: Player):
        player.position    = 10
        player.in_prison   = True
        player.prison_turns= 0
        player.double_count= 0
        self._add_event(f"🚔 {player.name} goes to PRISON!")

    def _handle_landing(self, player: Player, space: Dict, dice_roll: int):
        stype = space.get("type")
        pos   = space["pos"]

        if stype in ("property", "airport", "utility"):
            owner = next((p for p in self.players if pos in p.properties), None)
            if owner is None:
                # Unowned → set pending buy decision
                self.pending_buy_pos       = pos
                self.current_player_action = "buy_decision"
                self._add_event(f"{player.name} landed on {space['name']} (${space.get('price',0)}) — Buy or Pass?")
            elif owner == player:
                self._add_event(f"{player.name} is on their own {space['name']}")
            else:
                # Pay rent (skip if owner in prison and setting enabled)
                if self.settings.get("no_rent_in_prison") and owner.in_prison:
                    self._add_event(f"{player.name} landed on {space['name']} — owner in prison, no rent")
                    return
                rent = self.board.calculate_rent(pos, self.players, dice_roll)
                if rent > 0:
                    paid = player.pay(rent)
                    owner.receive(rent)
                    self._add_event(f"💸 {player.name} paid ${rent} rent to {owner.name} for {space['name']}")
                    if not paid:
                        self._handle_bankruptcy(player, owner)

        elif stype == "tax":
            amt = space.get("amount", 0)
            if isinstance(amt, str) and "%" in amt:
                amt = int(player.cash * int(amt.replace("%", "")) / 100)
            else:
                amt = int(amt)
            self._add_event(f"🧾 {player.name} pays ${amt} tax")
            self.vacation_pool += amt
            paid = player.pay(amt)
            if not paid:
                self._handle_bankruptcy(player, None)

        elif stype == "treasure":
            if not self.treasure_deck:
                self.treasure_deck = list(TREASURE_CARDS) * 2
                random.shuffle(self.treasure_deck)
            text, amt = self.treasure_deck.pop()
            player.receive(amt)
            self._add_event(f"💎 {player.name}: {text} (+${amt})")

        elif stype == "surprise":
            if not self.surprise_deck:
                self.surprise_deck = list(SURPRISE_CARDS) * 2
                random.shuffle(self.surprise_deck)
            text, action = self.surprise_deck.pop()
            self._add_event(f"❓ {player.name}: {text}")
            self._execute_surprise(player, action, dice_roll)

        elif stype == "prison":
            self._add_event(f"{player.name} is just visiting prison")

        elif stype == "go_prison":
            self._send_to_prison(player)

        elif stype == "vacation":
            self._add_event(f"🌴 {player.name} is on Vacation!")
            if self.settings.get("vacation_cash") and self.vacation_pool > 0:
                player.receive(self.vacation_pool)
                self._add_event(f"{player.name} collected ${self.vacation_pool} from vacation pool!")
                self.vacation_pool = 0

    def _execute_surprise(self, player: Player, action: str, dice_roll: int):
        if action == "go_start":
            player.teleport(0, collect_start=False)
            player.cash += 200
        elif action == "go_prison":
            self._send_to_prison(player)
        elif action == "pay_50":
            self.vacation_pool += 50
            paid = player.pay(50)
            if not paid: self._handle_bankruptcy(player, None)
        elif action == "pay_100":
            self.vacation_pool += 100
            paid = player.pay(100)
            if not paid: self._handle_bankruptcy(player, None)
        elif action == "pay_75":
            self.vacation_pool += 75
            paid = player.pay(75)
            if not paid: self._handle_bankruptcy(player, None)
        elif action == "receive_50":
            player.receive(50)
        elif action == "go_airport":
            airports = sorted(AIRPORT_POSITIONS,
                              key=lambda a: (a - player.position) % 40)
            if airports:
                player.teleport(airports[0], collect_start=True)
        elif action == "collect_40":
            total = 0
            for other in self.players:
                if other != player and not other.is_bankrupt:
                    paid = min(40, max(0, other.cash))
                    other.cash -= paid
                    total += paid
            player.receive(total)

    def _handle_bankruptcy(self, player: Player, creditor: Optional[Player]):
        if player.is_bankrupt:
            return
        player.is_bankrupt = True
        self._add_event(f"💀 {player.name} is BANKRUPT!")
        if creditor:
            for pos in player.properties:
                creditor.properties.append(pos)
            creditor.cash += max(0, player.cash)
        player.properties = []
        player.cash       = 0
        active = [p for p in self.players if not p.is_bankrupt]
        if len(active) == 1:
            self.game_over  = True
            self.winner     = active[0].name
            self.phase      = "game_over"
            self._add_event(f"🏆 GAME OVER! {self.winner} WINS!")

    def _err(self, msg: str) -> Dict:
        return {"error": msg, **self.get_full_state()}

    # ─────────────────────────────────────────────────────────────
    # AI decision helper
    # ─────────────────────────────────────────────────────────────

    def ai_should_buy(self, player: Player, space: Dict) -> bool:
        price = space.get("price", 0)
        if player.cash - price < 200:
            return False
        group = space.get("group")
        if group:
            members = GROUP_MEMBERS.get(group, [])
            owned   = sum(1 for m in members if m in player.properties)
            if owned == len(members) - 1 and player.cash >= price:
                return True
        return player.cash > price + 300

    # ─────────────────────────────────────────────────────────────
    # State serialization
    # ─────────────────────────────────────────────────────────────

    def get_full_state(self) -> Dict[str, Any]:
        return {
            "phase":                  self.phase,
            "turn":                   self.turn,
            "current_player_idx":     self.current_player_idx,
            "current_player":         self._cur().name if self.players else None,
            "current_player_action":  self.current_player_action,
            "dice":                   self.dice,
            "last_roll":              self.last_roll,
            "pending_buy_pos":        self.pending_buy_pos,
            "pending_trades":         self.pending_trades,
            "players":                [p.to_dict() for p in self.players],
            "board":                  self.board.get_all_state(self.players),
            "events":                 self.events[-10:],
            "vacation_pool":          self.vacation_pool,
            "game_over":              self.game_over,
            "winner":                 self.winner,
            "settings":               self.settings,
            "chat_messages":          self.chat_messages[-30:],
        }
