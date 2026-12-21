import os
from openpyxl import Workbook


def export_first_level_folder_names(folder_path, output_excel_path=r"D:\DanhSachThuMucCon.xlsx"):
    """Xuất danh sách tên các thư mục con ở lớp đầu tiên sang file Excel."""

    if not os.path.isdir(folder_path):
        raise FileNotFoundError(f"Không tìm thấy thư mục: {folder_path}")

    folder_names = sorted(
        name for name in os.listdir(folder_path)
        if os.path.isdir(os.path.join(folder_path, name))
    )

    wb = Workbook()
    ws = wb.active
    ws.title = "ThuMucCon_LopDau"
    ws.append(["Ten thu muc con"])

    for name in folder_names:
        ws.append([name])

    output_dir = os.path.dirname(output_excel_path)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)

    wb.save(output_excel_path)
    print(f"Đã xuất {len(folder_names)} thư mục con vào: {output_excel_path}")
    return folder_names


# Ví dụ: nhập đường dẫn thư mục cần xuất
folder_input = r"H:\DATA_1C3A1W2N\Ban do 2026\02. 25kmoi"
export_first_level_folder_names(folder_input, r"D:\Da tai 2025.xlsx")
