import os
from pathlib import Path

from bpy.types import Panel

from .helpers import get_addon_prefs, get_logo_icon_id, is_ffmpeg_available, is_pillow_installed


class UVANIMTOOLS_PT_panel(Panel):
    bl_label = "UVAnimTools"
    bl_idname = "UVANIMTOOLS_PT_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "UVAnimTools"

    def draw(self, context):
        layout = self.layout
        props = context.scene.uvanimtools_props

        prefs = get_addon_prefs(context, __package__)
        ffmpeg_path = prefs.ffmpeg_path if prefs and prefs.ffmpeg_path else "ffmpeg"

        pillow_ok = is_pillow_installed()
        ffmpeg_ok = is_ffmpeg_available(ffmpeg_path)

        atlas_box = layout.box()
        atlas_header = atlas_box.row()
        atlas_icon = "TRIA_DOWN" if props.show_atlas_menu else "TRIA_RIGHT"
        atlas_header.prop(props, "show_atlas_menu", icon=atlas_icon, text="Atlas Texture Maker", emboss=False)
        if props.show_atlas_menu:
            col = atlas_box.column(align=True)
            col.label(text="Dependencies (Important)")
            col.label(text="FFmpeg: {}".format("OK" if ffmpeg_ok else "MISSING"))
            col.label(text="Pillow: {}".format("OK" if pillow_ok else "MISSING"))

            if os.name == "nt":
                temp_ok = Path(r"C:\addons\blender").exists()
                col.label(
                    text="Temp folder: C:\\addons\\blender ({})".format(
                        "OK" if temp_ok else "MISSING"
                    )
                )

            col.separator()
            row = col.row(align=True)
            row.operator("uvanimtools.install_ffmpeg")
            row.operator("uvanimtools.install_pillow")
            col.operator("uvanimtools.remove_deps")

            col.separator()
            col.label(text="Input")
            col.prop(props, "video_path")
            col.prop(props, "output_dir")

            col.separator()
            col.label(text="Atlas")
            col.prop(props, "atlas_size")
            col.prop(props, "grid")
            atlas_size = int(props.atlas_size)
            grid = int(props.grid)
            cell = atlas_size // grid
            col.label(text="Cell: {}x{}".format(cell, cell))
            max_slots = grid * grid
            col.label(text="Max Frames: {}".format(max_slots))
            col.prop(props, "fill_black")

            col.separator()
            col.label(text="Frames Export")
            col.prop(props, "start_number")
            col.prop(props, "overwrite")
            col.prop(props, "use_jpg")

            col.separator()
            col.prop(props, "auto_open_image")

            col.separator()
            if props.atlas_is_generating:
                col.label(text="Generating atlas... please wait")
            row = col.row()
            row.enabled = not props.atlas_is_generating
            row.operator("uvanimtools.generate_atlas")

        uv_box = layout.box()
        uv_header = uv_box.row()
        uv_icon = "TRIA_DOWN" if props.show_uv_anim_menu else "TRIA_RIGHT"
        uv_header.prop(props, "show_uv_anim_menu", icon=uv_icon, text="UV Animation Maker", emboss=False)
        if props.show_uv_anim_menu:
            col = uv_box.column(align=True)
            col.label(text="Input")
            col.prop(props, "uv_anim_object")
            col.prop(props, "uv_anim_atlas_image")

            col.separator()
            col.label(text="Atlas")
            col.prop(props, "uv_anim_atlas_size")
            col.prop(props, "uv_anim_grid")

            col.separator()
            col.label(text="UV Scale")
            col.prop(props, "uv_anim_scale_mode")
            col.prop(props, "uv_anim_start_frame")

            col.separator()
            col.operator("uvanimtools.generate_uv_animation")

        layout.separator()
        credits_box = layout.column(align=True)
        logo_icon_id = get_logo_icon_id()
        if logo_icon_id:
            logo_row = credits_box.row(align=True)
            logo_row.alignment = 'CENTER'
            logo_row.scale_y = 0.5
            if hasattr(logo_row, "template_icon"):
                logo_row.template_icon(icon_value=logo_icon_id, scale=16)
            else:
                try:
                    logo_row.label(text="", icon_value=logo_icon_id)
                except TypeError:
                    logo_row.label(text="UVAnimTools")
