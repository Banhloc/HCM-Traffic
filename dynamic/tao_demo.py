"""Dựng bản demo Dynamic Dashboard tự chứa (một tệp HTML, không CDN, chạy được khi mất mạng).

    python dynamic/tao_demo.py --fixtures <thư mục giải nén hoặc dynamic_dashboard_Loc_v1.zip>

Nhúng Plotly (gói plotly đã khóa trong dashboard/requirements.txt), phiên replay 37 mốc,
historical_reference và hai danh mục ID (DEMO cho dữ liệu giả, main12 từ analysis/phase1/routes.json).
Fixture chỉ đọc từ ngoài Git; HTML ra nằm trong dynamic/out/ (đã .gitignore).
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import subprocess
import sys
import zipfile
from datetime import datetime
from pathlib import Path


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hop_dong as hd  # noqa: E402

ZIP_SHA_DA_CAP = "50db57d95fb5f9116e2ba5be3495d9a49a33f2c1751d1f325f1660909a4e55a7"  # theo DYNAMIC_DASHBOARD.md
CAN = ["fixtures/replay_session.json", "fixtures/historical_reference.json", "fixtures/latest_complete.json",
       "fixtures/latest_partial.json", "fixtures/latest_stale.json", "fixtures/latest_no_data.json"]


def doc_fixtures(src: Path) -> tuple[dict[str, bytes], str]:
    """Đọc fixture từ ZIP hoặc thư mục, kiểm SHA256SUMS. Trả (tệp, mô tả nguồn)."""
    if src.is_file():
        sha = hashlib.sha256(src.read_bytes()).hexdigest()
        with zipfile.ZipFile(src) as z:
            files = {n: z.read(n) for n in z.namelist() if not n.endswith("/")}
        moc = f"{src.name} sha256 {sha[:12]}…" + (" (khớp gói Kiên cấp)" if sha == ZIP_SHA_DA_CAP else " (KHÁC gói đã cấp)")
    else:
        files = {p.relative_to(src).as_posix(): p.read_bytes() for p in src.rglob("*") if p.is_file()}
        moc = f"thư mục {src.name}"
    sums = files.get("SHA256SUMS")
    if sums is None:
        raise SystemExit("Thiếu SHA256SUMS trong gói fixture")
    n = 0
    for line in sums.decode("utf-8").splitlines():
        if not line.strip():
            continue
        h, name = line.split("  ", 1)
        if name not in files or hashlib.sha256(files[name]).hexdigest() != h:
            raise SystemExit(f"Sai checksum hoặc thiếu tệp: {name}")
        n += 1
    for c in CAN:
        if c not in files:
            raise SystemExit(f"Gói fixture thiếu {c}")
    return files, f"{moc} · SHA256SUMS {n}/{n} khớp"


def git_head() -> str:
    try:
        return subprocess.run(["git", "-C", str(HERE), "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                              check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "ngoài git"


def build(fixtures: Path, routes: Path, out: Path, poll: int = 60) -> dict:
    """Kiểm gói fixture, dựng HTML tự chứa. Trả thông tin dùng lại cho provider."""
    from plotly.offline import get_plotlyjs  # chỉ cần khi dựng

    files, nguon = doc_fixtures(fixtures)
    rd = lambda n: json.loads(files[n].decode("utf-8"))  # noqa: E731
    replay = rd("fixtures/replay_session.json")
    demo = [{"id": r["segment_direction_id"], "road_name": r["road_name"], "direction_label": r["direction_label"]}
            for r in replay["frames"][0]["rows"]]
    if [c["id"] for c in demo] != hd.DEMO_IDS:
        raise SystemExit("Danh mục DEMO phải là DEMO_01…DEMO_12")
    ids = set(hd.DEMO_IDS)
    hd.kiem_phien(replay, ids)
    hist = hd.kiem_lich_su(rd("fixtures/historical_reference.json"), ids)
    latest = {}
    for n in CAN[2:]:
        latest[n.split("/")[-1][:-5]] = hd.kiem_snapshot(rd(n), ids)
    main12 = hd.catalog_main12(routes)

    cfg = {
        "catalogs": {"DEMO": demo, "main12": main12},
        "sessions": [dict(replay, label="fixture replay_session (SYNTHETIC)")],
        "historical": hist,
        "poll_seconds": max(30, min(60, poll)),
        "build": {"built_from": f"dynamic/tao_demo.py @ {git_head()} · {datetime.now().astimezone().strftime('%d/%m/%Y %H:%M')}",
                  "fixtures": nguon},
    }
    js = json.dumps(cfg, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = (HERE / "khung_dynamic.html").read_text(encoding="utf-8")
    html = html.replace("<script>/*__PLOTLY__*/</script>", f"<script>{get_plotlyjs()}</script>", 1)
    html = html.replace("/*__CFG__*/", js, 1)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(html.encode("utf-8"))
    return {"out": out, "nguon": nguon, "replay": replay, "historical": hist, "latest": latest,
            "sha256": hashlib.sha256(out.read_bytes()).hexdigest()}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fixtures", required=True, type=Path, help="thư mục đã giải nén hoặc ZIP dynamic_dashboard_Loc_v1")
    ap.add_argument("--routes", type=Path, default=HERE.parent / "analysis" / "phase1" / "routes.json",
                    help="registry công khai để dựng danh mục main12")
    ap.add_argument("--out", type=Path, default=HERE / "out" / "dynamic_demo.html")
    ap.add_argument("--poll", type=int, default=60, help="chu kỳ poll mặc định (giây, 30–60 theo kiến trúc)")
    a = ap.parse_args()
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    b = build(a.fixtures, a.routes, a.out, a.poll)
    print(f"Fixture: {b['nguon']}")
    print(f"Phiên replay {b['replay']['session_date']}: 37 mốc hợp lệ · historical {len(b['historical']['rows'])} dòng · danh mục DEMO 12 + main12 12")
    print(f"OK -> {b['out']} ({b['out'].stat().st_size / 1e6:.2f} MB, sha256 {b['sha256']})")


if __name__ == "__main__":
    main()
