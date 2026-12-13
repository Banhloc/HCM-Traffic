# Phân công công việc và bàn giao tài nguyên DS111

**XÂY DỰNG VÀ PHÂN TÍCH DỮ LIỆU CHUỖI THỜI GIAN VỀ ÙN TẮC GIAO THÔNG GIỜ CAO ĐIỂM CHIỀU TẠI TP.HCM**

Môn DS111 – Phân tích dữ liệu · Cập nhật ngày 14/12/2026 · Giờ Việt Nam (UTC+7)

| Mốc ngày 22/12/2026 | Yêu cầu |
|---|---|
| **18:00 – hạn nội bộ** | Khóa bản nộp, thử mở toàn bộ tệp, xác nhận đủ sản phẩm |
| **20:00 – hạn chính thức** | Hoàn tất nộp bài và lưu xác nhận |

## 1. Mục tiêu và việc cần làm ngay

**Trọng tâm là pipeline phân tích dữ liệu có thể tái lập.** Nhóm xây dựng bộ dữ liệu giao thông thực tế, khảo sát ùn tắc theo thời gian và không gian, phân tích liên hệ với thời tiết, hạ tầng và loại ngày. Nhóm ứng dụng Machine Learning (ML) cho một câu hỏi khả thi và trình bày kết quả qua dashboard.

| Thành viên | Phần việc | Bắt đầu ngày 14/12 |
|---|---|---|
| Huỳnh Chí Kiên | Data Pipeline & Data Analysis Lead | Bàn giao riêng hai ZIP train, kiểm tra phiên bản và cùng Hiển chốt câu hỏi |
| Nguyễn Hữu Bảo Lộc | Report, Dashboard & Presentation | Xác minh ZIP A, cập nhật hai phần báo cáo đã viết và phác thảo dashboard |
| Nguyễn Gia Hiển | Machine Learning & Evaluation | Xác minh ZIP B, đọc từ điển, đề xuất 2–3 câu hỏi và thống nhất một câu hỏi chính |

## 2. Dataset và tài nguyên chung

Kho mã nguồn chung [kienhuynh22/HCM-Traffic](https://github.com/kienhuynh22/HCM-Traffic) quản lý collector, ETL, phân tích, ML, dashboard và tài liệu. Xem [hướng dẫn gốc](../README.md), [kiến trúc và MST](PIPELINE_DS111.md), [từ điển](../analysis/phase1/dictionary.tsv) và [cấu hình phạm vi](../analysis/study_scope.json). Khi đọc bản độc lập, mở các đường dẫn tương ứng từ thư mục docs trên GitHub. Hai ZIP do Kiên chuyển riêng, không tải từ GitHub.

| Người nhận | Tệp | Cách dùng |
|---|---|---|
| Lộc | `phase1_A_main12_train_20261213_v1.zip` | Bảng gọn, danh sách tuyến và hạ tầng, phương pháp, kiểm định train, hướng dẫn dashboard |
| Hiển | `phase1_B_main12_train_20261213_v1.zip` | Cả hai bảng, lịch, cờ chất lượng, lý do thiếu, từ điển và hướng dẫn chống leakage |

**Phiên bản duy nhất cho toàn bộ đồ án là `20261213_main12_v1`.** Từ 19/11 đến 13/12/2026 có 25 ngày lịch, trong đó ngày 23/11 thiếu trọn phiên. Một dòng là một hướng tuyến tại một mốc của một ngày địa phương. Từ 16:00 đến 19:00 tính cả hai đầu, cách 5 phút có 37 mốc. Với 12 hướng trên 8 tên đường, mỗi ngày thu có 444 khóa. Tổng cộng 24 × 444 = **10.656 dòng theo lịch**. Gói phát triển chỉ dùng 14 ngày train, nên mỗi bảng quan sát có **6.216 dòng**. Không phải mọi dòng đều có đủ phép đo.

Collector thu 13 hướng. Bản nguồn `20261213_v1` chỉ phục vụ lưu trữ, truy xuất và tái lập. Nhóm dùng cây khung nhỏ nhất (MST) trên khoảng cách giữa hình học OSM, cắt tại bước nhảy lớn nhất của độ dài cạnh rồi giữ cụm lớn nhất gồm 12 hướng. Mục tiêu là nghiên cứu một cụm địa lý tập trung. Quyết định sau kiểm toán có nguy cơ thiên lệch chọn mẫu. Chỉ diễn giải trong phạm vi các hướng và khung giờ khảo sát.

### Cách đọc dữ liệu

- `observations.csv` gồm 15 cột để tổng hợp và hiển thị. `observations_full.csv` gồm 83 cột, giữ đủ 15 trường chung và bổ sung định danh, thông tin nguồn, trạng thái xử lý, độ phủ. Ghép hai bảng 1–1 qua `observation_id`, không dựa vào thứ tự dòng.
- `segment_direction_id` nhận diện một đoạn có chiều. Cùng tên Nguyễn Oanh có nhiều đoạn, kể cả hai đoạn cùng mã chiều. Với bảng gọn, nối nhiều–một sang `routes.csv` bằng cặp `road_name` và `direction_label`. Kiểm tra không tăng số dòng và đủ 12 mã sau nối.
- `ci` thuộc [0, 1], là trung bình theo chiều dài của một trừ tỷ lệ tốc độ so với mức thông thoáng. CI cao hơn biểu thị suy giảm tốc độ lớn hơn. `ci_raw` là kết quả trước cổng kiểm định, có thể còn giá trị khi CI bị chặn. Không dùng để bù CI thiếu.
- `current_speed_kmh` là tốc độ hiện tại (km/h), tổng hợp bằng trung bình điều hòa theo chiều dài. Tốc độ và CI dùng hai tập khoảng hợp lệ riêng. Coverage là tỷ phần chiều dài được chấp nhận, mỗi phép đo đòi hỏi ít nhất 95% và phải qua các kiểm tra khác.
- `ci_ready` cho biết CI có giá trị. `model_ready` còn phụ thuộc thời tiết và hạ tầng theo quy tắc ETL cũ. `needs_review` báo cần xem lý do. Không lọc chung theo một cờ. Tách `quality_reason_codes` bằng dấu chấm phẩy. Một dòng có thể có nhiều mã.
- Thiếu phép đo có thể do lỡ mốc, lỗi nguồn, xung đột, thiếu độ phủ hoặc thiếu thời tiết. Ô đo trống không phải số 0. CI bằng 0, tốc độ bằng 0 và mưa bằng 0 đều có nghĩa thực tế. Cột lý do trống thường chỉ không có mã. Báo cáo mẫu số theo chỉ tiêu.
- Trạng thái raw có tiền tố `collector13_` mô tả phiên thu gốc. Không suy ra mọi phép đo của 12 hướng đều hợp lệ từ một phiên complete.

## 3. Huỳnh Chí Kiên — Data Pipeline & Data Analysis Lead

**Đã hoàn thành đến Phase 1B.** Thiết kế và vận hành luồng thu TomTom, Open-Meteo và tham chiếu OSM với Cloudflare Worker và GitHub Actions. Tích hợp dữ liệu, kiểm tra nguồn, checksum, khóa, schema, lịch và chất lượng. Phase 1 đóng băng snapshot nguồn. Phase 1B chọn phạm vi bằng MST, dựng bộ 12 hướng, kiểm thử tái lập và tạo ZIP train cho hai vai trò. Phase 2A chưa triển khai.

**Công việc kế tiếp**

1. Lập quy tắc làm sạch và tiền xử lý, kiểm tra kiểu, đơn vị, khóa, ngày vắng, missing theo nguyên nhân và độ phủ. Gắn cờ ngoại lệ, đối chiếu nguồn trước khi quyết định xử lý. Không xóa mặc định các quan sát ùn tắc cao.
2. Thực hiện EDA phát triển trên train theo sáu hướng. Khảo sát đường cong theo giờ, so sánh không gian giữa các hướng, ngày thường với cuối tuần, thời tiết với giao thông, hạ tầng với ùn tắc, chất lượng và coverage. Khi so mưa, kiểm soát hướng, mốc giờ và loại ngày. Không cộng lặp cửa sổ mưa.
3. Xây dựng đặc trưng tổng quát và từ điển nguồn, đơn vị, thời điểm khả dụng. Phân tích thống kê có xét sự phụ thuộc giữa các mốc cùng ngày và các quan sát lặp trên tuyến. Báo cáo cỡ mẫu, độ bất định và giới hạn suy luận.
4. Rà soát leakage với Hiển, quản lý phân vùng, tích hợp sản phẩm và chạy lại từ đầu trong môi trường sạch. Chỉ mở EDA mô tả toàn kỳ sau khi khóa phương án ML.

**Bàn giao cho Lộc** gồm ZIP A, bảng hạ tầng, cách tính chỉ tiêu, biểu đồ và bảng tổng hợp có đơn vị, mẫu số, chú thích và nội dung phương pháp. Cập nhật dữ liệu cuối sau khi khóa ML. **Bàn giao cho Hiển** gồm ZIP B, schema, mã lý do, quy tắc chia tập, nguồn và thời điểm biến, thay đổi phiên bản, validation và test theo đúng mốc kiểm soát.

## 4. Nguyễn Hữu Bảo Lộc — Report, Dashboard & Presentation

### Báo cáo

Tiếp tục hai phần giới thiệu và mô tả dữ liệu đã viết. Phân biệt 13 hướng thu với 12 hướng nghiên cứu, thêm phương pháp MST và [hình phạm vi](../reports/phase1b/study_scope.png). Phối hợp Kiên viết thu thập, preprocessing, EDA, thống kê. Nhận phương pháp và kết quả ML từ Hiển. Tổng hợp hạn chế, kết luận, tài liệu tham khảo và nguồn hình. Kiểm tra cùng một bộ lọc cho cùng số liệu trên Word, PDF, dashboard và slide.

### Dashboard

| Màn hình đề xuất | Nội dung và tiêu chí đọc |
|---|---|
| 1. Tổng quan | Phiên bản, khoảng ngày, số hướng, số khóa và số đo hợp lệ |
| 2. Bản đồ | Định danh và chiều đi của 12 hướng, không nối nhầm các đường trùng tên |
| 3. Diễn biến theo giờ | CI và tốc độ theo 37 mốc, tách buổi, để khoảng trống khi thiếu |
| 4. So sánh hướng | Cùng khoảng ngày và giờ, hiển thị cỡ mẫu từng hướng |
| 5. Loại ngày | Ngày thường và cuối tuần, kèm số ngày |
| 6. Thời tiết | Lượng mưa (mm), mã thời tiết và liên hệ với giao thông |
| 7. Chất lượng | Mẫu số, tỷ lệ có phép đo, nguyên nhân thiếu |
| 8. ML nếu phù hợp | Baseline, mô hình, sai số và phạm vi đánh giá đã được duyệt |

Cung cấp bộ lọc ngày, giờ và hướng, tên chỉ tiêu và đơn vị rõ ràng. Hiển thị thiếu bằng khoảng trống hoặc ký hiệu, không thay bằng 0. Phát triển bằng ZIP A, gắn nhãn train 14 ngày. Sau khi khóa ML, thay dữ liệu bằng bản Kiên phát hành và đối chiếu lại số liệu. Ghi hướng dẫn cài đặt, vị trí đầu vào, lệnh chạy và cách kiểm tra dashboard.

### Thuyết trình

Chuẩn bị slide theo mạch câu hỏi → dữ liệu → phương pháp → phát hiện → hạn chế. Xây dựng kịch bản demo có bộ lọc cụ thể và ảnh dự phòng. Phân vai trình bày, diễn tập cùng Kiên và Hiển.

## 5. Nguyễn Gia Hiển — Machine Learning & Evaluation

### Chọn câu hỏi ngày 14/12

Đọc từ điển và khảo sát train. Viết 2–3 đề xuất, đánh giá tính khả thi với 14 ngày train và số mẫu thực có, thống nhất một bài toán chính cùng nhóm. Có thể chọn hồi quy, phân loại, dự báo hoặc hướng phù hợp khác. Không mặc định dự báo CI lúc 15:30.

| Mỗi đề xuất cần trả lời | Nội dung cần ghi |
|---|---|
| Câu hỏi và giá trị thực tế | Ai sử dụng kết quả, quyết định nào được hỗ trợ? |
| Mẫu và target | Một mẫu là gì, nhãn tính thế nào, xử lý nhãn thiếu ra sao? |
| Feature và thời điểm | Nguồn từng biến, khi nào có thể biết, độ trễ, có quan hệ trực tiếp với nhãn không? |
| Thiết kế đánh giá | Chia tập, baseline, mô hình, metric chính và phụ, tập mẫu chung |
| Khả thi và hạn chế | Số ngày độc lập, số mẫu từng nhóm, nguy cơ leakage và cách chặn |

### Thực nghiệm và diễn giải

- Xây dựng đặc trưng chuyên biệt, preprocessing trong từng fold và baseline có ý nghĩa thực tế. So sánh **ít nhất ba mô hình ML truyền thống ngoài baseline**. Chỉ bổ sung DL nếu dữ liệu và mục tiêu phù hợp.
- Tuning trên validation sau khi chốt câu hỏi. Ghi cấu hình, seed, phiên bản dữ liệu, điều kiện chọn mẫu và metric. Mọi phương pháp so sánh trên cùng tập khóa đánh giá. Báo cáo số mẫu không thể chấm.
- Khóa phương pháp với Kiên trước khi đánh giá test. So với baseline, phân tích sai số, trường hợp tốt và kém, đóng góp đặc trưng nếu phù hợp. Ghi hạn chế và kết luận theo bằng chứng. Bàn giao bảng và biểu đồ cho Lộc cùng phần diễn giải có thể đưa vào báo cáo.

## 6. Quy tắc bắt buộc phòng tránh data leakage

Leakage xảy ra khi thông tin ngoài phạm vi được phép ảnh hưởng đến mô hình hoặc quyết định nghiên cứu, khiến kết quả đánh giá quá lạc quan.

| Phân vùng 2026 | Mục đích |
|---|---|
| Train 19/11–03/12 | Chọn câu hỏi, EDA phát triển, thiết kế ban đầu và fit |
| Validation 04/12–09/12 | So sánh phương án và tuning sau khi chốt câu hỏi |
| Test 10/12–13/12 | Đánh giá cuối sau khi khóa phương án |

**Mọi thay đổi split phải thống nhất với Kiên trước khi thực nghiệm.** Thiết kế đánh giá phải phù hợp câu hỏi. Giữ nguyên khối ngày, không random split cho dự báo thời gian. Không tự thay đổi snapshot.

| Rủi ro | Ví dụ và biện pháp |
|---|---|
| Target leakage | Dùng ci_raw dự đoán ci cùng mốc có thể sao chép gần như trực tiếp nhãn đã qua kiểm định. Loại khỏi X. |
| Biến dẫn xuất | Nếu nhãn là lớp ùn tắc từ ngưỡng CI, bỏ chính CI, lớp và mọi bản mã hóa tương đương. Kiểm tra tốc độ cùng nguồn. |
| Temporal leakage | Dự báo lúc 16:00 cho 17:00 không được dùng quan sát 16:55 hay mưa thực đo lúc 17:00. scheduled_at không bảo đảm đã nhận và xử lý xong. |
| Tổng hợp lịch sử | Trung bình CI cùng tuyến và giờ tính trên cả train có thể chứa chính nhãn và ngày tương lai. Mỗi dòng dự báo chỉ dùng lịch sử đã có. Ngày 24/11 không được coi 22/11 là hôm qua. |
| Preprocessing leakage | Fit imputer, scaler, encoder, PCA, ngưỡng và chọn biến chỉ trên train của fold, sau đó transform phần đánh giá. |
| Metadata và cờ QC | model_ready, ci_ready, coverage hoặc mã lý do cùng mốc có thể tiết lộ kết quả, nhất là khi dự đoán thiếu dữ liệu. ID xử lý chỉ dùng truy vết. |
| Nhiễm train–test | Không dùng test, kể cả biểu đồ hoặc thống kê test, để chọn bài toán, xử lý, feature, threshold, mô hình hay hyperparameter. Khóa cả quy tắc cập nhật lịch sử trước khi chấm. |

EDA phát triển chỉ dùng train. EDA mô tả toàn kỳ phục vụ báo cáo sau khi phương án ML đã khóa. Không đưa phát hiện từ test trở lại vòng tinh chỉnh. Nếu phát hiện lỗi dữ liệu, dừng, báo Kiên và ghi lại ảnh hưởng đến tính độc lập của đánh giá.

## 7. Timeline và phối hợp

| Ngày | Huỳnh Chí Kiên | Nguyễn Hữu Bảo Lộc | Nguyễn Gia Hiển | Đầu ra cần hoàn thành |
|---|---|---|---|---|
| 14/12 | Giao train, duyệt split và câu hỏi | Sửa giới thiệu, phạm vi, phác thảo dashboard | Đề xuất 2–3 câu hỏi và chốt một | Xác minh hai ZIP, biên bản chọn bài toán |
| 15/12 | Làm sạch, rà soát missing và ngoại lệ | Hoàn thiện mô tả, thiết kế bộ lọc | Thiết kế nhãn, feature và baseline | Quy tắc dữ liệu, đặc tả ML, bố cục |
| 16/12 | Tiền xử lý, EDA train, biến chung | Dựng dashboard đầu tiên | Chạy baseline và mô hình đầu | Bảng đầu vào, biểu đồ thử, kết quả sơ bộ |
| 17/12 | Rà leakage, giao validation theo giao thức | Hoàn tất dashboard v1 | So sánh mô hình trên validation | Dashboard v1, bảng thực nghiệm |
| 18/12 | Thống kê train, rà soát và khóa phương án cùng Hiển | Tích hợp EDA và khung kết quả ML | Hoàn tất tuning, ghi cấu hình đã chốt | Khóa mẫu, feature, model và metric |
| 19/12 | Mở test nếu đủ điều kiện, chuẩn bị số liệu cuối | Tích hợp phân tích và ML sau phê duyệt | Đánh giá test, phân tích sai số | Kết quả cuối và dữ liệu hiển thị đã duyệt |
| 20/12 | Đối soát bảng, biểu đồ và EDA cuối kỳ | Hoàn thiện Word, PDF và dashboard | Giao mã, bảng, hình và diễn giải | Báo cáo hoàn chỉnh và gói ML |
| 21/12 | Chạy lại pipeline, tích hợp | Hoàn thiện slide, demo và diễn tập | Kiểm tra tái lập ML, diễn tập | Bản thử nộp, demo dự phòng |
| 22/12 | Kiểm tra và điều phối nộp | Thử mở PDF, slide và dashboard | Xác nhận mã và kết quả | Khóa trước 18:00, nộp và lưu xác nhận trước 20:00 |

Ngày 19/12 là mốc dự kiến, không tự động cấp quyền mở test. Nếu chưa khóa phương án, Kiên và Hiển thống nhất lại lịch. Lộc chỉ thay dữ liệu toàn kỳ sau xác nhận của Kiên.

### Checklist nghiệm thu và danh sách tệp

**Huỳnh Chí Kiên**

- [ ] Mã trong `analysis/`, cấu hình, `requirements-analysis.txt`, README, kiểm thử và lệnh chạy lại.
- [ ] Manifest, checksum, từ điển, quy tắc làm sạch, bảng QC và dữ liệu bàn giao riêng có phiên bản.
- [ ] Bảng EDA, thống kê, hình kèm đơn vị và mẫu số, biên bản kiểm tra leakage, bản tích hợp đã thử chạy.

**Nguyễn Hữu Bảo Lộc**

- [ ] Mã `dashboard/`, README, dependency hoặc lockfile, cấu hình mẫu không chứa bí mật.
- [ ] Báo cáo Word và PDF nhất quán với bảng đã duyệt, nguồn hình và tài liệu tham khảo.
- [ ] Slide, hình ảnh, kịch bản demo, bản dự phòng và kết quả thử chạy.

**Nguyễn Gia Hiển**

- [ ] Notebook hoặc source trong `modeling/`, README, dependency, cấu hình và seed.
- [ ] Đặc tả nhãn, thời điểm khả dụng, biên bản khóa phương án, bảng baseline và ít nhất ba mô hình.
- [ ] Biểu đồ, phân tích sai số, nội dung phương pháp và kết quả cho Lộc. Chuyển prediction riêng nếu phù hợp.

### Tên tệp và quản lý thay đổi

Dùng `<nhom>_<noi-dung>_<phien-ban-du-lieu>_<ngay>.<duoi>` cho sản phẩm xuất mới, ví dụ `eda_ci-theo-gio_20261213_main12_v1_20261218.png`. Giữ nguyên tên ZIP, schema, README và tệp chuẩn của pipeline. Ghi phiên bản dữ liệu, phạm vi train hay toàn kỳ, ngày tạo và commit trong ghi chú bàn giao.

1. Khi phát hiện sai lệch, gửi Kiên tên tệp, phiên bản, khóa lỗi và cách tái hiện qua kênh riêng. Không đính kèm dữ liệu hạn chế vào issue công khai.
2. Kiên đánh giá ảnh hưởng, tạo phiên bản mới nếu cần, kiểm thử và phát hành lại manifest, checksum, ZIP cùng danh sách thay đổi. Không ghi đè bản gốc.
3. Lộc và Hiển xác nhận checksum, cập nhật đường dẫn, chạy lại phần bị ảnh hưởng. Nếu holdout đã được mở, ghi rõ giới hạn trước khi đánh giá lại.

## 8. Chạy local và sử dụng GitHub

### Khởi động từ ZIP

Giải nén đúng gói vào thư mục riêng ngoài Git. Mở PowerShell trong thư mục có `verify.py`. Chạy `python -B verify.py` với Python 3.11. Kỳ vọng 12 hướng và 6.216 dòng train. Nếu kiểm tra thất bại, ngừng dùng gói và báo Kiên. Đọc README.md, method.md và dictionary.tsv trong gói. CSV dùng UTF-8 BOM. Có thể phát triển ngay từ ZIP, không cần khóa API, GitHub PAT hay chạy collector.

### Làm việc trong monorepo

| Phụ trách | Thư mục | Nhánh đề xuất cho công việc tiếp theo |
|---|---|---|
| Kiên | analysis/ | feat/data-analysis-pipeline |
| Lộc | dashboard/ | feat/dashboard-report |
| Hiển | modeling/ | feat/ml-experiments |
| Cả nhóm | docs/ | Theo nhánh của phần việc liên quan |

Nhánh tích hợp Phase 1 và 1B hiện là `feat/phase1b-study-scope`. Ba nhánh trong bảng là quy ước đề xuất. Lộc và Hiển tạo thư mục tương ứng khi có mã thực tế. Tách môi trường và dependency từng phần, không cài vào môi trường collector.

Ví dụ cho Lộc khi nhánh mới chưa tồn tại, chạy trong bản clone sạch. Hiển thay tên nhánh bằng `feat/ml-experiments`. Khi nhánh đã có trên remote, chuyển sang nhánh đó bằng `git switch --track origin/<ten-nhanh>` nếu chưa có local. Nếu đã có local, dùng `git switch <ten-nhanh>`.

```powershell
git clone https://github.com/kienhuynh22/HCM-Traffic.git
Set-Location HCM-Traffic
git fetch origin
git branch -a
git switch -c feat/dashboard-report origin/master
```

Nếu PR phân tích chưa được merge, tiếp tục phát triển với ZIP hoặc đọc tài liệu tại nhánh tích hợp. Không yêu cầu sửa master. Trước khi push, kiểm tra `git status -sb`, chỉ stage đường dẫn đã rà soát, xem `git diff --cached` và chạy kiểm thử của thành phần. Commit rồi dùng `git push -u origin HEAD` khi có quyền. Nếu dùng fork cá nhân, push nhánh lên fork và chọn đúng đích PR.

**Mọi PR phải chọn base repository `kienhuynh22/HCM-Traffic` và base branch `master`.** Ghi rõ thay đổi, phiên bản dataset và cách kiểm tra. Không đưa dữ liệu quan sát, ZIP, dự đoán từng dòng, notebook còn output nhạy cảm, credential hay báo cáo holdout lên Git. Không dispatch workflow, deploy Worker hay sửa cấu hình thu.
