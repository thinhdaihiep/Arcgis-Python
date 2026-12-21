---
name: arcpy-gdb-script-runner
description: Chạy, thiết kế và debug script ArcPy cho ArcGIS Pro 3.1 trực tiếp không MCP, chọn đúng Pro Python environment và xử lý import/license/CLI an toàn.
---

# ArcPy GDB Script Runner

## Khi nào dùng

- Cần tạo hoặc chạy script `.py` dùng ArcPy.
- Agent không có MCP; gọi Pro Python/conda environment và ArcPy trực tiếp.
- Cần debug `import arcpy`, wrong Python, wrong environment hoặc script-only execution.

## Runtime routing

Ưu tiên:

1. ArcGIS Pro Python environment được cấu hình cho workspace;
2. `arcgispro-py3`/clone tương thích hoặc conda environment chính xác;
3. Chạy bằng Python executable của environment, không dùng `.venv` không chứa ArcPy nếu import thất bại.

Không copy/duplicate ArcGIS Pro Python installation. Không giả định `.venv` có arcpy chỉ vì VS Code đang sử dụng `.venv`.

## Preflight

Trước chạy:

```powershell
where.exe python
python --version
python -c "import sys; print(sys.executable)"
python -c "import arcpy; print(arcpy.GetInstallInfo()['Version'])"
```

Trong environment nếu `import arcpy` fails:

- ghi rõ executable đang dùng;
- tìm Pro Python/conda environment;
- xác nhận ArcGIS Pro đã được cài và environment tương thích;
- không pip install `arcpy` như package thông thường;
- không thay đổi PATH/Python env bằng assumption.

VS Code/agent có thể sử dụng Python khác terminal. Ghi cả `sys.executable` trong script và selected interpreter.

## ArcGIS Pro 3.1 compatibility

- Không hard-code minor patch của Python/ArcGIS nếu chưa inspect máy.
- API/properties có thể khác theo ArcGIS Pro 3.1 maintenance release; verify runtime trước claim.
- Nếu script cần tính năng ArcGIS Pro mới hơn, nêu yêu cầu phiên bản thay vì giả định 3.1 hỗ trợ.
- Nếu chỉ có ArcGIS Pro 3.1 và MCP không hỗ trợ bản đó, vẫn có thể dùng ArcPy trực tiếp qua command line, Python window/notebook hoặc script tool.

## Script structure

Script CLI nên rõ ràng:

```python
import argparse
import sys
import arcpy


def main() -> int:
    print(f"Python: {sys.executable}")
    print(f"ArcGIS: {arcpy.GetInstallInfo()['Version']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

Không đặt import ArcPy ở module không cần nếu script cần chạy trên environment không có ArcPy; ghi dependency rõ.

## Logging and errors

- print/Log progress to stdout/stderr;
- capture GP messages;
- catch `arcpy.ExecuteError` and print `getMessages(2)`;
- không broad catch thành “done” hoặc success.
- exit non-zero khi operation fails.

## Bắt buộc kiểm tra transformation

Mọi script chuyển WGS84 ↔ VN-2000 phải khai báo và truyền transformation:

- 4326 không phải VN-2000; 4756 là một VN-2000 geographic reference và phải được xác nhận.
- 3405/3406 là VN-2000 UTM zones; 32648/32649 là WGS84 UTM zones.
- không để transformation dưới dạng fallback silent;
- không có “projectAs(target)” không transformation cho workflow đòi hỏi datum change;
- không dùng tên project convention nếu runtime không liệt kê hoặc không phù hợp vùng dữ liệu.

Script nên có preflight:

```python
import arcpy

source_sr = arcpy.SpatialReference(3405)
target_sr = arcpy.SpatialReference(4326)
available = arcpy.ListTransformations(source_sr, target_sr)

if not available:
    raise RuntimeError("No transformation available")

transformation = "VN_2000_To_WGS_1984_2"
if transformation not in available:
    raise RuntimeError(
        f"Transformation {transformation!r} unavailable; available={available}"
    )
```

Khi transformation không thể xác nhận, script phải dừng và nêu blocker. Không biến exception thành
output được tạo bằng `projectAs(target_sr)` không tham số.

Ví dụ:

```python
try:
    arcpy.management.GetCount(input_fc)
except arcpy.ExecuteError:
    arcpy.AddError(arcpy.GetMessages(2))
    raise
```

Khi chạy standalone, output/return code không đủ để xác nhận GIS success. Reopen outputs và validate.

## Script tool and Notebook

- Script tool: parameters, validation, derived outputs, environment; không dùng hard-coded absolute path nếu parameter contract cho phép.
- Notebook: verify kernel/executable and GDB locks; notebook có thể ở environment khác terminal.
- Không tự giả định Notebook trong ArcGIS Pro đang dùng cùng conda env với VS Code.

## MCP boundary

Nếu MCP không được cung cấp:

- không route sang MCP bridge;
- không claim MCP health/tool availability;
- dùng ArcPy and ArcGIS Pro tools directly;
- báo agent capabilities/blocked features thay vì fabricate MCP.

## Deliverables

Khi tạo script, bao gồm:

- intended operation;
- required Pro/ArcPy version;
- executable/conda environment;
- exact inputs/outputs;
- parameters;
- overwrite policy;
- destructive operations and confirmation;
- scratch/backup policy;
- logging;
- validation and exit behavior.
