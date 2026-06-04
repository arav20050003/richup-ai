from typing import List, Dict, Any, Optional

PLAYER_COLORS = ["#ff5722", "#2196f3", "#4caf50", "#9c27b0"]
PLAYER_AVATARS = ["🦙", "🤖", "🐉", "🌪️"]

class Player:
    def __init__(self, name: str, model_id: str, color: str, avatar: str, starting_cash: int = 1500, is_host: bool = False):
        self.name        = name
        self.model_id    = model_id
        self.color       = color
        self.avatar      = avatar
        self.cash        = starting_cash
        self.position    = 0
        self.properties: List[int] = []
        self.in_prison   = False
        self.prison_turns= 0
        self.is_bankrupt = False
        self.houses: Dict[int, int]  = {}
        self.hotels: Dict[int, bool] = {}
        self.mortgaged: Dict[int, bool] = {}
        self.double_count= 0
        self.is_host     = is_host

    def move(self, steps: int) -> bool:
        old = self.position
        self.position = (self.position + steps) % 40
        passed = (self.position < old) or (old == 0 and steps > 0 and self.position > 0)
        if passed:
            self.cash += 200
        return passed

    def teleport(self, pos: int, collect_start: bool = False):
        old = self.position
        self.position = pos
        if collect_start and pos < old and pos != 10:
            self.cash += 200

    def pay(self, amount: int) -> bool:
        self.cash -= amount
        return self.cash >= 0

    def receive(self, amount: int):
        self.cash += amount

    def buy_property(self, pos: int, price: int):
        self.cash -= price
        if pos not in self.properties:
            self.properties.append(pos)

    def mortgage(self, pos: int, value: int):
        if pos in self.properties and not self.mortgaged.get(pos, False):
            self.mortgaged[pos] = True
            self.cash += value // 2

    def net_worth(self) -> int:
        from game.board import BOARD_SPACES
        sm = {s["pos"]: s for s in BOARD_SPACES}
        w = self.cash
        for pos in self.properties:
            sp = sm.get(pos, {})
            price = sp.get("price", 0)
            w += price // 2 if self.mortgaged.get(pos, False) else price
            hcost = price // 2
            w += self.houses.get(pos, 0) * hcost
            if self.hotels.get(pos, False):
                w += hcost * 4
        return w

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "model_id": self.model_id,
            "color": self.color,
            "avatar": self.avatar,
            "cash": self.cash,
            "position": self.position,
            "properties": self.properties,
            "in_prison": self.in_prison,
            "prison_turns": self.prison_turns,
            "is_bankrupt": self.is_bankrupt,
            "houses": {str(k): v for k, v in self.houses.items()},
            "hotels": {str(k): v for k, v in self.hotels.items()},
            "mortgaged": {str(k): v for k, v in self.mortgaged.items()},
            "net_worth": self.net_worth(),
            "is_host": self.is_host,
            "double_count": self.double_count,
        }
