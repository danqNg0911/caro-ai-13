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

Chạy riêng từng cấu hình trong bảng dưới, lần lượt với `board = 9` và `board = 15`,
giữ `pair = 10`, `seed = 42`. Cặp thứ i dùng seed `42 + i` (i bắt đầu từ 0);
hai ván trong cặp đổi X/O, AI1/AI2 giữ nguyên danh tính.

| Nhóm | Cấu hình | Tên thư mục |
|---|---|---|
| A | Random–Minimax; Random–MCTS; Minimax–MCTS | `experiment-a1`, `experiment-a2`, `experiment-a3` |
| B | MCTS c = 0.5, 1.0, 1.4, 2.0; iterations = 300, radius = 1 | `experiment-b1` đến `experiment-b4` |
| C | MCTS iterations = 100, 300, 500, 700; c = 1.4, radius = 2 | `experiment-c1` đến `experiment-c4` |

Minimax trong các nhóm dùng depth = 2, bật alpha-beta. MCTS nhóm A dùng
c = 1.4, iterations = 300, radius = 1. Bản cơ sở dùng rollout `random`.

CSV được lưu tại `experiments/csv/<name>/YYYYMMDD_<lần chạy>.csv`.
Mỗi dòng là một ván, gồm cấu hình hai AI, người thắng (`AI1`, `AI2`, `draw`),
thời gian trung bình mỗi nước, cấu hình máy, `boardsize` và `seed` thực tế.
Các CSV kết quả đã có trong `experiments/csv/`.

Chạy ba cell báo cáo **A → B → C** cuối notebook để xem bảng và biểu đồ từ CSV,
không cần chạy lại cell thực nghiệm. Chỉ nhận file đủ 20 ván.
Thời gian báo cáo là trung bình các mức ms/nước từng ván.
Bảng và biểu đồ tách riêng bàn 9×9 và 15×15 theo cột `boardsize`.
Thời gian thực tế còn phụ thuộc máy và tải hệ thống.

## 5. Thực nghiệm phụ

### 5.1. Rollout heuristic

So sánh MCTS rollout ngẫu nhiên với rollout ưu tiên thắng, chặn thắng,
tạo/chặn bốn quân rồi chọn ngẫu nhiên gần quân. Giữ iterations = 300,
c = 1.4, radius = 1; đối thủ là Minimax + Alpha-Beta depth = 2.

Để tái lập, dùng cấu hình ví dụ ở mục 3 trong `experiments/compare_ai.ipynb`, sửa:

```python
board = 9
pair = 10
seed = 42
name = "experiment-heuristic"
ai1.update(exploration_constant=1.4, rollout_policy="heuristic")
```

Chạy cell thực nghiệm để tạo CSV trong `experiments/csv/experiment-heuristic/`.
Mở `experiments/compare_heuristic.ipynb` để xem bảng và biểu đồ bàn 9×9,
so với bản ngẫu nhiên đã có trong `experiment-a3` (MCTS là AI2).
Kết quả heuristic bàn 15×15 dừng ở 17 ván, không dùng trong báo cáo này.

### 5.2. Minimax có và không Alpha-Beta

So hai phiên bản trên cùng opening và độ sâu, đo số node đã duyệt và thời gian.
Nước đi và điểm đánh giá phải giống nhau. Mỗi cấu hình được lặp để lấy trung bình.
Tái lập bằng lệnh:

```powershell
.venv\Scripts\python experiments/minimaxsub.py --depths 2 3 --repeats 5
```

Dữ liệu đầu vào: `experiments/sub/opening_*.json`.
Kết quả: `experiments/csv/minimax-sub/minimax_sub_YYYYMMDD_<lần chạy>.csv`.
Mở `experiments/minimaxsub.ipynb`, chọn CSV cần xem và chạy cell thống kê.
