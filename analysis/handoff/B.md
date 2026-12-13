# B · Thiết kế bài toán ML

Đọc method.md. Dùng observations_full.csv với đủ 83 cột, nối observations.csv và quality_flags.csv bằng observation_id. Khóa tự nhiên gồm local_date, time_slot, segment_direction_id. calendar_grid.csv là lịch kỳ vọng, không phải phép đo. missing_by_column.csv đếm ô trống. quality_reason_codes tách bằng dấu chấm phẩy. Mã trống là không gắn mã. model_ready là cờ lịch sử phụ thuộc CI và covariate, không dùng để lọc chung. Chọn câu hỏi ML chỉ trên 12 hướng train này. Không áp đặt nhãn hoặc giờ dự báo.
- PARTIAL_CAPTURE là mốc thu thiếu một phần. MISSING_CAPTURE là mất mốc, gồm 12 dòng ngày 26/11 lúc 16:00. Run #20 lỗi bước tổng kết sau đóng gói, vẫn giữ 36 mốc thu đầy đủ. WEATHER_MISSING là thiếu dữ liệu thời tiết. TRAFFIC_TIME_MISALIGNED là lệch thời gian giao thông. SOURCE_SCHEMA_INVALID báo dữ liệu nguồn vi phạm schema.
- TARGET_COVERAGE_LOW và ABSOLUTE_SPEED_COVERAGE_LOW báo thiếu độ phủ của CI và tốc độ. RELATIVE_SPEED_CONFLICT và ABSOLUTE_SPEED_CONFLICT báo xung đột. RELATIVE_POLICY_RESOLVED cho biết một xung đột tương đối được xử lý theo policy. Tách mã theo dấu chấm phẩy.
- ci_ready phản ánh CI có giá trị. model_ready còn yêu cầu thời tiết, thuộc tính đường và không có COVARIATE_CONFLICT. needs_review đánh dấu dòng cần xem lý do. Không sử dụng các cờ này như tiêu chuẩn chọn mẫu chung.
- Chưa hiệu chuẩn độc lập ngoài thực địa. Mẫu tuyến có chủ đích, không đại diện toàn TP.HCM. Đơn vị lặp theo ngày và tuyến, các dòng gần nhau phụ thuộc mạnh.

## Trước khi chọn mô hình

Chỉ khảo sát train để xác định câu hỏi, đầu ra, đơn vị dự đoán, phạm vi áp dụng, thời điểm ra quyết định và biến có sẵn. Ghi rõ nguồn từng feature, lúc có thể biết, quy tắc tạo nhãn, xử lý thiếu, baseline và tiêu chí đánh giá. Nếu chưa chứng minh được thời điểm khả dụng thì loại biến đó khỏi đầu vào dự báo cho đến khi kiểm chứng.

| Loại bài toán | Nguy cơ leakage và cách kiểm soát |
|---|---|
| Dự báo chuỗi thời gian | Dùng giá trị có sẵn tại thời điểm ra quyết định. As-of join theo thời gian sẵn sàng. Không suy từ scheduled_at rằng dữ liệu đã về. Nếu cần xác minh độ trễ, yêu cầu Kiên trích thông tin raw của train. Giữ nhãn nằm trọn trong split, loại cửa sổ nhãn chạm kỳ sau. Không nội suy hai phía. |
| Hồi quy hoặc phân loại cùng mốc | Nếu nhãn từ CI, loại CI, ci_raw, phân lớp dẫn xuất và cờ tiết lộ nhãn. Kiểm tra quan hệ với speed cùng nguồn. Nếu nhãn từ speed hay mưa, làm tương tự với biến nguồn, mã hoặc cửa sổ đồng thời. Chứng minh thông tin còn lại có sẵn độc lập. |
| Dự đoán mất dữ liệu hoặc bất thường | Không đưa cờ kết quả, lý do QC, độ phủ hậu nghiệm hoặc chính trạng thái rỗng định nghĩa nhãn vào X. Không lọc mất lớp cần dự đoán. |
| Khái quát sang tuyến mới | Chia theo ngày chỉ đánh giá tương lai trên tuyến đã biết. Nếu cần, kiểm tra thêm theo nhóm tuyến trong train, giữ các đoạn liên quan cùng nhóm. Rà soát tên, mã, tọa độ và đặc trưng nhận dạng tuyến. |
| Phân cụm, giảm chiều | Fit chuẩn hóa, PCA, phân cụm và chọn số cụm trên train. Phân biệt mô tả thăm dò với kiểm chứng ngoài mẫu. |
| Mô hình không gian hoặc dùng thời tiết | Tránh chia ngẫu nhiên các quan sát dùng chung tile, ô lưới hay cửa sổ đo. Trạng thái tuyến khác tại thời điểm tương lai cũng là thông tin tương lai. |

Khoảng 19:00–16:00 hôm sau kéo dài 21 giờ. Không dùng độ trễ theo vị trí dòng khi cần ngày lịch. Tại 24/11, giá trị hôm qua phải thiếu. Profile lịch sử của mỗi dòng dự báo chỉ dùng quá khứ hợp lệ, không chứa chính nhãn. ID phiên và metadata chất lượng chỉ dành cho kiểm toán trừ khi chứng minh được lý do và tính khả dụng.

Dùng các khối ngày nối tiếp bên trong train để thử nghiệm ban đầu. Không random split. Fit imputer, scaler, encoder, ngưỡng học từ dữ liệu, chọn feature và điều chỉnh mô hình trong phần huấn luyện từng fold. Chốt bài toán trước khi nhận validation 04–09/12. Test 10–13/12 giữ riêng đến khi khóa quy trình. Không dùng thông tin test để chọn câu hỏi, nhãn, cách xử lý, biến, mô hình hoặc tham số. Nếu một bài toán không phù hợp split tạm thời, trao đổi với Kiên trước khi mở holdout.
