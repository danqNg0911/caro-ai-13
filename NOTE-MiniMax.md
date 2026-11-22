# MiniMax Agent và tính năng lưu lịch sử ván chơi

## 1. MiniMax Agent

- Đã thêm class `MiniMaxAgent` trong `agents/minimax.py`.
- Agent này chọn nước đi theo kiểu tối ưu hóa `MiniMax` kết hợp `alpha-beta pruning` để giảm số nút cần xét, tăng hiệu năng khi độ sâu tìm kiếm lớn hơn.
- Cấu hình cơ bản:
  - `depth`: độ sâu tìm kiếm của thuật toán.
  - `choose_move()`: trả về nước đi tốt nhất.
  - `choose_move_with_stats()`: trả về cả nước đi và thống kê như `depth`, `nodes_traversed` để đánh giá hiệu quả tìm kiếm.
- Logic đánh giá (`_evaluate`) dựa trên các đường thắng có thể hình thành, ưu tiên các chuỗi gần chiến thắng và chặn đối thủ.
- Các nước đi khả dĩ được lọc qua `candidate_moves`, ưu tiên các ô gần vị trí đã được đánh và trung tâm bàn cờ để tăng độ tự nhiên của nước đi.

## 2. Tính năng ghi log lịch sử ván chơi

- `GameController` trong `game/controller.py` đã được mở rộng để lưu lịch sử và nhật ký nước đi.
- Mỗi lần thực hiện nước đi hợp lệ:
  - trước đó, state hiện tại được lưu vào `self.history`,
  - sau đó, state mới được cập nhật,
  - metadata của nước đi được ghi vào `self.move_log`.
- Mỗi mục log chứa thông tin như:
  - số thứ tự nước đi,
  - người chơi / quân cờ,
  - tọa độ nước đi,
  - agent thực hiện (Human / MiniMax + Alpha-Beta),
  - `depth`, `time_ms`, `nodes_traversed` nếu có.
- Khi bắt đầu ván mới bằng `new_game()`, hệ thống sẽ xóa lịch sử cũ và tạo `game_id` mới.
- Khi gọi `save_log()`, dữ liệu được lưu dưới dạng JSON vào thư mục `logs/` với tên theo mẫu:
  - `game_YYYYMMDD_HHMMSS_<game_id>.json`
- File log có dạng dữ liệu JSON bao gồm:
  - `game_id`, `started_at`, `board_size`, `player1_mark`,
  - `completed`, `winner`, `status`,
  - danh sách `moves` ghi lại toàn bộ nước đi trong ván.
