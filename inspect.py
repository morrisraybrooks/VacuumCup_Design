import bpy

# List all objects
print("Objects in the scene:")
for obj in bpy.data.objects:
    print(f"  {obj.name} (type: {obj.type})")

# Check for armatures
print("\nArmatures:")
if bpy.data.armatures:
    for arm in bpy.data.armatures:
        print(f"  {arm.name}")
else:
    print("  None found")

# Check for custom properties
print("\nObject custom properties:")
for obj in bpy.data.objects:
    if obj.keys():
        print(f"  {obj.name}:")
        for key in obj.keys():
            print(f"    {key} = {obj[key]}")
    
print("\nScene custom properties:")
if bpy.context.scene.keys():
    for key in bpy.context.scene.keys():
        print(f"  {key} = {bpy.context.scene[key]}")
else:
    print("  None found")
