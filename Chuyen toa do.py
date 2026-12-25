from time import sleep
import arcpy
import openpyxl
import unicodedata
import arcpy.da
import re
import winsound
# ==============================
# 🔹 Các hàm xử lý dữ liệu Excel
# ==============================
def getData(excelFile, sheetIndex=0):
    try:
        wb = openpyxl.open(excelFile, read_only=True)
        try:
            ws = wb.worksheets[sheetIndex]
            return [list(rw) for rw in ws.iter_rows(min_row=2, values_only=True)]
        finally:
            wb.close()
    except Exception as err:
        print(f"⚠️ Lỗi đọc Excel: {err}")
        return []

def saveData(data, excelFile, sheetIndex=0):
    try:
        wb = openpyxl.open(excelFile)
        try:
            ws = wb.worksheets[sheetIndex]
            for i, rw in enumerate(data, start=2):
                for j, val in enumerate(rw, start=1):
                    ws.cell(row=i, column=j, value=val)
            wb.save(excelFile)
        finally:
            wb.close()
    except Exception as err:
        print(f"⚠️ Lỗi ghi Excel: {err}")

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
    sx={1:150,2:500,3:850,4:850,5:850,6:500,7:150,8:150,9:500}
    sy={1:850,2:850,3:850,4:500,5:150,6:150,7:150,8:500,9:500}

    if len(sCoor)<6:
        sCoor = sCoor.zfill(5)
        x=int(sCoor[:2])
        y=int(sCoor[2:4])
        if swap: 
            x,y=swapCoor(x,y)

        z=int(sCoor[4:])
        x=x*1000 + sx[z]
        y=y*1000 + sy[z]
       
    else:
        sc = re.split(r'\D+',sCoor)
        x = int(sc[0])
        y=  int(sc[1])
        if swap:
            x,y=swapCoor(x,y)
        # sCoor = str(x).zfill(6) + '-' + str(y).zfill(7)
    return x,y


def checkPoint(row, zone, nearPoint,swap=False):

    tenTinh = str(row[1])
    tenXa = str(row[2])
    xPoint,yPoint=getXY(row[3],swap)
    
    pol, spr = findPolygonCached(tenXa,tenTinh, zone)
    if not pol:
        row[8] = '❌ Kiểm tra lại tên xã!'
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
                row[9]=None
            else:
                row[9]='Đảo X và Y'
            pt = point_factory(point_class(xFull, yFull), spr)
            row[4] = f"{zone}N {xFull} {yFull}"
            if not pt.disjoint(pol):
                row[5], row[6], row[7] = toLongLat(xFull, yFull, spr)
                row[8] = '✔️ Nằm bên trong xã'
                return True, nearPoint
            
            dNear = pt.distanceTo(polygon_centroid)
            if not nearPoint or dNear < nearPoint[6]:
                row[5], row[6], row[7] = toLongLat(xFull, yFull, spr)
                nearPoint = (*row[4:10],dNear)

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
excel_file = r'D:\GIS DATA\Nguon\Chuyen toa do\Toa do.xlsx'
wsp = r'D:\GIS DATA\Database\Gisqk5.gdb'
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

# Đọc Excel
data = getData(excel_file, 0)
for row in data:
    tt = row[0] if len(row) > 0 else None
    if tt is None or (isinstance(tt, str) and not tt.strip()):
        continue
    try:
        
        if row[8] == '✔️ Nằm bên trong xã':
            # print('Bỏ qua...')
            continue
        print(f'Đang tìm xã: {str(row[2])}')
        nearPoint = ()
        for zone, swap in (('48', True), ('48', False), ('49', True), ('49', False)):
            found, nearPoint = checkPoint(row, zone, nearPoint, swap)
            if found:
                break
        if found:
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
            row[4:10] = list(nearPoint[:6])
            row[8] = note
        else:
            for i in range(4, 10):
                row[i] = None  # hoặc 'Null' nếu bạn muốn ghi ra file Excel là chữ "Null"
            row[8] = '❌ Kiểm tra lại tên xã!'
    except Exception as err:
        print(f"🚫 Lỗi dữ liệu dòng đang xử lý: {err}")
        row[8]='🚫 Lỗi dữ liệu đầu vào!'
# Ghi kết quả
if checkFile(excel_file):
    winsound.Beep(1000,500)
    print('⚠️ Vui lòng đóng file để lưu !')
i=2
while checkFile(excel_file):
    print(f'⚠️ Vui lòng đóng file để lưu ! ... {i}s')
    sleep(2)
    i+=2
    if i ==22: break
saveData(data, excel_file, 0)

print("\n🎯 Đã hoàn tất toàn bộ!")
