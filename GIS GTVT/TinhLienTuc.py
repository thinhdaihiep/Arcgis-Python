import arcpy
def findNext(cPt,pols,visited):
    for id,ln in pols:
        if ln in visited:
            continue
        if ln.firstPoint.equals(cPt):
                visited.append(ln)
                findNext(ln.lastPoint,pols,visited)
                break
        if ln.lastPoint.equals(cPt):
                visited.append(ln)
                findNext(ln.firstPoint,pols,visited)
                break
    return visited

def TinhLienTuc():
    spr = arcpy.SpatialReference(3405)
    fc_Line='Đoạn tim đường bộ'
    PolyLines=[]
    with arcpy.da.SearchCursor(fc_Line,['SHAPE@','OID@'],spatial_reference=spr) as cur:
        for row in cur:
            PolyLines.append(row[1],row[0])
    if len(PolyLines)<2:
        return True
    
    cln=PolyLines[0]
    visit1=[cln]
    visit2=[cln]
    findNext(cln.firstPoint,PolyLines,visit1)
    findNext(cln.lastPoint,PolyLines,visit2)

    visited_all = list({ln for ln in visit1 + visit2})
    if len(visited_all) == len(PolyLines):
        print("✅ Tuyến liên tục, không bị đứt.")
        return True
    else:
        missed = [id for id, ln in PolyLines if ln not in visited_all]
        print("⚠️ Tuyến bị đứt, chưa nối được các đoạn sau:")
        for m in missed:
            print(m)
        return False