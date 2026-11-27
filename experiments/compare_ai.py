import csv
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import platform
import random
import re
import sys
from time import perf_counter

import psutil

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agents.mcts_agent import MCTSAgent
from agents.minimax import MiniMaxAgent
from agents.random_agent import RandomAgent
from game.rules import apply_move, create_initial_state, is_terminal


def create_agent(config):
    params = {key: value for key, value in config.items() if key != "kind"}
    classes = {"mcts": MCTSAgent, "minimax": MiniMaxAgent, "random": RandomAgent}
    return classes[config["kind"]](**params)


def machine_info():
    cpu = platform.processor() or "unknown"
    if sys.platform == "win32":
        import winreg
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
        ) as key:
            cpu = winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
    return {
        "cpu": cpu,
        "cpu_threads": psutil.cpu_count(logical=True),
        "ram_gb": round(psutil.virtual_memory().total / 1024**3, 2),  
        "os": platform.platform(),
        "python_version": platform.python_version(),
    }


def run_experiment(board, pair, seed, name, ai1, ai2):
    create_initial_state(board)
    if type(pair) is not int or pair < 1 or type(seed) is not int:
        raise ValueError("pair phải là số nguyên dương; seed phải là số nguyên.")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", name):
        raise ValueError("Tên gồm chữ, số, '-' hoặc '_', bắt đầu bằng chữ/số.")
    defaults = {
        "mcts": dict(iterations=300, exploration_constant=1.4, candidate_radius=1,
                     rollout_policy="random"),  # Đổi thành "heuristic" để so rollout mới.
        "minimax": dict(depth=2, use_alpha_beta=True),
        "random": {},
    }
    configs = [dict(defaults[c["kind"]], **c) for c in (ai1, ai2)]
    for config in configs:
        create_agent(config) 
    machine = machine_info()

    folder = ROOT / "experiments" / "csv" / name
    folder.mkdir(parents=True, exist_ok=True)
    day = datetime.now(timezone(timedelta(hours=7))).strftime("%Y%m%d")
    numbers = [int(p.stem.split("_")[-1]) for p in folder.glob(f"{day}_*.csv")
               if p.stem.split("_")[-1].isdigit()]
    number = max(numbers, default=0) + 1
    while True:
        output = folder / f"{day}_{number}.csv"
        try:
            handle = output.open("x", newline="", encoding="utf-8-sig")
            break
        except FileExistsError:
            number += 1

    old_random = random.getstate()
    try:
        with handle:
            writer = csv.writer(handle)
            writer.writerow(["id", "ai1_config", "ai2_config", "winner",
                             "ai1_mean_time_ms", "ai2_mean_time_ms", *machine.keys(),
                             "boardsize", "seed"])
            for game in range(pair * 2):
                game_seed = seed + game // 2
                random.seed(game_seed)
                agents = [create_agent(c) for c in configs]
                player_to_ai = [0, 1] if game % 2 == 0 else [1, 0]
                state = create_initial_state(board)
                elapsed = [0.0, 0.0]
                moves = [0, 0]
                while not is_terminal(state):
                    index = player_to_ai[state.current_player - 1]
                    # Chỉ đo thời gian chọn nước; không gồm cập nhật bàn cờ hay ghi CSV.
                    start = perf_counter()
                    move = agents[index].choose_move(state)
                    elapsed[index] += (perf_counter() - start) * 1000
                    moves[index] += 1
                    state = apply_move(state, move)
                winner = "draw" if state.winner == 0 else f"AI{player_to_ai[state.winner - 1] + 1}"
                # Trung bình ms/nước theo danh tính AI, giữ đúng khi đổi X/O.
                averages = [elapsed[i] / moves[i] if moves[i] else 0.0 for i in (0, 1)]
                writer.writerow([game + 1, json.dumps(configs[0]), json.dumps(configs[1]),
                                 winner, *averages, *machine.values(), board, game_seed])
                handle.flush()
                print(f"Ván {game + 1}/{pair * 2}: {winner}", flush=True)
    finally:
        random.setstate(old_random)
    print(f"CSV: {output}")
    return output
