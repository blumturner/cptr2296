"""A small text-based dungeon adventure inspired by Dungeons & Dragons.

Run with:  python dungeon.py

Design notes
------------
* Game state is a plain dict created by ``create_game()``.
* ``handle_command(state, raw)`` processes one line of input and returns a list
  of message strings. It does no printing and no input, so it is easy to test.
* All randomness goes through three tiny functions: ``roll_d20``, ``roll_d6``
  and ``roll_loot``. Tests replace them to control outcomes.
* Only the Python standard library is used.
"""

import random

# --------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------

PLAYER_START_HEALTH = 20
HIT_THRESHOLD = 10      # an attack hits on a d20 roll of 10 or higher
LOOT_THRESHOLD = 50     # loot drops on a 1-100 roll of 50 or lower

DIRECTIONS = ("north", "south", "east", "west")
COMMANDS = DIRECTIONS + ("look", "attack", "inventory", "status", "help", "quit")

ROOMS = {
    "Entrance": {
        "description": "A damp stone chamber. Torchlight flickers on the walls.",
        "exits": {"north": "Main Hall"},
    },
    "Main Hall": {
        "description": "A vast hall with cracked pillars and a high vaulted ceiling.",
        "exits": {
            "south": "Entrance",
            "west": "Storage",
            "east": "Crypt",
            "north": "Exit",
        },
    },
    "Storage": {
        "description": "A cramped room of splintered crates and empty barrels.",
        "exits": {"east": "Main Hall"},
    },
    "Crypt": {
        "description": "A cold, silent burial chamber lined with stone coffins.",
        "exits": {"west": "Main Hall"},
    },
    "Exit": {
        "description": "Daylight spills through an open archway. Freedom!",
        "exits": {"south": "Main Hall"},
    },
}

HELP_TEXT = [
    "Commands:",
    "  north, south, east, west - move between rooms",
    "  look      - describe the current room",
    "  attack    - attack an enemy in the room",
    "  inventory - show collected loot",
    "  status    - show your health and location",
    "  help      - show this list",
    "  quit      - exit the game",
]


# --------------------------------------------------------------------------
# Dice and loot rolls (replace these in tests to control randomness)
# --------------------------------------------------------------------------

def roll_d20():
    """Roll a twenty-sided die (1-20)."""
    return random.randint(1, 20)


def roll_d6():
    """Roll a six-sided die (1-6)."""
    return random.randint(1, 6)


def roll_loot():
    """Roll the loot die (1-100)."""
    return random.randint(1, 100)


# --------------------------------------------------------------------------
# Game state
# --------------------------------------------------------------------------

def make_enemy(name, health, loot):
    """Create an enemy that drops ``loot`` if the loot roll succeeds."""
    return {"name": name, "health": health, "loot": loot}


def create_game():
    """Create a fresh game state."""
    return {
        "health": PLAYER_START_HEALTH,
        "inventory": [],
        "location": "Entrance",
        "enemies": {
            "Main Hall": make_enemy("goblin", 8, "gold coin"),
            "Crypt": make_enemy("skeleton", 10, "silver ring"),
        },
        "outcome": None,  # None while playing, else "won", "lost" or "quit"
    }


def is_alive(enemy):
    """Return True if the enemy still has health."""
    return enemy["health"] > 0


def get_living_enemy(state):
    """Return the living enemy in the player's room, or None."""
    enemy = state["enemies"].get(state["location"])
    if enemy is not None and is_alive(enemy):
        return enemy
    return None


# --------------------------------------------------------------------------
# Input validation
# --------------------------------------------------------------------------

def normalize_command(raw):
    """Strip whitespace and lowercase the input."""
    return str(raw).strip().lower()


def is_valid_command(command):
    """Return True if ``command`` (already normalized) is a known command."""
    return command in COMMANDS


# --------------------------------------------------------------------------
# Room handling
# --------------------------------------------------------------------------

def describe_room(state):
    """Return lines describing the current room, its contents and exits."""
    name = state["location"]
    room = ROOMS[name]
    enemy = state["enemies"].get(name)

    lines = [f"== {name} ==", room["description"]]
    if enemy is None:
        lines.append("Contents: nothing of interest.")
    elif is_alive(enemy):
        lines.append(
            f"Contents: a {enemy['name']} ({enemy['health']} health) blocks the way!"
        )
    else:
        lines.append(f"Contents: the defeated {enemy['name']} lies here.")

    exits = ", ".join(d for d in DIRECTIONS if d in room["exits"])
    lines.append(f"Exits: {exits}")
    return lines


# --------------------------------------------------------------------------
# Movement
# --------------------------------------------------------------------------

def move(state, direction):
    """Try to move the player. Returns a list of message lines."""
    destination = ROOMS[state["location"]]["exits"].get(direction)
    if destination is None:
        return [f"You can't go {direction} from here."]

    enemy = get_living_enemy(state)
    if enemy is not None:
        return [f"The {enemy['name']} blocks your way! Defeat it before leaving."]

    state["location"] = destination
    lines = [f"You walk {direction}."] + describe_room(state)

    if destination == "Exit" and state["health"] > 0:
        state["outcome"] = "won"
        lines.append("You escaped the dungeon alive. VICTORY!")
    return lines


# --------------------------------------------------------------------------
# Combat
# --------------------------------------------------------------------------

def is_hit(roll):
    """An attack hits on a d20 roll of HIT_THRESHOLD or higher."""
    return roll >= HIT_THRESHOLD


def try_loot_drop(enemy):
    """Roll for loot. Returns (roll, item) where item is None if no drop."""
    roll = roll_loot()
    item = enemy["loot"] if roll <= LOOT_THRESHOLD else None
    return roll, item


def player_attack(enemy):
    """Resolve the player's attack on ``enemy``. Returns message lines."""
    roll = roll_d20()
    lines = [f"You swing at the {enemy['name']} and roll {roll} on the d20."]
    if is_hit(roll):
        damage = roll_d6()
        enemy["health"] = max(0, enemy["health"] - damage)
        lines.append(f"Hit! You roll {damage} on the d6 and deal {damage} damage.")
        lines.append(f"The {enemy['name']} has {enemy['health']} health left.")
    else:
        lines.append("Miss! Your attack does no damage.")
    return lines


def resolve_enemy_defeat(state, enemy):
    """Handle a freshly defeated enemy, including its one loot roll."""
    lines = [f"You defeated the {enemy['name']}!"]
    roll, item = try_loot_drop(enemy)
    lines.append(f"Loot roll: {roll} (need {LOOT_THRESHOLD} or lower).")
    if item is None:
        lines.append(f"The {enemy['name']} dropped nothing.")
    else:
        state["inventory"].append(item)
        lines.append(f"The {enemy['name']} dropped a {item}! Added to your inventory.")
    return lines


def enemy_attack(state, enemy):
    """Resolve the enemy's counterattack. Returns message lines."""
    roll = roll_d20()
    lines = [f"The {enemy['name']} attacks and rolls {roll} on the d20."]
    if is_hit(roll):
        damage = roll_d6()
        state["health"] = max(0, state["health"] - damage)
        lines.append(f"It hits! You take {damage} damage.")
    else:
        lines.append("It misses!")
    lines.append(f"You have {state['health']} health remaining.")
    if state["health"] == 0:
        state["outcome"] = "lost"
        lines.append(f"The {enemy['name']} strikes you down. GAME OVER.")
    return lines


def attack(state):
    """Run one combat turn: player attacks, then the enemy if still alive."""
    enemy = get_living_enemy(state)
    if enemy is None:
        return ["There is nothing here to attack."]

    lines = player_attack(enemy)
    if is_alive(enemy):
        lines += enemy_attack(state, enemy)
    else:
        lines += resolve_enemy_defeat(state, enemy)
    return lines


# --------------------------------------------------------------------------
# Information commands
# --------------------------------------------------------------------------

def show_inventory(state):
    """Return lines listing the player's collected loot."""
    if not state["inventory"]:
        return ["Your inventory is empty."]
    return ["Inventory: " + ", ".join(state["inventory"])]


def show_status(state):
    """Return lines showing the player's health and location."""
    return [f"Health: {state['health']}/{PLAYER_START_HEALTH}",
            f"Location: {state['location']}"]


def quit_game(state):
    """Mark the game as quit and return a farewell message."""
    state["outcome"] = "quit"
    return ["You leave the dungeon. Goodbye!"]


# --------------------------------------------------------------------------
# Command handling and main loop
# --------------------------------------------------------------------------

def handle_command(state, raw):
    """Process one line of player input. Returns a list of message lines."""
    if state["outcome"] is not None:
        return ["The game is over."]

    command = normalize_command(raw)
    if not command:
        return ["Please enter a command. Type 'help' for a list."]
    if not is_valid_command(command):
        return [f"Unknown command {command[:30]!r}. Type 'help' for a list."]

    if command in DIRECTIONS:
        return move(state, command)
    if command == "look":
        return describe_room(state)
    if command == "attack":
        return attack(state)
    if command == "inventory":
        return show_inventory(state)
    if command == "status":
        return show_status(state)
    if command == "help":
        return list(HELP_TEXT)
    return quit_game(state)  # "quit"


def game_loop(state, input_fn=input, output_fn=print):
    """Read commands until the game ends. I/O functions are injectable."""
    while state["outcome"] is None:
        try:
            raw = input_fn("> ")
        except (EOFError, KeyboardInterrupt):
            raw = "quit"
        for line in handle_command(state, raw):
            output_fn(line)


def main():
    """Start a new game and run it in the terminal."""
    state = create_game()
    print("Welcome to the Dungeon! Find the exit and escape alive.")
    print("Type 'help' for commands.\n")
    for line in describe_room(state):
        print(line)
    game_loop(state)


if __name__ == "__main__":
    main()
