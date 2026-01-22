from bpy.props import BoolProperty, EnumProperty, IntProperty, PointerProperty, StringProperty
from bpy.types import Image, Object
from bpy.types import PropertyGroup


class UVANIMTOOLS_Props(PropertyGroup):
    video_path = StringProperty(
        name="MP4 File",
        description="Pick a .mp4 file",
        subtype="FILE_PATH",
        default="",
    )

    output_dir = StringProperty(
        name="Output Folder",
        description="Output folder for frames and atlas",
        subtype="DIR_PATH",
        default="",
    )

    grid = EnumProperty(
        name="Grid",
        items=[
            ("4", "4", ""),
            ("8", "8", ""),
            ("16", "16", ""),
            ("32", "32", ""),
            ("64", "64", ""),
            ("128", "128", ""),
        ],
        default="32",
        description="Atlas grid. Slots",
    )

    atlas_size = EnumProperty(
        name="Atlas Size",
        items=[
            ("1024", "1024 x 1024", ""),
            ("2048", "2048 x 2048", ""),
            ("4096", "4096 x 4096", ""),
        ],
        default="4096",
        description="Atlas output resolution",
    )

    start_number = IntProperty(
        name="Start Number",
        default=0,
        min=0,
        description="First frame number. 0 creates 0.png, 1.png, etc.",
    )

    overwrite = BoolProperty(
        name="Overwrite",
        default=True,
        description="Overwrite output if it already exists",
    )

    use_jpg = BoolProperty(
        name="Frames as JPG",
        default=False,
        description="JPG frames are smaller. PNG is cleaner",
    )

    fill_black = BoolProperty(
        name="Fill Background Black",
        default=True,
        description="Fill unused atlas slots with black",
    )

    auto_open_image = BoolProperty(
        name="Load Atlas to Blender",
        default=True,
        description="Load atlas PNG into Blender after generate",
    )

    atlas_is_generating = BoolProperty(
        name="Atlas Generating",
        default=False,
        options={'HIDDEN'},
    )

    show_atlas_menu = BoolProperty(
        name="Show Atlas Menu",
        default=False,
    )

    show_uv_anim_menu = BoolProperty(
        name="Show UV Animation Menu",
        default=False,
    )

    uv_anim_object = PointerProperty(
        name="Target Object",
        type=Object,
        description="Mesh object with UVs",
    )

    uv_anim_atlas_image = PointerProperty(
        name="Atlas Image",
        type=Image,
        description="Atlas texture image",
    )

    uv_anim_atlas_size = EnumProperty(
        name="Atlas Size",
        items=[
            ("1024", "1024 x 1024", ""),
            ("2048", "2048 x 2048", ""),
            ("4096", "4096 x 4096", ""),
        ],
        default="4096",
        description="Atlas output resolution",
    )

    uv_anim_grid = EnumProperty(
        name="Grid",
        items=[
            ("4", "4", ""),
            ("8", "8", ""),
            ("16", "16", ""),
            ("32", "32", ""),
            ("64", "64", ""),
            ("128", "128", ""),
        ],
        default="32",
        description="Atlas grid. 32 = 32x32 = 1024 slots",
    )

    uv_anim_scale_mode = EnumProperty(
        name="UV Scale Mode",
        items=[
            ("STRETCH_TO_GRID", "Stretch to Grid", ""),
            ("SCALE_TO_GRID", "Scale to Grid (No Stretch)", ""),
        ],
        default="STRETCH_TO_GRID",
        description="How UVs are scaled into a single atlas tile",
    )

    uv_anim_start_frame = IntProperty(
        name="Start Frame",
        default=0,
        min=0,
        description="Start frame for UV animation",
    )
