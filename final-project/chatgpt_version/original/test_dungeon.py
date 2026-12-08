"""Deterministic tests for the dungeon adventure."""
from copy import deepcopy
from unittest.mock import Mock
import pytest
import dungeon as d


@pytest.fixture
def game():
    return d.Game()


def enter_hall(game):
    d.handle_command(game, 'north')


def clear_hall(game):
    game.rooms['Main Hall'].enemy.health = 0
    enter_hall(game)


def test_initial_state(game):
    assert (game.health, game.location, game.inventory, game.outcome) == (20, 'Entrance', [], 'playing')
    assert len(game.rooms) == 5
    assert game.rooms['Main Hall'].enemy.health == 8
    assert game.rooms['Crypt'].enemy.health == 10


def test_connections(game):
    opposite = {'north': 'south', 'south': 'north', 'east': 'west', 'west': 'east'}
    for name, room in game.rooms.items():
        for direction, target in room.exits.items():
            assert game.rooms[target].exits[opposite[direction]] == name


def test_valid_movement(game):
    clear_hall(game)
    for command, target in [('west', 'Storage'), ('east', 'Main Hall'), ('south', 'Entrance'), (' NORTH ', 'Main Hall'), ('east', 'Crypt')]:
        d.handle_command(game, command)
        assert game.location == target


@pytest.mark.parametrize('command', ['south', 'east', 'west', 'jump', '', '   ', 'north east'])
def test_invalid_input_preserves_state(game, command, capsys):
    before = deepcopy(game)
    d.handle_command(game, command)
    assert game == before
    assert capsys.readouterr().out


def test_look(game, capsys):
    enter_hall(game)
    capsys.readouterr()
    before = deepcopy(game)
    d.handle_command(game, 'look')
    output = capsys.readouterr().out
    assert all(word in output for word in ['Main Hall', 'torchlit', 'goblin', '8 HP', 'north', 'south', 'east', 'west'])
    assert game == before


@pytest.mark.parametrize('sides', [6, 20])
@pytest.mark.parametrize('upper', [False, True])
def test_dice_range(monkeypatch, sides, upper):
    mock = Mock(return_value=sides if upper else 1)
    monkeypatch.setattr(d.random, 'randint', mock)
    assert d.roll_dice(sides) == (sides if upper else 1)
    mock.assert_called_once_with(1, sides)


@pytest.mark.parametrize('value', [1, 100])
def test_loot_range(monkeypatch, value):
    mock = Mock(return_value=value)
    monkeypatch.setattr(d.random, 'randint', mock)
    assert d.roll_loot() == value
    mock.assert_called_once_with(1, 100)


@pytest.mark.parametrize('roll, damage', [(1, 0), (9, 0), (10, 6), (20, 6)])
def test_attack_boundary(monkeypatch, roll, damage, capsys):
    mock = Mock(side_effect=[roll, 6])
    monkeypatch.setattr(d, 'roll_dice', mock)
    assert d.attack_damage('Player') == damage
    assert mock.call_count == (2 if damage else 1)
    assert ('hits' if damage else 'misses') in capsys.readouterr().out


def test_both_hit(game, monkeypatch):
    enter_hall(game)
    monkeypatch.setattr(d, 'roll_dice', Mock(side_effect=[10, 3, 20, 4]))
    d.handle_command(game, 'attack')
    assert game.rooms['Main Hall'].enemy.health == 5
    assert game.health == 16


def test_enemy_attacks_after_miss(game, monkeypatch):
    enter_hall(game)
    monkeypatch.setattr(d, 'roll_dice', Mock(side_effect=[9, 10, 2]))
    d.handle_command(game, 'attack')
    assert game.health == 18
    assert d.living_enemy(game).health == 8


def test_enemy_misses(game, monkeypatch):
    enter_hall(game)
    monkeypatch.setattr(d, 'roll_dice', Mock(side_effect=[10, 1, 9]))
    d.handle_command(game, 'attack')
    assert game.health == 20
    assert d.living_enemy(game).health == 7


@pytest.mark.parametrize('room,item', [('Main Hall', 'gold coin'), ('Crypt', 'silver ring')])
@pytest.mark.parametrize('loot_roll', [1, 50, 51, 100])
def test_enemy_defeat_and_loot(game, monkeypatch, room, item, loot_roll):
    if room == 'Crypt':
        clear_hall(game)
        d.handle_command(game, 'east')
    else:
        enter_hall(game)
    enemy = d.living_enemy(game)
    enemy.health = 1
    dice = Mock(side_effect=[20, 6])
    loot = Mock(return_value=loot_roll)
    monkeypatch.setattr(d, 'roll_dice', dice)
    monkeypatch.setattr(d, 'roll_loot', loot)
    d.handle_command(game, 'attack')
    assert enemy.health == 0
    assert game.health == 20
    assert game.inventory == ([item] if loot_roll <= 50 else [])
    d.handle_command(game, 'attack')
    d.handle_command(game, 'west' if room == 'Crypt' else 'south')
    d.handle_command(game, 'east' if room == 'Crypt' else 'north')
    d.handle_command(game, 'attack')
    assert enemy.health == 0
    assert dice.call_count == 2
    loot.assert_called_once_with()


@pytest.mark.parametrize('direction', d.DIRECTIONS)
def test_restricted_movement(game, direction, monkeypatch):
    enter_hall(game)
    mock = Mock(side_effect=AssertionError('Unexpected dice roll'))
    monkeypatch.setattr(d, 'roll_dice', mock)
    before = deepcopy(game)
    d.handle_command(game, direction)
    assert game == before
    mock.assert_not_called()


def test_empty_room_attack(game, monkeypatch, capsys):
    monkeypatch.setattr(d, 'roll_dice', Mock(side_effect=AssertionError('Unexpected roll')))
    before = deepcopy(game)
    d.handle_command(game, 'attack')
    assert game == before
    assert 'no enemy' in capsys.readouterr().out


def test_defeat(game, monkeypatch, capsys):
    enter_hall(game)
    game.health = 1
    monkeypatch.setattr(d, 'roll_dice', Mock(side_effect=[9, 20, 6]))
    d.handle_command(game, 'attack')
    assert game.health == 0 and game.outcome == 'lost'
    assert 'Defeat' in capsys.readouterr().out
    before = deepcopy(game)
    d.handle_command(game, 'attack')
    assert game == before


def test_victory(game, capsys):
    clear_hall(game)
    d.handle_command(game, 'north')
    assert game.location == 'Exit' and game.outcome == 'won'
    assert 'Victory' in capsys.readouterr().out


def test_information(game, monkeypatch, capsys):
    enter_hall(game)
    game.inventory.append('gold coin')
    before = deepcopy(game)
    monkeypatch.setattr(d, 'roll_dice', Mock(side_effect=AssertionError('Unexpected roll')))
    for command in ['status', 'inventory', 'help', 'look', 'invalid', '']:
        d.handle_command(game, command)
    output = capsys.readouterr().out
    assert all(word in output for word in ['Health: 20', 'Location: Main Hall', 'gold coin', 'Commands:'])
    assert game == before


def test_empty_inventory(game, capsys):
    d.handle_command(game, 'inventory')
    assert 'empty' in capsys.readouterr().out


def test_quit(game, capsys):
    d.handle_command(game, ' QUIT ')
    assert game.outcome == 'quit'
    assert 'Goodbye' in capsys.readouterr().out


def test_main_loop(monkeypatch):
    monkeypatch.setattr('builtins.input', Mock(side_effect=['', 'north', 'quit']))
    game = d.main()
    assert game.location == 'Main Hall' and game.outcome == 'quit'


def test_eof(monkeypatch):
    monkeypatch.setattr('builtins.input', Mock(side_effect=EOFError))
    assert d.main().outcome == 'quit'
