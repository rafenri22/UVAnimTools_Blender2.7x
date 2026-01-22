bl_info = {
    "name": "UVAnimTools",
    "author": "Rafky Ferdian Algiffari",
    "version": (1, 0, 0),
    "blender": (2, 79, 0),
    "location": "View3D > Sidebar > UVAnimTools",
    "description": "UVAnimTools: MP4 -> image sequence (1080p 30fps) -> atlas -> UV animation tools",
    "category": "UV",
}

import bpy

from .helpers import clear_previews
from .operators import (
    UVANIMTOOLS_OT_generate_atlas,
    UVANIMTOOLS_OT_generate_uv_animation,
    UVANIMTOOLS_OT_install_ffmpeg,
    UVANIMTOOLS_OT_install_pillow,
    UVANIMTOOLS_OT_remove_deps,
)
from .prefs import UVANIMTOOLS_AddonPrefs
from .props import UVANIMTOOLS_Props
from .ui import UVANIMTOOLS_PT_panel


classes = (
    UVANIMTOOLS_AddonPrefs,
    UVANIMTOOLS_Props,
    UVANIMTOOLS_OT_install_pillow,
    UVANIMTOOLS_OT_install_ffmpeg,
    UVANIMTOOLS_OT_remove_deps,
    UVANIMTOOLS_OT_generate_atlas,
    UVANIMTOOLS_OT_generate_uv_animation,
    UVANIMTOOLS_PT_panel,
)


def register():
    for c in classes:
        bpy.utils.register_class(c)
    bpy.types.Scene.uvanimtools_props = bpy.props.PointerProperty(type=UVANIMTOOLS_Props)


def unregister():
    for c in reversed(classes):
        bpy.utils.unregister_class(c)
    if hasattr(bpy.types.Scene, "uvanimtools_props"):
        del bpy.types.Scene.uvanimtools_props
    clear_previews()
