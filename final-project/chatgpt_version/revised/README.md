# Dungeon Adventure

A small Dungeons & Dragons-inspired terminal game. Explore five rooms, fight enemies, collect loot, and escape alive.

## Requirements and running

Python 3.10 or newer. Gameplay uses only the standard library.

Open a terminal in this directory and run:

```sh
python dungeon.py
```

## Commands

| Command | Action |
|---|---|
| north, south, east, west | Move in a connected direction |
| look | Inspect the room, enemies, and directions |
| attack | Attack the living enemy in the room |
| inventory | Display collected loot |
| status | Display health and location |
| help | List commands |
| quit | End the game |

Commands ignore capitalization and surrounding whitespace.

## Rules

Start at the Entrance with 20 HP and no loot. The Entrance connects north to Main Hall. Main Hall connects south to Entrance, west to Storage, east to Crypt, and north to Exit. Connections are bidirectional. Main Hall contains an 8 HP goblin and Crypt contains a 10 HP skeleton. You cannot leave a room with a living enemy.

An attack rolls a d20 and hits on 10 or higher. A hit rolls a d6 for damage. A surviving enemy counterattacks even if you miss. Health is clamped at zero. Defeated enemies stay dead and roll for loot once: 1–50 on a d100 awards the goblin's gold coin or skeleton's silver ring automatically. Reach Exit alive to win; zero HP means defeat. Only attack triggers combat.

## Automated tests

Install pytest as a development-only dependency, preferably in a virtual environment:

```sh
python -m pip install pytest
python -m pytest -q
```

The suite replaces dice and loot functions with deterministic mocks and tests movement, inspection, input, combat, boundaries, loot, victory, defeat, information commands, and quitting. Actual execution during creation: 44 passed in 0.11s. No claim is made about exhaustive testing or testing on every platform.

## Assumptions and limitations

Storage is empty. Loot is collected automatically and is cosmetic; there is no equipment or healing system. Fighting the skeleton is optional. The exit ends the game immediately. Enemies do not attack on movement or inspection. Random outcomes can make a run unwinnable. State is kept only in memory. EOF and Ctrl+C quit gracefully. Python 3.10+ is required for type annotation syntax.

## Security and dependencies

No eval, exec, shell execution, external APIs, networking, personal information collection, or permanent player storage. Commands are validated against a fixed allowlist. Randomness uses Python's non-cryptographic random module, which is appropriate for gameplay but not security-sensitive uses. Pytest is a third-party development dependency; install from a trusted package index and review its version and dependencies before installation. No dependency vulnerability audit or independent security review was performed. Long input can consume memory, and terminal output is not designed for hostile environments.
