# Giải thích source Caro AI

Tài liệu mô tả mã nguồn hiện tại: bàn cờ 9–15, ba chế độ chơi, Random AI,
hai phase SETUP/PLAYING và highlight chuỗi thắng. MiniMax/MCTS chưa được triển khai.

## 1. Cấu trúc và luồng phụ thuộc

```text
main.py
  └─ ui/pygame_ui.py
       ├─ game/controller.py → game/rules.py → game/state.py
       ├─ game/rules.py (lấy các ô thắng để tô màu)
       └─ agents/random_agent.py → agents/base.py + game/rules.py

tests/test_rules.py → game/ và RandomAgent
```

- **State** chứa dữ liệu của một thời điểm trong ván.
- **Rules** quyết định nước hợp lệ, kết quả thắng/hòa và tạo state mới.
- **Controller** giữ state hiện tại và lịch sử.
- **Agent** chọn nước đi, không tự cập nhật bàn cờ.
- **UI** nhận chuột, quản lý setup/phase, gọi controller/agent và vẽ màn hình.

`game/` không import Pygame. Có thể kiểm tra luật mà không mở cửa sổ.
Hiện UI trực tiếp tạo `RandomAgent`; controller không biết thuật toán cụ thể.

## 2. Các quy ước cần nhớ

| Giá trị | Ý nghĩa |
|---|---|
| `0` trong board | Ô trống |
| `1` / `-1` trong board | Quân X / O |
| `current_player` | ID Player 1 hoặc Player 2: 1/2 |
| `winner == -1` | Chưa kết thúc |
| `winner == 0` | Hòa |
| `winner == 1/2` | Player 1/2 thắng |
| `(row, col)` | Hàng, cột; bắt đầu từ 0 |
| ID player `1` | Player 1 |
| ID player `2` | Player 2 |

**Quân X/O khác với danh tính Player 1/Player 2.** Player 1 có thể cầm O,
nhưng X vẫn luôn đi trước. `player1_mark` lưu quân của Player 1.

Ví dụ `board[2][3] = -1` nghĩa là O ở hàng thứ 3, cột thứ 4.
Trong Pygame, tọa độ lại là `(x, y)`: x theo cột, y theo hàng.

## 3. `main.py`

Import `PygameUI` và gọi `PygameUI().run()` khi chạy `python main.py`.

`if __name__ == "__main__":` giúp việc import file này từ nơi khác không tự mở game.
File không định nghĩa hàm riêng; nó chỉ là điểm vào chương trình.

## 4. `game/state.py`

### Các hằng và kiểu dữ liệu

- `BOARD_SIZE = 9`: **kích thước mặc định**, không phải kích thước bắt buộc của mọi ván.
  Luật dùng `len(state.board)` để xử lý kích thước thực tế.
- `WIN_LENGTH = 5`: số quân liên tiếp tối thiểu để thắng.
- `Move = tuple[int, int]`: tên viết gọn cho kiểu tọa độ `(row, col)`.
  Type hint hỗ trợ đọc code; bản thân nó không tự kiểm tra dữ liệu lúc chạy.

### `GameState`

Dataclass tự sinh constructor, biểu diễn đối tượng và phép so sánh theo dữ liệu.
Có `mark_for(player)` trả quân của ID 1/2 và property `current_mark` trả quân
của người đến lượt. Hai hàm này giúp tách ID người chơi khỏi giá trị quân trên board.

| Thuộc tính | Kiểu / mặc định | Vai trò |
|---|---|---|
| `board` | `list[list[int]]`, bắt buộc truyền | Ma trận bàn cờ |
| `current_player` | `int`, `1` | ID người đến lượt: 1/2 |
| `winner` | `int`, `-1` | -1 đang chơi, 0 hòa, 1/2 ID người thắng |
| `player1_mark` | `int`, `1` | Quân Player 1: 1=X, -1=O |
| `move_count` | `int`, `0` | Tổng số nước đã đánh |
| `last_move` | `Move | None`, `None` | Nước cuối, dùng để highlight |

Dataclass này **không bị đóng băng**: vẫn có thể sửa field trực tiếp.
Tính không sửa state cũ đến từ cách `apply_move()` sao chép dữ liệu,
không phải do Python cấm sửa `GameState`.

## 5. `game/rules.py`

### `create_initial_state(size: int = BOARD_SIZE, player1_mark: int = 1) -> GameState`

Tạo ván trống kích thước `size × size`. Chỉ nhận số nguyên từ 9 đến 15;
sai kiểu hoặc ngoài khoảng thì ném `ValueError`.

`[[0] * size for _ in range(size)]` tạo từng hàng riêng biệt. Không dùng
`[[0] * size] * size`, vì cách đó khiến nhiều hàng cùng trỏ đến một list.
Tham số `player1_mark=1` chọn quân cho Player 1, chỉ nhận 1/-1.
current_player bắt đầu bằng 1 nếu Player 1 cầm X, ngược lại bằng 2; X luôn đi trước.

### `get_legal_moves(state: GameState) -> list[Move]`

Nếu `is_terminal(state)` đúng, trả `[]`. Nếu chưa kết thúc, duyệt toàn bộ ma trận
và trả tọa độ các ô có giá trị 0, theo thứ tự hàng rồi cột.
Hàm không sửa state. RandomAgent dùng danh sách này để chọn nước hợp lệ.

### `check_winner(state: GameState) -> int`

Duyệt từng ô khác 0. Từ mỗi ô, đếm các quân cùng loại liên tiếp theo bốn hướng:

| `(dr, dc)` | Hướng |
|---|---|
| `(0, 1)` | Ngang, sang phải |
| `(1, 0)` | Dọc, xuống dưới |
| `(1, 1)` | Chéo chính, xuống phải |
| `(1, -1)` | Chéo phụ, xuống trái |

Mỗi bước cập nhật `r += dr`, `c += dc`. Dừng khi ra ngoài bàn hoặc gặp quân khác.
Khi đếm đủ `WIN_LENGTH`, trả ID người thắng 1/2 dựa trên player1_mark.
Nếu không có thắng: trả 0 khi bàn đầy, -1 khi vẫn còn ô trống.
Do điều kiện là `>= 5`, chuỗi dài hơn 5 vẫn thắng. Không kiểm tra hai đầu mở/chặn.

Hàm chỉ đọc board, không tự gán `state.winner`. Trên bàn không hợp lệ có cả hai
bên thắng, nó trả bên được tìm thấy trước; game bình thường dừng ngay khi có thắng.

### `is_terminal(state: GameState) -> bool`

Trả `state.winner != -1`. Không còn field is_terminal riêng trong GameState.
Khi tự dựng board trong test, cần cập nhật winner bằng check_winner(state).

### `get_winning_cells(state: GameState) -> set[Move]`

Trả các ô cần highlight. Nếu winner không phải 1/2, trả tập rỗng,
bao gồm trường hợp hòa. Hàm dựa vào field winner đã được cập nhật trước đó.

Lấy quân thắng bằng state.mark_for(state.winner). Với mỗi ô thuộc quân thắng,
xét bốn hướng như trên. Kiểm tra ô liền trước
`(row - dr, col - dc)`; nếu ô đó cùng quân thì bỏ qua hướng này vì chưa phải
đầu chuỗi. Từ đầu chuỗi, thu toàn bộ tọa độ liên tiếp vào `line`.
Nếu chuỗi đủ 5, thêm tất cả ô vào `cells` bằng `set.update()`.

Dùng `set` để các ô giao nhau không bị lặp. Hàm trả toàn bộ chuỗi dài hơn 5,
và tất cả các đường thắng của bên thắng nếu có nhiều đường đồng thời.

### `apply_move(state: GameState, move: Move) -> GameState`

Đây là hàm thực hiện luật cho một nước đi:

1. Từ chối nếu ván đã kết thúc.
2. Kiểm tra move là tuple đúng hai phần tử nguyên.
3. Kiểm tra tọa độ nằm trong bàn.
4. Kiểm tra ô chưa có quân.
5. Sao chép board bằng `[line[:] for line in state.board]`.
6. Ghi quân `state.current_mark` vào bản sao.
7. Tạo state mới: đổi ID bằng `3 - current_player`, tăng move_count, lưu last_move và giữ player1_mark.
8. Tính winner cho state mới, không lưu terminal riêng.
9. Trả state mới.

Sai điều kiện thì ném `ValueError`. Board cũ và từng hàng cũ không bị sửa;
chỉ copy list ngoài sẽ chưa đủ vì các hàng bên trong vẫn dùng chung.
Ngay cả nước thắng cũng đổi current_player, nên sau game over field này chỉ
là lượt kế tiếp theo quy tắc; kết quả thực tế đọc từ winner.

Các hàm luật giả định state là bàn vuông với giá trị 0/1/-1 hợp lệ;
chúng không kiểm chứng lại toàn bộ một state do bên ngoài tự dựng.

## 6. `game/controller.py`

### `GameController.__init__() -> None`

Tạo state mặc định 9×9 và `history = []`. Mỗi phần tử history là state trước
một nước đi được chấp nhận.

### `human_move(move: Move) -> bool`

Hàm gọi chuyển tiếp đến `play_move(move)`. Giữ tên dễ đọc cho luồng chuột từ UI.
Nó không tự biết mode hay người hiện tại có thật sự là human không;
UI chịu trách nhiệm chặn click khi đang lượt AI.

### `play_move(move: Move) -> bool`

Gọi `apply_move(self.state, move)` trong `try/except ValueError`.
Nếu sai, trả `False`, không đổi state/history. Nếu đúng, thêm state cũ vào history,
gán state mới rồi trả `True`. Dùng chung cho nước người và AI.

Lưu tham chiếu state cũ vào history là đủ trong luồng hiện tại vì apply_move
không sửa nó. Nếu code ngoài tự sửa các state cũ, lịch sử cũng có thể bị ảnh hưởng.

### `new_game(size: int = 9, player1_mark: int = 1) -> None`

Tạo lại state theo kích thước và quân Player 1 được chọn, xóa history. Không quản lý phase,
mode hoặc AI: đó là các field bên UI.

### `status` — property trả `str`

Đọc bằng `controller.status`, không có dấu ngoặc. winner bằng 1/2 báo thắng,
bằng 0 báo hòa, bằng -1 báo lượt đi. Dùng mark_for/current_mark để hiển thị X/O.

## 7. `agents/base.py`

### Các hằng cấu hình

- `AGENT_TYPES`: Human, Random, MiniMax + Alpha-Beta, MCTS + UCT.
- `GAME_MODES`: Human vs Human, Human vs AI, AI vs AI.
- `MCTS_ITERATIONS`: 100, 300, 500; các lựa chọn dự kiến.
- `EXPLORATION_CONSTANTS`: 0.5, 1.0, 1.4, 2.0; các lựa chọn dự kiến.

Đây là tuple cấu hình độc lập Pygame. UI hiện dùng AGENT_TYPES/GAME_MODES,
chưa dùng hai tuple thông số MCTS.

### `AgentConfig`

Dataclass dự phòng cho cấu hình agent: `agent_type="Human"`, `depth=2`,
`iterations=100`, `exploration_constant=1.4`. Không có method tự viết.
UI hiện **chưa tạo AgentConfig**; nó lưu lựa chọn thuật toán bằng `ai_choices`.
Các giá trị depth/iterations/c chưa ảnh hưởng ván chơi hiện tại.

### `Agent.choose_move(state: GameState) -> Move`

Interface trừu tượng dùng `ABC` và `@abstractmethod`. Class con phải triển khai
choose_move thì mới khởi tạo được. Quy ước: nhận state, trả tọa độ hợp lệ,
không sửa state. Thân hàm gốc ném `NotImplementedError`, không chứa thuật toán.

## 8. `agents/random_agent.py`

### `RandomAgent.choose_move(state: GameState) -> Move`

Kế thừa Agent. Lấy danh sách từ get_legal_moves; nếu rỗng, ném ValueError.
Nếu có, `random.choice(moves)` chọn ngẫu nhiên một tọa độ trong danh sách.
`random` là thư viện chuẩn, không cần pip. Không tìm kiếm cây hay đánh giá thế cờ.
Agent không tự đặt quân; UI chuyển kết quả cho controller.play_move().

## 9. `ui/pygame_ui.py`

### Import và các hằng giao diện

- `os`: đặt biến môi trường DPI trước khi khởi tạo Pygame.
- `perf_counter`: đo thời gian chọn nước AI.
- `pygame`: cửa sổ, sự kiện, chữ, hình vẽ và đồng hồ vòng lặp.
- Các bộ ba RGB như BACKGROUND, INK, MUTED, RED, BLUE, BOARD, GRID,
  WIN_HIGHLIGHT lần lượt là màu nền, chữ, chữ phụ, X, O, bàn, lưới, ô thắng.
- `BOARD_RECT`: vùng bàn, tọa độ `(46, 116)`, rộng/cao 558 pixel.
- `SIZE_SELECT`: vùng chọn kích thước.
- `MODE_BUTTONS`, `MARK_BUTTONS`, `AI_BUTTONS`: các Rect của nút mode,
  chọn quân Player 1 và chọn thuật toán cho hai player.
- `START_GAME`, `NEW_GAME`: Rect của hai nút hành động.

`pygame.Rect(x, y, width, height)` vừa xác định vùng vẽ, vừa dùng kiểm tra click
bằng `collidepoint()`. Biên phải/dưới không thuộc vùng va chạm.

### `PygameUI.__init__() -> None`

Đặt `SDL_WINDOWS_DPI_AWARENESS=permonitorv2` bằng `setdefault`, tức chỉ đặt
khi môi trường chưa có giá trị này. Mục đích tránh Windows kéo giãn bitmap gây mờ.
Sau đó khởi tạo Pygame, cửa sổ 1100×720 và caption.

Tạo bốn font cỡ 24, 21, 40, 28. `Font(None, ...)` lấy font FreeSans Bold
đi kèm Pygame, không lấy Segoe UI từ hệ điều hành.

Các field còn lại:

| Field | Ban đầu | Vai trò |
|---|---|---|
| `controller` | GameController mới | Giữ ván hiện tại |
| `phase` | SETUP | Cho cấu hình hoặc cho chơi |
| `size` | 9 | Kích thước đã chọn |
| `mode` | 0 | Chỉ số trong GAME_MODES |
| `player1_mark` | 1 | Player 1 cầm X hay O |
| `ai_choices` | Dict `{1: "Random", 2: "Random"}` | Thuật toán theo ID player |
| `random_agent` | RandomAgent | Đối tượng chọn nước |
| `last_ai_ms` | None | Thời gian lần chọn AI gần nhất |
| `next_ai_tick` | 0 | Mốc sớm nhất AI được đi, tính bằng ms của Pygame |

### `is_ai(player: int) -> bool`

Nhận ID player 1/2, không nhận giá trị quân X/O.
Mode 2: cả hai là AI. Mode 1: chỉ Player 2 là AI.
Mode 0: cả hai là người.

### `can_start() -> bool`

Kiểm tra mọi player là AI đều chọn Random. Nếu có AI chọn MiniMax/MCTS thì False.
Human vs Human không có phần tử phải kiểm tra; `all()` trên tập rỗng trả True.
Đây là kiểm tra thuật toán sẵn có, chưa bao gồm kiểm tra phase.

### `current_player_id() -> int`

Trả trực tiếp state.current_player, ID 1/2. ai_choices dùng dict với key 1/2;
các vòng lặp AI_BUTTONS dùng enumerate(..., start=1) để thống nhất ID.

### `text(text, position, color=INK, font=None) -> None`

Render chuỗi thành Surface rồi `blit` lên màn hình tại position.
Nếu không truyền font thì dùng self.font. Đối số True trong render bật khử răng cưa.
Hàm không tự xuống dòng hoặc căn lề.

### `button(rect, label, enabled=True, selected=False) -> None`

Chọn màu theo enabled/selected, vẽ hình chữ nhật bo góc và đặt chữ chính giữa.
Đây chỉ là **hàm vẽ**; enabled không tự chặn sự kiện. handle_event/start_game
phải kiểm tra điều kiện tương ứng để nút vô hiệu hóa đúng chức năng.

### `start_game() -> None`

Chỉ chạy khi đang SETUP và can_start() đúng. Reset controller theo size,
đổi phase thành PLAYING, xóa thời gian AI cũ và hẹn AI sau 300 ms.
Gọi khi đang PLAYING không làm reset ván.

### `handle_event(event: pygame.event.Event) -> None`

Xử lý theo thứ tự:

1. Mouse wheel trong SETUP: nếu chuột nằm trong SIZE_SELECT thì cộng event.y
   vào size, giới hạn bằng `max(9, min(15, ...))`, rồi kết thúc xử lý.
2. Bỏ qua sự kiện không phải click chuột trái.
3. Click New Game: reset board, về SETUP, xóa last_ai_ms. Các lựa chọn mode,
   size, mark và thuật toán vẫn giữ nguyên.
4. Click Start Game: gọi start_game().
5. Trong SETUP: click nửa trái/phải SIZE_SELECT để giảm/tăng size;
   chọn mode; chọn X/O cho Player 1; click AI selector để chuyển vòng qua
   `AGENT_TYPES[1:]`. Chỉ player là AI mới đổi được thuật toán.
6. Ngoài SETUP, nếu click vào bàn và hiện là lượt human thì đổi pixel sang
   `(row, col)`, gọi human_move(). Nếu được chấp nhận, hẹn lượt AI sau 300 ms.

Công thức cột:

```python
col = ((x - BOARD_RECT.x + 1) * self.size - 1) // BOARD_RECT.width
```

Nó khớp với cách chia biên ô bằng phép chia nguyên khi vẽ, kể cả 10×10 hoặc
15×15 không chia đều 558 pixel. Công thức hàng tương tự với y/height.
Controller tiếp tục chặn ô có quân và nước đi sau game over.

### `update_ai() -> None`

Không làm gì nếu chưa PLAYING, ván đã kết thúc, đang lượt người hoặc chưa tới
next_ai_tick. Nếu đủ điều kiện, gọi RandomAgent.choose_move(), đo thời gian
bằng perf_counter, đổi giây sang ms, rồi chuyển nước cho controller.play_move().
Sau đó hẹn lần tiếp theo sau 300 ms.

Khoảng 300 ms chỉ giúp nhìn được lượt đi, không tính vào AI time, và không dùng
sleep nên cửa sổ vẫn nhận sự kiện. AI time chỉ đo choose_move, không gồm đặt quân/vẽ.
Một RandomAgent dùng cho cả hai player được vì nó không giữ trạng thái riêng.

### `draw_board() -> None`

Vẽ panel trắng và nền beige. Nếu SETUP, chỉ vẽ lời nhắc và return, chưa vẽ lưới/quân.
Nếu PLAYING:

1. Lấy các ô thắng bằng get_winning_cells().
2. Tính Rect từng ô từ row/col và size thực tế.
3. Tô xanh ô thuộc chuỗi thắng; nếu không phải ô thắng mà là last_move thì tô vàng nhạt.
4. Vẽ X bằng hai đoạn thẳng, O bằng đường tròn; kích cỡ theo chiều rộng ô.
5. Vẽ lưới ngang/dọc theo kích thước đã chọn.

`rect.inflate(-3, -3)` thu vùng tô nhẹ để chừa khoảng quanh viền.
Highlight thắng ưu tiên hơn highlight nước cuối và chỉ tô ô thuộc chuỗi,
không tô toàn bộ hàng/cột ngoài chuỗi.

### `draw() -> None`

Vẽ toàn bộ một frame: nền, title, nhãn Board, phase, bàn, panel setup và các nút.
Trong SETUP hiển thị `Board (_ x _)`; PLAYING hiển thị kích thước thực.

Biến setup quyết định màu enabled của các nút cấu hình. Vẽ ba mode cùng hàng,
Player 1 với nút X/O, Player 2 nhận quân đối diện, và nhãn Human/AI tương ứng.
Tính first_player từ người cầm X. Căn phải câu “Player ... goes first” bằng
`1014 - self.small.size(first_label)[0]`.

Chỉ vẽ AI SETTINGS khi mode khác 0, chỉ vẽ selector của player là AI.
Khung thông số hiển thị reserved hoặc báo thuật toán chưa triển khai.
Cuối cùng vẽ status, Moves/size², AI time, Nodes, Start Game và New Game.
Nodes luôn là dấu gạch vì Random không duyệt cây tìm kiếm.

Sau game over, phase vẫn là PLAYING để giữ bàn kết quả; is_terminal(state)
chặn nước tiếp theo. Nút New Game mới đưa về SETUP.

### `run() -> None`

Tạo Clock và lặp khi running còn True. Mỗi vòng:

1. Lấy sự kiện từ pygame.event.get(). QUIT đặt running=False;
   sự kiện khác chuyển cho handle_event().
2. Gọi update_ai().
3. Gọi draw().
4. Gọi pygame.display.flip() để đưa frame lên cửa sổ.
5. clock.tick(60) giới hạn tốc độ khoảng tối đa 60 vòng/giây.

`finally: pygame.quit()` giải phóng tài nguyên cả khi vòng lặp gặp exception.
Không có thread AI; Random hiện đủ đơn giản để chạy trực tiếp trong vòng lặp.

## 10. `tests/test_rules.py`

Import unittest từ thư viện chuẩn. `RulesTests(unittest.TestCase)` chứa các method
có tên bắt đầu bằng test_ để unittest tự tìm. Không import UI/Pygame.

| Method | Nội dung kiểm tra |
|---|---|
| `test_player_ids_and_swapped_marks()` | Hai cách gán X/O, ID người đi trước, thắng đúng ID và highlight |
| `test_winning_cells()` | Bàn trống không highlight; X/O, bốn hướng, chuỗi 5/6, bàn 9/15 trả đúng tập ô thắng, không gồm quân lẻ |
| `test_variable_board_sizes()` | Kích thước 9–15, số ô hợp lệ, đánh góc dưới phải, state cũ giữ nguyên, thắng sát biên, chặn vượt biên, reset controller theo size; từ chối 8/16/9.5 |
| `test_random_agent()` | Random chọn nước hợp lệ, không sửa board, ném lỗi nếu terminal |
| `test_initial_state()` | Bàn trống 9×9, X đi trước, 81 nước hợp lệ, chưa kết thúc, count=0, chưa có last_move |
| `test_turns_and_immutability()` | X rồi O, đổi lượt, tăng count, lưu last_move; list hàng mới độc lập và state cũ không đổi |
| `test_invalid_moves()` | Từ chối ô đã có quân, tọa độ âm/vượt biên và số thực |
| `test_wins_all_directions_and_players()` | Cả X/O thắng đủ bốn hướng sau nước cuối; terminal, hết legal moves, chặn đánh tiếp |
| `test_more_than_five_and_blocked_ends()` | Nối khoảng trống thành chuỗi 6, hai đầu bị O chặn, X vẫn thắng |
| `test_draw()` | Dựng mẫu không có chuỗi thắng, đánh ô cuối để hòa, không cho đánh tiếp |
| `test_history_and_reset()` | Không thêm history cho nước sai; lưu đúng state trước mỗi nước; reset xóa history |

`subTest(...)` ghi rõ tổ hợp nào sai khi kiểm tra nhiều hướng/kích thước trong
một method. `assertRaises(ValueError)` xác nhận lỗi được ném đúng lúc.
Một số tests dựng board trực tiếp để tập trung vào luật, không mô phỏng toàn bộ
lịch sử lượt đi. `test_draw` dùng mẫu `(r + 2*c) % 4 < 2` để phân bố X/O,
đồng thời xác nhận check_winner trả -1 trước khi đánh ô cuối.

Khối `if __name__ == "__main__": unittest.main()` cho phép chạy trực tiếp file;
cách khuyến nghị từ thư mục gốc là:

```powershell
python -m unittest discover -s tests -v
```

Bộ test hiện có 11 method, không phải 11 tình huống đơn lẻ vì có nhiều subTest.
Nó không tự kiểm tra vị trí chữ, pixel hay sự kiện UI.

## 11. Các file còn lại

### `game/__init__.py`, `agents/__init__.py`, `ui/__init__.py`

Hiện các file này rỗng. Chúng đánh dấu thư mục là Python package,
không có hàm, state hay tác dụng khởi tạo riêng.

### `requirements.txt`

Chỉ có `pygame==2.6.1`: cố định phiên bản thư viện ngoài.
dataclasses, abc, random, time, os, unittest đều thuộc thư viện chuẩn.
Không cần cài thư viện font riêng.

### `README.md`

Hướng dẫn cài Python 3.11+, tạo venv, cài dependency, chạy game/tests,
cách chơi, kiến trúc và phần AI đã làm/chưa làm. Không phải file được game thực thi.

### `.gitignore`

`*__pycache__` bỏ qua cache bytecode; `*.venv` bỏ qua môi trường ảo theo pattern;
`.env` bỏ qua file biến môi trường cá nhân khi Git chưa theo dõi file đó.
Các pattern chỉ tác động Git, không ảnh hưởng luật hoặc giao diện.

### `.env` nếu có trên máy

Source hiện không có đoạn đọc `.env` hoặc dùng python-dotenv. Tạo file này
không tự đưa các giá trị vào os.environ, trừ khi IDE/công cụ chạy nạp chúng.
NOTE không ghi lại nội dung cấu hình cá nhân trong file này.

### `NOTE.md`

Tài liệu giải thích source; không tham gia chạy game.

## 12. Ví dụ theo dõi một ván

1. Chạy main.py → tạo PygameUI → phase SETUP.
2. Chọn bàn 12, mode Human vs AI, Player 1 cầm O.
3. is_ai(0)=False, is_ai(1)=True; Player 2 cầm X nên đi trước.
4. Start Game → controller.new_game(12) → phase PLAYING.
5. Sau mốc hẹn, update_ai chọn nước Random cho Player 2/X.
6. play_move → apply_move → state mới current_player=1 (Player 1 cầm O).
7. Người click → handle_event chuyển pixel sang row/col → human_move → play_move.
8. Mỗi frame draw_board lấy board mới và vẽ quân/nước cuối.
9. Nước thắng làm winner bằng ID 1/2; get_winning_cells lấy chuỗi để tô xanh.
10. New Game → xóa ván, về SETUP, giữ cấu hình để có thể đổi hoặc bắt đầu lại.

## 13. Những điểm cần chú ý khi mở rộng AI

- Chỉ có Random chạy thật. Chọn MiniMax/MCTS hiện làm can_start() trả False;
  không có chuyện âm thầm dùng Random thay cho thuật toán chưa triển khai.
- AgentConfig và hằng thông số là phần chuẩn bị, chưa nối vào UI.
- Phase, mode và việc quyết định bên nào là AI hiện nằm trong UI, không nằm trong GameState.
- Controller giữ history để popup History hiển thị các nước đi sau ván.
- Khi thêm agent mới, triển khai choose_move, nối lựa chọn agent và tham số trong UI,
  rồi cập nhật can_start/update_ai. Luật áp dụng nước vẫn dùng chung apply_move.
- Thuật toán nặng chạy đồng bộ trong update_ai có thể làm cửa sổ đứng trong lúc tính;
  đây là điểm cần xem xét khi tích hợp sau này, chưa có cơ chế chạy nền hiện tại.
- Thay BOARD_SIZE chỉ đổi mặc định ở create_initial_state; UI và controller còn
  giá trị mặc định 9 riêng. Thay WIN_LENGTH ảnh hưởng luật nhưng một số tests vẫn
  cố tình dựng trường hợp thắng 5 theo yêu cầu hiện tại.
