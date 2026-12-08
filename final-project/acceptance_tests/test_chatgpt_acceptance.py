import sys
from pathlib import Path
from copy import deepcopy
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'chatgpt_version' / 'original'))
import dungeon as d


def hall():
    game = d.Game()
    d.handle_command(game, 'north')
    return game


def rolls(monkeypatch, values):
    mock = Mock(side_effect=values)
    monkeypatch.setattr(d, 'roll_dice', mock)
    return mock


def test_01_valid_movement(capsys):
    game = d.Game()
    d.handle_command(game, ' NORTH ')
    assert game.location == 'Main Hall'
    assert 'Main Hall' in capsys.readouterr().out


def test_02_invalid_movement(capsys):
    game = d.Game()
    before = deepcopy(game)
    d.handle_command(game, 'west')
    assert game == before
    assert 'cannot' in capsys.readouterr().out.lower()


def test_03_room_inspection(capsys):
    game = hall()
    capsys.readouterr()
    before = deepcopy(game)
    d.handle_command(game, 'look')
    output = capsys.readouterr().out.lower()
    for word in ['main hall', 'goblin', '8', 'north', 'south', 'east', 'west']:
        assert word in output
    assert game == before


def test_04_dice_ranges(monkeypatch):
    for sides in (20, 6):
        for value in (1, sides):
            rng = Mock(return_value=value)
            monkeypatch.setattr(d.random, 'randint', rng)
            assert d.roll_dice(sides) == value
            rng.assert_called_once_with(1, sides)

def test_05_successful_attack(monkeypatch):
    game = hall()
    rolls(monkeypatch, [15, 4, 5])
    d.handle_command(game, 'attack')
    assert game.rooms['Main Hall'].enemy.health == 4
    assert game.health == 20
def test_06_missed_attack(monkeypatch):
    game = hall()
    rolls(monkeypatch, [5, 5])
    d.handle_command(game, 'attack')
    assert game.rooms['Main Hall'].enemy.health == 8


def test_07_attack_boundary(monkeypatch):
    game = hall()
    rolls(monkeypatch, [10, 1, 5])
    d.handle_command(game, 'attack')
    assert game.rooms['Main Hall'].enemy.health == 7


def test_08_enemy_attack(monkeypatch):
    game = hall()
    rolls(monkeypatch, [5, 15, 3])
    d.handle_command(game, 'attack')
    assert game.health == 17


def defeat_goblin(game, monkeypatch, loot):
    rolls(monkeypatch, [15, 4, 5, 15, 4])
    monkeypatch.setattr(d, 'roll_loot', Mock(return_value=loot))
    d.handle_command(game, 'attack')
    d.handle_command(game, 'attack')
    assert game.rooms['Main Hall'].enemy.health == 0


def test_09_successful_loot(monkeypatch):
    game = hall()
    defeat_goblin(game, monkeypatch, 50)
    assert game.inventory == ['gold coin']


def test_10_unsuccessful_loot(monkeypatch):
    game = hall()
    defeat_goblin(game, monkeypatch, 51)
    assert game.inventory == []


def test_11_invalid_input(capsys):
    game = hall()
    before = deepcopy(game)
    capsys.readouterr()
    d.handle_command(game, 'abc')
    assert game == before
    assert 'invalid' in capsys.readouterr().out.lower()


def test_12_empty_input(capsys):
    game = d.Game()
    before = deepcopy(game)
    d.handle_command(game, '')
    assert game == before
    assert capsys.readouterr().out
    d.handle_command(game, 'north')
    assert game.location == 'Main Hall'


def test_13_restricted_movement(monkeypatch):
    game = hall()
    before = deepcopy(game)
    dice = rolls(monkeypatch, [])
    for direction in ['north', 'south', 'east', 'west']:
        d.handle_command(game, direction)
        assert game == before
    dice.assert_not_called()


def test_14_player_defeat(monkeypatch, capsys):
    game = hall()
    game.health = 2
    rolls(monkeypatch, [5, 15, 6])
    d.handle_command(game, 'attack')
    assert game.health == 0
    assert game.outcome == 'lost'
    assert 'defeat' in capsys.readouterr().out.lower()
    before = deepcopy(game)
    d.handle_command(game, 'attack')
    assert game == before


def test_15_enemy_defeat(monkeypatch):
    game = hall()
    defeat_goblin(game, monkeypatch, 50)
    assert game.health == 20
    d.handle_command(game, 'attack')
    d.handle_command(game, 'south')
    d.handle_command(game, 'north')
    d.handle_command(game, 'attack')
    assert game.rooms['Main Hall'].enemy.health == 0
    assert game.inventory == ['gold coin']
    assert game.health == 20
    d.roll_loot.assert_called_once_with()


def test_16_victory(monkeypatch, capsys):
    game = hall()
    defeat_goblin(game, monkeypatch, 51)
    d.handle_command(game, 'north')
    assert game.location == 'Exit'
    assert game.health > 0
    assert game.outcome == 'won'
    assert 'victory' in capsys.readouterr().out.lower()


def test_17_quit(monkeypatch):
    monkeypatch.setattr('builtins.input', Mock(side_effect=['quit']))
    game = d.main()
    assert game.outcome == 'quit'


def test_18_player_information(monkeypatch, capsys):
    game = hall()
    defeat_goblin(game, monkeypatch, 50)
    before = deepcopy(game)
    capsys.readouterr()
    d.handle_command(game, 'inventory')
    d.handle_command(game, 'status')
    output = capsys.readouterr().out.lower()
    assert 'gold coin' in output
    assert '20' in output
    assert 'main hall' in output
    assert game == before