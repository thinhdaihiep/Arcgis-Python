---
name: arcpy-gdb-core
description: Nền tảng an toàn để AI Agent inspect và thao tác File Geodatabase bằng ArcPy trong ArcGIS Pro 3.1 trực tiếp, không phụ thuộc MCP.
---

# ArcPy GDB Core

## Khi nào dùng

- Cần inspect, mô tả hoặc thao tác `.gdb` bằng ArcPy.
- Chạy trong môi trường ArcGIS Pro 3.1 hoặc Python được cấu hình tương thích với ArcGIS Pro.
- MCP không khả dụng; workflow phải dùng trực tiếp `arcpy`, ArcGIS Python environment và geoprocessing tools.

## Không giả định

- Không giả định đường dẫn GDB, tên feature class/table, field, CRS, workspace hay license.
- Không xác định ArcGIS-specific object chỉ bằng phần mở rộng `.gdb`; inspect trước bằng ArcPy.
- Không coi một mục trong `arcpy.ListDatasets()` là đủ để bao phủ mọi loại dữ liệu. GDB có thể chứa feature classes, standalone tables, feature datasets, rasters, relationship class, topology, utility network và các object khác.
- Không ghi trực tiếp GDB nguồn nếu chưa xác nhận target, quyền ghi, lock, backup/scratch và loại dữ liệu.

## Preflight bắt buộc

Trước khi chạy, thu thập:

```python
import sys
import arcpy

print("Python:", sys.version)
print("Executable:", sys.executable)
print("ArcGIS:", arcpy.GetInstallInfo()["Version"])
print("Install directory:", arcpy.GetInstallInfo()["InstallDir"])
```

Đối với mỗi GDB:

- tồn tại và có thể truy cập;
- là File GDB hay Enterprise/other workspace;
- đường dẫn tuyệt đối hoặc UNC/long path đã được normalize;
- GDB có đang mở hoặc bị khóa bởi ArcGIS/QGIS/tool khác không;
- workspace có thể ghi không;
- số lượng object ở mức top-level.

Ví dụ inspect an toàn:

```python
from pathlib import Path
import arcpy

gdb = r"H:\GIS DATA\Python\HanhChinh.gdb"
gdb = str(Path(gdb))

if not arcpy.Exists(gdb):
    raise FileNotFoundError(gdb)

arcpy.env.workspace = gdb
print("Workspace:", gdb)
print("Datasets:", arcpy.ListDatasets("*", "Feature"))
print("Feature classes:", arcpy.ListFeatureClasses())
print("Tables:", arcpy.ListTables())
```

Danh sách trong một feature dataset:

```python
for dataset in arcpy.ListDatasets("*", "Feature") or []:
    arcpy.env.workspace = str(Path(gdb) / dataset)
    print(dataset, arcpy.ListFeatureClasses())
```

Đặt lại `arcpy.env.workspace = gdb` sau bước này để tránh resolve nhầm path tương đối.

## Describe và schema

Không chấp nhận field theo tên nếu chưa inspect:

```python
fc = r"H:\GIS DATA\Python\HanhChinh.gdb\TEN_FEATURE_CLASS"
desc = arcpy.Describe(fc)

print("Name:", desc.name)
print("DataType:", desc.dataType)
print("Path:", desc.catalogPath)
print("ShapeType:", getattr(desc, "shapeType", None))
print("SpatialReference:", getattr(desc, "spatialReference", None).name)

for field in arcpy.ListFields(fc):
    print(field.name, field.aliasName, field.type, field.length,
          "nullable=" + str(field.nullable),
          "editable=" + str(field.editable),
          "required=" + str(field.required))
```

Kiểm tra tối thiểu:

- data type;
- shape type;
- spatial reference và factory code nếu có;
- fields/type/length/nullability/editability;
- domains, subtypes, indexes, joins/relates nếu workflow liên quan;
- ObjectID field;
- shape/token field không tự sửa;
- row count bằng `arcpy.management.GetCount`.

Không tự thêm field có tên trùng case-insensitive hoặc tên reserved. ArcGIS có thể báo tồn tại dù field lookup khác với local convention.

## Environment

Thiết lập environment rõ ràng và chỉ override các giá trị operation cần:

```python
arcpy.env.overwriteOutput = False
arcpy.env.extent = "DEFAULT"
arcpy.env.addOutputsToMap = False
arcpy.env.workspace = gdb
```

Nếu không gian/datum units yêu cầu, xác nhận:

- projected vs geographic CRS;
- linear units;
- transform cần dùng;
- extent;
- XY tolerance/resolution và Z/M policy;
- scratch/output location.

Không set CRS bằng text đoán mò. Dùng `arcpy.SpatialReference("EPSG:...")` hoặc spatial reference của source sau khi xác nhận authority/code.

## Phân biệt hệ tọa độ địa lý và hệ tọa độ phẳng

Trước tính/đổi tham số, xác định loại CRS:

| Loại | Thể hiện tọa độ | Đơn vị thường gặp | Ví dụ |
|---|---|---|---|
| Geographic (địa lý) | kinh/vĩ độ | độ (DMS/DD) | WGS84 EPSG:4326; VN-2000 EPSG:4756 |
| Projected (phẳng) | Easting/Northing | mét hoặc đơn vị tuyến tính khác | VN-2000 UTM 48N EPSG:3405; 49N EPSG:3406; WGS84 UTM 48N EPSG:32648; 49N EPSG:32649 |

Quy tắc định hướng:

1. Geographic → geographic:
   - xác định datum/source GCS và target GCS;
   - nếu khác datum/ellipsoid, cần datum/geographic transformation;
   - ví dụ WGS84 4326 ↔ VN-2000 4756;
   - target spatial reference gồm GCS nhưng không gồm projection.
2. Geographic → projected:
   - target spatial reference là PCS/projected;
   - cần datum/geographic transformation nếu hai datum khác nhau;
   - sau đó ArcGIS áp projection (UTM/Mui 3/Mui 3 theo .prj,...);
   - ví dụ 4326 → 3405 có thể cần datum + UTM projection.
3. Projected → geographic:
   - target spatial reference là GCS;
   - cần inverse projection từ PCS, rồi datum/geographic transformation nếu datum khác;
   - ví dụ 3405 → 4326.
4. Projected → projected:
   - xác nhận hai PCS có cùng hay khác datum;
   - cần datum/geographic transformation nếu khác datum;
   - ArcGIS thực hiện chuỗi inverse projection + datum change + forward projection;
   - ví dụ 3405 → 32648 cần VN-2000-to-WGS84 transformation, không chỉ đổi EPSG.

Trong `PointGeometry.projectAs(target_sr, transformation)`:

- `target_sr` bắt buộc mô tả đúng loại đích: GCS cho geographic hoặc PCS cho projected;
- tham số thứ hai là datum/geographic transformation khi cần đổi datum;
- không truyền tên một projection như transformation; projection nằm trong `target_sr`.

Trong `arcpy.Project_management(in, out, out_coor_system, transform_method)`:

- `out_coor_system` mô tả GCS/PCS đích;
- `transform_method` là datum/geographic transformation;
- với cùng datum và chỉ đổi projection, không tự giả định cần datum transform; xác nhận runtime
  và policy, có thể để tham số phù hợp thay vì invent một transformation.

Không dùng heuristic X/Y `< 200` để kết luận geographic nếu workbook không xác nhận; đó chỉ là
dấu hiệu phạm vi có thể là địa lý, không thay contract của CRS. Không dùng 32648/32649 cho dữ
liệu VN-2000 chỉ vì cùng zone UTM.

## Bắt buộc với chuyển đổi WGS84 ↔ VN-2000

Khi source hoặc target liên quan đến WGS84 và VN-2000, **không được phép dùng mặc định**
ngầm hoặc phép chiếu không có datum transformation khi dữ liệu khác datum/ellipsoid.
Mọi chuyển đổi phải có tham số transformation được xác nhận rõ:

- với `Geometry.projectAs`: truyền tên transformation ở tham số thứ hai;
- với `arcpy.Project_management`: truyền đúng `transform_method`;
- ghi lại tên transformation, chiều chuyển đổi, source CRS và target CRS;
- không đổi chiều hoặc đảo dấu tọa độ để “khớp” nếu chưa xác nhận datum/projection.

Phân biệt ít nhất các CRS thường gặp trong project:

- WGS84 geographic: EPSG:4326;
- VN-2000 geographic: EPSG:4756;
- VN-2000 / UTM zone 48N: EPSG:3405;
- VN-2000 / UTM zone 49N: EPSG:3406;
- WGS84 / UTM zone 48N: EPSG:32648;
- WGS84 / UTM zone 49N: EPSG:32649.

`32648/32649` là WGS84 UTM, không được thay thế cho `3405/3406` VN-2000 UTM chỉ vì cùng zone
hoặc cùng phạm vi X/Y. Các script đang có thể chỉ dùng 32648/32649 để tạo geometry từ dữ liệu
được xác nhận là WGS84 UTM; nếu source thực tế là VN-2000, phải dùng 3405/3406 hoặc một VN-2000
UTM spatial reference phù hợp và transformation tương ứng.

Tên như `VN_2000_To_WGS_1984_2` xuất hiện trong các script project không phải là mặc định chung
được áp dụng cho mọi máy/workflow. Trước dùng, xác nhận:

- ArcGIS runtime tại máy có chứa transformation name đó;
- name được áp dụng theo đúng chiều source/target hoặc ArcPy runtime xử lý chiều như thế nào;
- khu vực/zone/datum của dữ liệu có phù hợp;
- nếu project yêu cầu transformation khác, name/parameter chính xác là gì.

Không thêm fallback “bỏ transformation” và tự động success. Fallback chỉ được phép khi user đã
ủy quyền và risk đã được ghi; kết quả không giống nhau về datum thì phải bị report là khác policy,
không báo là same coordinates.

Ví dụ có cấu trúc, không phải tên transformation bắt buộc cho mọi dữ liệu:

```python
import arcpy

vn2000_48 = arcpy.SpatialReference(3405)
wgs84 = arcpy.SpatialReference(4326)
transformation = "VN_2000_To_WGS_1984_2"  # confirm on this runtime and data area

if not arcpy.ListTransformations(vn2000_48, wgs84):
    raise RuntimeError("No available transformations for the selected source/target")

point = arcpy.PointGeometry(arcpy.Point(800000, 1600000), vn2000_48)
point_wgs84 = point.projectAs(wgs84, transformation)
```

Đối với Excel:

- xác nhận cột là X(longitude)/Y(latitude) hay UTM E/N;
- không infer geographic CRSs chỉ dựa `X/Y < 200`;
- ghi rõ units, zone, hemisphere và datum;
- nếu dữ liệu đã là VN-2000 projected hoặc geographic, không coi 4326 là VN-2000;
- kiểm tra hoán đổi X/Y bằng contract của workbook, không dùng heuristic tự động nếu có thể ambiguous.

## Scratch và output

Ưu tiên tạo scratch GDB trong thư mục được ủy quyền:

```python
from pathlib import Path
import arcpy

workdir = Path(r"H:\GIS DATA\Python")
scratch = workdir / "scratch_arcpy.gdb"
if not arcpy.Exists(str(scratch)):
    arcpy.management.CreateFileGDB(str(workdir), scratch.name)
```

Không dùng thư mục GDB nguồn làm scratch khi chưa cần. Không mặc định overwrite output. Trước ghi, kiểm tra exact target và đề xuất backup nếu target có dữ liệu.

## Xác nhận trước mutation

Mutation GDB chỉ chạy sau khi user đã xác nhận:

- exact GDB và dataset/table;
- operation;
- fields/geometry thay đổi;
- target rows hoặc WHERE clause;
- overwrite/append/truncate policy;
- backup hoặc scratch đã tạo;
- lock/active edit session đã xử lý.

Nếu user chỉ yêu cầu phân tích hoặc tạo script, không chạy mutation bằng assumption.

## Validation

Sau inspect/export/geoprocessing:

- reopen output bằng `arcpy.Exists`;
- so count;
- so CRS/projection;
- so extent tolerance;
- geometry type;
- null/empty geometry;
- field names/types;
- row/feature count và sample values;
- GP result messages/warnings.

Nêu rõ limitation nếu không thể reopen, GDB bị khóa hoặc ArcGIS object không được hỗ trợ.

## Routing

- Cursor/schema/edit/insert/update/delete: dùng `arcpy-gdb-editing`.
- Buffer/clip/project/overlay/dissolve/analysis: dùng `arcpy-gdb-geoprocessing`.
- Cách chọn ArcGIS Pro Python environment, chạy script và debug import/license: dùng `arcpy-gdb-script-runner`.
