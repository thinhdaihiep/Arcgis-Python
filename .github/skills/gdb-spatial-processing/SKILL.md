---
name: gdb-spatial-processing
description: Xử lý không gian GDB bằng GeoPandas/Shapely/GDAL hoặc QGIS; dùng cho buffer, clip, overlay, dissolve, spatial join và sửa geometry cơ bản.
---

# GDB Spatial Processing

## Quy trình

1. Xác định intended output, CRS, units, tolerance và method.
2. Inspect source(s), count, geometry type, CRS, extent và invalid geometry.
3. Copy/interchange sang GPKG/scratch nếu GDB read-only hoặc xử lý Python không ổn.
4. Chuẩn hóa CRS trước spatial operation.
5. Chọn GeoPandas/Shapely cho phân tích nhỏ/trung bình; GDAL/QGIS cho dataset lớn hoặc workflow batch.
6. Không ghi đè input; xuất scratch trước.
7. Reopen và validate kết quả.

## Đơn vị và CRS

- Buffer dựa trên distance đơn vị CRS.
- Với CRS geographic (degrees), project sang CRS metric phù hợp trước buffer/area/distance.
- Không thay đổi CRS bằng set/assign. Reproject phải khai báo source/target CRS.
- Ghi nhận datum transformation khi environment yêu cầu lựa chọn.

## Geometry checks

Trước xử lý:

- is_empty;
- is_valid;
- null geometry;
- geometry type;
- multipart/mixed geometry;
- ring/self-intersection tùy tool.

Không dùng blanket `buffer(0)` để “sửa” invalid geometry nếu chưa hiểu tác dụng. Nêu invalid policy: reject, report, repair hoặc skip.

## Routing

- Buffer/area/distance/overlay: GeoPandas/Shapely hoặc QGIS.
- Clip/dissolve/spatial join: ogr2ogr/GDAL hoặc GeoPandas tùy scale.
- Dataset lớn/nhiều bước batch: GDAL/ogr2ogr/QGIS processing.
- Topology, geodatabase topology rules, annotation, utility network: không tự claim tương đương; cần ArcGIS.

## Cập nhật GDB

Chỉ làm khi:

- target exact và operation đã được ủy quyền;
- write support và lock đã xác nhận;
- backup/copy đã có;
- overwrite không mặc định.

Nếu chỉ cần attribute hoặc feature output, ưu tiên GPKG và báo GDB chưa được cập nhật thay vì tạo GDB output không hỗ trợ.

## Validation

- output count theo expected method;
- CRS/units;
- extent;
- invalid/empty geometry;
- dissolve/overlay invariants;
- count/area/length thay đổi có lý do;
- sample features/attributes.
