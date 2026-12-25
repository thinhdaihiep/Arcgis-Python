# Skills

Bộ skill tự chứa cho workspace GIS này (ArcGIS Pro Python + GDAL/OGR + Excel).

| Skill | Dùng khi | Runtime chính |
|---|---|---|
| [arcpy-gdb](skills/arcpy-gdb/SKILL.md) | Inspect, edit, geoprocessing, validate `.gdb` | ArcPy (ArcGIS Pro Python) |
| [gpkg-operations](skills/gpkg-operations/SKILL.md) | Inspect, create, update, convert, validate `.gpkg` | GDAL/OGR (`osgeo`) + ArcPy read-only |
| [gis-open-tools](skills/gis-open-tools/SKILL.md) | Đọc GDB không cần ArcPy, join Excel, xử lý không gian open-source | GDAL `OpenFileGDB`, pandas/openpyxl |

Quy tắc chung:

- Đọc (read-only) trước; mọi thay đổi dữ liệu cần user ủy quyền đúng đường dẫn/dataset.
- Không hard-code đường dẫn máy; tìm Python/runtime theo hướng dẫn trong từng skill và probe lại.
- Baseline đã kiểm chứng ngày 2026-12-25 trên máy dự án: ArcGIS Pro 3.1.5 / Python 3.9.16, ArcInfo; `osgeo` GDAL 3.4.0e (GPKG đọc+ghi, OpenFileGDB đọc); không có `ogr2ogr`/`ogrinfo` trên PATH, không có geopandas/pyogrio/fiona/shapely; `.venv` không có package GIS.
- Sau mọi thao tác ghi: mở lại output và kiểm tra count, schema, CRS/WKID, extent, geometry, sample attributes.

Cấu hình tự động:

- OpenCode: `opencode.json` ở root trỏ `skills` tới `./.github/skills`.
- GitHub Copilot / VS Code: tự phát hiện `.github/skills`.
