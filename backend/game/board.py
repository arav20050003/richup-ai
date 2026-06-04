from typing import List, Dict, Any, Optional

BOARD_SPACES = [
    {"pos": 0,  "type": "start",    "name": "Start",         "icon": "🏁"},
    {"pos": 1,  "type": "property", "name": "Salvador",      "group": "Brazil",   "price": 120, "base_rent": 60,  "icon": "🇧🇷"},
    {"pos": 2,  "type": "treasure", "name": "Treasure",      "icon": "💎"},
    {"pos": 3,  "type": "property", "name": "Rio",           "group": "Brazil",   "price": 120, "base_rent": 60,  "icon": "🇧🇷"},
    {"pos": 4,  "type": "tax",      "name": "Earnings Tax",  "amount": "10%",     "icon": "💸"},
    {"pos": 5,  "type": "airport",  "name": "TLV Airport",   "price": 200, "base_rent": 50,     "icon": "✈️"},
    {"pos": 6,  "type": "property", "name": "Tel Aviv",      "group": "Israel",   "price": 200, "base_rent": 100, "icon": "🇮🇱"},
    {"pos": 7,  "type": "surprise", "name": "Surprise",      "icon": "❓"},
    {"pos": 8,  "type": "property", "name": "Haifa",         "group": "Israel",   "price": 200, "base_rent": 100, "icon": "🇮🇱"},
    {"pos": 9,  "type": "property", "name": "Jerusalem",     "group": "Israel",   "price": 240, "base_rent": 120, "icon": "🇮🇱"},
    {"pos": 10, "type": "prison",   "name": "Prison",        "icon": "🔒"},
    {"pos": 11, "type": "property", "name": "Venice",        "group": "Italy",    "price": 280, "base_rent": 140, "icon": "🇮🇹"},
    {"pos": 12, "type": "utility",  "name": "Electric Co.",  "price": 150, "base_rent": 0,      "icon": "⚡"},
    {"pos": 13, "type": "property", "name": "Milan",         "group": "Italy",    "price": 280, "base_rent": 140, "icon": "🇮🇹"},
    {"pos": 14, "type": "property", "name": "Rome",          "group": "Italy",    "price": 320, "base_rent": 160, "icon": "🇮🇹"},
    {"pos": 15, "type": "airport",  "name": "MUC Airport",   "price": 200, "base_rent": 50,     "icon": "✈️"},
    {"pos": 16, "type": "property", "name": "Frankfurt",     "group": "Germany",  "price": 360, "base_rent": 180, "icon": "🇩🇪"},
    {"pos": 17, "type": "treasure", "name": "Treasure",      "icon": "💎"},
    {"pos": 18, "type": "property", "name": "Munich",        "group": "Germany",  "price": 360, "base_rent": 180, "icon": "🇩🇪"},
    {"pos": 19, "type": "property", "name": "Berlin",        "group": "Germany",  "price": 400, "base_rent": 200, "icon": "🇩🇪"},
    {"pos": 20, "type": "vacation", "name": "Vacation",      "icon": "🌴"},
    {"pos": 21, "type": "property", "name": "Shenzhen",      "group": "China",    "price": 440, "base_rent": 220, "icon": "🇨🇳"},
    {"pos": 22, "type": "surprise", "name": "Surprise",      "icon": "❓"},
    {"pos": 23, "type": "property", "name": "Beijing",       "group": "China",    "price": 440, "base_rent": 220, "icon": "🇨🇳"},
    {"pos": 24, "type": "property", "name": "Shanghai",      "group": "China",    "price": 480, "base_rent": 240, "icon": "🇨🇳"},
    {"pos": 25, "type": "airport",  "name": "CDG Airport",   "price": 200, "base_rent": 50,     "icon": "✈️"},
    {"pos": 26, "type": "property", "name": "Lyon",          "group": "France",   "price": 520, "base_rent": 260, "icon": "🇫🇷"},
    {"pos": 27, "type": "property", "name": "Toulouse",      "group": "France",   "price": 520, "base_rent": 260, "icon": "🇫🇷"},
    {"pos": 28, "type": "utility",  "name": "Water Co.",     "price": 150, "base_rent": 0,      "icon": "🚰"},
    {"pos": 29, "type": "property", "name": "Paris",         "group": "France",   "price": 560, "base_rent": 280, "icon": "🇫🇷"},
    {"pos": 30, "type": "go_prison","name": "Go to Prison",  "icon": "☠️"},
    {"pos": 31, "type": "property", "name": "Liverpool",     "group": "UK",       "price": 600, "base_rent": 300, "icon": "🇬🇧"},
    {"pos": 32, "type": "property", "name": "Manchester",    "group": "UK",       "price": 600, "base_rent": 300, "icon": "🇬🇧"},
    {"pos": 33, "type": "treasure", "name": "Treasure",      "icon": "💎"},
    {"pos": 34, "type": "property", "name": "London",        "group": "UK",       "price": 640, "base_rent": 320, "icon": "🇬🇧"},
    {"pos": 35, "type": "airport",  "name": "JFK Airport",   "price": 200, "base_rent": 50,     "icon": "✈️"},
    {"pos": 36, "type": "surprise", "name": "Surprise",      "icon": "❓"},
    {"pos": 37, "type": "property", "name": "San Francisco", "group": "USA",      "price": 700, "base_rent": 350, "icon": "🇺🇸"},
    {"pos": 38, "type": "tax",      "name": "Premium Tax",   "amount": 75,        "icon": "🔄"},
    {"pos": 39, "type": "property", "name": "New York",      "group": "USA",      "price": 800, "base_rent": 400, "icon": "🇺🇸"},
]

GROUP_COLORS = {
    "Brazil":  "#4caf50",
    "Israel":  "#7986cb",
    "Italy":   "#e53935",
    "Germany": "#424242",
    "China":   "#e53935",
    "France":  "#1e88e5",
    "UK":      "#8e24aa",
    "USA":     "#f4511e",
}

GROUP_BG_COLORS = {
    "Brazil":  "rgba(76,175,80,0.18)",
    "Israel":  "rgba(121,134,203,0.18)",
    "Italy":   "rgba(229,57,53,0.18)",
    "Germany": "rgba(66,66,66,0.30)",
    "China":   "rgba(229,57,53,0.18)",
    "France":  "rgba(30,136,229,0.18)",
    "UK":      "rgba(142,36,170,0.18)",
    "USA":     "rgba(244,81,30,0.18)",
}

GROUP_MEMBERS: Dict[str, List[int]] = {}
for _s in BOARD_SPACES:
    if _s.get("group"):
        GROUP_MEMBERS.setdefault(_s["group"], []).append(_s["pos"])

AIRPORT_POSITIONS = [s["pos"] for s in BOARD_SPACES if s["type"] == "airport"]
UTILITY_POSITIONS = [s["pos"] for s in BOARD_SPACES if s["type"] == "utility"]


class Board:
    def __init__(self):
        self.spaces = {s["pos"]: dict(s) for s in BOARD_SPACES}

    def get_space(self, pos: int) -> Dict[str, Any]:
        return self.spaces.get(pos % 40, {})

    def is_full_group_owned(self, group: str, players: List) -> Optional[object]:
        members = GROUP_MEMBERS.get(group, [])
        if not members:
            return None
        for p in players:
            if all(m in p.properties for m in members):
                return p
        return None

    def calculate_rent(self, pos: int, players: List, dice_roll: int = 7) -> int:
        space = self.get_space(pos)
        owner = next((p for p in players if pos in p.properties), None)
        if not owner or owner.mortgaged.get(pos, False):
            return 0
        base = space.get("base_rent", 0)
        stype = space.get("type")
        if stype == "airport":
            return 50 * sum(1 for ap in AIRPORT_POSITIONS if ap in owner.properties)
        if stype == "utility":
            owned = sum(1 for ut in UTILITY_POSITIONS if ut in owner.properties)
            return (10 if owned == 2 else 4) * dice_roll
        if stype == "property":
            hotel = owner.hotels.get(pos, False)
            houses = owner.houses.get(pos, 0)
            if hotel:
                return base * 12
            if houses == 3:
                return base * 8
            if houses == 2:
                return base * 5
            if houses == 1:
                return base * 3
            if self.is_full_group_owned(space.get("group"), players):
                return base * 2
            return base
        return 0

    def get_all_state(self, players: List) -> List[Dict[str, Any]]:
        owner_map = {}
        for p in players:
            for pos in p.properties:
                owner_map[pos] = p
        result = []
        for pos in range(40):
            sp = dict(self.spaces[pos])
            owner = owner_map.get(pos)
            sp["owner"]        = owner.name if owner else None
            sp["owner_color"]  = owner.color if owner else None
            sp["owner_idx"]    = players.index(owner) if owner else None
            sp["houses"]       = owner.houses.get(pos, 0) if owner else 0
            sp["hotel"]        = owner.hotels.get(pos, False) if owner else False
            sp["mortgaged"]    = owner.mortgaged.get(pos, False) if owner else False
            sp["group_color"]  = GROUP_COLORS.get(sp.get("group"), None)
            sp["group_bg"]     = GROUP_BG_COLORS.get(sp.get("group"), None)
            result.append(sp)
        return result
