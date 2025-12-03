#!/usr/bin/env python3
"""
Perfect Nim — you vs. an optimal AI

How to play:
- There are several heaps of stones. On your turn, pick ONE heap and remove 1+ stones from it.
- In NORMAL play, the player who takes the last stone WINS.
- In MISÈRE play, the player who takes the last stone LOSES (classic twist).

Controls:
- Type moves as: <heap_index> <stones_to_remove>
  e.g., "2 3" means remove 3 stones from heap #2 (1-based index).
- Press Enter to submit. Invalid moves are rejected; try again.

Run:
    python nim_game.py
(choose normal or misère at start)
"""

import random
import sys
from typing import List, Tuple

def nim_sum(heaps: List[int]) -> int:
    s = 0
    for h in heaps:
        s ^= h
    return s

def is_game_over(heaps: List[int]) -> bool:
    return all(h == 0 for h in heaps)

def optimal_move_normal(heaps: List[int]) -> Tuple[int, int]:
    """Optimal move under normal play. Returns (heap_index, remove_count)."""
    s = nim_sum(heaps)
    if s == 0:
        # No winning move: remove 1 from the first non-empty heap
        for i, h in enumerate(heaps):
            if h > 0:
                return i, 1
    # Make heap i into h' with h' = h ^ s < h
    for i, h in enumerate(heaps):
        target = h ^ s
        if target < h:
            return i, h - target
    # Fallback (shouldn't happen)
    for i, h in enumerate(heaps):
        if h > 0:
            return i, 1
    return 0, 0

def optimal_move_misere(heaps: List[int]) -> Tuple[int, int]:
    """Optimal move under misère play (last move loses)."""
    # Count heaps > 1 and heaps == 1
    big = sum(1 for h in heaps if h > 1)
    ones = sum(1 for h in heaps if h == 1)

    if big == 0:
        # All heaps are 1's: leave an odd number for the opponent
        # If ones is even, take 1 from any heap → leaves odd
        # If ones is odd, take entire one heap → leaves even-1 (odd) for opponent
        # Simpler: take 1 from heap 0
        i = next(i for i, h in enumerate(heaps) if h == 1)
        return i, 1

    if big == 1:
        # Exactly one heap > 1: reduce it carefully to leave opponent all 1's with a bad parity.
        i = next(i for i, h in enumerate(heaps) if h > 1)
        # If ones is even, reduce big heap to 1.
        # If ones is odd, reduce big heap to 0 (take all).
        if ones % 2 == 0:
            remove = heaps[i] - 1
            return i, remove if remove >= 1 else 1
        else:
            return i, heaps[i]  # take all

    # big >= 2: play like normal Nim
    return optimal_move_normal(heaps)

def print_heaps(heaps: List[int]) -> None:
    print("\nHeaps:")
    for i, h in enumerate(heaps, 1):
        bar = "#" * min(h, 50)  # cap for display
        print(f" {i:>2}: {h:>2} | {bar}")
    print()

def parse_move(move: str, heaps: List[int]) -> Tuple[int, int]:
    parts = move.strip().split()
    if len(parts) != 2:
        raise ValueError("Enter: <heap_index> <stones_to_remove>")
    i, r = int(parts[0]), int(parts[1])
    if i < 1 or i > len(heaps):
        raise ValueError("Heap index out of range.")
    if r < 1 or r > heaps[i-1]:
        raise ValueError("Invalid remove amount.")
    return i-1, r

def human_turn(heaps: List[int]) -> None:
    while True:
        try:
            move = input("Your move (heap stones): ").strip()
            i, r = parse_move(move, heaps)
            heaps[i] -= r
            break
        except Exception as e:
            print(f"  ! {e} Try again.")

def ai_turn(heaps: List[int], misere: bool) -> None:
    if misere:
        i, r = optimal_move_misere(heaps)
    else:
        i, r = optimal_move_normal(heaps)
    print(f"AI removes {r} from heap {i+1}.")
    heaps[i] -= r

def choose_mode() -> bool:
    while True:
        ans = input("Mode? [N]ormal win (last move wins) or [M]isère (last move loses): ").strip().lower()
        if ans in ("n", "normal", ""):
            print("Mode: NORMAL (last move WINS).")
            return False
        if ans in ("m", "misere", "misère"):
            print("Mode: MISÈRE (last move LOSES).")
            return True
        print("Please type N or M.")

def random_start_heaps() -> List[int]:
    # 3–5 heaps, each 1–12 stones
    k = random.randint(3, 5)
    return [random.randint(1, 12) for _ in range(k)]

def who_starts() -> str:
    while True:
        ans = input("Who starts? [Y]ou or [A]I: ").strip().lower()
        if ans in ("y", "you", ""):
            return "human"
        if ans in ("a", "ai", "computer"):
            return "ai"
        print("Please type Y or A.")

def main():
    random.seed()
    print("=" * 50)
    print("          PERFECT NIM — BEAT THE AI")
    print("=" * 50)
    misere = choose_mode()
    heaps = random_start_heaps()
    turn = who_starts()

    while True:
        print_heaps(heaps)

        if is_game_over(heaps):
            # Someone just moved and emptied it.
            if misere:
                # In misère, the player who made the last move LOSES.
                winner = "AI" if turn == "human" else "You"
            else:
                # In normal play, last mover WINS.
                winner = "You" if turn == "human" else "AI"
            print(f"Game over. {winner} win!")
            break

        if turn == "human":
            human_turn(heaps)
            turn = "ai"
        else:
            ai_turn(heaps, misere)
            turn = "human"

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
