import arcpy
def TinhChieuDai():
    aprx = arcpy.mp.ArcGISProject("CURRENT")
    m = aprx.activeMap
    spr = arcpy.SpatialReference(3405)
    TotalLength=0
    for lyr in m.listLayers():
        if lyr.getSelectionSet():
            desc = arcpy.Describe(lyr)
            if  desc.shapeType=='Polyline':
                with arcpy.da.SearchCursor(lyr,['SHAPE@','ten'],spatial_reference=spr) as cur:
                    for row in cur:
                        cLength = row[0].length
                        TotalLength+=cLength
                        cName=row[1]
                break
    if TotalLength>1000:
        print(f'Chiều dài {cName}: {TotalLength/1000:.3f} km')
    else:
        print(f'Chiều dài {cName} {TotalLength:.3f} m')