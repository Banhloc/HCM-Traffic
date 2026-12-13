# HCM-Traffic · DS111 · Gói train cho thành viên B

**Phạm vi 19/11–03/12/2026, giờ Việt Nam (UTC+7).** Có 14 ngày thu, gồm 10 ngày thường và 4 ngày cuối tuần. Ngày 23/11 thiếu toàn bộ. Mỗi ngày có 13 hướng tuyến × 37 mốc cách nhau 5 phút từ 16:00 đến 19:00. Tổng cộng 6.734 khóa. Không có dữ liệu validation hoặc test trong gói.

B chọn câu hỏi ML và thiết kế nhãn, đặc trưng chuyên biệt, mô hình và cách đánh giá. Kiên phụ trách dữ liệu chung, EDA, thống kê, kiểm định và kiểm soát leakage. Nhóm chưa cố định biến đích, thời điểm phát dự báo hay chân trời. Các tên có chữ target trong bảng phản ánh cách ETL tính CI.

## Đọc và xác minh

Giải nén vào thư mục riêng. Chạy `python verify_train.py` bằng Python 3.11 để kiểm SHA-256, ngày, khóa, schema và các cột chung. Tệp CSV dùng UTF-8 có BOM và dấu phẩy. Đọc dạng chuỗi trước khi gán kiểu theo từ điển. Giữ ID dưới dạng chuỗi. Ô trống của phép đo nghĩa là thiếu, số 0 có ý nghĩa thật. Cờ boolean ghi true/false, không ép bằng bool trên chuỗi.

| Tệp | Cách dùng |
|---|---|
| observations_full.csv | Bảng chính giữ 83 cột. Khóa tự nhiên gồm local_date, time_slot, segment_direction_id. |
| observations.csv | Bản gọn 15 cột cho biểu đồ. Nối 1–1 qua observation_id, thứ tự dòng có thể khác. |
| dictionary.tsv | Từ điển đủ 83 cột, đọc bằng dấu tab. 15 dòng đầu cũng là schema bản gọn. Nhóm cột không thay thế kiểm tra khả dụng theo bài toán. |
| routes.json | 13 mã hướng, tên và chiều dài theo registry. Không nối chỉ bằng tên đường. |
| calendar.csv | Lịch đủ 15 ngày, gồm ngày thiếu. |
| daily_manifest.csv | ID GitHub, phiên bản code, hash ZIP, bundle, checkpoint, SQLite và CSV gốc, số lượng theo ngày. Hash CSV gốc áp dụng cho từng tệp trong artifact. |
| slot_exceptions.csv | Các mốc partial và missed theo giờ địa phương. |
| quality_codes.csv | Số dòng chứa từng mã. Một dòng có thể có nhiều mã. |
| quality_by_route_day.csv | Độ đầy đủ và số lần xuất hiện mã theo hướng và ngày. |
| missing_by_column.csv | Số ô rỗng mỗi cột. Mã lý do trống nghĩa là không gắn mã. |
| SHA256.json | Hash các tệp bàn giao sau khi gộp. |

## Quy trình thu và cách đọc chất lượng

GitHub Actions thực hiện phiên thu theo lịch. Mỗi mốc yêu cầu 11 tile TomTom Orbis Vector Flow v2 và 13 điểm Open-Meteo current. ETL giải mã OpenLR, đối chiếu hình học và chiều trên đồ thị OSM, chia khoảng đường không chồng lấp và ghép thuộc tính tĩnh cùng thời tiết. Hệ thống lưu raw, inventory, bảng công bố và checkpoint SQLite. Ở Phase 1, Kiên kiểm hash, tính toàn vẹn SQLite, khóa và ô chung rồi nối theo ngày, giữ nguyên giá trị. Có thể tra phiên nguồn tại https://github.com/kienhuynh22/HCM-Traffic/actions bằng run_id.

- CI là trung bình của 1 trừ tốc độ tương đối, có trọng số chiều dài trên khoảng hợp lệ. Tốc độ tuyệt đối là trung bình điều hòa có trọng số chiều dài, bằng 0 nếu có khoảng hợp lệ tốc độ 0. Hai phép đo có tập khoảng hợp lệ riêng, cần phủ ít nhất 95% và qua cổng chất lượng. Không suy ngược tốc độ thông thoáng.
- Open-Meteo cung cấp thời tiết hiện tại. Cửa sổ mưa dài 900 giây có thể lặp lại ở các mốc 5 phút. Cộng trực tiếp theo dòng có thể đếm trùng. ETL cho phép thời tiết cũ tối đa 900 giây, lệch về tương lai tối đa 60 giây và lưới cách tối đa 5 km. Hiệu lực, lịch thu, lúc nhận và lúc xử lý xong là các thời điểm khác nhau.
- Trong train có 6.354 dòng có tốc độ, 6.462 có CI, 6.677 đủ cả hai trường thời tiết và 6.304 đủ đồng thời. Đừng lọc đồng loạt theo một tiêu chí. Xác định mẫu hợp lệ theo từng câu hỏi và báo cáo mẫu số.
- PARTIAL_CAPTURE là mốc thu thiếu một phần. MISSING_CAPTURE là mất mốc, gồm 13 dòng ngày 26/11 lúc 16:00. Run #20 lỗi bước tổng kết sau đóng gói, vẫn giữ 36 mốc thu đầy đủ. WEATHER_MISSING là thiếu dữ liệu thời tiết. TRAFFIC_TIME_MISALIGNED là lệch thời gian giao thông. SOURCE_SCHEMA_INVALID báo dữ liệu nguồn vi phạm schema.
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
