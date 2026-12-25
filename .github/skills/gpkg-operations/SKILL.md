---
name: gpkg-operations
description: Đọc, tạo, sửa, chuyển đổi và kiểm tra GeoPackage (.gpkg) bằng GDAL/OGR (osgeo) trong ArcGIS Pro Python hoặc open tools - inspect layer/schema/CRS/count, ghi layer/table, GDB↔GPKG, transaction, validate. Dùng khi người dùng hoặc tác vụ nhắc tới .gpkg, GeoPackage, geopackage, ogr, gdal, chuyển đổi GDB sang GPKG.
---

# GeoPackage Operations

## Khi nào dùng

- Inspect, tạo, cập nhật, append, xóa, chuyển đổi, validate `.gpkg`.
- GeoPackage là 1 file SQLite chứa nhiều vector layer + attribute table + metadata tables (`gpkg_contents`, `gpkg_geometry_columns`, `gpkg_spatial_ref_sys`); mỗi layer có thể có CRS riêng.
- Thao tác `.gdb` bằng ArcPy → `../arcpy-gdb/SKILL.md`. Excel/không gian open-source → `../gis-open-tools/SKILL.md`.

## Runtime đã kiểm chứng (2026-12-25, máy dự án)

- Pro Python (`C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe`, Python 3.9.16) có `osgeo` GDAL 3.4.0e: driver `GPKG` đọc **và ghi**, driver `OpenFileGDB` chỉ đọc; không có driver `FileGDB`.
- ArcPy **đọc được** GPKG: `arcpy.Exists(gpkg)` → `True` (Workspace); `arcpy.env.workspace = gpkg; arcpy.ListFeatureClasses()` trả `['main.<layer>']`; `ListTables()` trả `['main.<table>']`; đường dẫn layer `gpkg\layer` hoặc `gpkg\main.layer` đều Describe được; `CopyFeatures`/`CopyRows` GPKG→GDB chạy OK.
- ArcPy **không tạo/ghi được** feature class/table trong GPKG (`CreateFeatureclass` thất bại). Mọi ghi GPKG phải qua OGR/GDAL.
- Không có `ogr2ogr`/`ogrinfo`/`qgis_process`/`sqlite3` trên PATH; không có geopandas/pyogrio/fiona/shapely trong Pro Python hay `.venv`. Dùng trực tiếp API `osgeo.ogr`/`osgeo.gdal` (hoặc python `sqlite3` để đọc metadata).
- Máy khác: probe lại trước khi dùng.

Preflight:

```python
import sys
from osgeo import gdal, ogr
print(sys.version, sys.executable)
print("GDAL:", gdal.__version__)
print("GPKG driver:", ogr.GetDriverByName("GPKG") is not None)
print("OpenFileGDB driver:", ogr.GetDriverByName("OpenFileGDB") is not None)
```

## Quy tắc an toàn ghi dữ liệu

- Không ghi đè/xóa/sửa layer/table khi chưa được ủy quyền với đúng `.gpkg` + tên layer/table. Mơ hồ → dừng hỏi.
- Ưu tiên tạo layer mới hoặc file `.gpkg` mới thay vì sửa layer hiện có. `CreateLayer` khi layer đã tồn tại sẽ lỗi (không raise exception trong Python, trả `None`/in ERROR); `OVERWRITE=YES` và `DeleteLayer` là destructive, cần explicit approval.
- Không sửa tay các bảng `gpkg_*` bằng SQL; chỉ dùng OGR API (trừ đọc metadata).
- Một writer tại một thời điểm. Luôn đóng dataset (`ds = None`) và feature (`f = None`) trước khi mở lại/validate.
- Backup file `.gpkg` bằng copy file khi không có process đang mở; không xóa/force file `-wal`/`-shm`.
- Lỗi mở update (`ogr.Open(path, 1)` trả `None`), lock, GDAL ERROR → dừng và báo; không retry mù.
- Ghi nhiều bước nên dùng transaction; kiểm tra `lyr is None` sau `CreateLayer`.

## Inspect (read-only)

```python
from osgeo import ogr
import sqlite3

gpkg = r"H:\DUONG_DAN\file.gpkg"
ds = ogr.Open(gpkg, 0)
if ds is None:
    raise RuntimeError("Không mở được GPKG: " + gpkg)
for i in range(ds.GetLayerCount()):
    lyr = ds.GetLayer(i)
    srs = lyr.GetSpatialRef()
    srs_info = (srs.GetAuthorityName(None), srs.GetAuthorityCode(None)) if srs else None
    fields = [(fd.GetName(), fd.GetTypeName()) for fd in lyr.schema]
    print(lyr.GetName(), "| features:", lyr.GetFeatureCount(),
          "| geom:", ogr.GeometryTypeToName(lyr.GetGeomType()),
          "| srs:", srs_info, "| fields:", fields, "| extent:", lyr.GetExtent())

# Đếm geometry null/empty/invalid (read-only)
lyr = ds.GetLayerByName("layer_name")
bad = 0
for f in lyr:
    g = f.GetGeometryRef()
    if g is None or g.IsEmpty() or not g.IsValid():
        bad += 1
print("null/empty/invalid:", bad)
ds = None

# Metadata SQLite (chỉ đọc); bảng không geometry có extent rác nên bỏ qua extent của nó
from pathlib import Path
import sqlite3
uri = Path(gpkg).resolve().as_uri() + "?mode=ro"
con = sqlite3.connect(uri, uri=True)
print(con.execute("select table_name, data_type, srs_id from gpkg_contents").fetchall())
print(con.execute("select table_name, column_name, geometry_type_name, srs_id, z, m from gpkg_geometry_columns").fetchall())
print("integrity:", con.execute("PRAGMA integrity_check").fetchone()[0])
con.close()
```

## Tạo/ghi layer và table (OGR)

```python
from osgeo import ogr, osr

gpkg = r"H:\DUONG_DAN\output.gpkg"
drv = ogr.GetDriverByName("GPKG")
ds = drv.CreateDataSource(gpkg)          # file mới; nếu cần sửa file có sẵn: drv.Open(gpkg, 1)
if ds is None:
    raise RuntimeError("Không tạo/mở update được GPKG")

srs = osr.SpatialReference()
srs.ImportFromEPSG(3405)                 # xác nhận CRS thật của dữ liệu, không đoán
lyr = ds.CreateLayer("new_layer", srs, ogr.wkbPoint,
                     options=["GEOMETRY_NAME=geom", "FID=fid", "SPATIAL_INDEX=YES"])
if lyr is None:
    raise RuntimeError("CreateLayer thất bại (layer đã tồn tại?)")

fd = ogr.FieldDefn("ten", ogr.OFTString); fd.SetWidth(100)
lyr.CreateField(fd)
defn = lyr.GetLayerDefn()
f = ogr.Feature(defn)
f.SetField("ten", "A")
f.SetGeometry(ogr.CreateGeometryFromWkt("POINT (800000 1600000)"))
lyr.CreateFeature(f)
f = None
lyr = None
ds = None
```

Attribute table (không geometry) và transaction:

```python
ds = ogr.Open(gpkg, 1)
f = None
tbl = None
ds.StartTransaction()
try:
    tbl = ds.CreateLayer("attr_table", geom_type=ogr.wkbNone)
    if tbl is None:
        raise RuntimeError("CreateLayer table thất bại")
    tbl.CreateField(ogr.FieldDefn("code", ogr.OFTString))
    tbl.CreateField(ogr.FieldDefn("val", ogr.OFTInteger))
    f = ogr.Feature(tbl.GetLayerDefn())
    f.SetField("code", "X"); f.SetField("val", 5)
    tbl.CreateFeature(f)
    ds.CommitTransaction()
except Exception:
    ds.RollbackTransaction()
    raise
finally:
    f = None
    tbl = None
    ds = None
```

Update/delete row qua OGR (theo FID hoặc key đã xác nhận):

```python
ds = ogr.Open(gpkg, 1)
lyr = ds.GetLayerByName("new_layer")
lyr.ResetReading()
for f in lyr:
    if f.GetField("ten") == "A":
        f.SetField("ten", "B")
        lyr.SetFeature(f)      # hoặc lyr.DeleteFeature(f.GetFID()) sau khi được duyệt
ds = None
```

## Chuyển đổi GDB ↔ GPKG

GDB → GPKG (phải mở cả `.gdb`, không truyền đường dẫn feature class):

```python
from osgeo import gdal

gdb = r"H:\DUONG_DAN\input.gdb"
out_gpkg = r"H:\DUONG_DAN\output.gpkg"
src = gdal.OpenEx(gdb)                   # OpenFileGDB, read-only
if src is None:
    raise RuntimeError("Không mở được GDB qua GDAL: " + gdb)
out = gdal.VectorTranslate(
    out_gpkg, src, format="GPKG",
    layers=["TEN_FEATURE_CLASS"],        # bỏ qua nếu muốn tất cả layer
    layerName="TEN_LAYER",               # đổi tên layer output nếu cần
    layerCreationOptions=["GEOMETRY_NAME=geom", "FID=fid", "SPATIAL_INDEX=YES"],
)
if out is None:
    raise RuntimeError("VectorTranslate thất bại")
out = None
src = None
```

- Append vào layer có sẵn: `gdal.VectorTranslate(gpkg, src, format="GPKG", accessMode="append", layers=[...], layerName="...")` — yêu cầu cùng schema; kiểm tra field trước. `accessMode="overwrite"` là destructive, cần approval.
- Đổi CRS/datum khi convert bằng GDAL: khai báo `dstSRS` và `coordinateOperation` tường minh (PROJ string/WKT) đã xác nhận; nếu không chắc transformation (đặc biệt WGS84 ↔ VN-2000), dùng ArcPy `Project` rồi convert.
- GPKG → GDB bằng ArcPy (đã kiểm chứng):

```python
import arcpy
out_dir = r"H:\DUONG_DAN"
arcpy.management.CreateFileGDB(out_dir, "output.gdb")
arcpy.management.CopyFeatures(gpkg + r"\TEN_LAYER", out_dir + r"\output.gdb\TEN_LAYER")
arcpy.management.CopyRows(gpkg + r"\TEN_TABLE", out_dir + r"\output.gdb\TEN_TABLE")
```

- GPKG → GeoJSON/Shapefile: `gdal.VectorTranslate(out_path, gpkg, format="GeoJSON", layers=["TEN_LAYER"])`. Shapefile có giới hạn tên field 10 ký tự, 2GB, một geometry type, encoding — chỉ dùng khi consumer yêu cầu.

## CRS, field và giới hạn

| CRS | EPSG |
|---|---|
| WGS84 geographic | 4326 |
| VN-2000 geographic | 4756 |
| VN-2000 UTM 48N / 49N | 3405 / 3406 |
| WGS84 UTM 48N / 49N | 32648 / 32649 |

- Không thay 3405/3406 bằng 32648/32649 chỉ vì cùng zone; không đoán CRS từ giá trị X/Y.
- GPKG không bảo toàn đầy đủ object Esri-specific: domain, subtype, relationship class, annotation, attachments, topology, utility network, versioning. Nêu rõ giới hạn nếu chuyển từ GDB và kiểm tra field/values sau convert.
- Mỗi feature table của GPKG chỉ có 1 geometry column chuẩn (theo spec); tên FID/geometry cột tùy `FID=`, `GEOMETRY_NAME=`. Field type SQLite hạn chế hơn GDB — đối chiếu schema sau khi tạo/convert.
- ArcGIS đọc GPKG layer dạng `main.<layer>`; luôn dùng đúng tên layer gốc khi thao tác OGR (`GetLayerByName("<layer>")`).

## Validation sau ghi/convert

Mở lại bằng OGR (`ogr.Open(path, 0)`): đủ layer, feature count, schema fields/type, SRS authority code/EPSG, extent; đếm geometry null/empty/invalid; đọc sample attributes; `PRAGMA integrity_check` = `ok`; `gpkg_contents` khớp layer thực tế. Nếu consumer là ArcGIS, mở thử lại bằng ArcPy (`ListFeatureClasses`, `GetCount`). Sai count/CRS/schema → báo lỗi rõ, không coi exit code là thành công.

## Routing

- GDB/ArcPy: `../arcpy-gdb/SKILL.md`.
- Excel/không gian open-source/GDAL đọc GDB: `../gis-open-tools/SKILL.md`.
