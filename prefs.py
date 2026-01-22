from bpy.props import StringProperty
from bpy.types import AddonPreferences


class UVANIMTOOLS_AddonPrefs(AddonPreferences):
    bl_idname = __package__

    ffmpeg_path = StringProperty(
        name="FFmpeg Path",
        description="Use 'ffmpeg' if it is already on PATH, or pick ffmpeg.exe",
        subtype="FILE_PATH",
        default="ffmpeg",
    )

    def draw(self, context):
        layout = self.layout
        layout.label(text="Dependencies")
        layout.prop(self, "ffmpeg_path")
        layout.label(text="ffmpeg is used for MP4 -> frames.")
        layout.label(text="Pillow is used for atlas packing.")
