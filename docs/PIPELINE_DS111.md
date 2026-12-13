# Kiến trúc pipeline và lựa chọn phạm vi DS111

[Phân công và lịch](PHAN_CONG_CONG_VIEC_DS111.md) · [Từ điển](../analysis/phase1/dictionary.tsv) · [Cấu hình](../analysis/study_scope.json)

## Luồng và hợp đồng dữ liệu

| Tầng | Đầu vào và xử lý | Bàn giao |
|---|---|---|
| Thu và ETL | Worker kiểm tra run, Actions thu TomTom và Open-Meteo, khớp OpenLR với OSM, kiểm tra độ phủ | Artifact ngày, inventory, CSV, checkpoint lưu riêng |
| Phase 1 | Xác minh digest ZIP, thành phần, checkpoint, integrity_check trên bản sao SQLite, kiểm lịch và khóa, đối chiếu 15 trường chung và số đếm log | Snapshot bất biến 20261213_v1 chỉ để tái lập |
| Phase 1B | Chọn cụm bằng hình học, lọc bảng full theo mã hướng và bảng gọn theo observation_id, giữ nguyên giá trị, chia theo ngày kế thừa | 20261213_main12_v1, registry dẫn xuất, manifest, lịch và gói train theo vai trò |
| Dự kiến sau Phase 1B | Kiên xử lý và phân tích, Hiển thiết kế và đánh giá ML, Lộc tích hợp dashboard và báo cáo | Mã từng phần có dependency riêng, dữ liệu trao đổi ngoài Git |

Một quan sát có khóa tự nhiên local_date × time_slot × segment_direction_id. Giữ nguyên observation_id để truy xuất qua hai bảng. Lịch kỳ vọng độc lập với phép đo. Trạng thái collector13_raw_* mô tả lần thu gốc. Mỗi phép đo có thể bị chặn ở bước chất lượng. Không tự gán trạng thái raw mới cho 12 hướng. Dùng train khi phát triển, mở validation theo giao thức đã thống nhất và khóa phương án trước khi mở test. Các báo cáo QC toàn kỳ chỉ dùng nội bộ.

## Chọn phạm vi bằng hình học

![Phân bố hướng tuyến và cạnh bị cắt](../reports/phase1b/study_scope.png)

[PDF vector](../reports/phase1b/study_scope.pdf) · Dữ liệu hình học © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright).

[scope.py](../analysis/scope.py) kiểm SHA-256 của paths.json trong registry main13_20261117_869a0f5a. Chiếu đường gấp khúc WGS84 sang UTM 48N (EPSG:32648). Với mỗi cặp trong 13 hướng, dùng khoảng cách ngắn nhất giữa hai hình học.

$$d(i,j)=\min_{p\in G_i,q\in G_j}\|p-q\|_2$$

Trên đồ thị đầy đủ 78 cạnh, Kruskal dựng cây khung có tổng trọng số nhỏ nhất. Sắp trọng số tăng dần, xét khoảng nhảy tuyệt đối giữa hai cạnh liên tiếp. Giữ các cạnh đến trước bước nhảy lớn nhất và chọn thành phần liên thông lớn nhất. Dừng nếu điểm cắt hoặc cụm lớn nhất không duy nhất.

Bước nhảy từ 4.997,89 m lên 12.523,86 m tách hướng Lê Quý Đôn khỏi cụm 12 hướng. Chỉ sau khi chọn, chương trình mới đối chiếu ID với quyết định đã khóa. Tất cả phân tích dùng cụm 12 hướng trên 8 đường. Không có phân tích riêng cho hướng bị loại.

Phạm vi được chốt sau kiểm toán. Phép tính chỉ dùng hình học tĩnh, nhưng kiến thức từ kiểm toán có thể ảnh hưởng gián tiếp đến quyết định. Không coi đây là tiêu chí đăng ký trước. Khoảng cách trong mẫu không đo kết nối đường bộ. Không suy rộng toàn TP.HCM.

## Tái lập

Xem [Phase 1](../analysis/phase1/README.md) và [lệnh Phase 1B](../README.md). Người phụ trách tái lập cần cache artifact và tệp registry đã ghim checksum. Hai ZIP train đủ để phát triển phần việc riêng. Bản clone công khai không kèm dữ liệu quan sát.

Khi cần khôi phục registry, lấy đúng tệp paths.json từ gói tham chiếu [v1.0.0-inputs](https://github.com/kienhuynh22/HCM-Traffic/releases/tag/v1.0.0-inputs) vào `data/reference/candidates/main13_20261117_869a0f5a/`. Không dùng bundle main12 cũ. Chạy các bước trong thư mục gốc, giữ môi trường riêng. Kết quả kiểm thử cần có đối chiếu từng dòng, lịch, ranh giới ngày, tính toàn vẹn nguồn và tái tạo được cả hai ZIP trong cùng môi trường.
