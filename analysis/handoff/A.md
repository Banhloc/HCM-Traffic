# A · Dashboard và báo cáo

Đọc method.md trước. Dùng observations.csv và nối routes.csv qua cặp road_name, direction_label. Kiểm tra quan hệ nhiều–một, đủ 6.216 dòng và 12 hướng sau khi nối. Không gộp chỉ theo tên đường. day_of_week là số ISO 1–7. Trục thời gian gồm 37 mốc theo giờ địa phương. Hiển thị khoảng trống ngày 23/11 và tách các buổi chiều.

Gắn nhãn rõ **train 14 ngày**, trình bày số mẫu hợp lệ và tỷ lệ thiếu của từng chỉ tiêu theo bộ lọc. Không dùng số dòng đủ đồng thời làm mẫu số chung. Không cộng lượng mưa lặp theo ô thời gian hoặc theo tuyến. Không suy rộng toàn thành phố hay diễn giải tương quan như quan hệ nhân quả. Chỉ cập nhật toàn kỳ sau khi nhóm khóa phương án ML và cho phép sử dụng các phân vùng còn lại.
