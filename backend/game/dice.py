import random

def roll_dice():
    """Roll two dice, return (die1, die2, total, is_double)."""
    d1 = random.randint(1, 6)
    d2 = random.randint(1, 6)
    return d1, d2, d1 + d2, d1 == d2
