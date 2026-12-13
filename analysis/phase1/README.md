# Phase 1 · HCM-Traffic · Snapshot 20261213_v1

Snapshot phục vụ nhiều phân tích và bài toán ML. Bảng full giữ đủ 83 cột nguồn. Không gán nhãn, thời điểm dự báo, feature ML hoặc quy tắc chọn mẫu. Không có bước sửa giá trị, nội suy, chuẩn hóa hay huấn luyện. Mọi bước dùng thư viện chuẩn Python 3.11. Việc đọc artifact GitHub cần GitHub CLI với quyền Actions read.

## Tái lập từ thư mục gốc

Chạy lần lượt các lệnh sau trong PowerShell và dừng khi có lỗi. Không chạy đồng thời nhiều tiến trình ghi cùng cache.

```powershell
.\.venv\Scripts\python.exe -B analysis/phase1/fetch.py
.\.venv\Scripts\python.exe -B analysis/phase1/audit.py
.\.venv\Scripts\python.exe -B analysis/phase1/build.py
.\.venv\Scripts\python.exe -B analysis/phase1/test_phase1.py -v
.\.venv\Scripts\python.exe -B analysis/phase1/verify_train.py deliverables/phase1_B_train_20261213_v1.zip
```

- `sources.csv` ghim 24 phiên production theo ngày ICT, GitHub run ID, commit, artifact ID, kích thước và SHA-256 từ API GitHub. Không lấy trial, dry-run, schedule trễ hay phiên ngoài phạm vi. Giữ #20 vì lỗi bước tổng kết sau đóng gói. Danh sách rỗng ngày 23/11 phản ánh mất phiên. Không tự động chọn run mới nhất.
- `fetch.py` dùng GET trên repo kienhuynh22/HCM-Traffic. Cache gốc tại `data/snapshots/20261213_v1/<artifact_id>.zip`. Chạy lại khi đã có cache sẽ kiểm tra hash mà không kết nối mạng. Sau hạn lưu GitHub 90 ngày cần bảo quản và phục hồi các ZIP gốc từ bản sao nội bộ. Chỉ có mã nguồn sẽ không đủ. Không công khai ZIP raw hoặc checkpoint.
- `audit.py` kiểm ZIP theo nguồn đã ghim, SHA-256 của bundle và checkpoint theo sidecar, từng tệp theo archive_manifest.json, SQLite theo checkpoint_manifest.json và integrity_check trên bản sao chỉ đọc. Đối chiếu tổng lượt theo provider với ledger, trích hai CSV gốc và liên kết từng mốc raw. Không giải nén tùy ý đường dẫn trong tar. Có thể tái tạo thư mục trung gian `checked/` từ các ZIP.
- `proofs.json` ghim SHA-256 của từng audit.json, gồm nguồn, hash CSV, metadata kiểm tra và liên kết 37 snapshot. Đây là bằng chứng cố định của lần phát hành đầu. Không cập nhật tự động khi gặp sai lệch. `routes.json` trích nguyên tên và chiều dài theo ID từ `data/reference/candidates/main13_20261117_869a0f5a/paths.json`. Mỗi bản phát hành mới phải đối chiếu registry và nguồn trước khi ghim lại.
- `validate.py` kiểm schema, kiểu, miền dữ liệu, lịch 16:00–19:00 ICT bước 5 phút, ID, mã hướng, thông tin phiên bản, chính sách, coverage, cờ CI và bằng nhau của 15 trường chung qua observation_id. So sánh tỷ phần với dung sai 1e-9 do số thực. Giữ 13 dòng missed của ngày 26/11 16:00 với hash policy trống. Kiểm định chất lượng chỉ là kiểm tra kỹ thuật, không chứng minh độ chính xác thực địa.
- `build.py` dùng các tệp đã kiểm định và khóa bằng proofs.json. Nếu cache checked còn nguyên thì có thể chạy riêng bước này để tái tạo bảng, không thay thế kiểm toán ZIP gốc. Snapshot và gói B có sẵn phải trùng bản dựng mới, nếu khác thì dừng. Không sửa snapshot đã phát hành. Đổi phiên bản khi cần thay đổi. Hash nội dung từng tệp đáng tin cậy hơn hash ZIP khi thay đổi phiên bản zlib.
- `test_phase1.py` kiểm tập khóa theo ngày, cô lập giữa các tập, hash đầu ra, đối chiếu train với snapshot 14 ngày cũ nếu có và thử chèn ngày ngoài train. `verify_train.py` cũng được đóng kèm trong ZIP để B tự xác minh.

## Quyền sử dụng từng phần

Bản ghi các chỉ số kỹ thuật từ 24 runner logs được giữ riêng. build.py so sánh SHA-256 của toàn bộ bảng số đếm tái tạo từ inventory và CSV với digest đã khóa từ log. Không cần runner_counts.csv khi dựng lại. Báo cáo kiểm toán toàn kỳ chỉ sử dụng nội bộ.

Tại `data/processed/20261213_v1/`, hai bảng logic observations.csv và observations_full.csv được gộp theo ngày và lưu thành ba phân vùng. Không tạo CSV trộn test vào dữ liệu phát triển. Mỗi phân vùng có calendar.csv, daily_manifest.csv, slot_exceptions.csv, missing_by_column.csv, quality_codes.csv và quality_by_route_day.csv.

| Đường dẫn | Phạm vi | Sử dụng |
|---|---|---|
| train/ | 19/11–03/12 | Dữ liệu phát triển, EDA và chọn câu hỏi ML |
| validation/ | 04–09/12 | Chỉ dùng sau khi chốt câu hỏi và giao thức kiểm định |
| restricted/test/ | 10–13/12 | Giữ riêng để đánh giá sau khi khóa phương án |
| split_manifest.csv | 25 ngày lịch | Kế hoạch chia tạm, gồm cả ngày vắng |
| snapshot_manifest.csv và .json | 24 phiên có dữ liệu | Kiểm toán nội bộ toàn kỳ, không dùng lựa chọn mô hình |
| SHA256.json | Mọi tệp snapshot trừ chính nó | Kiểm tra toàn vẹn |

Phân vùng là cách ly tệp, không phải mã hóa hay phân quyền hệ điều hành. Những ai có quyền đọc thư mục gốc, cache hoặc GitHub Actions vẫn có thể truy cập dữ liệu. Không chia sẻ thư mục gốc cho B trong giai đoạn này. Gói Phase 1 cũ chỉ phục vụ kiểm toán. Chỉ giao các ZIP train main12 nêu trong [phân công](../../docs/PHAN_CONG_CONG_VIEC_DS111.md).

Bảo toàn 25 ngày lịch trong manifest, 24 ngày có dữ liệu trong bảng. Các ô rỗng ở cột mã lý do không nhất thiết là thiếu dữ liệu. Các mã QC có thể trùng nhau trên cùng dòng. Số phép đo hợp lệ phụ thuộc từng câu hỏi, không chọn model_ready làm điều kiện lọc chung. Tổng lượt ledger có cả lịch sử trước nghiên cứu. Không diễn giải thành số request của riêng 24 phiên.
