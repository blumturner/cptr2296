# Dungeon Adventure

A small terminal dungeon crawler inspired by Dungeons & Dragons. Explore five
rooms, fight a goblin and a skeleton with dice rolls, collect loot, and reach
the exit alive.

## Requirements

- Python 3.8 or newer (the game itself uses only the standard library)
- `pytest` (only for running the tests)

## Run the game

```bash
python dungeon.py
```

## Run the tests

```bash
pip install pytest
python -m pytest -v
```

## Commands

| Command | Effect |
|---|---|
| `north`, `south`, `east`, `west` | Move between connected rooms |
| `look` | Show the current room, its contents and exits |
| `attack` | Attack the enemy in the room (the only command that starts combat) |
| `inventory` | Show collected loot |
| `status` | Show your health and location |
| `help` | List commands |
| `quit` | Exit the game |

Commands ignore capitalization and surrounding whitespace.

## Map

```
            [Exit]
               |
[Storage] - [Main Hall] - [Crypt]
               |
          [Entrance]
```

## Rules

- You start at the Entrance with 20 health and an empty inventory.
- **Main Hall:** goblin (8 health), drops a gold coin. **Crypt:** skeleton
  (10 health), drops a silver ring.
- You cannot leave a room while a living enemy is in it.
- Attacks use a d20 and hit on 10 or higher. A hit deals d6 damage.
- Each `attack` is one turn: you attack, then the enemy attacks if it is still
  alive (even if you missed).
- A defeated enemy gets one loot roll (1-100); 50 or lower drops its item.
  Defeated enemies stay defeated.
- Reach the Exit alive to win. Health reaching 0 means you lose.

## Files

- `dungeon.py` - the game
- `test_dungeon.py` - pytest suite
- `README.md` - this file

## Testing design

All randomness goes through `roll_d20()`, `roll_d6()` and `roll_loot()`. Tests
replace these with scripted sequences, so every outcome is deterministic.
`handle_command(state, raw)` returns messages instead of printing them, and
`game_loop` accepts injectable input/output functions.

## Assumptions and limitations

- Loot is added to the inventory automatically when dropped. There is no
  pick-up command, and rooms contain no loot other than enemy drops (Storage
  is intentionally empty).
- "Cannot leave a room with a living enemy" is applied to every exit, including
  going back the way you came. You must beat the goblin to leave the Main Hall.
- Direction validity is checked before the enemy-blocking rule, so walking into
  a wall gives "can't go that way" even with an enemy present. State is
  unchanged either way.
- Commands are single words only (`go north` and `north east` are invalid).
- Health does not regenerate and there is no save system. Nothing is written
  to disk.
- Dice use Python's `random` module, which is fine for a game but not
  cryptographically secure.

## Security notes

- No `eval`, `exec`, shell commands, network access, file I/O or personal data.
- Input is matched against a fixed whitelist of commands and never executed.
- Unknown input is echoed back via `repr()` and truncated to 30 characters,
  so control characters are escaped rather than sent to your terminal.
- Ctrl+C and end-of-input (Ctrl+D / closed stdin) are treated as `quit`.
