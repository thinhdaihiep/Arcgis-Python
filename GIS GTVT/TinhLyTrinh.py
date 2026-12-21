import arcpy
def LyTrinh(reserved=False):
    spr = arcpy.SpatialReference(3405)
    aprx = arcpy.mp.ArcGISProject("CURRENT")
    m = aprx.activeMap
    
    #Lấy danh sách đường
    PolyLines=[]
    with arcpy.da.SearchCursor('Đoạn tim đường bộ',['SHAPE@','OID@'],spatial_reference=spr) as cur:
        for row in cur:
            PolyLines.append([row[1], row[0]])
    if not PolyLines:
        print('Vui lòng chọn tuyến !')
        return False
    
    #Lấy danh điểm
    Point = None
    for lyr in m.listLayers():
        if lyr.getSelectionSet():
            if lyr=='Đoạn tim đường bộ' or 'Phuong an' in str(lyr):
                continue
            desc = arcpy.Describe(lyr)
            if desc.shapeType=='Point':
                with arcpy.da.SearchCursor(lyr,['SHAPE@XY','ten'],spatial_reference=spr) as cur:
                    for row in cur:
                        x,y = row[0]
                        Point = arcpy.PointGeometry(arcpy.Point(x,y))
                        print (f'{lyr} - {row[1]}')
                        break

            elif desc.shapeType=='Polyline':
                with arcpy.da.SearchCursor(lyr,['SHAPE@','ten'],spatial_reference=spr) as cur:
                    for row in cur:
                        geo=row[0]
                        Point = geo.positionAlongLine(0.5,use_percentage=True)
                        print (f'{lyr}- {row[1]}: {geo.length/1000:.3f}')
                        break              
        if PolyLines and Point:
            break
    
    if not Point:
        print('Vui lòng chọn điểm cần tính !')
        return False

    mDist = float('inf')
    TotalLength=0
    cLength=0
    #Tìm line gần điểm nhất
    for id,ln in PolyLines:
        TotalLength +=ln.length
        d = ln.distanceTo(Point)
        if d<mDist:
            mDist=d
            cLength = ln.measureOnLine(Point,use_percentage=False)
            cLine=id
            Visited=[id]
            cPoint=ln.firstPoint
            if reserved:
                cPoint=ln.lastPoint
                cLength=ln.length - cLength
    print(f'Đoạn gần: {cLine}')   

    #Duyệt qua các line còn lại và cộng độ dài
    while True:
        found=False
        for id,ln in PolyLines:
            if id in Visited:
                continue
            if ln.firstPoint.equals(cPoint):
                cPoint=ln.lastPoint
                cLength+=ln.length
                cLine=id
                Visited.append(id)
                found=True
                break
            if ln.lastPoint.equals(cPoint):
                cPoint=ln.firstPoint
                cLength+=ln.length
                cLine=id
                Visited.append(id)
                found=True 
                break
        if not found:
            break
    print(f'Đoạn đo: {cLine}')
    TotalLength/=1000
    cLength/=1000
    print(f'Độ dài toàn tuyến: {TotalLength:.3f} km')
    print(f'Khoảng cách đến điểm đo: {cLength:.3f} km')
    print(f'Khoảng cách đến điểm còn lại: {(TotalLength - cLength):.3f} km')
