import argparse
import csv
from datetime import datetime
import json
from pathlib import Path
import platform
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from agents.minimax import MiniMaxAgent
from game.rules import apply_move, create_initial_state, is_terminal


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--depths', nargs='+', type=int, default=[2, 3])
    parser.add_argument('--repeats', type=int, default=5)
    args = parser.parse_args()
    if args.repeats < 1 or any(d < 1 for d in args.depths):
        parser.error('depths and repeats must be positive')

    from datetime import timezone, timedelta
    day = datetime.now(timezone(timedelta(hours=7))).strftime('%Y%m%d')
    folder = ROOT / 'experiments' / 'csv' / 'minimax-sub'
    folder.mkdir(parents=True, exist_ok=True)
    prefix = f'minimax_sub_{day}_'
    turns = [int(path.stem[len(prefix):]) for path in folder.glob(f'{prefix}*.csv')
             if path.stem[len(prefix):].isdigit()]
    turn = max(turns, default=0) + 1
    while True:
        output = folder / f'{prefix}{turn}.csv'
        try:
            handle = output.open('x', newline='', encoding='utf-8')
            break
        except FileExistsError:
            turn += 1

    with handle:
        writer = None
        for path in sorted((Path(__file__).parent / 'sub').glob('opening_*.json')):
            opening = json.loads(path.read_text())
            state = create_initial_state(size=opening['board_size'])
            for move in opening['moves']:
                state = apply_move(state, tuple(move))
            if is_terminal(state):
                raise ValueError(f'{path}: opening already terminal')
            original_board = [line[:] for line in state.board]
            candidates = len(MiniMaxAgent._candidate_moves(state))
            for depth in args.depths:
                agents = {name: MiniMaxAgent(depth, use_alpha_beta=enabled)
                          for name, enabled in [('minimax', False), ('alpha_beta', True)]}
                for agent in agents.values():
                    agent.choose_move_with_stats(state)
                reference = None
                for repeat in range(1, args.repeats + 1):
                    order = list(agents) if repeat % 2 else list(reversed(agents))
                    pair = {}
                    for order_index, name in enumerate(order, 1):
                        agent = agents[name]
                        start = perf_counter()
                        decision = agent.choose_move_with_stats(state)
                        elapsed_ms = (perf_counter() - start) * 1000
                        result = (decision.move, agent.last_score)
                        if reference is None:
                            reference = result
                        if result != reference or state.board != original_board:
                            raise AssertionError(f'Mismatched result or mutated board: {path}, depth={depth}')
                        pair[name] = decision.nodes_traversed
                        row = dict(state_id=opening['id'], 
                                   source=opening['source'],
                                   board_size=opening['board_size'], 
                                   opening_moves=len(opening['moves']),
                                   root_candidates=candidates, 
                                   depth=depth, 
                                   repeat=repeat,
                                   order=order_index, 
                                   algorithm=name, 
                                   move_row=decision.move[0],
                                   move_col=decision.move[1], 
                                   root_score=agent.last_score,
                                   nodes=decision.nodes_traversed, 
                                   elapsed_ms=elapsed_ms,
                                   python=platform.python_version(), 
                                   machine=platform.platform(),
                                   processor=platform.processor(), 
                                   seed='not_used',
                                   inference_limit='depth_only')
                        if writer is None:
                            writer = csv.DictWriter(handle, fieldnames=row.keys())
                            writer.writeheader()
                        writer.writerow(row)
                        handle.flush()

                    if pair['alpha_beta'] > pair['minimax']:
                        raise AssertionError('Alpha-beta visited more nodes')
                    
                print(f"{opening['id']}: depth={depth} complete", flush=True)
    print(output)


if __name__ == '__main__':
    main()

'''
default: python experiments/minimaxsub.py

custom: python experiments/minimaxsub.py --depths 2 3 --repeats 3
'''