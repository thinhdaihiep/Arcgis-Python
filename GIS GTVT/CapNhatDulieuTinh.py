import arcpy
import os
wsp = r'D:\GIS DATA\Project\QK5 Scene.gdb'
arcpy.env.workspace = wsp
dataset = arcpy.ListDatasets(feature_type='feature')
layers = arcpy.ListFeatureClasses()
for ds in dataset:
    cEnv = os.path.join(wsp,ds)
    arcpy.env.workspace = cEnv
    clys = arcpy.ListFeatureClasses()
    for ly in clys:
        cLy = os.path.join(ds,ly)
        layers.append(cLy)
arcpy.env.workspace = wsp
for lyr in layers:
    i=0
    j=0
    with arcpy.da.UpdateCursor(lyr,['*']) as cursor:
        for row in cursor:
            try:
                j+=1
                for id,sr in enumerate(row,0):
                    if isinstance(sr,str):
                        if 'Nguon\\Giao thong' in sr:
                            i+=1
                            row[id] = sr.replace('Nguon\\Giao thong','Nguon\\Dieu tra GIS 2024')
                cursor.updateRow(row)
            except:
                pass
        print(lyr,':',i,'/',j)