import arcpy
def TimDauCuoi():
    spr = arcpy.SpatialReference(3405)
     #Lấy danh sách đường
    PolyLines=[]
    with arcpy.da.SearchCursor('Đoạn tim đường bộ',['SHAPE@','OID@'],spatial_reference=spr) as cur:
        for row in cur:
            PolyLines.append([row[1], row[0]])

    if not PolyLines:
        print('Vui lòng chọn tuyến !')
        return False
    fLine=PolyLines[0][1]
    if not fLine:
        print('Vui lòng chọn điểm cần tính !')
        return False

    cLine=PolyLines[0][0]
    Visited=[]
    Visited.append(cLine)
    cPoint=fLine.firstPoint
    while True:
        found=False
        for id,ln in PolyLines:
            if id in Visited:
                continue
            if ln.firstPoint.equals(cPoint):
            # if abs(cPoint.X - ln.firstPoint.X)+ abs(cPoint.Y - ln.firstPoint.Y)<5:
                cPoint=ln.lastPoint
                cLine=id
                Visited.append(id)
                found=True
                break
            if ln.lastPoint.equals(cPoint):
            # if abs(cPoint.X - ln.lastPoint.X) + abs(cPoint.Y - ln.lastPoint.Y)<5:
                cPoint=ln.firstPoint
                cLine=id
                Visited.append(id)
                found=True 
                break
        if not found:# Dừng nếu không còn đoạn nối tiếp nào
            break
    print(f'Đoạn 1 {cLine}:')
    print(f'48P {round(cPoint.X)} {round(cPoint.Y)}')
    print(round(cPoint.Y))
    print(round(cPoint.X))

    print('-----------------')
    cPoint=fLine.lastPoint
    cLine=PolyLines[0][0]
    while True:
        found=False
        for id,ln in PolyLines:
            if id in Visited:
                continue
            if ln.firstPoint.equals(cPoint):
            # if abs(cPoint.X - ln.firstPoint.X) + abs(cPoint.Y - ln.firstPoint.Y)<5:
                cPoint=ln.lastPoint
                cLine=id
                Visited.append(id)
                found=True
                break
            if ln.lastPoint.equals(cPoint):
            # if abs(cPoint.X - ln.lastPoint.X) + abs(cPoint.Y - ln.lastPoint.Y)<5:
                cPoint=ln.firstPoint
                cLine=id
                Visited.append(id)
                found=True 
                break
        if not found:# Dừng nếu không còn đoạn nối tiếp nào
            break
    print(f'Đoạn 2 {cLine}:')
    print(f'48P {round(cPoint.X)} {round(cPoint.Y)}')
    print(round(cPoint.Y))
    print(round(cPoint.X))
    if len(Visited)<len(PolyLines):
        print('!!! Tuyến không nối tiếp đầu cuối !!!')