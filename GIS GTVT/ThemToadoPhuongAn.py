import arcpy
wsp = r'D:\GIS DATA\Nguon\Dieu tra GIS 2026\Project\DieuTra_2026.gdb'
arcpy.env.workspace = wsp
# dataset_name = 'DaNang' #arcpy.GetParameter(0)
# layers = arcpy.ListFeatureClasses(feature_dataset=dataset_name)
# for lyr in layers:
lyr='ChinhThuc'
spr='3405'
with arcpy.da.UpdateCursor(lyr,['SHAPE@','ToaDoDau','ToaDoCuoi'],None,spr) as cur:
    for row in cur:
        try:
            geo= row[0]
            row[1]=str(round(geo.firstPoint.Y)) + ' ' + str(round(geo.firstPoint.X))
            row[2]=str(round(geo.lastPoint.Y)) + ' ' + str(round(geo.lastPoint.X))
            cur.updateRow(row)
        except Exception as e:
            print(e)
            break
    