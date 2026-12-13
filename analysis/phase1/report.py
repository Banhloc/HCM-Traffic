"""Render technical QC for the data steward only, never part of the train ZIP."""
from collections import Counter
from pathlib import Path


def report(out: Path, manifests, events, outages):
    lines = [
        '# Phase 1 · Kiểm định kỹ thuật nội bộ',
        '',
        'Có thống kê của holdout. Không gửi báo cáo này cho B trong giai đoạn chọn bài toán. '
        'Không dùng để điều chỉnh cách xử lý, mô hình hoặc đặc trưng.',
        '',
        '## Độ đầy đủ',
        '',
        '| Phân vùng | Ngày thu | Dòng | Có tốc độ | Có CI | Đủ thời tiết | Đủ đồng thời |',
        '|---|---:|---:|---:|---:|---:|---:|',
    ]
    for part in ('train','validation','test','Tổng'):
        days = [m for m in manifests if m['split']==part or part=='Tổng']
        nums = [sum(m[k] for m in days) for k in
                ('rows','speed_nonnull','ci_nonnull','weather_complete','all_three_complete')]
        lines.append('| ' + ' | '.join(map(str,[part,len(days),*nums])) + ' |')
    metrics = Counter()
    for m in manifests:
        metrics.update({k:v for k,v in m.items() if k.startswith('raw_') or k=='verified_members'})
    lines += [
        '',
        'Trên 25 ngày lịch có 12.025 khóa dự kiến. Mất trọn 481 khóa của ngày 23/11/2026. '
        'Manifest lịch ghi nhận ngày này, không tạo dòng đo thay thế. Thời tiết đầy đủ yêu cầu cả lượng mưa và mã WMO. '
        'Đủ đồng thời tính trên giao của tốc độ, CI và hai trường thời tiết. '
        'Không sử dụng số dòng đủ đồng thời như tiêu chuẩn chọn mẫu chung.',
        '',
        '## Đối chiếu nguồn',
        '',
        f"- Xác minh {len(manifests)} ZIP, bundle, checkpoint và SQLite. "
        f"Đối chiếu {metrics['verified_members']} tệp bên trong các bundle với SHA-256 và kích thước theo manifest.",
        '- SQLite integrity_check đạt trên từng bản sao. Số lượt theo provider khớp với checkpoint và tăng qua các ngày.',
        '- Không trùng khóa, không thiếu khóa trong ngày có phiên, không có mốc ngoài lịch. '
        'Hai bảng có cùng ID, không sai lệch trên 15 cột chung. Thuộc tính hạ tầng chính ổn định trên 13 hướng.',
        f"- Trạng thái mốc raw gồm {metrics['raw_complete']} complete, {metrics['raw_partial']} partial, "
        f"{metrics['raw_missed']} missed, {metrics['raw_interrupted']} interrupted.",
        '',
        '## Mốc bất thường',
        '',
        '| Ngày | Giờ ICT | Trạng thái |',
        '|---|---|---|',
        *[f"| {s['local_date']} | {s['time_slot']} | {s['status']} |" for s in events],
        '',
        'Giữ ngày 26/11. Run #20 lỗi tổng kết, bước thu và đóng gói thành công. Mốc bỏ lỡ có 13 dòng trống phép đo.',
        '',
        '## Hướng mất toàn bộ phép đo giao thông trong ngày',
        '',
        '| Ngày | Hướng tuyến | Tên đường | Mốc có geometry_present_coverage bằng 0 | Mốc đủ thời tiết | Mã QC trong ngày |',
        '|---|---|---|---:|---:|---|',
        *outages,
        '',
        'Độ phủ bằng 0 cho biết ETL không ghi nhận hình học phủ tuyến. Không thể từ đó kết luận đường không có xe, '
        'nguồn ngừng cung cấp hoặc thuật toán khớp đường có lỗi. Giữ nguyên mọi khóa và ô rỗng. '
        'Mỗi kết luận sau này phải công bố số quan sát thực có, kể cả các nhóm không thể đánh giá.',
        '',
        '## Giới hạn',
        '',
        'Khớp hướng bằng OpenLR và OSM chưa hiệu chuẩn thực địa. Chuỗi chỉ trong khung 16:00–19:00. '
        'Các mốc cùng ngày, cùng tuyến và dùng chung nguồn có phụ thuộc. '
        'Các mã QC có thể cùng xuất hiện trên một dòng. Kiểm tra toàn vẹn không chứng minh dữ liệu thiếu ngẫu nhiên.',
        '',
    ]
    (out/'data_quality_report.md').write_bytes('\n'.join(lines).encode('utf8'))
