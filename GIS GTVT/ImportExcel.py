from re import S
import arcpy
import openpyxl
import openpyxl.cell
import openpyxl.worksheet
from sympy import true
import xlrd
import os
import arcpy.da
import sys
def get_Data(excelFile, sheetIndex=0):
    try:
        dt =[]
        hd=[]
        ext = os.path.splitext(excelFile)
        if ext[1]=='.xlsx':
            wb = openpyxl.open(excelFile)
            ws = wb.worksheets[sheetIndex]
            hd = [cl.value for cl in ws[1]]
            for rw in ws.iter_rows(min_row=2,values_only=True):
                dt.append(rw)
            wb.close()
        else:
            wb = xlrd.open_workbook(excelFile)
            ws = wb.sheet_by_index(sheetIndex)
            hd = ws.row_values(0)
            for i in range(1,ws.nrows):
                rd=ws.row_values(i)
                dt.append(rd)
        return hd,dt

    except Exception as err:
        arcpy.AddError(err)
        raise
def get_Point(X,Y,City='',RePoint=True):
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
            
            if (X >740000 and X<930000): # He toa do UTM VN-2000 zone 48
                spr = arcpy.SpatialReference(3405)
                # spr = arcpy.SpatialReference(32648)
            elif (X>150000 and X<330000):   # He toa do UTM VN-2000 zone 49 (175000)
                spr = arcpy.SpatialReference(3406)
                # spr = arcpy.SpatialReference(32649)
            else:
                spr = get_Mui3(City) 
            p = arcpy.PointGeometry(arcpy.Point(X,Y),spr)
            if RePoint:
                sp = p.projectAs('GCS_WGS_1984')
                p = re_Point(sp)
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
    hd,dt = get_Data('D:\\GIS DATA\\Project\\Tools\\Anhxa.xlsx')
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
                rw['mucDoHienThi']=0
                rw['nguonDuLieu']='Quân khu 5 điều tra ngoại nghiệp'
                rw['donViCapNhat']='Quân khu 5'
                rw['thoiGianCapNhat']='01/09/2025'
                rw['diaBan']=6
    columns.append(['Mức độ hiển thị','mucDoHienThi','SmallInteger',2])   
    columns.append(['Nguồn dữ liệu','nguonDuLieu','String',50])      
    columns.append(['Đơn vị cập nhât','donViCapNhat','String',50])
    columns.append(['Thời gian cập nhật','thoiGianCapNhat','Date',8])
    columns.append(['địa bàn',	'diaBan','SmallInteger',2])
    return True
    # Thêm trường thông tin bị thiếu -----------------
    # for nf in nfd:
    #     try:
    #         arcpy.AddField_management(Layer,nf[1],field_alias=nf[0],field_type=nf[2], field_length=nf[3])
    #     except:
    #         pass
def getCoor(Fields,rev =0):
    if rev==2:
        return 'toaDoDinhX','toaDoDinhY'
    x=''
    y=''
    if rev==1:
        fd = reversed(Fields)
    else:
        fd = Fields
    for f in  fd:
        if 'toaDo' in f:
            if 'X' in f and x=='': 
                x = f
            if 'Y' in f and y=='':
                y=f
    return x,y
def to_Table(Layer,Rows,Columns,Rev=0,Rep=True):
    fns = [c[1] for c in Columns]
    xF, yF = getCoor(fns,Rev) #Check point coordinate here-------------------
    i=0
    n= len(rows)
    cr=''
    with arcpy.da.InsertCursor(Layer,['SHAPE@'] + fns) as cursor:
        for row in Rows:
            try:
                try:
                    tinh = row['tinh']
                except:
                    tinh = 'Da Nang'
                point=get_Point(row[xF],row[yF],tinh,Rep)
                if point:
                    if Rev ==1:
                        row['ten']='Điểm cuối ' + row['ten']
                    elif Rev==2:
                        row['ten']='Đỉnh ' + row['ten']
                    rw = list(row.values())
                    cursor.insertRow([point]+rw)
                    i+=1
            except Exception as e:
                print (row['ten'], str(e) )
    print ("Đã cập nhật: %d/%d đối tượng" %(i,n))
def update_Picture(Layer,Rows,Columns,Field):
    fns = [c[1] for c in Columns]
    xF, yF = getCoor(fns)
    for row in Rows:
        fil = "ten='" + row['ten'] + "'"
        with arcpy.da.UpdateCursor(Layer,Field,fil) as cursor:
            for cur in cursor:
                try:
                    cur[cursor.fields.index(Field)]=row[Field]
                    cursor.updateRow(cur)
                except Exception as e:
                    print (row['ten'], str(e) )
                
#----------------------MAIN----------------------

# try:
#     excel_file= arcpy.GetParameterAsText(0)
#     sheet_index= int(arcpy.GetParameterAsText(1))
#     layer_name = arcpy.GetParameter(2)
# except:
excel_file= r'D:\GIS DATA\Nguon\Dieu tra GIS 2025\Ban ban do\Tram xang dau - Ban.xlsx'
sheet_index=0 #Số thứ tự sheet 1:Cau, 2: Deo, 3: Ham, 4: Nút giao, 5: Trạm xăng, 6: Sạt lở...
layer_name='TramXangDauP'

wsp = r'D:\GIS DATA\Database\DieuTra_2025.gdb\Ban'
header, data = get_Data(excel_file,sheet_index)
columns = get_Columns(header)
rows = get_Rows(columns,data)

arcpy.env.workspace = wsp
if check_Fields():
    to_Table(layer_name,rows,columns,0,False)
# update_Picture(layer_name,rows,columns,'anhDau')