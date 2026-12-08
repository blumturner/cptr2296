"""Pytest suite for dungeon.py.

Randomness is controlled by replacing dungeon.roll_d20 / roll_d6 / roll_loot
with scripted sequences. A scripted roller raises AssertionError if the game
rolls more often than expected, and ``assert_all_used`` catches the opposite.
"""

import copy

import pytest

import dungeon


# --------------------------------------------------------------------------
# Helpers and fixtures
# --------------------------------------------------------------------------

class ScriptedRolls:
    def __init__(self, monkeypatch, d20=(), d6=(), loot=()):
        self.queues = {"d20": list(d20), "d6": list(d6), "loot": list(loot)}
        monkeypatch.setattr(dungeon, "roll_d20", self._make("d20"))
        monkeypatch.setattr(dungeon, "roll_d6", self._make("d6"))
        monkeypatch.setattr(dungeon, "roll_loot", self._make("loot"))

    def _make(self, name):
        def roll():
            if not self.queues[name]:
                raise AssertionError(f"unexpected {name} roll")
            return self.queues[name].pop(0)
        return roll

    def assert_all_used(self):
        assert self.queues == {"d20": [], "d6": [], "loot": []}


@pytest.fixture
def game():
    return dungeon.create_game()


@pytest.fixture
def script(monkeypatch):
    def _script(d20=(), d6=(), loot=()):
        return ScriptedRolls(monkeypatch, d20, d6, loot)
    return _script


def go(game, room):
    game["location"] = room


def text(lines):
    return "\n".join(lines)


# --------------------------------------------------------------------------
# Initial state and layout
# --------------------------------------------------------------------------

def test_initial_state(game):
    assert game["health"] == 20
    assert game["inventory"] == []
    assert game["location"] == "Entrance"
    assert game["outcome"] is None
    assert game["enemies"]["Main Hall"]["name"] == "goblin"
    assert game["enemies"]["Main Hall"]["health"] == 8
    assert game["enemies"]["Crypt"]["name"] == "skeleton"
    assert game["enemies"]["Crypt"]["health"] == 10


def test_room_connections_match_spec():
    assert dungeon.ROOMS["Entrance"]["exits"] == {"north": "Main Hall"}
    assert dungeon.ROOMS["Main Hall"]["exits"] == {
        "south": "Entrance", "west": "Storage", "east": "Crypt", "north": "Exit"}
    assert set(dungeon.ROOMS) == {"Entrance", "Main Hall", "Storage", "Crypt", "Exit"}


def test_all_connections_work_in_both_directions():
    opposite = {"north": "south", "south": "north", "east": "west", "west": "east"}
    for room, data in dungeon.ROOMS.items():
        for direction, neighbor in data["exits"].items():
            back = dungeon.ROOMS[neighbor]["exits"].get(opposite[direction])
            assert back == room


# --------------------------------------------------------------------------
# Dice
# --------------------------------------------------------------------------

def test_dice_ranges():
    for _ in range(2000):
        assert 1 <= dungeon.roll_d20() <= 20
        assert 1 <= dungeon.roll_d6() <= 6
        assert 1 <= dungeon.roll_loot() <= 100


def test_dice_can_reach_both_ends():
    d20 = {dungeon.roll_d20() for _ in range(5000)}
    d6 = {dungeon.roll_d6() for _ in range(2000)}
    assert 1 in d20 and 20 in d20
    assert d6 == {1, 2, 3, 4, 5, 6}


# --------------------------------------------------------------------------
# Movement
# --------------------------------------------------------------------------

def test_valid_movement(game):
    out = dungeon.handle_command(game, "north")
    assert game["location"] == "Main Hall"
    assert "Main Hall" in text(out)


def test_invalid_direction_leaves_state_unchanged(game):
    before = copy.deepcopy(game)
    out = dungeon.handle_command(game, "south")
    assert game == before
    assert "can't go south" in text(out)


@pytest.mark.parametrize("direction,room", [
    ("west", "Storage"), ("east", "Crypt")])
def test_side_rooms_and_return(game, direction, room):
    go(game, "Main Hall")
    game["enemies"]["Main Hall"]["health"] = 0
    dungeon.handle_command(game, direction)
    assert game["location"] == room
    back = {"west": "east", "east": "west"}[direction]
    if room in game["enemies"]:
        game["enemies"][room]["health"] = 0
    dungeon.handle_command(game, back)
    assert game["location"] == "Main Hall"


def test_cannot_leave_room_with_living_enemy(game):
    go(game, "Main Hall")
    before = copy.deepcopy(game)
    for direction in ("south", "west", "east", "north"):
        out = dungeon.handle_command(game, direction)
        assert "blocks your way" in text(out)
        assert game == before


def test_cannot_leave_crypt_with_living_skeleton(game):
    go(game, "Crypt")
    out = dungeon.handle_command(game, "west")
    assert game["location"] == "Crypt"
    assert "skeleton" in text(out)


def test_can_leave_after_enemy_defeated(game):
    go(game, "Main Hall")
    game["enemies"]["Main Hall"]["health"] = 0
    dungeon.handle_command(game, "west")
    assert game["location"] == "Storage"


# --------------------------------------------------------------------------
# Look
# --------------------------------------------------------------------------

def test_look_in_entrance(game):
    before = copy.deepcopy(game)
    out = text(dungeon.handle_command(game, "look"))
    assert "Entrance" in out
    assert "Exits: north" in out
    assert "nothing of interest" in out
    assert game == before


def test_look_shows_living_enemy_and_exits(game):
    go(game, "Main Hall")
    out = text(dungeon.handle_command(game, "look"))
    assert "goblin" in out and "8 health" in out
    assert "Exits: north, south, east, west" in out


def test_look_shows_defeated_enemy(game):
    go(game, "Main Hall")
    game["enemies"]["Main Hall"]["health"] = 0
    out = text(dungeon.handle_command(game, "look"))
    assert "defeated goblin" in out


# --------------------------------------------------------------------------
# Attacks: hits, misses, boundaries
# --------------------------------------------------------------------------

def test_successful_attack_deals_damage(game, script):
    go(game, "Main Hall")
    # player hit (15), dmg 3; enemy miss (2)
    rolls = script(d20=[15, 2], d6=[3])
    out = text(dungeon.handle_command(game, "attack"))
    assert game["enemies"]["Main Hall"]["health"] == 5
    assert "deal 3 damage" in out
    assert game["health"] == 20
    rolls.assert_all_used()


def test_missed_attack_deals_no_damage_and_enemy_still_attacks(game, script):
    go(game, "Main Hall")
    # player miss (3); enemy hit (12), dmg 4
    rolls = script(d20=[3, 12], d6=[4])
    out = text(dungeon.handle_command(game, "attack"))
    assert game["enemies"]["Main Hall"]["health"] == 8
    assert game["health"] == 16
    assert "Miss" in out
    rolls.assert_all_used()


@pytest.mark.parametrize("roll,hits", [(1, False), (9, False), (10, True), (20, True)])
def test_player_attack_boundary(game, script, roll, hits):
    go(game, "Main Hall")
    d6 = [2] if hits else []
    rolls = script(d20=[roll, 1], d6=d6)  # enemy always misses with 1
    dungeon.handle_command(game, "attack")
    expected = 6 if hits else 8
    assert game["enemies"]["Main Hall"]["health"] == expected
    rolls.assert_all_used()


@pytest.mark.parametrize("damage", [1, 6])
def test_damage_range_boundaries(game, script, damage):
    go(game, "Main Hall")
    script(d20=[10, 1], d6=[damage])
    dungeon.handle_command(game, "attack")
    assert game["enemies"]["Main Hall"]["health"] == 8 - damage


# --------------------------------------------------------------------------
# Enemy attacks
# --------------------------------------------------------------------------

@pytest.mark.parametrize("roll,hits", [(9, False), (10, True)])
def test_enemy_attack_boundary(game, script, roll, hits):
    go(game, "Main Hall")
    d6 = [5] if hits else []
    rolls = script(d20=[1, roll], d6=d6)  # player misses
    dungeon.handle_command(game, "attack")
    assert game["health"] == (15 if hits else 20)
    rolls.assert_all_used()


def test_enemy_does_not_attack_when_killed(game, script):
    go(game, "Main Hall")
    game["enemies"]["Main Hall"]["health"] = 3
    # only one d20 roll is scripted: a second would raise
    rolls = script(d20=[18], d6=[6], loot=[99])
    dungeon.handle_command(game, "attack")
    assert game["health"] == 20
    rolls.assert_all_used()


def test_player_health_never_below_zero(game, script):
    go(game, "Main Hall")
    game["health"] = 2
    script(d20=[1, 20], d6=[6])
    dungeon.handle_command(game, "attack")
    assert game["health"] == 0


def test_enemy_health_never_below_zero(game, script):
    go(game, "Main Hall")
    game["enemies"]["Main Hall"]["health"] = 1
    script(d20=[20], d6=[6], loot=[100])
    dungeon.handle_command(game, "attack")
    assert game["enemies"]["Main Hall"]["health"] == 0


# --------------------------------------------------------------------------
# Enemy defeat and loot
# --------------------------------------------------------------------------

def test_goblin_defeat_with_loot(game, script):
    go(game, "Main Hall")
    game["enemies"]["Main Hall"]["health"] = 2
    rolls = script(d20=[12], d6=[4], loot=[50])  # 50 is the success boundary
    out = text(dungeon.handle_command(game, "attack"))
    assert game["inventory"] == ["gold coin"]
    assert "defeated the goblin" in out
    rolls.assert_all_used()


def test_goblin_defeat_without_loot(game, script):
    go(game, "Main Hall")
    game["enemies"]["Main Hall"]["health"] = 2
    rolls = script(d20=[12], d6=[4], loot=[51])  # 51 is the failure boundary
    out = text(dungeon.handle_command(game, "attack"))
    assert game["inventory"] == []
    assert "dropped nothing" in out
    rolls.assert_all_used()


def test_skeleton_drops_silver_ring(game, script):
    go(game, "Crypt")
    game["enemies"]["Crypt"]["health"] = 1
    script(d20=[10], d6=[1], loot=[1])
    dungeon.handle_command(game, "attack")
    assert game["inventory"] == ["silver ring"]


def test_skeleton_no_loot(game, script):
    go(game, "Crypt")
    game["enemies"]["Crypt"]["health"] = 1
    script(d20=[10], d6=[1], loot=[100])
    dungeon.handle_command(game, "attack")
    assert game["inventory"] == []


def test_defeated_enemy_cannot_be_attacked_or_drop_loot_again(game, script):
    go(game, "Main Hall")
    game["enemies"]["Main Hall"]["health"] = 1
    rolls = script(d20=[10], d6=[1], loot=[1])
    dungeon.handle_command(game, "attack")
    rolls.assert_all_used()

    before = copy.deepcopy(game)
    out = text(dungeon.handle_command(game, "attack"))  # any roll would raise
    assert "nothing here to attack" in out
    assert game == before
    assert game["inventory"] == ["gold coin"]


def test_defeated_enemy_does_not_respawn(game, script):
    go(game, "Main Hall")
    game["enemies"]["Main Hall"]["health"] = 1
    script(d20=[10], d6=[1], loot=[100])
    dungeon.handle_command(game, "attack")
    dungeon.handle_command(game, "west")
    dungeon.handle_command(game, "east")
    assert game["location"] == "Main Hall"
    assert dungeon.get_living_enemy(game) is None


def test_attack_in_empty_room_changes_nothing(game):
    before = copy.deepcopy(game)
    out = text(dungeon.handle_command(game, "attack"))  # no rolls allowed
    assert "nothing here to attack" in out
    assert game == before


# --------------------------------------------------------------------------
# Defeat, victory, quit
# --------------------------------------------------------------------------

def test_player_defeat(game, script):
    go(game, "Main Hall")
    game["health"] = 3
    script(d20=[1, 15], d6=[3])
    out = text(dungeon.handle_command(game, "attack"))
    assert game["health"] == 0
    assert game["outcome"] == "lost"
    assert "GAME OVER" in out


def test_commands_ignored_after_defeat(game, script):
    go(game, "Main Hall")
    game["health"] = 1
    script(d20=[1, 20], d6=[6])
    dungeon.handle_command(game, "attack")
    before = copy.deepcopy(game)
    out = text(dungeon.handle_command(game, "attack"))
    assert "game is over" in out
    assert game == before


def test_victory_by_reaching_exit(game):
    go(game, "Main Hall")
    game["enemies"]["Main Hall"]["health"] = 0
    out = text(dungeon.handle_command(game, "north"))
    assert game["location"] == "Exit"
    assert game["outcome"] == "won"
    assert game["health"] > 0
    assert "VICTORY" in out


def test_full_playthrough(game, script):
    rolls = script(d20=[10, 1, 10], d6=[4, 4], loot=[10])
    dungeon.handle_command(game, "north")
    dungeon.handle_command(game, "attack")   # goblin 8 -> 4, enemy misses
    dungeon.handle_command(game, "attack")   # goblin dies, loot
    assert game["inventory"] == ["gold coin"]
    dungeon.handle_command(game, "north")
    assert game["outcome"] == "won"
    rolls.assert_all_used()


def test_quit(game):
    out = text(dungeon.handle_command(game, "quit"))
    assert game["outcome"] == "quit"
    assert "Goodbye" in out


# --------------------------------------------------------------------------
# Input handling
# --------------------------------------------------------------------------

@pytest.mark.parametrize("raw", ["", "   ", "\t", "\n"])
def test_empty_input(game, raw):
    before = copy.deepcopy(game)
    out = text(dungeon.handle_command(game, raw))
    assert "Please enter a command" in out
    assert game == before


@pytest.mark.parametrize("raw", ["dance", "north east", "go north", "attack!", "12345", "\x1b[A"])
def test_invalid_commands(game, raw):
    before = copy.deepcopy(game)
    out = text(dungeon.handle_command(game, raw))
    assert "Unknown command" in out
    assert game == before


@pytest.mark.parametrize("raw", ["NORTH", "  north  ", "NoRtH", "\tnorth\n"])
def test_case_and_whitespace_insensitive(game, raw):
    dungeon.handle_command(game, raw)
    assert game["location"] == "Main Hall"


def test_attack_command_is_case_insensitive(game, script):
    go(game, "Main Hall")
    script(d20=[1, 1])
    dungeon.handle_command(game, "  ATTACK ")


def test_only_attack_triggers_combat(game, script):
    go(game, "Main Hall")
    rolls = script()  # any roll raises
    for cmd in ["look", "status", "inventory", "help", "", "bogus", "south", "west"]:
        dungeon.handle_command(game, cmd)
    rolls.assert_all_used()
    assert game["health"] == 20
    assert game["enemies"]["Main Hall"]["health"] == 8


def test_normalize_and_validate_helpers():
    assert dungeon.normalize_command("  LoOk ") == "look"
    assert dungeon.is_valid_command("look")
    assert not dungeon.is_valid_command("")
    assert not dungeon.is_valid_command("Look")  # must be normalized first


# --------------------------------------------------------------------------
# Player information
# --------------------------------------------------------------------------

def test_status(game):
    out = text(dungeon.handle_command(game, "status"))
    assert "Health: 20/20" in out
    assert "Location: Entrance" in out


def test_status_reflects_changes(game):
    game["health"] = 7
    go(game, "Crypt")
    out = text(dungeon.handle_command(game, "status"))
    assert "Health: 7/20" in out
    assert "Location: Crypt" in out


def test_inventory_empty_and_filled(game):
    assert "empty" in text(dungeon.handle_command(game, "inventory"))
    game["inventory"] = ["gold coin", "silver ring"]
    out = text(dungeon.handle_command(game, "inventory"))
    assert "gold coin" in out and "silver ring" in out


def test_help_lists_all_commands(game):
    out = text(dungeon.handle_command(game, "help"))
    for cmd in dungeon.COMMANDS:
        assert cmd in out


# --------------------------------------------------------------------------
# Game loop
# --------------------------------------------------------------------------

def run_loop(inputs):
    state = dungeon.create_game()
    feed = iter(inputs)
    out = []
    dungeon.game_loop(state, input_fn=lambda _prompt: next(feed), output_fn=out.append)
    return state, out


def test_game_loop_quit():
    state, out = run_loop(["look", "quit"])
    assert state["outcome"] == "quit"
    assert any("Goodbye" in line for line in out)


def test_game_loop_survives_bad_input_then_quits():
    state, _ = run_loop(["", "???", "south", "  QUIT "])
    assert state["outcome"] == "quit"
    assert state["location"] == "Entrance"


def test_game_loop_handles_eof_as_quit():
    state = dungeon.create_game()

    def raise_eof(_prompt):
        raise EOFError

    dungeon.game_loop(state, input_fn=raise_eof, output_fn=lambda _l: None)
    assert state["outcome"] == "quit"


def test_game_loop_handles_ctrl_c_as_quit():
    state = dungeon.create_game()

    def raise_interrupt(_prompt):
        raise KeyboardInterrupt

    dungeon.game_loop(state, input_fn=raise_interrupt, output_fn=lambda _l: None)
    assert state["outcome"] == "quit"
