import os
import time
import shutil
from openpyxl import Workbook
from core_copier import (
    normalize_maso,
    find_maso_column,
    parse_extensions,
    should_copy_file,
    copy_folder_content,
    run_copy_process
)


def test_core():
    print("=== BẮT ĐẦU KIỂM THỬ CORE COPIER ===")
    test_dir = r"h:\GIS DATA\Python\Copy_Sheet\test_env"
    if os.path.exists(test_dir):
        shutil.rmtree(test_dir)
    os.makedirs(test_dir, exist_ok=True)

    src_root = os.path.join(test_dir, "source")
    dest_root = os.path.join(test_dir, "dest")
    os.makedirs(src_root, exist_ok=True)
    os.makedirs(dest_root, exist_ok=True)

    # 1. Test parse extensions
    assert parse_extensions(".pdf;.tif,.jpg") == {".pdf", ".tif", ".jpg"}
    assert parse_extensions("") == set()
    print("[1] Test parse_extensions: PASS")

    # 2. Test should_copy_file
    f_src = os.path.join(test_dir, "f_src.txt")
    f_dest = os.path.join(test_dir, "f_dest.txt")

    with open(f_src, "w", encoding="utf-8") as f:
        f.write("AAA")
    time.sleep(0.05)
    with open(f_dest, "w", encoding="utf-8") as f:
        f.write("AAA")

    # dest is newer -> should not copy
    ok, reason = should_copy_file(f_src, f_dest, force_overwrite=False)
    assert not ok, f"Expected False because dest is newer, got {ok} ({reason})"

    # force_overwrite=True -> should copy
    ok, reason = should_copy_file(f_src, f_dest, force_overwrite=True)
    assert ok, f"Expected True for force_overwrite, got {ok}"

    # update src to be newer
    time.sleep(0.05)
    with open(f_src, "w", encoding="utf-8") as f:
        f.write("AAA_UPDATED")
    ok, reason = should_copy_file(f_src, f_dest, force_overwrite=False)
    assert ok, f"Expected True because src is newer, got {ok} ({reason})"

    # same mtime, src larger size
    mtime_now = time.time()
    with open(f_src, "w", encoding="utf-8") as f:
        f.write("1234567890")  # 10 bytes
    with open(f_dest, "w", encoding="utf-8") as f:
        f.write("123")  # 3 bytes
    os.utime(f_src, (mtime_now, mtime_now))
    os.utime(f_dest, (mtime_now, mtime_now))
    ok, reason = should_copy_file(f_src, f_dest, force_overwrite=False)
    assert ok, f"Expected True because src has larger size, got {ok} ({reason})"

    # same mtime, src smaller size
    with open(f_src, "w", encoding="utf-8") as f:
        f.write("1")  # 1 byte
    os.utime(f_src, (mtime_now, mtime_now))
    ok, reason = should_copy_file(f_src, f_dest, force_overwrite=False)
    assert not ok, f"Expected False because src is smaller, got {ok} ({reason})"
    print("[2] Test should_copy_file logic: PASS")

    # 3. Test Excel run_copy_process
    folder_1 = os.path.join(src_root, "BanDo_1234")
    os.makedirs(folder_1, exist_ok=True)
    with open(os.path.join(folder_1, "map.pdf"), "w") as f:
        f.write("PDF map content")
    with open(os.path.join(folder_1, "map.tif"), "w") as f:
        f.write("TIF map content")
    with open(os.path.join(folder_1, "readme.txt"), "w") as f:
        f.write("TXT content")

    excel_file = os.path.join(test_dir, "test_excel.xlsx")
    wb = Workbook()
    ws = wb.active
    ws.cell(row=1, column=1, value="STT")
    ws.cell(row=1, column=2, value="MASO")
    ws.cell(row=1, column=3, value="GHI_CHU")
    ws.cell(row=2, column=1, value=1)
    ws.cell(row=2, column=2, value="1234")  # Existing
    ws.cell(row=3, column=1, value=2)
    ws.cell(row=3, column=2, value="9999")  # Non-existing
    wb.save(excel_file)
    wb.close()

    logs = []
    summary = run_copy_process(
        excel_path=excel_file,
        source_root=src_root,
        dest_root=dest_root,
        file_extensions=".pdf;.tif",
        force_overwrite=False,
        log_callback=lambda msg, lvl: logs.append((lvl, msg)),
        progress_callback=lambda c, t: print(f"Progress: {c}/{t}")
    )

    assert summary["success"] == 1
    assert summary["not_found"] == 1
    assert os.path.exists(os.path.join(dest_root, "BanDo_1234", "map.pdf"))
    assert os.path.exists(os.path.join(dest_root, "BanDo_1234", "map.tif"))
    assert not os.path.exists(os.path.join(dest_root, "BanDo_1234", "readme.txt")), "TXT should be filtered out"
    print("[3] Test run_copy_process & extension filtering: PASS")

    # Clean up test env
    shutil.rmtree(test_dir)
    print("=== TẤT CẢ KIỂM THỬ CORE ĐỀU ĐẠT CHUẨN! ===")


if __name__ == "__main__":
    test_core()
