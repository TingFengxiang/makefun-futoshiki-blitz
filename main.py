"""Futoshiki Blitz solver.

Reads puzzles made of an n x n Latin grid plus inequality signs between
cells, and fills every blank so each row/column holds 1..n exactly once
and every inequality holds.  Pure standard library, bitmask MRV search.
"""

import glob
import os
import sys

sys.setrecursionlimit(100000)


class Board:
    """One puzzle: givens, inequality edges, and the search state."""

    def __init__(self, size, givens, edges):
        self.size = size
        self.cells = [row[:] for row in givens]
        # below[i][j]: neighbours that must end up larger than (i, j)
        # above[i][j]: neighbours that must end up smaller than (i, j)
        self.below = [[[] for _ in range(size)] for _ in range(size)]
        self.above = [[[] for _ in range(size)] for _ in range(size)]
        for (ai, aj, bi, bj) in edges:  # cell a < cell b
            self.below[ai][aj].append((bi, bj))
            self.above[bi][bj].append((ai, aj))
        self.floor, self.ceil = self._chain_bounds(edges)
        self.row_bits = [0] * size
        self.col_bits = [0] * size
        self.blanks = []
        for i in range(size):
            for j in range(size):
                digit = self.cells[i][j]
                if digit:
                    self.row_bits[i] |= 1 << digit
                    self.col_bits[j] |= 1 << digit
                else:
                    self.blanks.append((i, j))
        self.all_digits = (1 << (size + 1)) - 2  # bits 1..size set

    def _chain_bounds(self, edges):
        """Tighten per-cell min/max by walking inequality chains.

        If a < b then b is at least floor[a] + 1 and a is at most
        ceil[b] - 1; relaxing every edge repeatedly (boards are tiny)
        propagates those facts along chains of any length.
        """
        size = self.size
        floor = [[1] * size for _ in range(size)]
        ceil = [[size] * size for _ in range(size)]
        for _ in range(size * size):
            moved = False
            for (ai, aj, bi, bj) in edges:
                if floor[bi][bj] <= floor[ai][aj]:
                    floor[bi][bj] = floor[ai][aj] + 1
                    moved = True
                if ceil[ai][aj] >= ceil[bi][bj]:
                    ceil[ai][aj] = ceil[bi][bj] - 1
                    moved = True
            if not moved:
                break
        return floor, ceil

    def options(self, i, j):
        """Bitmask of digits still legal at (i, j) right now."""
        lo = self.floor[i][j]
        hi = self.ceil[i][j]
        for (pi, pj) in self.above[i][j]:
            placed = self.cells[pi][pj]
            if placed >= lo:
                lo = placed + 1
        for (pi, pj) in self.below[i][j]:
            placed = self.cells[pi][pj]
            if placed and placed <= hi:
                hi = placed - 1
        if lo > hi:
            return 0
        window = ((1 << (hi + 1)) - 1) ^ ((1 << lo) - 1)
        return self.all_digits & window & ~self.row_bits[i] & ~self.col_bits[j]

    def search(self):
        """Depth-first fill, always branching on the tightest blank."""
        pick = None
        pick_mask = 0
        pick_count = self.size + 1
        for (i, j) in self.blanks:
            if self.cells[i][j]:
                continue
            mask = self.options(i, j)
            count = mask.bit_count()
            if count == 0:
                return False
            if count < pick_count:
                pick, pick_mask, pick_count = (i, j), mask, count
                if count == 1:
                    break
        if pick is None:
            return True
        i, j = pick
        # Try candidate digits in ascending order, undoing each guess
        # exactly (cell plus its row/column bits) before the next one.
        remaining = pick_mask
        while remaining:
            lowest = remaining & -remaining
            remaining ^= lowest
            self._place(i, j, lowest)
            if self.search():
                return True
            self._clear(i, j, lowest)
        return False

    def _place(self, i, j, bit):
        self.cells[i][j] = bit.bit_length() - 1
        self.row_bits[i] |= bit
        self.col_bits[j] |= bit

    def _clear(self, i, j, bit):
        self.cells[i][j] = 0
        self.row_bits[i] &= ~bit
        self.col_bits[j] &= ~bit


def solve_stream(text):
    """Parse the whole input blob and render every solved board."""
    numbers = text.split()
    if not numbers:
        return ""
    cursor = iter(numbers)
    case_total = int(next(cursor))
    rendered = []
    for _ in range(case_total):
        size = int(next(cursor))
        edge_total = int(next(cursor))
        givens = [[int(next(cursor)) for _ in range(size)]
                  for _ in range(size)]
        edges = [tuple(int(next(cursor)) for _ in range(4))
                 for _ in range(edge_total)]
        board = Board(size, givens, edges)
        board.search()
        rendered.extend(" ".join(str(d) for d in row) for row in board.cells)
    return "\n".join(rendered) + "\n"


def entrypoint():
    inputs = sorted(glob.glob("/input/*.in"))
    if not inputs:
        sys.stdout.write(solve_stream(sys.stdin.read()))
        return
    os.makedirs("/output", exist_ok=True)
    for path in inputs:
        stem = os.path.splitext(os.path.basename(path))[0]
        with open(path, encoding="utf-8") as handle:
            payload = handle.read()
        with open(os.path.join("/output", stem + ".out"), "w",
                  encoding="utf-8") as handle:
            handle.write(solve_stream(payload))


if __name__ == "__main__":
    entrypoint()
