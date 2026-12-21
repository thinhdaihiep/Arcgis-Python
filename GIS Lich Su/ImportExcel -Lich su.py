from re import S
import arcpy
from matplotlib.dates import YEARLY
from numpy import cdouble
import openpyxl
import openpyxl.cell
import openpyxl.worksheet
import os
import arcpy.da
import sys
import re
def get_Data(excelFile, sheetIndex=0):
    try:
        dt = []
        hd = []
        ext = os.path.splitext(excelFile)[1].lower()  # Chuyển về chữ thường để tránh lỗi .XLSX
        
        if ext == '.xlsx':
            # Sử dụng load_workbook và tối ưu với read_only=True nếu chỉ cần đọc
            wb = openpyxl.load_workbook(excelFile, read_only=True, data_only=True)
            try:
                ws = wb.worksheets[sheetIndex]
                
                # Lấy header (dòng 1)
                # Vì dùng read_only, ta dùng next() để lấy dòng đầu tiên hiệu quả hơn
                first_row = next(ws.iter_rows(max_row=1, values_only=True), None)
                if first_row:
                    hd = list(first_row)
                
                # Lấy data (từ dòng 2 trở đi)
                for rw in ws.iter_rows(min_row=2, values_only=True):
                    # Kiểm tra dòng trống (ít nhất ô đầu tiên phải có dữ liệu)
                    if rw and rw[0] is not None and str(rw[0]).strip() != "":
                        dt.append(list(rw))
            finally:
                wb.close()  # Đảm bảo luôn đóng workbook
                
        else:
            raise ValueError(f"Định dạng file {ext} không được hỗ trợ. Chỉ nhận .xlsx hoặc .xls")
            
        return hd, dt

    except Exception as err:
        arcpy.AddError(f"Lỗi khi đọc file Excel: {str(err)}")
        raise
def get_Point(X,Y,City=''):
        if X==0 or Y ==0 or X==Y :
            return None
        if X<200 or Y<200: # He toa do Dia Ly
            if X<Y:
                sw =X
                X= Y
                Y =sw
            spr = arcpy.SpatialReference(4326)
            sp = arcpy.PointGeometry(arcpy.Point(X,Y),spr)
            p = sp.projectAs('GCS_VN_2000','VN_2000_To_WGS_1984_2')
            return p
        else:
            if X>Y:
                sw =X
                X=Y
                Y =sw
            if X in range(740000,823000): # He toa do UTM VN-2000 zone 48
                # spr = arcpy.SpatialReference(3405)
                spr = arcpy.SpatialReference(32648)
            elif X in range(175000,330000):   # He toa do UTM VN-2000 zone 49
                # spr = arcpy.SpatialReference(3406)
                spr = arcpy.SpatialReference(32649)
            else:
                spr = get_Mui3(City) 
                p = arcpy.PointGeometry(arcpy.Point(X,Y),spr)
                return p
            p = arcpy.PointGeometry(arcpy.Point(X,Y),spr)
            # Chuyển từ WGS84 sang VN-2000:
            # sp = p.projectAs('GCS_WGS_1984')
            # p = re_Point(sp)
            return p
def re_Point(sPoint): #Chuyen toa do tu hinh cau sang elip
    x =sPoint.firstPoint.X
    y = sPoint.firstPoint.Y
    spr = arcpy.SpatialReference(4326)
    sp = arcpy.PointGeometry(arcpy.Point(x,y),spr)
    p = sp.projectAs('GCS_VN_2000','VN_2000_To_WGS_1984_2')
    return p
def get_Mui3(City):
    str = City.lower()
    str = str.replace('tỉnh','')
    str = str.replace('tp','')
    str = str.replace('ắ','ă')
    str = str.replace('oà','òa')
    prj = 'D:\\Nguon-2D\\Projection\\'
    if str in 'kon tum':
        prj+='KonTum.prj'
    elif str in 'quảng nam; đà nẵng':
        prj+='DaNang.prj'
    elif str in 'quảng ngãi':
        prj+='QuangNgai.prj'
    elif str in 'bình định; khánh hòa; ninh thuận':
        prj+='BinhDinh.prj'
    else: #str in 'phú yên; gia lai; đăk lăk; đăk nông'
        prj+='PhuYen.prj'
    spr = arcpy.SpatialReference(prj)
    return spr
def get_Columns(Header):
    hd,dt = get_Data('D:\\GIS DATA\\Python\\Anhxa.xlsx',1)
    cols=[]
    for h in Header:
        if not h:
            continue
        chk=True
        for rw in dt:
            if Compare(h,rw[0]) or Compare(h,rw[1]):
                cols.append(rw)
                chk=False
                break
        if chk: 
            r =[h,h,'String',50]
            cols.append(r)
    return cols
def Compare(str1, str2):
    s1 = str(str1).strip().casefold()
    s2 = str(str2).strip().casefold()
    return s1==s2
def get_Type(Value,Type):
    try:
        if Value == '':
            return None
        elif Type == 'String':
            rv=str(Value)
        elif Type == 'Double':
            rv = float(Value)
        elif 'Integer' in Type:
            rv = int(Value)
        else:
            rv = Value
        return rv
    except:
        return None  
def get_Rows(Columns,Data):
    rws=[]
    cols =[cl[1] for cl in Columns]
    for rw in Data:
        rwd =dict(zip(cols,rw))
        if rw[0] == None: 
            continue
        for c in Columns:
            v= rwd[c[1]]
            rwd[c[1]] =get_Type(v,c[2])
        rws.append(rwd)
    return rws
def check_Fields():
    fds = arcpy.ListFields(layer_name)
    fns = [f.name for f in fds]
    nfd = [c for c in columns if c[1] not in fns]
    for nf in nfd:
        print(nf)

    if nfd:
        uip = input('Tiếp tục thực hiện không? : ')
        if uip.lower()=='n':
            return False
    for i in range(len(columns)-1,-1,-1):
        cl = columns[i]
        if cl[1]not in fns:
            del columns[i]
            for rw in rows:
                rw.pop(cl[1])
                rw['CapNhat']='07/01/2026'
                rw['Nguon']=nguonTT
                # rw['diaBan']=6
    columns.append(['TG cập nhật','CapNhat','Date',8])
    columns.append(['Nguồn TT','Nguon','String',50])
    # columns.append(['địa bàn',	'diaBan','SmallInteger',2])
    return True
    # Thêm trường thông tin bị thiếu ----
    # for nf in nfd:
    #     try:
    #         arcpy.AddField_management(Layer,nf[1],field_alias=nf[0],field_type=nf[2], field_length=nf[3])
    #     except:
    #         pass
import re

def get_Coor(Coor):
    if not isinstance(Coor, str):
        return None, None
        
    # Chuẩn hóa chuỗi (xóa khoảng trắng, đồng bộ các ký tự nháy phút giây)
    clean_str = Coor.strip().replace('′', "'").replace('’', "'").replace('”', '"')
    
    # 1. XỬ LÝ ĐỊNH DẠNG ĐỘ - PHÚT - GIÂY (DMS)
    if '°' in clean_str:
        # Quét lấy các cụm số của Độ, Phút, Giây (bỏ qua mọi chữ cái N, E, W, S nếu có)
        dms_pattern = r'(\d+)(?:°|\s+)(\d+)(?:\'|\s+)(?:(\d+(?:\.\d+)?)(?:"|\'\'))?'
        matches = re.findall(dms_pattern, clean_str)
        
        if len(matches) >= 2:
            deg1, min1, sec1 = matches[0]
            val1 = float(deg1) + float(min1)/60.0 + (float(sec1)/3600.0 if sec1 else 0.0)
            
            deg2, min2, sec2 = matches[1]
            val2 = float(deg2) + float(min2)/60.0 + (float(sec2)/3600.0 if sec2 else 0.0)
            
            # Cứ số lớn là X (Long - Kinh độ tại VN), số nhỏ là Y (Lat - Vĩ độ tại VN)
            return (val1, val2) if val1 > val2 else (val2, val1)

    # 2. XỬ LÝ ĐỊNH DẠNG SỐ THẬP PHÂN (Bất kể dấu phân tách là , hay .)
    # Sửa dấu phẩy kẹp giữa 2 số thành dấu chấm (Ví dụ: 16,00 -> 16.00)
    processed_str = re.sub(r'(\d+),(\d+)', r'\1.\2', clean_str)
    
    # Quét sạch các cụm số nguyên hoặc số thập phân thuần túy
    num_pattern = r'\d+\.\d+|\d+'
    numbers = re.findall(num_pattern, processed_str)
    
    if len(numbers) >= 2:
        val1 = float(numbers[0])
        val2 = float(numbers[1])
        
        # Luôn luôn số lớn là X, số nhỏ là Y
        return (val1, val2) if val1 > val2 else (val2, val1)
        
    return None, None

def to_Table(Layer,Rows,Columns):
    fns = [c[1] for c in Columns]
    i=0
    n= len(rows)
    with arcpy.da.InsertCursor(Layer,['SHAPE@'] + fns) as cursor:
        for row in Rows:
            try:
                try:
                    tinh = row['Tinh']
                except:
                    tinh = 'Da Nang'
                X,Y=get_Coor(row['ToaDo'])
                point=get_Point(X,Y,tinh)
                if point:
                    # row['ToaDo']= str(point.firstPoint.Y) + ' - ' + str(point.firstPoint.X)
                    rw = list(row.values())
                    cursor.insertRow([point]+rw)
                    i+=1
                else:
                    print ("--" + row['Ten'], ': Sai tọa độ!' )
            except Exception as e:
                print ("--" + row['Ten'], str(e) )
    print (f"Đã cập nhật: {i}/{n} đối tượng")
def update_Picture(Layer,Rows,Columns,Field):
    fns = [c[1] for c in Columns]
    for row in Rows:
        fil = "ten='" + row['ten'] + "'"
        with arcpy.da.UpdateCursor(Layer,Field,fil) as cursor:
            for cur in cursor:
                try:
                    cur[cursor.fields.index(Field)]=row[Field]
                    cursor.updateRow(cur)
                except Exception as e:
                    print ("--" + row['ten'], str(e) )
                
#----------------------MAIN----------------------

try:
    excel_file= arcpy.GetParameterAsText(0)
    sheet_index= int(arcpy.GetParameterAsText(1))
    layer_name = arcpy.GetParameter(2)
except:
    excel_file='D:\\GIS DATA\\Nguon\\Lich su\\Tong hop cac tran danh\\Import - Quang Ngai 2.xlsx'
    sheet_index=0
    layer_name='TranDanh_QNg2'
nguonTT='Cục Chính trị'
wsp = 'D:\\GIS DATA\\Database\\ChinhLy.gdb'
header, data = get_Data(excel_file,sheet_index)
columns = get_Columns(header)
rows = get_Rows(columns,data)

arcpy.env.workspace = wsp
if check_Fields():
    to_Table(layer_name,rows,columns)
