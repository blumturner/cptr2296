import os
import importlib.util
from pathlib import Path
from copy import deepcopy
from unittest.mock import Mock

version = os.environ.get('DUNGEON_VERSION', 'original')
path = Path(__file__).resolve().parents[1] / 'claude_version' / version / 'dungeon.py'
spec = importlib.util.spec_from_file_location('claude_dungeon', path)
d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)


def command(game, raw):
    for line in d.handle_command(game, raw):
        print(line)


def hall():
    game = d.create_game()
    command(game, 'north')
    return game


def rolls(monkeypatch, d20, d6=()):
    attack = Mock(side_effect=d20)
    damage = Mock(side_effect=d6)
    monkeypatch.setattr(d, 'roll_d20', attack)
    monkeypatch.setattr(d, 'roll_d6', damage)
    return attack, damage


def test_01_valid_movement(capsys):
    game = d.create_game()
    command(game, ' NORTH ')
    assert game['location'] == 'Main Hall'
    assert 'Main Hall' in capsys.readouterr().out


def test_02_invalid_movement(capsys):
    game = d.create_game()
    before = deepcopy(game)
    command(game, 'west')
    assert game == before
    assert "can't go" in capsys.readouterr().out.lower()


def test_03_room_inspection(capsys):
    game = hall()
    capsys.readouterr()
    before = deepcopy(game)
    command(game, 'look')
    output = capsys.readouterr().out.lower()
    for word in ['main hall', 'goblin', '8', 'north', 'south', 'east', 'west']:
        assert word in output
    assert game == before


def test_04_dice_ranges(monkeypatch):
    for roller, sides in ((d.roll_d20, 20), (d.roll_d6, 6)):
        for value in (1, sides):
            rng = Mock(return_value=value)
            monkeypatch.setattr(d.random, 'randint', rng)
            assert roller() == value
            rng.assert_called_once_with(1, sides)


def test_05_successful_attack(monkeypatch):
    game = hall()
    rolls(monkeypatch, [15, 5], [4])
    command(game, 'attack')
    assert game['enemies']['Main Hall']['health'] == 4
    assert game['health'] == 20


def test_06_missed_attack(monkeypatch):
    game = hall()
    rolls(monkeypatch, [5, 5])
    command(game, 'attack')
    assert game['enemies']['Main Hall']['health'] == 8


def test_07_attack_boundary(monkeypatch):
    game = hall()
    rolls(monkeypatch, [10, 5], [1])
    command(game, 'attack')
    assert game['enemies']['Main Hall']['health'] == 7


def test_08_enemy_attack(monkeypatch):
    game = hall()
    rolls(monkeypatch, [5, 15], [3])
    command(game, 'attack')
    assert game['health'] == 17


def defeat_goblin(game, monkeypatch, loot):
    rolls(monkeypatch, [15, 5, 15], [4, 4])
    monkeypatch.setattr(d, 'roll_loot', Mock(return_value=loot))
    command(game, 'attack')
    command(game, 'attack')
    assert game['enemies']['Main Hall']['health'] == 0


def test_09_successful_loot(monkeypatch):
    game = hall()
    defeat_goblin(game, monkeypatch, 50)
    assert game['inventory'] == ['gold coin']


def test_10_unsuccessful_loot(monkeypatch):
    game = hall()
    defeat_goblin(game, monkeypatch, 51)
    assert game['inventory'] == []


def test_11_invalid_input(capsys):
    game = hall()
    before = deepcopy(game)
    capsys.readouterr()
    command(game, 'abc')
    assert game == before
    assert 'unknown command' in capsys.readouterr().out.lower()


def test_12_empty_input(capsys):
    game = d.create_game()
    before = deepcopy(game)
    command(game, '')
    assert game == before
    assert capsys.readouterr().out
    command(game, 'north')
    assert game['location'] == 'Main Hall'


def test_13_restricted_movement(monkeypatch):
    game = hall()
    before = deepcopy(game)
    attack, damage = rolls(monkeypatch, [])
    for direction in ['north', 'south', 'east', 'west']:
        command(game, direction)
        assert game == before
    attack.assert_not_called()
    damage.assert_not_called()


def test_14_player_defeat(monkeypatch, capsys):
    game = hall()
    game['health'] = 2
    rolls(monkeypatch, [5, 15], [6])
    command(game, 'attack')
    assert game['health'] == 0
    assert game['outcome'] == 'lost'
    assert 'game over' in capsys.readouterr().out.lower()
    before = deepcopy(game)
    command(game, 'attack')
    assert game == before


def test_15_enemy_defeat(monkeypatch):
    game = hall()
    defeat_goblin(game, monkeypatch, 50)
    assert game['health'] == 20
    command(game, 'attack')
    command(game, 'south')
    command(game, 'north')
    command(game, 'attack')
    assert game['enemies']['Main Hall']['health'] == 0
    assert game['inventory'] == ['gold coin']
    assert game['health'] == 20
    d.roll_loot.assert_called_once_with()


def test_16_victory(monkeypatch, capsys):
    game = hall()
    defeat_goblin(game, monkeypatch, 51)
    command(game, 'north')
    assert game['location'] == 'Exit'
    assert game['health'] > 0
    assert game['outcome'] == 'won'
    assert 'victory' in capsys.readouterr().out.lower()


def test_17_quit(monkeypatch):
    game = d.create_game()
    d.game_loop(game, input_fn=Mock(side_effect=['quit']))
    assert game['outcome'] == 'quit'


def test_18_player_information(monkeypatch, capsys):
    game = hall()
    defeat_goblin(game, monkeypatch, 50)
    before = deepcopy(game)
    capsys.readouterr()
    command(game, 'inventory')
    command(game, 'status')
    output = capsys.readouterr().out.lower()
    assert 'gold coin' in output
    assert '20' in output
    assert 'main hall' in output
    assert game == before
