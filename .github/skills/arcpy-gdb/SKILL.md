---
name: arcpy-gdb
description: Thao tác File Geodatabase (.gdb) trực tiếp bằng ArcPy trong ArcGIS Pro (không qua MCP) - chọn runtime, preflight, inspect schema/CRS/count, cursor edit, geoprocessing, scratch, validation và kiểm soát quyền ghi. Dùng khi người dùng hoặc tác vụ nhắc tới .gdb, File Geodatabase, arcpy, ArcGIS Pro Python.
---

# ArcPy GDB

## Khi nào dùng

- Inspect, sửa, tính toán trên `.gdb` bằng `arcpy` (ArcGIS Pro, không MCP).
- Không dùng cho `.gpkg` → xem `../gpkg-operations/SKILL.md`.
- Không dùng GDAL/ogr2ogr để ghi `.gdb`; OpenFileGDB chỉ đọc → xem `../gis-open-tools/SKILL.md`.

## Runtime và preflight

Khám phá interpreter (không hard-code cho máy khác):

```powershell
Get-ChildItem 'C:\Program Files\ArcGIS\Pro\bin\Python\envs' -Directory -ErrorAction SilentlyContinue |
  ForEach-Object { Join-Path $_.FullName 'python.exe' } | Where-Object { Test-Path $_ }
```

Baseline đã kiểm chứng tại máy dự án (2026-12-25): ArcGIS Pro 3.1.5, Python 3.9.16, license `ArcInfo`; extension `Spatial`, `Network`, `3D`, `GeoStats`, `DataInteroperability` available. Interpreter: `C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe`.

```python
import sys, arcpy
print(sys.version, sys.executable)
print(arcpy.GetInstallInfo()["Version"], arcpy.ProductInfo())
print(arcpy.CheckExtension("Spatial"))  # chỉ gọi khi tác vụ cần extension
```

- Viết code tương thích Python 3.9 (không `match`, không `int | str` runtime, không `zip(strict=True)`).
- Không `pip install arcpy`; không dùng `.venv` của project (không có `arcpy`).
- `arcpy` import/license lỗi → dừng, báo lỗi probe; không tìm cách lách license.

## Quy tắc an toàn ghi dữ liệu

- Đọc/inspect trước; không suy schema, CRS, count từ tên file.
- Tạo output mới hoặc copy sang scratch khi khám phá. In-place update/delete/field/schema/overwrite cần exact target + user ủy quyền rõ; mơ hồ → dừng hỏi.
- Giữ `arcpy.env.overwriteOutput = False`; chỉ bật trong process cho overwrite đã được duyệt.
- Trước mutation: xác nhận GDB không bị mở/khóa (ArcGIS Pro/QGIS/process khác). Lỗi lock/in-use → dừng, báo; không xóa lock file, không force.
- Backup GDB bằng copy thư mục khi không có process mở; verify bản copy.
- Dùng `with arcpy.da.*Cursor(...)` để đóng cursor; không mở nested cursor sửa cùng dataset.
- Không sửa field hệ thống (`OBJECTID`, `SHAPE`, `SHAPE_Length`, `SHAPE_Area`...). Không tự thêm field trùng tên (ArcGIS so khớp không phân biệt hoa thường).
- Lỗi `arcpy.ExecuteError` → in `arcpy.GetMessages(2)` và giữ nguyên lỗi, không báo success.

## Inspect (read-only)

```python
import arcpy
from pathlib import Path

fc = r"H:\DUONG_DAN\file.gdb\FeatureClass"
gdb = str(Path(fc).parent)
arcpy.env.workspace = gdb
print("Datasets:", arcpy.ListDatasets("*", "Feature"))
print("Feature classes:", arcpy.ListFeatureClasses())
print("Tables:", arcpy.ListTables())

if not arcpy.Exists(fc):
    raise FileNotFoundError(fc)
d = arcpy.Describe(fc)
print(d.dataType, getattr(d, "shapeType", None), d.spatialReference.name, d.spatialReference.factoryCode)
info = [(f.name, f.type, f.length, f.nullable, f.editable) for f in arcpy.ListFields(fc)]
print(info)
print("Count:", arcpy.management.GetCount(fc))
```

Kiểm tra thêm domains, subtypes, indexes, relationship nếu workflow liên quan. Feature class trong feature dataset: set workspace tới dataset để liệt kê, sau đó reset workspace về GDB.

## CRS và datum

| CRS | EPSG |
|---|---|
| WGS84 geographic | 4326 |
| VN-2000 geographic | 4756 |
| VN-2000 UTM 48N / 49N | 3405 / 3406 |
| WGS84 UTM 48N / 49N | 32648 / 32649 |

- Phân biệt geographic (độ) hay projected (mét) trước mọi tính toán. Buffer/area/distance dùng CRS projected có đơn vị phù hợp.
- Không thay 3405/3406 bằng 32648/32649 chỉ vì cùng zone. Không đoán CRS từ khoảng giá trị X/Y (ví dụ `< 200`).
- WGS84 ↔ VN-2000 phải có datum transformation tường minh:

```python
src_sr = arcpy.SpatialReference(3405)
dst_sr = arcpy.SpatialReference(4326)
print(arcpy.ListTransformations(src_sr, dst_sr))
# Chọn đúng tên transformation từ runtime theo vùng dữ liệu và chiều chuyển đổi
transformation = "<NAME_FROM_RUNTIME>"
```

- `geometry.projectAs(dst_sr, transformation)` hoặc `arcpy.management.Project(in_fc, out_fc, dst_sr, transformation)`.
- Không dùng `projectAs(target)` không transformation cho dữ liệu khác datum; không fallback im lặng. Không chép tên transformation từ script cũ khi chưa xác nhận runtime/vùng dữ liệu.

## Editing và cursor

- Backup/copy trước khi sửa. Update theo key ổn định (ObjectID hoặc key duy nhất đã kiểm tra):

```python
oid_field = arcpy.Describe(fc).OIDFieldName
with arcpy.da.UpdateCursor(fc, [oid_field, "FIELD_A"], "FIELD_A IS NULL") as cur:
    for oid, _ in cur:
        cur.updateRow([oid, "GIA_TRI_MOI"])
```

- `InsertCursor`: kiểm tra required/domain; geometry tạo đúng CRS/units; không dùng `SHAPE@XY` nếu chưa xác nhận coordinate system.
- Delete (`DeleteFeatures`, cursor): nêu rõ WHERE clause/OID list, đếm target trước, cần explicit ủy quyền; không xóa toàn bảng khi chưa rõ.
- Schema (`AddField`, `AlterField`, `DeleteField`): xác nhận tên/type/length/nullable/domain/default/index impact; mở lại dataset và so schema sau khi sửa.
- `arcpy.da.Editor` chỉ cần cho versioned/transactional cần thiết; File GDB cursor edit thường không cần.

## Geoprocessing

- Xác định tool, license và extension chính xác. Nếu cần extension:

```python
status = arcpy.CheckOutExtension("Spatial")
try:
    if status != "CheckedOut":
        raise RuntimeError("Spatial extension không khả dụng")
    # gọi tool
finally:
    arcpy.CheckInExtension("Spatial")
```

- Env rõ ràng: `workspace`, `scratchGDB`, `overwriteOutput=False`, `addOutputsToMap=False`; tạo scratch GDB bằng `CreateFileGDB` nếu chưa có và nằm trong workspace được phép.
- Luôn giữ messages và kiểm tra output tồn tại:

```python
try:
    res = arcpy.analysis.Buffer(in_fc, out_fc, "100 Meters")
    print(res.getMessages())
except arcpy.ExecuteError:
    print(arcpy.GetMessages(2))
    raise
```

- Buffer/area/distance phải khớp đơn vị CRS. Không blanket `RepairGeometry`/`buffer(0)` để sửa invalid geometry; ghi rõ policy (report/reject/skip/repair).
- Tool/license extension thiếu → báo limitation, không silently thay bằng phương pháp khác mà không nêu.

## Validation sau ghi

Mở lại output bằng `arcpy.Exists`/`Describe`: count, schema/fields, CRS/WKID, geometry type, extent, null/empty geometry, sample attributes, messages/warnings. Với dữ liệu WGS84/VN-2000 kiểm tra thêm vài control points/extent hợp lý. Một Result object trả về không chứng minh output đúng.

## Routing

- GeoPackage `.gpkg`: `../gpkg-operations/SKILL.md`.
- GDAL/OpenFileGDB/Excel/open-source: `../gis-open-tools/SKILL.md`.
