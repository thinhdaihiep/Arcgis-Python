# -*- coding: utf-8 -*-
import arcpy

gdb = r"D:\GIS DATA\Database\ChinhLy.gdb"

arcpy.env.workspace = gdb

old_field = "BenTa"
new_field = "DonVi"

# Chỉ lấy Feature Class nằm ở root của GDB
for fc in arcpy.ListFeatureClasses("TranDanh_*",feature_type="Point"):
    print(f"Đang kiểm tra: {fc}")

    # Lấy danh sách field
    fields = [f.name for f in arcpy.ListFields(fc)]

    # Chỉ đổi khi tồn tại BenTa và chưa có DonVi
    if old_field in fields:
        if new_field in fields:
            print(f"  -> Bỏ qua: '{new_field}' đã tồn tại.")
            continue

        try:
            arcpy.management.AlterField(
                in_table=fc,
                field=old_field,
                new_field_name=new_field,
                new_field_alias=new_field
            )
            print(f"  -> Đã đổi: {old_field} -> {new_field}")
            
        except Exception as ex:
            print(f"  -> Lỗi: {ex}")
    else:
        print(f"  -> Không có field '{old_field}'.")

print("Hoàn thành.")