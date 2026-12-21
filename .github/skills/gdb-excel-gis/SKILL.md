---
name: gdb-excel-gis
description: Tích hợp dữ liệu GDB và Excel bằng pandas/openpyxl cùng GIS runtime; dùng cho import thuộc tính, join Excel-GDB, validate key và export.
---

# GDB Excel GIS

## Workflow

1. Xác định workbook/sheet/range/header/key fields.
2. Đọc Excel bằng pandas/openpyxl và chuẩn hóa header/key; không giả định sheet đầu tiên.
3. Inspect GDB table/layer fields và types.
4. Xác nhận unique/duplicate/null keys ở cả hai phía.
5. Thực hiện join/append/update theo contract đã ghi.
6. Xuất scratch GPKG/CSV/XLSX hoặc GDB chỉ khi write support và ủy quyền.
7. Validate counts, unmatched keys và giá trị thay đổi.

## Excel

- ghi nhận sheet name/range/header;
- giữ key dạng text nếu leading zeros có thể tồn tại;
- loại trim/normalize chỉ khi user contract cho phép;
- ghi unmatched rows ra report;
- không silently convert formula/result hoặc date.

## Join GDB-Excel

- preserve GDB ObjectID/primary key unless operation yêu cầu;
- report duplicate keys;
- report unmatched GDB keys và unmatched Excel keys;
- không update theo row position trừ khi user xác nhận;
- tách match-many/match-one policy.

## Attribute import

Phân biệt:

- add fields;
- insert features;
- update existing features;
- append;
- overwrite.

Các thao tác destructive cần exact target và explicit overwrite/confirm.

## Geometry + Excel

Nếu Excel chứa X/Y/longlat:

- xác nhận columns/units/CRS;
- validate ranges;
- project vào CRS đầu ra;
- report rows không tạo được geometry;
- dùng dedicated point geometry creation, không đoán CRS.

## Validation

- input Excel rows vs loaded rows;
- sheet/range;
- key uniqueness;
- unmatched keys;
- GDB count before/after;
- field values for sample keys;
- geometry count/ranges for XY imports;
- output reopen.
