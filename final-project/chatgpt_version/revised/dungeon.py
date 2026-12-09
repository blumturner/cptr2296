"""A small terminal dungeon adventure."""
import random
from dataclasses import dataclass, field


@dataclass
class Enemy:
    name: str
    health: int
    loot: str


@dataclass
class Room:
    description: str
    exits: dict[str, str]
    enemy: Enemy | None = None


def create_rooms():
    """Create a fresh dungeon with connected rooms and enemies."""
    return {
        'Entrance': Room('A cold stone entrance.', {'north': 'Main Hall'}),
        'Main Hall': Room(
            'A torchlit hall.',
            {
                'south': 'Entrance',
                'west': 'Storage',
                'east': 'Crypt',
                'north': 'Exit',
            },
            Enemy('goblin', 8, 'gold coin'),
        ),
        'Storage': Room(
            'Dusty, empty crates line the walls.',
            {'east': 'Main Hall'},
        ),
        'Crypt': Room(
            'Ancient tombs surround you.',
            {'west': 'Main Hall'},
            Enemy('skeleton', 10, 'silver ring'),
        ),
        'Exit': Room(
            'Daylight shines through an open doorway.',
            {'south': 'Main Hall'},
        ),
    }


@dataclass
class Game:
    health: int = 20
    location: str = 'Entrance'
    inventory: list[str] = field(default_factory=list)
    rooms: dict[str, Room] = field(default_factory=create_rooms)
    outcome: str = 'playing'


def roll_dice(sides):
    """Return a random integer from 1 through the number of sides."""
    return random.randint(1, sides)


def roll_loot():
    """Return a random loot roll from 1 through 100."""
    return random.randint(1, 100)


def current_room(game):
    """Return the room at the player's current location."""
    return game.rooms[game.location]


def living_enemy(game):
    """Return the current room's living enemy, or None."""
    enemy = current_room(game).enemy
    return enemy if enemy is not None and enemy.health > 0 else None


def look(game):
    """Display the current room, living enemy, and available exits."""
    room = current_room(game)
    print(f'{game.location}: {room.description}')
    enemy = living_enemy(game)
    print(
        f'Enemy: {enemy.name} ({enemy.health} HP)'
        if enemy else 'No living enemies.'
    )
    print('Directions: ' + ', '.join(room.exits))


def move(game, direction):
    """Move through a valid exit if combat permits, and check for victory."""
    if living_enemy(game):
        print('You cannot leave while an enemy is alive.')
        return
    destination = current_room(game).exits.get(direction)
    if destination is None:
        print('You cannot move in that direction.')
        return
    game.location = destination
    print(f'You move {direction} to {destination}.')
    look(game)
    if destination == 'Exit' and game.health > 0:
        game.outcome = 'won'
        print('Victory! You escaped the dungeon.')


def attack_damage(attacker):
    """Roll for an attack and return damage, or zero on a miss."""
    roll = roll_dice(20)
    print(f'{attacker} rolls d20: {roll}')
    if roll < 10:
        print(f'{attacker} misses.')
        return 0
    damage = roll_dice(6)
    print(f'{attacker} hits! d6: {damage} damage.')
    return damage


def collect_loot(game, enemy):
    """Roll for loot and add the defeated enemy's item on success."""
    roll = roll_loot()
    print(f'Loot roll: {roll}')
    if roll <= 50:
        game.inventory.append(enemy.loot)
        print(f'Collected: {enemy.loot}')
    else:
        print('No loot dropped.')


def combat(game):
    """Resolve a player attack, loot drop, or enemy counterattack."""
    enemy = living_enemy(game)
    if enemy is None:
        print('There is no enemy to attack.')
        return
    enemy.health = max(0, enemy.health - attack_damage('Player'))
    print(f'{enemy.name} health: {enemy.health}')
    if enemy.health == 0:
        print(f'You defeated the {enemy.name}!')
        collect_loot(game, enemy)
        return
    game.health = max(0, game.health - attack_damage(enemy.name))
    print(f'Player health: {game.health}')
    if game.health == 0:
        game.outcome = 'lost'
        print('Defeat! You died in the dungeon.')


DIRECTIONS = ('north', 'south', 'east', 'west')
COMMANDS = DIRECTIONS + ('look', 'attack', 'inventory', 'status', 'help', 'quit')


def validate_input(raw):
    """Normalize input and return a recognized command or None."""
    command = raw.strip().lower()
    return command if command in COMMANDS else None


def handle_command(game, raw):
    """Process one command while the game is active."""
    if game.outcome != 'playing':
        return
    command = validate_input(raw)
    if command is None:
        print('Invalid or empty command. Type help for commands.')
    elif command in DIRECTIONS:
        move(game, command)
    elif command == 'look':
        look(game)
    elif command == 'attack':
        combat(game)
    elif command == 'inventory':
        print('Inventory: ' + (', '.join(game.inventory) or 'empty'))
    elif command == 'status':
        print(f'Health: {game.health} | Location: {game.location}')
    elif command == 'help':
        print('Commands: ' + ', '.join(COMMANDS))
    elif command == 'quit':
        game.outcome = 'quit'
        print('Goodbye!')


def main():
    """Run the terminal game loop and return the final game state."""
    game = Game()
    print('Welcome to Dungeon Adventure! Type help for commands.')
    look(game)
    while game.outcome == 'playing':
        try:
            handle_command(game, input('> '))
        except (EOFError, KeyboardInterrupt):
            print()
            handle_command(game, 'quit')
    return game


if __name__ == '__main__':
    main()
