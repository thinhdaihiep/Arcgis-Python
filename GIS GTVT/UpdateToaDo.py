import arcpy
wsp = r'D:\\GIS DATA\Nguon\Dieu tra GIS 2026\\San pham\\4. Co so du lieu\\CSDLMGTVTQS_QK5_2026.gdb'
arcpy.env.workspace = wsp
# dataset_name = 'DaNang' #arcpy.GetParameter(0)
# layers = arcpy.ListFeatureClasses(feature_dataset=dataset_name)
# for lyr in layers:
lyr='TramXangDauP'
desc = arcpy.Describe(lyr)
shapedict = {'POINT':1,
                'MULTIPOINT':1.5,
                'POLYLINE':2,
                'POLYGON':3,}
shapedim = shapedict[str(desc.shapeType).upper()] # type: ignore
fields = arcpy.ListFields(lyr)
listCoor= [fd.name for fd in fields if 'toaDo' in fd.name]

firstX='toaDoX;toaDoDauX;toaDoBen1_X;toaDoDiemDauX;toaDoBenHuuX'
firstY='toaDoY;toaDoDauY;toaDoBen1_Y;toaDoDiemDauY;toaDoBenHuuY'

lastX ='toaDoCuoiX;toaDoBen2_X;toaDoDiemCuoiX;toaDoBenTaX'
lastY ='toaDoCuoiY;toaDoBen2_Y;toaDoDiemCuoiY;toaDoBenTaY'

CenterX='toaDoDinhX'
CenterY='toaDoDinhY'
m48 = '3405'
j=0
i=0
with arcpy.da.UpdateCursor(lyr,['SHAPE@',listCoor],"donViCapNhat = 'Quân khu 5 - 2026'",m48) as cur:
    for row in cur:
        try:
            j+=1
            geo = row[0]
            if shapedim==2: #Nếu là Polyline
                midPoint = geo.positionAlongLine(0.5,use_percentage=True)
                midX= round(midPoint.firstPoint.Y,0)
                midY= round(midPoint.firstPoint.X,0)
                if 'toaDoX' in listCoor: #Nếu là cầu thì lấy tọa độ điểm giữa
                    row[cur.fields.index('toaDoX')]=midX
                    row[cur.fields.index('toaDoY')]=midY
                    cur.updateRow(row)
                    i+=1
                    continue
                if 'toaDoDinhX' in listCoor: #Nếu là nút giao thì lấy tọa độ điểm giữa
                    
                    # row[cur.fields.index('toaDoDinhX')]=midX
                    # row[cur.fields.index('toaDoDinhY')]=midY
                    row[cur.fields.index('toaDoDauY')]=round(geo.firstPoint.X,0)
                    row[cur.fields.index('toaDoDauX')]=round(geo.firstPoint.Y,0)
                    row[cur.fields.index('toaDoCuoiY')]=round(geo.lastPoint.X,0)
                    row[cur.fields.index('toaDoCuoiX')]=round(geo.lastPoint.Y,0)
                    cur.updateRow(row)
                    i+=1
                    continue
            for cr in listCoor:
                #rw=row[cur.fields.index(cr)] !!!!KHÔNG DÙNG rw DE THAY THẾ!!!!!!
                if cr in firstX: #Điểm đầu X
                    row[cur.fields.index(cr)]=round(geo.firstPoint.Y,0)
                elif cr in firstY: #Điểm đầu Y
                    row[cur.fields.index(cr)]=round(geo.firstPoint.X,0)
                elif cr in lastX: #Điểm cuối X
                    row[cur.fields.index(cr)]=round(geo.lastPoint.Y,0)
                elif cr in lastY: #Điểm cuối Y
                    row[cur.fields.index(cr)]=round(geo.lastPoint.X,0)
                elif cr in CenterX: #Điểm giữa X
                    row[cur.fields.index(cr)]=midX
                elif cr in CenterY: #Điểm giữa Y
                    row[cur.fields.index(cr)]=midY
            cur.updateRow(row)
            i+=1
        except:
            pass
print(f'Cập nhật tọa độ cho lớp [{lyr}]: {i}/{j}')