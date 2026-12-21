import arcpy

# --- Cấu hình ---
arcpy.env.workspace = r"D:\GIS DATA\Database\ChinhLy.gdb"
arcpy.env.overwriteOutput = True

fc= "Luoi_VN2000"
spatial_ref = arcpy.SpatialReference(3405)  # VN2000 UTM zone 48

# --- Kiểm tra tồn tại ---
if arcpy.Exists(fc):
    # Nếu FC tồn tại → làm rỗng
    arcpy.TruncateTable_management(fc)
else:
    # Nếu chưa tồn tại → tạo mới
    arcpy.CreateFeatureclass_management(
        arcpy.env.workspace,
        fc,
        "POLYLINE",
        spatial_reference=spatial_ref
    )

lat_min, lat_max = 4.0, 27.0
lon_min, lon_max = 97.0, 120.0

grid_step = 0.25      # khoảng cách giữa các đường lưới
spacing_deg = 0.01    # khoảng cách giữa các điểm nội suy trên đường

# --- Hàm tạo dãy float ---
def frange(start, stop, step):
    vals = []
    v = float(start)
    eps = step * 1e-9
    while v <= stop + eps:
        vals.append(round(v, 10))
        v += step
    if abs(vals[-1] - stop) > 1e-9:
        vals.append(round(stop, 10))
    return vals

# --- Tạo feature class ---
if arcpy.Exists(fc):
    arcpy.Delete_management(fc)

arcpy.CreateFeatureclass_management(
    arcpy.env.workspace, fc, "POLYLINE", spatial_reference=spatial_ref
)

# --- Ghi dữ liệu ---
with arcpy.da.InsertCursor(fc, ["SHAPE@"]) as cursor:

    # Vĩ tuyến (ngang)
    for lat in frange(lat_min, lat_max, grid_step):
        lon_points = frange(lon_min, lon_max, spacing_deg)
        pts = [arcpy.Point(lon, lat) for lon in lon_points]
        poly = arcpy.Polyline(arcpy.Array(pts), spatial_ref)
        cursor.insertRow([poly])

    # Kinh tuyến (dọc)
    for lon in frange(lon_min, lon_max, grid_step):
        lat_points = frange(lat_min, lat_max, spacing_deg)
        pts = [arcpy.Point(lon, lat) for lat in lat_points]
        poly = arcpy.Polyline(arcpy.Array(pts), spatial_ref)
        cursor.insertRow([poly])

print("✅ Xong! Đã tạo lưới 0.25° với đường polyline nhiều đỉnh trong", fc)
