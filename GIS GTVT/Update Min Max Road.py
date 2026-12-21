import arcpy


def update_min_max_road_width(
    layer_name="Đoạn tim đường bộ",
    actual_width_field="DoRongNenThucTe",
    min_width_field="DoRongNenNhoNhat",
    max_width_field="DoRongNenLonNhat",
):
    """Cập nhật trường độ rộng nền lớn nhất và nhỏ nhất cho các feature được chọn
    trong lớp 'Đoạn tim đường bộ' dựa trên giá trị thực tế của trường độ rộng nền.

    Parameters:
        layer_name (str): tên layer/feature class đang mở trong ArcGIS Pro
        actual_width_field (str): trường chứa độ rộng nền thực tế
        min_width_field (str): trường chứa giá trị độ rộng nền nhỏ nhất
        max_width_field (str): trường chứa giá trị độ rộng nền lớn nhất
    """
    values = []
    with arcpy.da.SearchCursor(layer_name, [actual_width_field]) as cursor:
        for row in cursor:
            value = row[0]
            if value is not None:
                values.append(float(value))

    if not values:
        raise arcpy.ExecuteError(
            f"Không có giá trị hợp lệ trong trường '{actual_width_field}' "
            f"của các feature đang được chọn trong '{layer_name}'."
        )

    min_value = min(values)
    max_value = max(values)

    with arcpy.da.UpdateCursor(layer_name, [min_width_field, max_width_field]) as cursor:
        for row in cursor:
            row[0] = min_value
            row[1] = max_value
            cursor.updateRow(row)

# Ví dụ gọi hàm trong ArcGIS Pro:
# update_min_max_road_width(
#     layer_name="Đoạn tim đường bộ",
#     actual_width_field="DoRongNenThucTe",
#     min_width_field="DoRongNenNhoNhat",
#     max_width_field="DoRongNenLonNhat",
# )
