import os
import shutil
from openpyxl import load_workbook


SOURCE_ROOT = r"D:\Kho Ban do\Quan khu - 25k"
EXCEL_PATH = r"D:\Thinh-2026\Cap phat ban do so\Don vi\Da Nang\BangChap_DN.xlsx"
DEST_ROOT = r"D:\Thinh-2026\Cap phat ban do so\Don vi\Da Nang\Bang chap"

# Để trống để sao chép tất cả loại file.
# Ví dụ bắt buộc: .pdf;.tif;.jpg
FILE_EXTENSIONS = ""


def normalize_maso(value):
    """Chuyển giá trị MASO về dạng chuỗi chuẩn để dùng làm tên thư mục."""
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
    raise ValueError("Không tìm thấy cột 'MASO' ở sheet đầu tiên.")


def find_matching_folder(source_root, maso):
    """Tìm trên thư mục con lớp đầu tiên của source_root những thư mục có chứa chuỗi MASO."""
    exact_path = os.path.join(source_root, maso)
    if os.path.isdir(exact_path):
        return exact_path

    for folder_name in os.listdir(source_root):
        folder_path = os.path.join(source_root, folder_name)
        if os.path.isdir(folder_path) and maso in folder_name:
            return folder_path

    return None


def parse_extensions(extension_text):
    """Chuyển chuỗi đuôi file bắt buộc có dấu chấm thành tập hợp đuôi."""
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


def copy_folder(source_folder, target_folder, extensions):
    """Sao chép toàn bộ thư mục hoặc chỉ các file có đuôi nằm trong danh sách."""
    if not extensions:
        shutil.copytree(source_folder, target_folder)
        return

    os.makedirs(target_folder, exist_ok=True)

    for root, dirnames, filenames in os.walk(source_folder):
        relative_root = os.path.relpath(root, source_folder)
        target_root = target_folder if relative_root == "." else os.path.join(target_folder, relative_root)

        for filename in filenames:
            _, extension = os.path.splitext(filename)
            if extension.lower() in extensions:
                os.makedirs(target_root, exist_ok=True)
                shutil.copy2(os.path.join(root, filename), os.path.join(target_root, filename))


def copy_folders_from_excel(excel_path, source_root, dest_root):
    """Copy các thư mục theo danh sách MASO trong Excel."""
    if not os.path.isdir(source_root):
        raise FileNotFoundError(f"Không tìm thấy thư mục nguồn: {source_root}")

    wb = load_workbook(excel_path, data_only=True)
    ws = wb[wb.sheetnames[0]]

    maso_col = find_maso_column(ws)
    result_col = ws.max_column + 1
    ws.cell(row=1, column=result_col, value="KET_QUA")

    os.makedirs(dest_root, exist_ok=True)

    extensions = parse_extensions(FILE_EXTENSIONS)

    for row in range(2, ws.max_row + 1):
        maso = normalize_maso(ws.cell(row=row, column=maso_col).value)
        if not maso:
            continue

        source_folder = find_matching_folder(source_root, maso)
        if not source_folder:
            ws.cell(row=row, column=result_col, value=f"Không tìm thấy thư mục: {maso}")
            print(f"Không tìm thấy thư mục: {maso}")
            continue

        target_folder = os.path.join(dest_root, os.path.basename(source_folder))

        try:
            if os.path.exists(target_folder):
                shutil.rmtree(target_folder)
            copy_folder(source_folder, target_folder, extensions)
            ws.cell(row=row, column=result_col, value="OK")
            print(f"OK: {maso} -> {source_folder}")
        except Exception as ex:
            ws.cell(row=row, column=result_col, value=f"Lỗi copy: {ex}")
            print(f"Lỗi copy {maso}: {ex}")

    wb.save(excel_path)
    wb.close()
    print(f"Hoàn tất. Kết quả được ghi vào cột 'KET_QUA' trong: {excel_path}")

if __name__ == "__main__":
    copy_folders_from_excel(EXCEL_PATH, SOURCE_ROOT, DEST_ROOT)
