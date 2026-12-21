---
name: arcpy-gdb-geoprocessing
description: Thiết kế và chạy geoprocessing ArcPy trong ArcGIS Pro 3.1 với environment, scratch, tools và validation đo được.
---

# ArcPy GDB Geoprocessing

## Khi nào dùng

- Buffer, clip, project, overlay, dissolve, spatial join, analysis hoặc batch GP.
- Cần gọi geoprocessing tool qua ArcPy thay vì MCP.
- Workflow phải xử lý ArcGIS data, rasters, feature classes hoặc GDB-specific objects.

## Tool contract

Trước chạy:

1. Xác định tool đúng product/license/extension.
2. Inspect inputs bằng `arcpy.Describe`.
3. Xác nhận spatial reference và units.
4. Xác nhận output exact path/name.
5. Xác nhận overwrite policy.
6. Xác nhận environment: scratch, workspace, extent, XY tolerance/resolution, Z/M, parallel processing nếu có.
7. Kiểm tra extension bằng `arcpy.CheckExtension(...)` nếu tool cần.

Ví dụ kiểm tra tool/extension:

```python
import arcpy

if arcpy.Exists(r"H:\GIS DATA\Python\HanhChinh.gdb\TEN_FEATURE_CLASS"):
    print("Input OK")
```

Không gọi `CheckExtension("Spatial Analyst")` với chuỗi đoán mò; dùng tên extension chính xác được environment hỗ trợ và xử lý availability.

## Unit và CRS

- Buffer/length/area dựa trên CRS và units; geographic CRS không phù hợp cho khoảng cách/area tính theo độ.
- Chưa chắc CRS: inspect source; không ép EPSG.
- Phân loại source/target trước:
  - Geographic CRS: angular; ví dụ 4326/4756.
  - Projected CRS: linear E/N; ví dụ 3405/3406/32648/32649.
- Target trong `projectAs`/`Project_management` phải là GCS hoặc PCS đúng loại đích.
- Khi đổi datum WGS84/VN-2000, truyền datum/geographic transformation riêng; projection nằm trong target spatial reference.
- Khi cùng datum chỉ đổi projection, transformation datum không phải thiết bị cố định; xác nhận
  ArcGIS/runtime policy thay vì đoán name.
- Reproject bằng tool ArcPy hoặc `arcpy.Project_management`, không chỉ gán spatial reference.
- Ghi nhận datum/coordinate transformation nếu tool yêu cầu.
- Với VN-2000 ↔ WGS84: transformation là bắt buộc trong contract, không được tự động bỏ
  hoặc fallback sang projection không datum transform.
- Với geometry API: truyền transformation vào `projectAs`.
- Với geoprocessing: truyền `transform_method` cho `Project_management`; log exact name.
- Không dùng 32648/32649 thay 3405/3406 chỉ dựa số zone.
- Với business units hoặc projection tùy chọn, hỏi/confirm thay vì tự chọn “đúng nhất”.

## WGS84/VN-2000 projection preflight

Trước gọi Project/tool:

1. Xác định source datum: WGS84 hay VN-2000.
2. Xác định source coordinate form: geographic hoặc projected; zone/UTM nếu projected.
3. Xác định target datum và coordinate form.
4. Liệt kê các transformation khả dụng trong runtime bằng `arcpy.ListTransformations(source_sr, target_sr, extent)` hoặc equivalent cho tool đang dùng.
5. Chọn transformation theo data area và project convention, không chọn theo tên gần giống.
6. Ghi log source/target CRS, transformation và phạm vi dữ liệu.

Ví dụ:

```python
import arcpy

source_sr = arcpy.SpatialReference(3405)
target_sr = arcpy.SpatialReference(4326)

transformations = arcpy.ListTransformations(source_sr, target_sr)
print(transformations)
```

Không đoán rằng VN-2000 phải dùng một name duy nhất cho mọi khu vực/version. Các script project
có thể dùng `VN_2000_To_WGS_1984_2`; name đó phải được kiểm tra trong ArcGIS runtime và phù hợp
nguồn dữ liệu. Nếu không có transformation phù hợp hoặc user chưa xác nhận, dừng và báo blocker,
không chạy “không có tham số”.

Trong `arcpy.Project_management`, tham số `transform_method` có thể là chuỗi transformation name.
Nếu tool yêu cầu nhiều transformations hoặc “cell”/chain, ghi toàn bộ chuỗi theo thứ tự ArcGIS
runtime hiển thị; không tự ghép chuỗi ẩn.

## Scratch và output

```python
import arcpy

gdb = r"H:\GIS DATA\Python\HanhChinh.gdb"
scratch_gdb = r"H:\GIS DATA\Python\scratch_arcpy.gdb"

arcpy.env.workspace = gdb
arcpy.env.scratchWorkspace = scratch_gdb
arcpy.env.overwriteOutput = False
arcpy.env.addOutputsToMap = False
```

Không giả định scratch GDB tồn tại. Dùng `arcpy.Exists`; tạo bằng CreateFileGDB nếu được phép.

## Result và messages

Luôn giữ result và messages:

```python
result = arcpy.management.GetCount(input_fc)
arcpy.AddMessage(str(result.getMessages()))
print(result.getOutput(0))
```

Với tool call, inspect:

- `getMessages()`;
- severity warning/error;
- result output;
- output existence.

Không success-shaped fallback: không coi tool trả về “Result object” là output đã tồn tại nếu chưa check.

## Ví dụ buffer an toàn

```python
import arcpy

input_fc = r"H:\GIS DATA\Python\HanhChinh.gdb\TEN_FEATURE_CLASS"
output_fc = r"H:\GIS DATA\Python\scratch_arcpy.gdb\TEN_FEATURE_CLASS_buffer"

if not arcpy.Exists(input_fc):
    raise FileNotFoundError(input_fc)
if arcpy.Exists(output_fc):
    raise RuntimeError("Output exists; choose overwrite policy explicitly")

result = arcpy.analysis.Buffer(input_fc, output_fc, "100 Meters")
arcpy.AddMessage(str(result.getMessages()))
```

Đơn vị và method phải khớp intended CRS/data.

## Invalid/empty geometry

Trước spatial operation:

- count null/empty geometry;
- shape type;
- invalid geometry nếu tool/runtime hỗ trợ;
- mixed multipart/singlepart;
- Z/M policy.

Không blanket chạy `RepairGeometry` hoặc buffer 0 để sửa dữ liệu nếu chưa có policy. Ghi rõ reject/report/repair/skip.

## Batch

- Chia nhỏ và enumerate inputs deterministic;
- log input/output/parameters/messages;
- không overwrite bằng loop nếu không explicit;
- stop or continue policy cho partial failures;
- report partial success counts;
- không xóa scratch/output khỏi GDB đang dùng.

## Tool-specific objects

Không claim topology, network, annotation, parcel fabric, utility network hoặc geodatabase relationship được xử lý tương đương open-source runtime nếu ArcPy tool không hỗ trợ đúng object.

## Validation

- output tồn tại và reopen;
- count theo expected method;
- spatial reference;
- source/target CRS và exact datum transformation được ghi/đối soát;
- với WGS84/VN-2000, kiểm tra một vài control points bằng giá trị/extent hợp lý;
- không chỉ kiểm tra output “không lỗi” nếu không có test point;
- units;
- extent;
- geometry type;
- null/empty/invalid counts;
- sample attributes;
- count/length/area changes có lý do;
- GP messages/warnings.

Nếu tool không chạy do license/extension, report limitation thay vì substitute silent.
