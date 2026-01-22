import os
import subprocess
import sys
import threading
from pathlib import Path

import bpy
from bpy.types import Operator

from .helpers import (
    _log,
    build_atlas_pillow,
    get_addon_prefs,
    get_blender_python_exe,
    get_deps_dir,
    required_temp_dir_windows,
    run_ffmpeg,
    setup_ffmpeg_windows,
)


class UVANIMTOOLS_OT_install_pillow(Operator):
    bl_idname = "uvanimtools.install_pillow"
    bl_label = "Install Pillow"
    bl_description = "Install Pillow for Blender Python (without pip upgrade). Windows needs C:\\addons\\blender"

    _timer = None
    _thread = None
    _done = False
    _error = None
    _progress = 0

    def _run_install(self, py_exec: str, env: dict):
        try:
            import ensurepip
            ensurepip.bootstrap(upgrade=True)
            self._progress = 30

            cmd = [py_exec, "-m", "pip", "install", "Pillow", "--no-cache-dir"]
            _log("pip cmd: " + " ".join(cmd))
            self._progress = 80
            subprocess.check_call(cmd, env=env)
            self._progress = 100
        except Exception as e:
            self._error = str(e)
        finally:
            self._done = True

    def execute(self, context):
        return self.invoke(context, None)

    def invoke(self, context, event):
        if os.name != "nt":
            self.report({'ERROR'}, "This operator is for Windows. On other OS, install Pillow manually.")
            return {'CANCELLED'}

        tmp = required_temp_dir_windows()
        py_exec = get_blender_python_exe()

        env = os.environ.copy()
        env["TEMP"] = str(tmp)
        env["TMP"] = str(tmp)
        # Avoid missing pip-req-tracker issues on some Windows machines.
        req_tracker = tmp / "pip-req-tracker"
        req_tracker.mkdir(parents=True, exist_ok=True)
        env["PIP_REQ_TRACKER"] = str(req_tracker)

        self._done = False
        self._error = None
        self._progress = 0
        self._thread = threading.Thread(target=self._run_install, args=(py_exec, env), daemon=True)
        self._thread.start()

        wm = context.window_manager
        wm.progress_begin(0, 100)
        self._timer = wm.event_timer_add(0.2, window=context.window)
        wm.modal_handler_add(self)
        return {'RUNNING_MODAL'}

    def modal(self, context, event):
        if event.type == 'TIMER':
            context.window_manager.progress_update(self._progress)
            if self._done:
                context.window_manager.progress_update(100)
                context.window_manager.progress_end()
                context.window_manager.event_timer_remove(self._timer)
                if self._error:
                    self.report(
                        {'ERROR'},
                        "Failed to install Pillow.\n"
                        "Make sure you are online.\n"
                        "Make sure C:\\addons\\blender exists and is writable.\n"
                        "Details: {}".format(self._error)
                    )
                    return {'CANCELLED'}
                self.report({'INFO'}, "Pillow installed. Restart Blender, then Generate.")
                return {'FINISHED'}
        return {'RUNNING_MODAL'}


class UVANIMTOOLS_OT_install_ffmpeg(Operator):
    bl_idname = "uvanimtools.install_ffmpeg"
    bl_label = "Install FFmpeg"
    bl_description = "Download FFmpeg and set FFmpeg Path"

    _timer = None
    _thread = None
    _done = False
    _error = None
    _progress = 0
    _ffmpeg_path = None

    def _run_install(self):
        try:
            ffmpeg_urls = [
                "https://github.com/BtbN/FFmpeg-Builds/releases/latest/download/ffmpeg-master-latest-win64-lgpl.zip",
                "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip",
            ]
            deps_dir = get_deps_dir()

            def _ffmpeg_progress(pct: int):
                self._progress = min(int(pct * 0.7), 70)

            ffmpeg_exe = setup_ffmpeg_windows(deps_dir, ffmpeg_urls, progress_cb=_ffmpeg_progress)
            self._ffmpeg_path = str(ffmpeg_exe)
            self._progress = 100
        except Exception as e:
            self._error = str(e)
        finally:
            self._done = True

    def execute(self, context):
        return self.invoke(context, None)

    def invoke(self, context, event):
        if os.name != "nt":
            self.report({'ERROR'}, "This setup is for Windows only.")
            return {'CANCELLED'}

        prefs = get_addon_prefs(context, __package__)
        if not prefs:
            self.report({'ERROR'}, "Addon preferences not found.")
            return {'CANCELLED'}

        self._done = False
        self._error = None
        self._progress = 0
        self._ffmpeg_path = None
        self._thread = threading.Thread(target=self._run_install, daemon=True)
        self._thread.start()

        wm = context.window_manager
        wm.progress_begin(0, 100)
        self._timer = wm.event_timer_add(0.2, window=context.window)
        wm.modal_handler_add(self)
        return {'RUNNING_MODAL'}

    def modal(self, context, event):
        if event.type == 'TIMER':
            context.window_manager.progress_update(self._progress)
            if self._done:
                context.window_manager.progress_update(100)
                context.window_manager.progress_end()
                context.window_manager.event_timer_remove(self._timer)
                if self._error:
                    self.report(
                        {'ERROR'},
                        "Failed to install FFmpeg.\n"
                        "Make sure you are online.\n"
                        "Details: {}".format(self._error)
                    )
                    return {'CANCELLED'}
                prefs = get_addon_prefs(context, __package__)
                if prefs and self._ffmpeg_path:
                    prefs.ffmpeg_path = self._ffmpeg_path
                self.report({'INFO'}, "FFmpeg installed. Restart Blender if needed.")
                return {'FINISHED'}
        return {'RUNNING_MODAL'}


class UVANIMTOOLS_OT_remove_deps(Operator):
    bl_idname = "uvanimtools.remove_deps"
    bl_label = "Remove FFmpeg + Pillow"
    bl_description = "Remove local FFmpeg and uninstall Pillow from Blender Python"

    def execute(self, context):
        try:
            if os.name != "nt":
                self.report({'ERROR'}, "This operator is for Windows.")
                return {'CANCELLED'}

            # If PIL is already loaded, uninstall will fail on Windows.
            if "PIL" in sys.modules or "PIL._imaging" in sys.modules:
                self.report({'ERROR'}, "Pillow is in use. Restart Blender, then click Remove again.")
                return {'CANCELLED'}

            # Uninstall Pillow
            py_exec = get_blender_python_exe()
            cmd = [py_exec, "-m", "pip", "uninstall", "-y", "Pillow"]
            _log("pip cmd: " + " ".join(cmd))
            env = os.environ.copy()
            tmp = required_temp_dir_windows()
            env["TEMP"] = str(tmp)
            env["TMP"] = str(tmp)
            req_tracker = tmp / "pip-req-tracker"
            req_tracker.mkdir(parents=True, exist_ok=True)
            env["PIP_REQ_TRACKER"] = str(req_tracker)
            subprocess.check_call(cmd, env=env)

            # Remove local ffmpeg
            deps_dir = get_deps_dir()
            if deps_dir.exists():
                import shutil
                shutil.rmtree(str(deps_dir), ignore_errors=True)

            prefs = get_addon_prefs(context, __package__)
            if prefs:
                prefs.ffmpeg_path = "ffmpeg"

        except subprocess.CalledProcessError:
            self.report({'ERROR'}, "Failed to uninstall Pillow.")
            return {'CANCELLED'}
        except Exception as e:
            self.report({'ERROR'}, str(e))
            return {'CANCELLED'}

        self.report({'INFO'}, "Dependencies removed. Restart Blender if needed.")
        return {'FINISHED'}


class UVANIMTOOLS_OT_generate_atlas(Operator):
    bl_idname = "uvanimtools.generate_atlas"
    bl_label = "Generate Texture Atlas"
    bl_description = "MP4 -> frames 1080p 30fps -> Generate Atlas"

    _timer = None
    _thread = None
    _done = False
    _error = None
    _progress = 0
    _result = None
    _auto_open = False

    def _run_generate(
        self,
        ffmpeg_path: str,
        video_path: Path,
        frames_dir: Path,
        atlas_path: Path,
        start_number: int,
        overwrite: bool,
        use_jpg: bool,
        grid: int,
        atlas_size: int,
        fill_black: bool,
    ):
        try:
            self._progress = 5
            run_ffmpeg(
                ffmpeg_path=ffmpeg_path,
                video_path=video_path,
                frames_dir=frames_dir,
                start_number=start_number,
                overwrite=overwrite,
                use_jpg=use_jpg,
            )
            self._progress = 40

            def _atlas_progress(pct: int):
                self._progress = 40 + int(pct * 0.6)

            max_slots = grid * grid
            filled, total = build_atlas_pillow(
                frames_dir=frames_dir,
                output_file=atlas_path,
                grid=grid,
                atlas_size=atlas_size,
                fill_black=fill_black,
                max_frames=max_slots,
                progress_cb=_atlas_progress,
            )
            self._result = (atlas_path, filled, total)
            self._progress = 100
        except FileNotFoundError:
            self._error = "ffmpeg not found. Set FFmpeg Path in Addon Preferences."
        except PermissionError:
            self._error = (
                "ffmpeg could not be executed (Access is denied).\n"
                "Make sure FFmpeg Path points to ffmpeg.exe or a folder that contains bin\\ffmpeg.exe."
            )
        except subprocess.CalledProcessError:
            self._error = "ffmpeg failed. Check the ffmpeg path and make sure the MP4 can be read."
        except Exception as e:
            self._error = "Failed to build atlas: {}".format(e)
        finally:
            self._done = True

    def execute(self, context):
        return self.invoke(context, None)

    def invoke(self, context, event):
        props = context.scene.uvanimtools_props

        prefs = get_addon_prefs(context, __package__)
        ffmpeg_path = prefs.ffmpeg_path if prefs and prefs.ffmpeg_path else "ffmpeg"

        video_path = Path(bpy.path.abspath(props.video_path)).expanduser()
        output_dir = Path(bpy.path.abspath(props.output_dir)).expanduser() if props.output_dir else None
        atlas_size = int(props.atlas_size)

        if not video_path.exists() or video_path.suffix.lower() != ".mp4":
            self.report({'ERROR'}, "MP4 file is invalid or not found.")
            return {'CANCELLED'}

        if output_dir is None:
            self.report({'ERROR'}, "Output Folder is not set.")
            return {'CANCELLED'}

        grid = int(props.grid)

        if atlas_size % grid != 0:
            self.report({'ERROR'}, "Atlas Size must be divisible by Grid.")
            return {'CANCELLED'}

        if not output_dir.exists():
            output_dir.mkdir(parents=True, exist_ok=True)

        if props.atlas_is_generating:
            self.report({'WARNING'}, "Atlas generation already running.")
            return {'CANCELLED'}

        stem = video_path.stem
        frames_dir = output_dir / "{}_frames".format(stem)
        atlas_path = output_dir / "{}_atlas_{}.png".format(stem, atlas_size)

        self._done = False
        self._error = None
        self._progress = 0
        self._result = None
        self._auto_open = props.auto_open_image
        self._atlas_grid = grid
        self._atlas_size = atlas_size
        props.atlas_is_generating = True

        self._thread = threading.Thread(
            target=self._run_generate,
            args=(
                ffmpeg_path,
                video_path,
                frames_dir,
                atlas_path,
                props.start_number,
                props.overwrite,
                props.use_jpg,
                grid,
                atlas_size,
                props.fill_black,
            ),
            daemon=True,
        )
        self._thread.start()

        wm = context.window_manager
        wm.progress_begin(0, 100)
        self._timer = wm.event_timer_add(0.2, window=context.window)
        wm.modal_handler_add(self)
        return {'RUNNING_MODAL'}

    def modal(self, context, event):
        if event.type == 'TIMER':
            context.window_manager.progress_update(self._progress)
            if self._done:
                context.window_manager.progress_update(100)
                context.window_manager.progress_end()
                context.window_manager.event_timer_remove(self._timer)
                context.scene.uvanimtools_props.atlas_is_generating = False
                if self._error:
                    self.report({'ERROR'}, self._error)
                    return {'CANCELLED'}

                atlas_path, filled, total = self._result
                img = None
                if atlas_path.exists():
                    try:
                        img = bpy.data.images.get(atlas_path.name)
                        if img and Path(bpy.path.abspath(img.filepath)) == atlas_path:
                            img.reload()
                        else:
                            img = bpy.data.images.load(str(atlas_path), check_existing=True)
                    except Exception:
                        img = None

                if img:
                    img["uvanimtools_frames"] = int(filled)
                    img["uvanimtools_grid"] = int(self._atlas_grid)
                    img["uvanimtools_atlas_size"] = int(self._atlas_size)

                if self._auto_open and img:
                    try:
                        area = next((a for a in context.screen.areas if a.type == 'IMAGE_EDITOR'), None)
                        if area is None and context.screen.areas:
                            area = context.screen.areas[0]
                            area.type = 'IMAGE_EDITOR'
                        if area:
                            space = area.spaces.active
                            space.image = img
                            if hasattr(space, "mode"):
                                space.mode = 'UV'
                    except Exception:
                        pass

                self.report(
                    {'INFO'},
                    "Done. Atlas: {}. Filled {} frames from {} frame files.".format(
                        atlas_path.name,
                        filled,
                        total,
                    ),
                )
                return {'FINISHED'}
        return {'RUNNING_MODAL'}


class UVANIMTOOLS_OT_generate_uv_animation(Operator):
    bl_idname = "uvanimtools.generate_uv_animation"
    bl_label = "Generate UV Animation"
    bl_description = "Create a UV animation material and fit UVs into the first atlas tile"

    def execute(self, context):
        props = context.scene.uvanimtools_props
        obj = props.uv_anim_object
        atlas_img = props.uv_anim_atlas_image

        if not obj or obj.type != 'MESH':
            self.report({'ERROR'}, "Select a mesh object as the target.")
            return {'CANCELLED'}

        if not atlas_img:
            self.report({'ERROR'}, "Select an atlas image.")
            return {'CANCELLED'}

        mesh = obj.data
        if not mesh.uv_layers:
            self.report({'ERROR'}, "Target mesh has no UV map.")
            return {'CANCELLED'}

        uv_layer = mesh.uv_layers.active
        if not uv_layer:
            self.report({'ERROR'}, "No active UV map found on target mesh.")
            return {'CANCELLED'}

        atlas_size = int(props.uv_anim_atlas_size)
        grid = int(props.uv_anim_grid)
        if atlas_size % grid != 0:
            self.report({'ERROR'}, "Atlas Size must be divisible by Grid.")
            return {'CANCELLED'}

        tile = 1.0 / float(grid)

        # Create or reuse material
        mat_name = "uv_animation"
        mat = bpy.data.materials.get(mat_name)
        if not mat:
            mat = bpy.data.materials.new(mat_name)
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        if mat.node_tree.animation_data:
            mat.node_tree.animation_data_clear()
        if hasattr(nodes, "clear"):
            nodes.clear()
        else:
            for node in list(nodes):
                nodes.remove(node)

        tex_coord = nodes.new("ShaderNodeTexCoord")
        mapping = nodes.new("ShaderNodeMapping")
        mapping.name = "UVANIMTOOLS_Mapping"
        mapping.label = "UVAnimTools Mapping"
        image_tex = nodes.new("ShaderNodeTexImage")
        principled = nodes.new("ShaderNodeBsdfPrincipled")
        output = nodes.new("ShaderNodeOutputMaterial")

        tex_coord.location = (-800, 0)
        mapping.location = (-600, 0)
        image_tex.location = (-300, 0)
        principled.location = (0, 0)
        output.location = (300, 0)

        if hasattr(mapping, "vector_type"):
            mapping.vector_type = 'POINT'

        loc_socket = mapping.inputs.get("Location") or mapping.inputs.get("Translation")
        rot_socket = mapping.inputs.get("Rotation")
        scale_socket = mapping.inputs.get("Scale")

        if rot_socket:
            rot_socket.default_value = (0.0, 0.0, 0.0)
        if scale_socket:
            scale_socket.default_value = (1.0, 1.0, 1.0)
        if loc_socket:
            loc_socket.default_value = (0.0, 0.0, 0.0)
        elif hasattr(mapping, "translation"):
            mapping.translation = (0.0, 0.0, 0.0)
        image_tex.image = atlas_img
        image_tex.interpolation = 'Linear'
        image_tex.projection = 'FLAT'
        image_tex.extension = 'REPEAT'
        if image_tex.image and hasattr(image_tex.image, "colorspace_settings"):
            image_tex.image.colorspace_settings.name = 'sRGB'

        links.new(tex_coord.outputs["UV"], mapping.inputs["Vector"])
        links.new(mapping.outputs["Vector"], image_tex.inputs["Vector"])
        links.new(image_tex.outputs["Color"], principled.inputs["Base Color"])
        links.new(principled.outputs["BSDF"], output.inputs["Surface"])

        # Assign material to object
        if obj.data.materials:
            obj.data.materials[0] = mat
        else:
            obj.data.materials.append(mat)
        obj.active_material = mat

        # Fit UVs into the top-left atlas tile at frame 0.
        uvs = uv_layer.data
        min_u = min((uv.uv.x for uv in uvs), default=0.0)
        max_u = max((uv.uv.x for uv in uvs), default=1.0)
        min_v = min((uv.uv.y for uv in uvs), default=0.0)
        max_v = max((uv.uv.y for uv in uvs), default=1.0)
        width = max(max_u - min_u, 1e-6)
        height = max(max_v - min_v, 1e-6)

        if props.uv_anim_scale_mode == "STRETCH_TO_GRID":
            for uv in uvs:
                u = (uv.uv.x - min_u) / width
                v = (uv.uv.y - min_v) / height
                uv.uv.x = u * tile
                uv.uv.y = v * tile + (1.0 - tile)
        else:
            center_u = (min_u + max_u) * 0.5
            center_v = (min_v + max_v) * 0.5
            scale = tile / max(width, height)
            for uv in uvs:
                uv.uv.x = (uv.uv.x - center_u) * scale + (tile * 0.5)
                uv.uv.y = (uv.uv.y - center_v) * scale + (1.0 - tile * 0.5)

        # Animate Mapping location with keyframes (frame-based)
        start = int(props.uv_anim_start_frame)
        frames_in_atlas = 0
        if atlas_img:
            try:
                frames_in_atlas = int(atlas_img.get("uvanimtools_frames", atlas_img.get("uvtools_frames", 0)))
            except Exception:
                frames_in_atlas = 0
        if frames_in_atlas <= 0:
            frames_in_atlas = grid * grid
        frames_in_atlas = max(1, min(frames_in_atlas, grid * grid))

        scene = context.scene
        current_frame = scene.frame_current
        scene.frame_start = start
        scene.frame_end = start + frames_in_atlas - 1

        anim_data = mat.node_tree.animation_data_create()
        action = bpy.data.actions.new(name="{}_uv_anim".format(mat_name))
        anim_data.action = action

        loc_index = -1
        if loc_socket:
            loc_index = mapping.inputs.find(loc_socket.name)
        if loc_index == -1:
            loc_index = mapping.inputs.find("Location")
        if loc_index == -1:
            loc_index = mapping.inputs.find("Translation")

        if loc_index != -1:
            data_path = 'nodes["{}"].inputs[{}].default_value'.format(mapping.name, loc_index)
        else:
            data_path = 'nodes["{}"].translation'.format(mapping.name)

        fcurve_x = action.fcurves.new(data_path=data_path, index=0)
        fcurve_y = action.fcurves.new(data_path=data_path, index=1)

        for i in range(frames_in_atlas):
            frame = start + i
            x = (i % grid) * tile
            y = -(i // grid) * tile
            fcurve_x.keyframe_points.insert(frame, x, options={'FAST'})
            fcurve_y.keyframe_points.insert(frame, y, options={'FAST'})

        for fcurve in (fcurve_x, fcurve_y):
            for key in fcurve.keyframe_points:
                key.interpolation = 'CONSTANT'
            fcurve.update()

        if scene.frame_start <= current_frame <= scene.frame_end:
            scene.frame_set(current_frame)
        else:
            scene.frame_set(scene.frame_start)

        self.report({'INFO'}, "UV animation created: {} keyframes.".format(frames_in_atlas))
        return {'FINISHED'}
