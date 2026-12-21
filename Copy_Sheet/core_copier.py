import os
import shutil
from openpyxl import load_workbook


def normalize_maso(value):
    """Chuyển giá trị MASO về dạng chuỗi chuẩn."""
    if value is None:
        return ""
    if isinstance(value, float):
        if value.is_integer():
            return str(int(value))
        return str(value)
    return str(value).strip()


def find_maso_column(ws):
    """Tìm cột có tiêu đề MASO ở hàng 1."""
    for col in range(1, ws.max_column + 1):
        cell_value = ws.cell(row=1, column=col).value
        if cell_value is not None and str(cell_value).strip().lower() == "maso":
            return col
    raise ValueError("Không tìm thấy cột 'MASO' ở sheet đầu tiên của file Excel.")


def find_or_create_result_column(ws):
    """Tìm cột KET_QUA có sẵn hoặc tạo mới ở cột kế tiếp."""
    for col in range(1, ws.max_column + 1):
        cell_value = ws.cell(row=1, column=col).value
        if cell_value is not None and str(cell_value).strip().upper() == "KET_QUA":
            return col
    new_col = ws.max_column + 1
    ws.cell(row=1, column=new_col, value="KET_QUA")
    return new_col


def find_matching_folder(source_root, maso):
    """Tìm thư mục con ở cấp 1 của source_root khớp hoặc chứa chuỗi maso."""
    exact_path = os.path.join(source_root, maso)
    if os.path.isdir(exact_path):
        return exact_path

    try:
        for folder_name in os.listdir(source_root):
            folder_path = os.path.join(source_root, folder_name)
            if os.path.isdir(folder_path) and maso in folder_name:
                return folder_path
    except Exception:
        pass

    return None


def parse_extensions(extension_text):
    """Chuyển chuỗi đuôi tệp ngăn cách bởi dấu ; hoặc , thành tập hợp đuôi."""
    if not extension_text or not str(extension_text).strip():
        return set()

    extensions = set()
    for item in str(extension_text).replace(",", ";").split(";"):
        item = item.strip().lower()
        if not item:
            continue
        if not item.startswith("."):
            item = "." + item
        extensions.add(item)
    return extensions


def should_copy_file(src_path, dest_path, force_overwrite=False):
    """
    Quy tắc kiểm tra tệp:
    1. Nếu force_overwrite=True hoặc tệp đích chưa có: luôn chép.
    2. Nếu tệp đích đã có:
       - Ưu tiên mtime gần nhất (src_mtime > dest_mtime).
       - Nếu mtime bằng nhau: ưu tiên dung lượng lớn hơn (src_size > dest_size).
    """
    if force_overwrite or not os.path.exists(dest_path):
        return True, "Mới/Chép đè"

    try:
        src_stat = os.stat(src_path)
        dest_stat = os.stat(dest_path)

        src_mtime = round(src_stat.st_mtime, 2)
        dest_mtime = round(dest_stat.st_mtime, 2)

        if src_mtime > dest_mtime:
            return True, "Nguồn mới hơn"
        elif src_mtime < dest_mtime:
            return False, "Đích mới hơn"
        else:
            if src_stat.st_size > dest_stat.st_size:
                return True, "Dung lượng lớn hơn"
            else:
                return False, "Trùng hoặc nhỏ hơn"
    except Exception:
        # Nếu có lỗi khi đọc stat (vd quyền hạn), mặc định chép
        return True, "Không xác định stat"


def copy_folder_content(source_folder, target_folder, extensions, force_overwrite=False, stop_event=None):
    """
    Sao chép thư mục theo cây thư mục con:
    - Không xóa thư mục đích.
    - So sánh từng file theo quy tắc mtime và size (hoặc force_overwrite).
    """
    os.makedirs(target_folder, exist_ok=True)
    copied_count = 0
    skipped_count = 0

    for root, _, filenames in os.walk(source_folder):
        if stop_event and stop_event.is_set():
            break

        relative_root = os.path.relpath(root, source_folder)
        target_root = target_folder if relative_root == "." else os.path.join(target_folder, relative_root)

        for filename in filenames:
            if stop_event and stop_event.is_set():
                break

            _, ext = os.path.splitext(filename)
            if extensions and ext.lower() not in extensions:
                continue

            src_file = os.path.join(root, filename)
            dest_file = os.path.join(target_root, filename)

            do_copy, reason = should_copy_file(src_file, dest_file, force_overwrite)
            if do_copy:
                os.makedirs(target_root, exist_ok=True)
                shutil.copy2(src_file, dest_file)
                copied_count += 1
            else:
                skipped_count += 1

    return copied_count, skipped_count


def run_copy_process(
    excel_path,
    source_root,
    dest_root,
    file_extensions="",
    force_overwrite=False,
    log_callback=None,
    progress_callback=None,
    stop_event=None
):
    """
    Hàm thực thi toàn bộ luồng sao chép từ Excel:
    - Đọc file Excel
    - Quét từng hàng theo MASO
    - Cập nhật tiến độ và ghi kết quả vào KET_QUA
    """
    def log(msg, level="INFO"):
        if log_callback:
            log_callback(msg, level)

    if not os.path.isdir(source_root):
        raise FileNotFoundError(f"Thư mục nguồn không tồn tại: {source_root}")
    if not os.path.isfile(excel_path):
        raise FileNotFoundError(f"File Excel không tồn tại: {excel_path}")

    log("Đang mở file Excel...", "INFO")
    wb = load_workbook(excel_path)
    ws = wb[wb.sheetnames[0]]

    maso_col = find_maso_column(ws)
    result_col = find_or_create_result_column(ws)

    os.makedirs(dest_root, exist_ok=True)
    extensions = parse_extensions(file_extensions)

    # Đếm số hàng hợp lệ
    valid_rows = []
    for row in range(2, ws.max_row + 1):
        maso = normalize_maso(ws.cell(row=row, column=maso_col).value)
        if maso:
            valid_rows.append((row, maso))

    total = len(valid_rows)
    log(f"Tìm thấy {total} mã MASO cần xử lý.", "INFO")
    if extensions:
        log(f"Lọc theo đuôi tệp: {', '.join(sorted(extensions))}", "INFO")
    else:
        log("Sao chép tất cả loại tệp (không lọc đuôi).", "INFO")

    if force_overwrite:
        log("Chế độ: 🔄 Chép đè tất cả (bỏ qua so sánh tệp)", "WARN")
    else:
        log("Chế độ: 🔍 So sánh tệp (ưu tiên mtime mới nhất -> dung lượng lớn hơn)", "INFO")

    success_count = 0
    not_found_count = 0
    error_count = 0

    try:
        for idx, (row, maso) in enumerate(valid_rows, start=1):
            if stop_event and stop_event.is_set():
                log("Đã nhận lệnh dừng tiến trình!", "WARN")
                break

            source_folder = find_matching_folder(source_root, maso)
            if not source_folder:
                msg = f"Không tìm thấy thư mục cho mã: {maso}"
                ws.cell(row=row, column=result_col, value=msg)
                log(f"[!] {msg}", "WARN")
                not_found_count += 1
            else:
                target_folder = os.path.join(dest_root, os.path.basename(source_folder))
                try:
                    copied, skipped = copy_folder_content(
                        source_folder, target_folder, extensions, force_overwrite, stop_event
                    )
                    status_text = f"OK (Chép: {copied}, Bỏ qua: {skipped})"
                    ws.cell(row=row, column=result_col, value=status_text)
                    log(f"[✓] {maso}: Chép {copied} tệp, Bỏ qua {skipped} tệp -> {os.path.basename(source_folder)}", "SUCCESS")
                    success_count += 1
                except Exception as ex:
                    err_msg = f"Lỗi copy: {ex}"
                    ws.cell(row=row, column=result_col, value=err_msg)
                    log(f"[X] {maso}: {err_msg}", "ERROR")
                    error_count += 1

            if progress_callback:
                progress_callback(idx, total)

    finally:
        log("Đang lưu lại kết quả vào file Excel...", "INFO")
        try:
            wb.save(excel_path)
            wb.close()
            log(f"Đã lưu kết quả thành công vào file Excel: {excel_path}", "SUCCESS")
        except Exception as ex:
            log(f"Không thể lưu file Excel: {ex}. Hãy đảm bảo file Excel không bị mở bởi ứng dụng khác!", "ERROR")

    summary = {
        "total": total,
        "processed": success_count + not_found_count + error_count,
        "success": success_count,
        "not_found": not_found_count,
        "error": error_count,
        "stopped": stop_event.is_set() if stop_event else False
    }
    return summary
