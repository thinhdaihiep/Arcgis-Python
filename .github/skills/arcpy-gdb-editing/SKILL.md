---
name: arcpy-gdb-editing
description: Chỉnh sửa schema và dữ liệu File GDB bằng ArcPy an toàn trong ArcGIS Pro 3.1, với cursor, Editor, backup và validation rõ ràng.
---

# ArcPy GDB Editing

## Khi nào dùng

- Thêm/sửa/xóa field, insert/update/delete feature hoặc table row.
- Cần sử dụng `arcpy.da.SearchCursor`, `InsertCursor`, `UpdateCursor` hoặc `arcpy.da.Editor`.
- Workflow không được route qua MCP; dùng trực tiếp ArcPy.

## Phân loại operation

Phân biệt rõ:

- **Schema change:** AddField, DeleteField, AlterField, domains/subtypes/index.
- **Feature/table insert:** InsertCursor hoặc geoprocessing append/import.
- **Update existing rows:** UpdateCursor theo ObjectID/key/WHERE clause.
- **Delete:** DeleteFeatures hoặc cursor; destructive và cần xác nhận exact WHERE clause.
- **Truncate/overwrite:** thường destructive hơn DeleteRows/DeleteFeatures; cần explicit ủy quyền.

Không dùng update theo thứ tự row nếu không có stable key hoặc ObjectID contract.

## Preflight

Trước edit:

1. Confirm exact target và operation.
2. Backup GDB hoặc copy dataset/table sang scratch.
3. Inspect fields and types.
4. Count rows trước.
5. Xác nhận unique key nếu update theo key.
6. Confirm GDB không bị lock và không có edit session khác đang conflict.
7. Xác nhận overwrite/truncate/append policy.

Không mặc định backup bằng copy binary thư mục `.gdb` trong lúc GDB đang mở/locked.

## UpdateCursor an toàn

Chỉ truy cập fields cần thiết:

```python
import arcpy

fc = r"H:\GIS DATA\Python\HanhChinh.gdb\TEN_FEATURE_CLASS"
oid_field = arcpy.Describe(fc).OIDFieldName
fields = [oid_field, "TEN_FIELD"]

with arcpy.da.UpdateCursor(fc, fields, "TEN_FIELD IS NULL") as cursor:
    for oid, value in cursor:
        cursor.updateRow([oid, "GIA_TRI_MOI"])
```

Với Cursor, không hard-code thứ tự field trong values ngoài danh sách fields đã khai báo.

Nếu update geometry, validate shape và spatial reference:

```python
fields = ["SHAPE@", "OID@"]
with arcpy.da.UpdateCursor(fc, fields) as cursor:
    for shape, oid in cursor:
        # Validate shape before cursor.updateRow(...)
        pass
```

Không dùng `SHAPE@XY`, `SHAPE@TRUECENTROID` hoặc WKT/JSON nếu không hiểu output units/coordinate system.

## InsertCursor

Kiểm tra required/non-null fields trước insert:

```python
import arcpy

fc = r"H:\GIS DATA\Python\HanhChinh.gdb\TEN_FEATURE_CLASS"
fields = ["SHAPE@", "TEN_FIELD"]

with arcpy.da.InsertCursor(fc, fields) as cursor:
    cursor.insertRow([arcpy.PointGeometry(arcpy.Point(1.0, 2.0)), "GIA_TRI"])
```

Point construction chỉ đúng khi x/y đã được xác nhận theo spatial reference target. Với Z/M hoặc multipart/polyline/polygon, dùng API geometry tương ứng và validate shape.

## Editor sessions

Cho versioned/transactional/non-default operations, xem xét `arcpy.da.Editor`:

```python
with arcpy.da.Editor(r"H:\GIS DATA\Python\HanhChinh.gdb") as editor:
    # Mở các cursor; không edit nhiều workspace ngoài transaction nếu không cần.
    pass
```

Không dùng `Editor.startEditing(False, False); stopEditing(True)` mà không đọc tác dụng của `multiuser_mode`/workspace và không có try/finally. Không giả định Enterprise GDB semantics giống File GDB.

## Schema edits

Trước `AddField`/`AlterField`:

- field name và alias;
- type/length/precision/scale;
- nullable và default;
- domain/subtype;
- index/relationship impact;
- layer view symbology/tool references.

Sau schema edit reopen dataset và so expected fields.

## Delete policy

- Luôn ghi rõ WHERE clause hoặc ObjectID list.
- Verify count target trước delete.
- Không dùng empty WHERE clause để “delete all” nếu user không explicit.
- Với DeleteFeatures/Truncate, cần explicit xác nhận và backup.

## Validation

- count before/after theo đúng operation;
- target key/ObjectID có đúng;
- `UpdateCursor` row counts khớp expected;
- field values for sample rows;
- geometry count/type/empty/null/extent;
- GP warnings/errors nếu dùng management tools;
- reopen GDB/dataset sau edit.

Nếu chỉ một phần row được sửa, report exact row count và sample IDs, không report “success” chung chung.
