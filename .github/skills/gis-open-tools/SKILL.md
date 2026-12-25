---
name: gis-open-tools
description: Xử lý GIS bằng công cụ mở - đọc File Geodatabase read-only bằng GDAL OpenFileGDB, phân tích không gian cơ bản, join/import/export Excel-GIS bằng pandas/openpyxl - ưu tiên GeoPackage làm định dạng làm việc. Dùng khi không dùng hoặc không có ArcPy, hoặc cần thao tác với Excel/CSV và dữ liệu GIS.
---

# GIS Open Tools

## Khi nào dùng

- Cần đọc `.gdb` mà không dùng ArcPy, hoặc xử lý bằng GDAL/OGR.
- Join/import/export thuộc tính giữa Excel/CSV và GIS.
- Phân tích không gian cơ bản bằng Python open-source (nếu package thực sự có).
- Ghi/sửa `.gdb` hoặc geoprocessing ArcGIS đầy đủ → `../arcpy-gdb/SKILL.md`.
- Thao tác `.gpkg` (inspect/ghi/convert) → `../gpkg-operations/SKILL.md`.

## Runtime và preflight

Không giả định công cụ có sẵn. Probe trước:

```python
import importlib.util
for name in ("osgeo", "geopandas", "pyogrio", "fiona", "shapely", "pandas", "openpyxl"):
    print(name, bool(importlib.util.find_spec(name)))
```

```powershell
foreach ($t in 'ogr2ogr','ogrinfo','gdalinfo','qgis_process') {
  $c = Get-Command $t -ErrorAction SilentlyContinue
  if ($c) { "$t -> $($c.Source)" } else { "$t -> NOT FOUND" }
}
```

Baseline đã kiểm chứng tại máy dự án (2026-12-25): Pro Python có `osgeo` GDAL 3.4.0e (`GPKG` đọc+ghi, `OpenFileGDB` đọc, không có `FileGDB`), `pandas` 1.4.4, `openpyxl` 3.0.10; **không có** geopandas/pyogrio/fiona/shapely; **không có** `ogr2ogr`/`ogrinfo`/`qgis_process` trên PATH; `.venv` của project không có package GIS nào. Dùng Pro Python:

`C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe`

Không `pip install` package vào runtime dùng chung khi chưa được phép; nếu thiếu package, dùng `osgeo` trực tiếp hoặc chuyển hướng sang ArcPy.

## Đọc GDB read-only bằng GDAL

```python
from osgeo import gdal

gdb = r"H:\DUONG_DAN\file.gdb"
ds = gdal.OpenEx(gdb)           # OpenFileGDB (read-only)
if ds is None:
    raise RuntimeError("Không mở được GDB qua GDAL")
for i in range(ds.GetLayerCount()):
    lyr = ds.GetLayer(i)
    print(lyr.GetName(), lyr.GetFeatureCount(),
          lyr.GetGeomType(), [(f.GetName(), f.GetTypeName()) for f in lyr.schema])
ds = None
```

- Không ghi `.gdb` bằng GDAL (không có driver ghi FileGDB trên runtime này). Không parse binary `.gdb` tự viết.
- Muốn xử lý: convert layer cần thiết sang `.gpkg` scratch bằng `gdal.VectorTranslate` (xem `../gpkg-operations/SKILL.md`), rồi thao tác trên GPKG.
- Kết quả cuối có thể trả về GPKG/GeoJSON/CSV; nếu bắt buộc ghi `.gdb`, dùng ArcPy `CopyFeatures`/`CopyRows` từ GPKG.

## Phân tích không gian cơ bản

- Trước xử lý: xác nhận CRS, units, geometry type, invalid/empty geometry, extent, count.
- Buffer/area/distance phải dùng CRS projected phù hợp (không tính theo độ của CRS geographic). Ghi rõ datum transformation nếu reproject.
- Invalid geometry: ghi policy report/reject/skip/repair; không blanket `buffer(0)`.
- Không ghi đè input; xuất ra layer/file mới (ưu tiên GPKG/scratch).
- Nếu geopandas/shapely không có: dùng `osgeo.ogr` API hoặc ArcPy; không trộn set CRS giả.
- Topology GDB, annotation, utility network, relationship class: không claim open-source tương đương; cần ArcGIS.

## Excel ↔ GIS

Quy trình:

1. Xác định workbook/sheet/header/range và key fields; không mặc định sheet đầu tiên.
2. Đọc Excel bằng `pandas.read_excel` hoặc `openpyxl`; giữ key dạng text nếu có leading zeros; policy trim/normalize chỉ khi user xác nhận.
3. Inspect layer đích (fields/types) bằng OGR hoặc ArcPy.
4. Kiểm tra duplicate/null key ở cả hai phía; xác định quan hệ 1-1/1-n.
5. Cập nhật theo key ổn định, không theo thứ tự row; báo unmatched keys, không silent drop.
6. Xuất report (CSV/JSON/Excel) hoặc GPKG; ghi `.gdb` chỉ qua ArcPy và theo `../arcpy-gdb/SKILL.md`.

Geometry từ Excel X/Y:

- Xác nhận ý nghĩa cột (X/kinh độ, Y/vĩ độ, hay UTM E/N), CRS/datum và units; không suy từ khoảng giá trị nhỏ/lớn.
- Tạo geometry bằng OGR/ArcPy theo CRS đã xác nhận; reproject đúng transformation khi cần.
- Báo số row tạo geometry thất bại; validate count/extent/ranges.

## Validation

- Output reopen được (OGR và ArcPy nếu consumer là ArcGIS).
- Count khớp expected/filter; schema/field names/types; CRS authority code/EPSG; extent; geometry type; empty/invalid count.
- Báo unmatched/duplicate keys và sample values cho CSV/Excel/report.
- Ghi rõ limitation (object Esri-specific bị mất, phần bị skip, version runtime).
