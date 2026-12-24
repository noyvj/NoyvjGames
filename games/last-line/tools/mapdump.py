"""Print a map as text and time how long generation takes.

    python3 games/last-line/tools/mapdump.py [seed] [wave]       one map
    python3 games/last-line/tools/mapdump.py --time [n]          time n maps (base maze plus the first forecast)
"""
import sys
import time
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(GAME_DIR), str(GAME_DIR.parents[1] / "shared")]

import hedge      # noqa: E402
import pads       # noqa: E402


def timing(n):
    spans = []
    for k in range(n):
        start = time.perf_counter()
        maze = pads.base_maze("LASTLINE-T%d" % k)
        hedge.forecast(maze, 1)
        spans.append(time.perf_counter() - start)
    spans.sort()
    print("%d maps, ms: median %.1f, 95th %.1f, worst %.1f" % (n, spans[n // 2] * 1000, spans[int(n * 0.95)] * 1000, spans[-1] * 1000))


if __name__ == "__main__":
    if "--time" in sys.argv:
        timing(int(sys.argv[2]) if len(sys.argv) > 2 else 200)
    else:
        seed_text = sys.argv[1] if len(sys.argv) > 1 else "LASTLINE-START"
        wave = int(sys.argv[2]) if len(sys.argv) > 2 else 1
        maze = pads.base_maze(seed_text)
        print(pads.ascii_map(maze, wave=wave))
        print("routes:", [len(r) - 1 for r in hedge.routes(maze, hedge.state(maze, wave))], "pads:", len(maze.pads))
