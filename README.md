# Caro AI

Game Caro bằng Pygame, hỗ trợ Random, Minimax + Alpha-Beta và MCTS + UCT.
Bàn cờ từ 9×9 đến 15×15; X đi trước. Có từ 5 quân liên tiếp là thắng, kể cả bị chặn hai đầu.

## 1. Cài đặt

Dùng Python 3.11 trở lên. Mở terminal tại thư mục dự án:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pip install ipykernel
```

Mở notebook bằng VS Code với extension Jupyter, chọn kernel `.venv` vừa tạo.

## 2. Chạy game

```powershell
.venv\Scripts\python main.py
```

Chọn kích thước bàn, chế độ chơi, quân X/O và thuật toán, rồi nhấn **Start Game**.
Có ba chế độ: người–người, người–AI, AI–AI. **New Game** tạo ván mới;
**History** xem lịch sử nước đi. Log ván được lưu trong `logs/`.

Nhấn **Params** cạnh mỗi AI để chỉnh tham số trước khi bắt đầu ván.
Trường số cho nhập trực tiếp; Alpha-Beta và chế độ rollout bấm để chuyển.
Nhấn **Save** để lưu hoặc **Cancel** để hủy. Mỗi người chơi có cấu hình riêng.
Giao diện giới hạn Minimax depth từ 1 đến 3, MCTS iterations từ 1 đến 700.

## 3. Cấu hình và chạy thực nghiệm

Mở `experiments/compare_ai.ipynb`, sửa cell cấu hình, rồi chạy cell thực nghiệm.
Ví dụ MCTS đấu Minimax:

```python
board = 9
pair = 10                 # 10 cặp đổi X/O = 20 ván
seed = 42
name = "experiment-b1"

ai1 = {
    "kind": "mcts",
    "iterations": 300,
    "exploration_constant": 0.5,
    "candidate_radius": 1,
    "rollout_policy": "random",
}
ai2 = {"kind": "minimax", "depth": 2, "use_alpha_beta": True}
```

- Random: dùng `{"kind": "random"}`.
- Minimax: `depth` là độ sâu; `use_alpha_beta` bật/tắt cắt tỉa.
- MCTS: `iterations` là số vòng tìm kiếm; `exploration_constant` là hệ số c;
  `candidate_radius` là bán kính nước ứng viên; `rollout_policy` nhận `random` hoặc `heuristic`.

Mỗi lần chạy chỉ so hai cấu hình. Giới hạn suy luận là số iteration hoặc độ sâu,
không có giới hạn thời gian. Mỗi ván chơi đến khi thắng hoặc hòa.

## 4. Tái lập và xem kết quả

Chạy riêng từng cấu hình trong bảng dưới, lần lượt với `board = 9, 12, 15`,
giữ `pair = 10`, `seed = 42`. Cặp thứ i dùng seed `42 + i` (i bắt đầu từ 0);
hai ván trong cặp đổi X/O, AI1/AI2 giữ nguyên danh tính.

| Nhóm | Cấu hình | Tên thư mục |
|---|---|---|
| A | Random–Minimax; Random–MCTS; Minimax–MCTS | `experiment-a1`, `experiment-a2`, `experiment-a3` |
| B | MCTS c = 0.5, 1.0, 1.4, 2.0; iterations = 300, radius = 1 | `experiment-b1` đến `experiment-b4` |
| C | MCTS iterations = 100, 300, 500; c = 1.4, radius = 2 | `experiment-c-100`, `experiment-c-300`, `experiment-c-500` |

Minimax trong các nhóm dùng depth = 2, bật alpha-beta. MCTS nhóm A dùng
c = 1.4, iterations = 300, radius = 1. Bản cơ sở dùng rollout `random`.
Để thử bản mở rộng, đổi sang `heuristic` và thêm hậu tố `-heuristic` vào tên thư mục.

CSV được lưu tại `experiments/csv/<name>/YYYYMMDD_<lần chạy>.csv`.
Mỗi dòng là một ván, gồm cấu hình hai AI, người thắng (`AI1`, `AI2`, `draw`),
thời gian trung bình mỗi nước và cấu hình máy. Các CSV kết quả đã có trong `experiments/csv/`.

Chạy ba cell báo cáo **A → B → C** cuối notebook để xem bảng và biểu đồ từ CSV,
không cần chạy lại cell thực nghiệm. Chỉ nhận file đủ 20 ván.
Thời gian báo cáo là trung bình các mức ms/nước từng ván.
CSV cũ không ghi kích thước bàn nên báo cáo gộp theo thư mục;
thời gian thực tế còn phụ thuộc máy và tải hệ thống.

Thực nghiệm phụ so Minimax có/không alpha-beta:

```powershell
.venv\Scripts\python experiments/minimaxsub.py --depths 2 3 --repeats 5
```

Dữ liệu đầu vào nằm trong `experiments/sub/`; kết quả là
`experiments/csv/minimax_sub_YYYYMMDD_<lần chạy>.csv`.

## 5. Kiểm tra code

```powershell
.venv\Scripts\python -m unittest discover -s tests -v
```
