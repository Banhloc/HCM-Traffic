# Nguồn và phạm vi · DS111

Phiên bản 20261213_main12_v1 chỉ sử dụng 12 hướng thuộc 8 đường. Gói này chỉ có train 19/11–03/12/2026 theo giờ Việt Nam. Thiếu ngày 23/11. Có 14 ngày × 37 mốc × 12 hướng = 6.216 dòng. Mỗi hướng có 518 khóa. Không ghép với gói cũ.

## Thu thập

Mỗi 5 phút từ 16:00 đến 19:00, collector gốc yêu cầu 11 tile TomTom Orbis Vector Flow và 13 điểm Open-Meteo current. ETL giải mã OpenLR, khớp đồ thị OSM có hướng, chia khoảng không chồng lấp và ghép hạ tầng, thời tiết. CI là trung bình có trọng số chiều dài của một trừ tốc độ tương đối. Tốc độ là trung bình điều hòa theo chiều dài, bằng 0 nếu một khoảng hợp lệ có tốc độ 0. Mỗi phép đo có ngưỡng phủ 95% riêng và các cổng chất lượng. Thời tiết là quan sát hiện tại, cửa sổ giáng thủy có thể lặp. Chưa hiệu chuẩn độc lập ngoài thực địa.

## Phạm vi

Trên hình học tĩnh của 13 hướng ban đầu, chiếu UTM 48N (EPSG:32648), lấy khoảng cách ngắn nhất giữa hai đường và dựng cây khung nhỏ nhất bằng Kruskal. Cắt tại bước nhảy tuyệt đối lớn nhất trong dãy độ dài cạnh tăng dần (4,998 đến 12,524 km). Giữ thành phần lớn nhất. 12 hướng là phạm vi duy nhất. Quyết định sau kiểm toán có nguy cơ thiên lệch chọn mẫu. Tính gần nhau trong mẫu không chứng minh kết nối đường bộ hoặc đại diện toàn TP.HCM.

## Đọc gói

Giải nén rồi chạy `python verify.py` bằng Python 3.11. CSV dùng UTF-8 BOM, từ điển TSV tách bằng tab. 15 dòng đầu từ điển mô tả bảng gọn. Chủ động đọc ID dạng chuỗi. Không thay phép đo rỗng bằng số 0.

routes.csv chứa mã, tên, tọa độ đầu cuối và hạ tầng. calendar.csv phân biệt ngày vắng. daily_manifest.csv và summary.csv ghi số dòng, số hợp lệ và thiếu. collector13_raw_* và collector13_exceptions.csv chỉ mô tả phiên raw gốc. Không suy ra trạng thái raw mới cho 12 hướng. quality_codes.csv đếm số dòng chứa mã, một dòng có thể có nhiều mã. quality_by_route_day.csv tổng hợp theo hướng và ngày.
