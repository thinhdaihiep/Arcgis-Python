from time import sleep
import sys
import arcpy
import openpyxl
import unicodedata
import arcpy.da
import re
import winsound
from difflib import SequenceMatcher

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')
# ==============================
# 🔹 Các hàm xử lý dữ liệu Excel
# ==============================
def normalizeHeader(value):
    if value is None:
        return ''
    value = unicodedata.normalize('NFKD', str(value))
    value = ''.join(c for c in value if unicodedata.category(c) != 'Mn')
    value = value.lower().replace('đ', 'd')
    value = re.sub(r'[^a-z0-9]+', ' ', value).strip()
    return re.sub(r'\s+', ' ', value)

def findHeader(headers, aliases, requiredWords=(), excludedHeaders=()):
    normalized = [normalizeHeader(v) for v in headers]
    normalized_aliases = [normalizeHeader(v) for v in aliases]
    normalized_excluded = [normalizeHeader(v) for v in excludedHeaders]
    best_col = None
    best_score = 0

    for col, header in enumerate(normalized):
        if not header:
            continue
        if header in normalized_excluded:
            continue
        if requiredWords and not any(word in header for word in requiredWords):
            continue

        score = 0
        for alias in normalized_aliases:
            if header == alias:
                score = max(score, 100)
            elif alias and (alias in header or header in alias):
                score = max(score, 85)
            else:
                score = max(score, 70 * SequenceMatcher(None, header, alias).ratio())

        if score > best_score:
            best_score = score
            best_col = col

    if best_col is not None and best_score >= 60:
        return best_col + 1
    return None

def findTTColumn(ws):
    candidates = []
    for col in range(1, ws.max_column + 1):
        header = normalizeHeader(ws.cell(1, col).value)
        if header not in ('tt', 'thu tu', 'so thu tu'):
            continue

        numeric_count = 0
        nonempty_count = 0
        for row in range(2, ws.max_row + 1):
            value = ws.cell(row, col).value
            if value is None or (isinstance(value, str) and not value.strip()):
                continue
            nonempty_count += 1
            if isinstance(value, (int, float)):
                numeric_count += 1
            elif str(value).strip().isdigit():
                numeric_count += 1
        candidates.append((numeric_count, nonempty_count, col))

    if not candidates:
        return None
    return max(candidates, key=lambda item: (item[0], item[1], item[2]))[2]

def prepareResultHeaders(ws, tt_col):
    result_headers = [
        ('Tọa độ UTM', ('utm', 'toa do utm', 'toa do vn 2000')),
        ('Tọa độ DMS', ('dms', 'do phut giay', 'toa do dms')),
        ('Kinh độ', ('kinh do', 'longitude', 'long')),
        ('Vĩ độ', ('vi do', 'latitude', 'lat')),
        ('Kiểm tra', ('kiem tra', 'trang thai', 'ket qua')),
        ('Ghi chú', ('ghi chu', 'dao x y', 'ghi chu ket qua', 'note')),
    ]

    headers = [ws.cell(1, col).value for col in range(1, ws.max_column + 1)]
    existing = set()
    missing = []
    for header, aliases in result_headers:
        found = findHeader(headers, aliases)
        if found:
            existing.add(found)
        else:
            missing.append((header, aliases))

    if missing:
        insert_at = tt_col + 1
        ws.insert_cols(insert_at, amount=len(missing))
        headers = [ws.cell(1, col).value for col in range(1, ws.max_column + 1)]
        for offset, (header, _) in enumerate(missing):
            ws.cell(1, insert_at + offset, header)

    headers = [ws.cell(1, col).value for col in range(1, ws.max_column + 1)]
    result_cols = {}
    for header, aliases in result_headers:
        col = findHeader(headers, aliases)
        if col:
            result_cols[header] = col
    return result_cols

# =========================
# 🔹 Các hàm xử lý chuỗi
# =========================
def stripAccents(text):
    return ''.join(c for c in unicodedata.normalize('NFD', text) if unicodedata.category(c) != 'Mn')

def fixString(s):
    s = s.lower().strip()
    s = s.replace('đ', 'd')  # Chuyển đ → d trước
    s = stripAccents(s)
    # Xóa các từ không cần thiết
    eStrs = ('xa', 'phuong', 'dac khu', 'dk', 'thi tran', 'tt', 'tinh', 'thanh pho', 'tp','ph.','p.','x.')
    for oStr in eStrs:
        s = s.replace(oStr, ' ')
    s=s.replace('qui','quy') #Sửa lỗi xã Quy Nhơn
    s=s.replace('bo y','po y') #Sửa lỗi xã Pờ Y
    s=s.replace('Đ','D')
    s=s.replace('đ','d')
    s=s.replace('’','\'')
    s=s.replace('‘','\'')
    # Gộp khoảng trắng thừa còn lại
    s = re.sub(r'\s+', ' ', s).strip()
    return s
# =========================
# 🔹 Tải dữ liệu xã trước
# =========================
def loadPolygons():
    fc_name = 'CapXaMoi'
    polygons = {'48': [], '49': []}
    polygon_indexes = {'48': {}, '49': {}}

    # Kiểm tra workspace và feature class tồn tại
    if not arcpy.Exists(fc_name):
        return None
    try:
        for zone, code in [('48', 3405), ('49', 3406)]:
            spr = arcpy.SpatialReference(code)
            with arcpy.da.SearchCursor(fc_name, ['SHAPE@', 'Ten','Tinh'], spatial_reference=spr) as cursor:
                for shape, xa, tinh in cursor:
                    if shape:
                        normalized_xa = fixString(xa)
                        normalized_tinh = fixString(tinh)
                        item = (normalized_xa, normalized_tinh, xa, shape, spr)
                        polygons[zone].append(item)
                        polygon_indexes[zone].setdefault(normalized_xa, []).append(item)
    except Exception as err:
        print(f"⚠️ Lỗi nạp dữ liệu GIS: {err}")
        return None
    
    return polygons, polygon_indexes

def findPolygonCached(tenXa, tenTinh, zone):
    nXa = fixString(tenXa)
    nTinh = fixString(tenTinh)
    for nPoly, tinh, xa, shape, spr in polygon_indexes[zone].get(nXa, []):
        if tinh == nTinh or nTinh == 'none':
            return shape, spr
    return None, None

# =========================
# 🔹 Xử lý tọa độ & kiểm tra
# =========================
def getPrefix(pol):
    ext = pol.extent
    return (int(ext.XMin // 100000), int(ext.XMax // 100000),
            int(ext.YMin // 100000), int(ext.YMax // 100000))

def toDMS(x, y):
    def dms(v):
        d = int(v)
        m = int((v - d) * 60)
        s = int(((v - d) * 60 - m) * 60)
        return f"{d}°{m}'{s}\""
    return f"{dms(x)} {dms(y)}"

def toLongLat(x, y, spr):
    p = arcpy.PointGeometry(arcpy.Point(x, y), spr).projectAs('GCS_WGS_1984', 'VN_2000_To_WGS_1984_2')
    return toDMS(p.centroid.X, p.centroid.Y), p.centroid.X, p.centroid.Y
def swapCoor(x,y):
    return y,x
def getXY(cCoor,swap):
    sCoor = str(cCoor).strip()
    if not sCoor or sCoor.lower() in ('none', 'nan'):
        raise ValueError('Tọa độ đang rỗng')

    sx={1:150,2:500,3:850,4:850,5:850,6:500,7:150,8:150,9:500}
    sy={1:850,2:850,3:850,4:500,5:150,6:150,7:150,8:500,9:500}

    digits = re.sub(r'\D', '', sCoor)
    if len(digits) < 3:
        raise ValueError(f'Tọa độ quá ngắn: "{cCoor}"')

    if len(digits) <= 5:
        sCoor = digits.zfill(5)
        x=int(sCoor[:2])
        y=int(sCoor[2:4])
        z=int(sCoor[4])
        if z not in sx:
            raise ValueError(f'Mã ô {z} không hợp lệ')

        if swap:
            x,y=swapCoor(x,y)

        x=x*1000 + sx[z]
        y=y*1000 + sy[z]
    else:
        sc = [part for part in re.split(r'\D+', sCoor) if part]
        if len(sc) >= 2:
            x = int(sc[0])
            y = int(sc[1])
        elif len(digits) >= 13:
            x = int(digits[:6])
            y = int(digits[6:])
        elif len(digits) == 12:
            x = int(digits[:6])
            y = int(digits[6:])
        else:
            raise ValueError(f'Không đọc được cặp tọa độ từ "{cCoor}"')
        if swap:
            x,y=swapCoor(x,y)
        # sCoor = str(x).zfill(6) + '-' + str(y).zfill(7)
    return x,y


def checkPoint(row, zone, nearPoint, province_col, commune_col, coordinate_col,
               utm_col, dms_col, longitude_col, latitude_col, status_col, note_col,
               swap=False):

    tenTinh = str(row[province_col - 1])
    tenXa = str(row[commune_col - 1])
    xPoint,yPoint=getXY(row[coordinate_col - 1],swap)
    
    pol, spr = findPolygonCached(tenXa,tenTinh, zone)
    if not pol:
        row[status_col - 1] = '❌ Kiểm tra lại tên xã!'
        return False, nearPoint

    xMin, xMax, yMin, yMax = getPrefix(pol)
    point_factory = arcpy.PointGeometry
    point_class = arcpy.Point
    polygon_centroid = pol.centroid

    for x in range(xMin, xMax + 1):
        for y in range(yMin, yMax + 1):
            xFull = x * 100000 + xPoint
            yFull = y * 100000 + yPoint
            if swap:
                row[note_col - 1]=None
            else:
                row[note_col - 1]='Đảo X và Y'
            pt = point_factory(point_class(xFull, yFull), spr)
            row[utm_col - 1] = f"{zone}N {xFull} {yFull}"
            if not pt.disjoint(pol):
                row[dms_col - 1], row[longitude_col - 1], row[latitude_col - 1] = toLongLat(xFull, yFull, spr)
                row[status_col - 1] = '✔️ Nằm bên trong xã'
                return True, nearPoint
            
            dNear = pt.distanceTo(polygon_centroid)
            if not nearPoint or dNear < nearPoint[6]:
                row[dms_col - 1], row[longitude_col - 1], row[latitude_col - 1] = toLongLat(xFull, yFull, spr)
                nearPoint = (
                    row[utm_col - 1], row[dms_col - 1], row[longitude_col - 1],
                    row[latitude_col - 1], row[status_col - 1], row[note_col - 1], dNear
                )

    return False, nearPoint
def checkFile(path):
    try:
        with open(path, 'a'):
            pass
        return False
    except (OSError, IOError):
        return True
# =========================
# 🔹 Chương trình chính
# =========================
excel_file = r'F:\Bluetooth\test.xlsx'
wsp = r'H:\GIS DATA\Database\ChinhLy.gdb'
arcpy.env.workspace = wsp

# Tải tất cả xã (chỉ một lần)
print('Đang nạp dữ liệu xã, phường...')
polygon_data = loadPolygons()
if polygon_data is None:
    print('🚫 Không nạp được dữ liệu xã phường !')
    raise SystemExit(1)

polygons, polygon_indexes = polygon_data
spatial_references = {
    '48': arcpy.SpatialReference(3405),
    '49': arcpy.SpatialReference(3406),
}

# Đọc Excel và tìm cột theo tiêu đề
wb = openpyxl.open(excel_file)
ws = wb.worksheets[0]
headers = [ws.cell(1, col).value for col in range(1, ws.max_column + 1)]

tt_col = findTTColumn(ws)
if tt_col is None:
    ws.insert_cols(1)
    ws.cell(1, 1, 'TT')
    last_used_row = ws.max_row
    for row_number in range(2, last_used_row + 1):
        ws.cell(row_number, 1, row_number - 1)
    tt_col = 1
    headers = [ws.cell(1, col).value for col in range(1, ws.max_column + 1)]

result_header_names = (
    'Tọa độ UTM',
    'Tọa độ DMS',
    'Kinh độ',
    'Vĩ độ',
    'Kiểm tra',
    'Ghi chú',
)

result_cols = prepareResultHeaders(ws, tt_col)
utm_col = result_cols['Tọa độ UTM']
dms_col = result_cols['Tọa độ DMS']
longitude_col = result_cols['Kinh độ']
latitude_col = result_cols['Vĩ độ']
status_col = result_cols['Kiểm tra']
note_col = result_cols['Ghi chú']

headers = [ws.cell(1, col).value for col in range(1, ws.max_column + 1)]
tt_col = findTTColumn(ws) or tt_col
province_col = findHeader(headers, ('Tỉnh', 'Tinh', 'Tỉnh thành', 'Province'), ('tinh',))
commune_col = findHeader(headers, ('Xã', 'Xa', 'Phường', 'Thị trấn', 'Xa phuong'), ('xa', 'phuong', 'tran'))
coordinate_col = findHeader(
    headers,
    ('Tọa độ ô', 'Toa do o'),
    ('toa', 'toạ', 'coord'),
    result_header_names,
)
if coordinate_col is None:
    coordinate_col = findHeader(
        headers,
        ('Tọa độ', 'Toa do', 'Coordinate', 'Coord'),
        ('toa', 'toạ', 'coord'),
        result_header_names,
    )

missing_headers = []
if province_col is None:
    missing_headers.append('Tỉnh')
if commune_col is None:
    missing_headers.append('Xã')
if coordinate_col is None:
    missing_headers.append('Tọa độ')
if missing_headers:
    wb.close()
    raise RuntimeError(f"Không tìm được cột: {', '.join(missing_headers)}")

data = [list(rw) for rw in ws.iter_rows(min_row=2, max_col=ws.max_column, values_only=True)]
for row_number, row in enumerate(data, start=2):
    tt = row[tt_col - 1] if len(row) >= tt_col else None
    if tt is None or (isinstance(tt, str) and not tt.strip()):
        continue
    try:
        if row[status_col - 1] == '✔️ Nằm bên trong xã':
            for col in range(1, ws.max_column + 1):
                ws.cell(row_number, col, row[col - 1])
            continue
        print(f'Đang tìm xã: {str(row[commune_col - 1])}')
        nearPoint = ()
        found = False
        for zone, swap in (('48', True), ('48', False), ('49', True), ('49', False)):
            found, nearPoint = checkPoint(
                row, zone, nearPoint, province_col, commune_col, coordinate_col,
                utm_col, dms_col, longitude_col, latitude_col, status_col, note_col, swap
            )
            if found:
                break
        if found:
            for col in range(1, ws.max_column + 1):
                ws.cell(row_number, col, row[col - 1])
            continue

        if nearPoint:
            coord = nearPoint[0].split()
            zoneNear, xFull, yFull = coord[0][:2], float(coord[1]), float(coord[2])
            sr = spatial_references[zoneNear]
            pt = arcpy.PointGeometry(arcpy.Point(xFull, yFull),sr)
            note='❔ Nằm bên ngoài không rõ xã'
            for pData in polygons[zoneNear]:
                nPol = pData[3]
                if nPol.contains(pt):
                    note=f'⚠️ Nằm ở xã khác: {pData[2]}'
                    break
            row[utm_col - 1] = nearPoint[0]
            row[dms_col - 1] = nearPoint[1]
            row[longitude_col - 1] = nearPoint[2]
            row[latitude_col - 1] = nearPoint[3]
            row[note_col - 1] = nearPoint[5]
            row[status_col - 1] = note
        else:
            for col in (utm_col, dms_col, longitude_col, latitude_col, status_col, note_col):
                row[col - 1] = None
            row[status_col - 1] = '❌ Kiểm tra lại tên xã!'

        for col in range(1, ws.max_column + 1):
            ws.cell(row_number, col, row[col - 1])
    except Exception as err:
        coordinate = row[coordinate_col - 1] if len(row) >= coordinate_col else None
        print(f"🚫 Lỗi dữ liệu dòng đang xử lý: {err}; tọa độ={coordinate!r}")
        row[status_col - 1]='🚫 Lỗi dữ liệu đầu vào!'
        for col in range(1, ws.max_column + 1):
            ws.cell(row_number, col, row[col - 1])

# Ghi kết quả
if checkFile(excel_file):
    winsound.Beep(1000,500)
    print('⚠️ Vui lòng đóng file để lưu!')
i=2
while checkFile(excel_file):
    print(f'⚠️ Vui lòng đóng file để lưu! ... {i}s')
    sleep(2)
    i+=2
    if i ==22: break
wb.save(excel_file)
wb.close()

print("\n🎯 Đã hoàn tất toàn bộ!")
