import os
from openpyxl import Workbook


def compare_first_level_folders(folder_a, folder_b, output_excel_path=r"D:\So sanh.xlsx"):
    """So sánh các thư mục con ở tầng thứ nhất giữa 2 thư mục và xuất Excel."""

    def get_first_level_dirs(path):
        if not os.path.isdir(path):
            raise FileNotFoundError(f"Không tìm thấy thư mục: {path}")

        return {
            name for name in os.listdir(path)
            if os.path.isdir(os.path.join(path, name))
        }

    dirs_a = get_first_level_dirs(folder_a)
    dirs_b = get_first_level_dirs(folder_b)

    only_in_a = sorted(dirs_a - dirs_b)
    only_in_b = sorted(dirs_b - dirs_a)

    print("=== KẾT QUẢ SO SÁNH THƯ MỤC CON TẦNG THỨ NHẤT ===")
    print(f"Thư mục A: {folder_a}")
    print(f"Thư mục B: {folder_b}")
    print(f"Số thư mục con tầng 1 ở A: {len(dirs_a)}")
    print(f"Số thư mục con tầng 1 ở B: {len(dirs_b)}")

    if only_in_a:
        print(f"\nThiếu ở B so với A: {only_in_a}")
    else:
        print("\nB không thiếu thư mục nào so với A.")

    if only_in_b:
        print(f"Thiếu ở A so với B: {only_in_b}")
    else:
        print("A không thiếu thư mục nào so với B.")

    if not only_in_a and not only_in_b:
        print("\nHai thư mục giống hệt nhau về danh sách thư mục con tầng 1.")

    wb = Workbook()
    ws = wb.active
    ws.title = "Thieu_A"
    ws.append(["Ten thu muc A con thieu so voi B"])

    if only_in_a:
        for name in only_in_a:
            ws.append([name])
    else:
        ws.append(["Không có thư mục nào thiếu"])

    output_dir = os.path.dirname(output_excel_path)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)

    wb.save(output_excel_path)
    print(f"\nĐã xuất file Excel: {output_excel_path}")

    return {
        "so_luong_a": len(dirs_a),
        "so_luong_b": len(dirs_b),
        "chi_co_trong_a": only_in_a,
        "chi_co_trong_b": only_in_b,
        "file_excel": output_excel_path,
    }


# Nhập đường dẫn 2 thư mục cần so sánh
folder_1 = r"D:\DuLieu\ThuMuc1"
folder_2 = r"D:\DuLieu\ThuMuc2"

compare_first_level_folders(folder_1, folder_2, r"D:\So sanh.xlsx")
