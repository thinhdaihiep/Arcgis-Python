---
name: gdb-open-operations
description: Điều phối thao tác File Geodatabase bằng runtime mở không cần ArcGIS Pro license; dùng khi yêu cầu đọc, kiểm tra, chuyển đổi hoặc xử lý dữ liệu .gdb.
---

# GDB Open Operations

Skill điều phối cho các thao tác GDB bằng GDAL/OGR, QGIS hoặc Python GIS open-source.

## Khi nào dùng

- Yêu cầu thao tác `.gdb` hoặc File Geodatabase.
- Máy không có ArcGIS Pro license hoặc không có ArcPy/arcgis-mcp-bridge.
- Cần đọc, export, phân tích, sửa thuộc tính hoặc xử lý không gian với runtime mở.

## Quy tắc bắt buộc

1. Phân biệt **FileGDB** và **Enterprise Geodatabase**. Enterprise GDB cần kết nối RDBMS tương ứng, không xử lý như thư mục GDB.
2. Không tự parse binary trong thư mục `.gdb` bằng thư viện/đoạn code tự viết.
3. Không ghi trực tiếp lên GDB nguồn trước khi xác nhận:
   - driver có write support;
   - GDB không đang mở/khóa bởi ArcGIS/QGIS/tools khác;
   - user đã ủy quyền thay đổi exact target;
   - tạo bản sao/scratch đã hoàn tất.
4. Ưu tiên non-destructive: copy hoặc export sang GeoPackage/scratch trước, sau đó mới ghi lại GDB nếu thực sự cần.
5. Không giả định GIS thành công chỉ dựa trên exit code 0. Luôn reopen và kiểm tra counts/CRS/extent/geometry.
6. ArcGIS-specific objects (domain/subtype/relationship/topology/annotation/utility network/attachments, versioning) không tự động bảo toàn qua export. Ghi rõ fallback hoặc dữ liệu mất.

## Preflight

Chạy kiểm tra:

```powershell
ogrinfo --formats
ogrinfo --formats | findstr /i "FileGDB OpenFileGDB"
ogrinfo "DUONG_DAN_DEN.gdb"
```

Kiểm tra Python:

```powershell
python -c "import osgeo; print('GDAL', osgeo.__version__)"
python -c "import geopandas, pyogrio, pandas, shapely, openpyxl; print('Python GIS OK')"
```

Ghi lại kết quả: GDAL version, GDB drivers, Python packages, quyền truy cập và lock.

## Định tuyến

- Inspect/list/schema/CRS/count/export: dùng `gdb-inspect-convert`.
- Vector overlay/buffer/dissolve/spatial join/topology cơ bản: dùng `gdb-spatial-processing`.
- Join Excel/bảng thuộc tính hoặc import/export bảng: dùng `gdb-excel-gis`.
- Ghi GDB: thử scratch/GeoPackage trước. Chỉ ghi GDB khi driver và lock support đã được xác nhận.

## Khi driver GDB không support write

Không giả vờ ghi GDB bằng script. Lựa chọn theo thứ tự:

1. Làm việc trên GeoPackage/scratch GPKG.
2. Xem có Esri File Geodatabase API binary tương thích hoặc FileGDB GDAL driver không.
3. Xuất kết quả sang GPKG/GeoJSON/CSV và báo rõ GDB đích chưa được cập nhật.
4. Nếu tính năng Esri-specific là bắt buộc, chuyển sang ArcGIS runtime hoặc quy trình thủ công có license.

## Chuẩn đầu ra

Mỗi workflow phải trả về:

- inputs và exact paths;
- runtime/drivers/packages đã dùng;
- phép ghi/overwrite và target đã ủy quyền;
- steps thực thi;
- output paths;
- counts/CRS/extent/geometry validation;
- limitations và objects không được bảo toàn.
