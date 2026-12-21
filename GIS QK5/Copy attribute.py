import arcpy
from attr import NOTHING
wsp = 'D:\\GIS DATA\\Database\\Gisqk5.gdb'
arcpy.env.workspace = wsp
# Input feature layers
first_layer = "CapXa"   # The source layer (attributes to copy)
second_layer = "CapXaMoi" # The target layer (receives attributes)

# Field(s) to copy
# Example: copy "Name" and "Type"
exclude_fields = ["objectid","shape","shape_length","shape_area"]
fields_all = [f.name.lower() for f in arcpy.ListFields(first_layer)]
fields_to_copy =[f for f in fields_all if f not in exclude_fields]

# Add missing fields in second_layer if not already exist
existing_fields = [f.name.lower() for f in arcpy.ListFields(second_layer)]
for field in fields_to_copy:
    if field not in existing_fields:
        arcpy.AddField_management(second_layer, field, "TEXT")  # Adjust type if needed


# Use a spatial join-like approach
with arcpy.da.SearchCursor(first_layer, ["SHAPE@"] + fields_to_copy) as source_cursor:
    for row in source_cursor:
        source_geom = row[0]
        attr_values = row[1:]  # Attribute values from source

        # Now search second_layer where centroid is inside this source geometry
        with arcpy.da.UpdateCursor(second_layer, ["SHAPE@"] + fields_to_copy) as target_cursor:
            for t_row in target_cursor:
                target_name = t_row(target_cursor.fields.index('Ten'))
                if target_name != '':
                    break
                target_geom = t_row[0]
                try:
                    if source_geom.contains(target_geom.centroid):
                        # Copy attribute values into target feature
                        for i, val in enumerate(attr_values):
                            t_row[1 + i] = val
                        target_cursor.updateRow(t_row)
                        break
                except:
                    pass

