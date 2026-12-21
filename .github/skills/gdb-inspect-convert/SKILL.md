---
name: gdb-inspect-convert
description: Inspect, liệt kê và chuyển đổi File Geodatabase bằng GDAL/OGR hoặc Python; dùng cho .gdb read-only, schema, CRS, count và export.
---

# GDB Inspect and Convert

## Inspect

Danh sách layer:

```powershell
ogrinfo "DUONG_DAN_DEN.gdb"
```

Chi tiết layer:

```powershell
ogrinfo -so "DUONG_DAN_DEN.gdb" "TEN_LAYER"
ogrinfo -al -so "DUONG_DAN_DEN.gdb"
```

Với Python/GDAL, inspect bằng `ogr.GetLayer`, không giả định tất cả object là feature class.

Kiểm tra tối thiểu:

- tên layer/table;
- geometry type;
- feature count;
- fields và types;
- CRS/authority nếu có;
- extent;
- null/empty geometry count;
- invalid geometry nếu runtime hỗ trợ;
- dataset-specific warnings.

## Export sang GeoPackage

Ưu tiên GPKG làm scratch interchange:

```powershell
ogr2ogr -f GPKG "KET_QUA.gpkg" "DUONG_DAN_DEN.gdb" "TEN_LAYER"
```

Export nhiều layer:

```powershell
ogr2ogr -f GPKG "KET_QUA.gpkg" "DUONG_DAN_DEN.gdb"
```

Lưu ý: GPKG có thể không bảo toàn domain/subtype/relationship/annotation Esri-specific; kiểm tra schema sau export.

## Export layer/vector dạng khác

```powershell
ogr2ogr -f "ESRI Shapefile" "THU_MUC_SHAPE" "DUONG_DAN_DEN.gdb" "TEN_LAYER"
ogr2ogr -f GeoJSON "KET_QUA.geojson" "DUONG_DAN_DEN.gdb" "TEN_LAYER"
```

Chỉ dùng SHP khi user/consumer yêu cầu và có chấp nhận giới hạn tên field, 2GB, encoding và một geometry type.

## Python routing

Ưu tiên `pyogrio.read_dataframe/read_info` cho đọc vector:

- read-only: `pyogrio.read_dataframe(gdb_path, layer=...)` có thể hoạt động khác theo GDB driver;
- schema/count: dùng `ogrinfo`/`read_info` để tránh load toàn bộ;
- export lớn: dùng GDAL/ogr2ogr thay vì load toàn bộ RAM.

Trước phân tích, mở rộng chọn thống nhất CRS. Không tự động ép EPSG nếu unknown/ambiguous; kiểm tra WKT và datum transform.

## Validation

- source count == output count khi không có filter;
- CRS/EPSG hoặc authority/WKT tương thích;
- extent gần đúng theo tolerance đã nêu;
- geometry type; invalid/empty count;
- fields có đủ và values không đổi ngoài quy tắc conversion;
- reopen output bằng runtime khác nếu khả thi.
