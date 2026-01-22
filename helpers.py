import bpy
import bpy.utils.previews
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path


_preview_collections = {}


def _log(msg: str):
    print("[UVAnimTools] " + msg)


def ensure_dir(p: Path):
    p.mkdir(parents=True, exist_ok=True)


def natural_sort_key(s: str):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]


def list_frame_files(frames_dir: Path):
    if not frames_dir.exists():
        return []
    files = [p for p in frames_dir.iterdir() if p.is_file() and p.suffix.lower() in [".png", ".jpg", ".jpeg"]]
    files.sort(key=lambda p: natural_sort_key(p.name))
    return files


def try_import_pillow():
    try:
        from PIL import Image  # noqa: F401
        return True, None
    except Exception as e:
        return False, str(e)


def is_pillow_installed() -> bool:
    # Avoid importing PIL so DLLs are not locked during uninstall.
    return importlib.util.find_spec("PIL") is not None


def required_temp_dir_windows() -> Path:
    """
    Required folder to avoid pip issues on some Windows machines.
    User must create it manually.
    """
    tmp = Path(r"C:\addons\blender")
    if not tmp.exists():
        raise RuntimeError(
            "Required folder is missing.\n"
            "Create this folder manually:\n"
            "C:\\addons\\blender"
        )

    try:
        test_file = tmp / "_write_test.tmp"
        with open(str(test_file), "w") as f:
            f.write("test")
        test_file.unlink()
    except Exception:
        raise RuntimeError(
            "Required folder is not writable:\n"
            "C:\\addons\\blender\n"
            "Try creating a file manually in that folder."
        )

    return tmp


def _python_candidates_from_blender(blender_path: Path):
    if not blender_path:
        return []
    base = blender_path if blender_path.is_dir() else blender_path.parent
    bases = [base, base.parent]
    ver = getattr(bpy.app, "version", None)
    ver_dir = "{}.{}".format(ver[0], ver[1]) if ver and len(ver) >= 2 else None

    candidates = []
    for b in bases:
        candidates.append(b / "python" / "bin" / "python.exe")
        candidates.append(b / "python" / "bin" / "python3.exe")
        if ver_dir:
            candidates.append(b / ver_dir / "python" / "bin" / "python.exe")
            candidates.append(b / ver_dir / "python" / "bin" / "python3.exe")
    return candidates


def get_blender_python_exe() -> str:
    candidates = []

    env_path = os.environ.get("BLENDER_PYTHON_EXE")
    if env_path:
        candidates.append(Path(env_path))

    for attr in ("binary_path_python", "python_binary_path"):
        if hasattr(bpy.app, attr):
            val = getattr(bpy.app, attr)
            if val:
                candidates.append(Path(val))

    if getattr(bpy.app, "binary_path", None):
        candidates.extend(_python_candidates_from_blender(Path(bpy.app.binary_path)))

    if sys.executable:
        candidates.append(Path(sys.executable))
        candidates.extend(_python_candidates_from_blender(Path(sys.executable)))

    seen = set()
    for p in candidates:
        try:
            p = Path(p)
        except Exception:
            continue
        key = str(p).lower()
        if key in seen:
            continue
        seen.add(key)
        if p.exists() and p.name.lower().startswith("python") and p.suffix.lower() == ".exe":
            return str(p)

    raise RuntimeError(
        "Blender Python not found.\n"
        "Set BLENDER_PYTHON_EXE to python.exe, or reinstall Blender with bundled Python."
    )


def run_ffmpeg(ffmpeg_path: str, video_path: Path, frames_dir: Path, start_number: int, overwrite: bool, use_jpg: bool):
    ensure_dir(frames_dir)

    ffmpeg_exec = resolve_ffmpeg_path(ffmpeg_path)

    ext = "jpg" if use_jpg else "png"
    out_pattern = str(frames_dir / ("%d.{}".format(ext)))

    vf = "fps=30,scale=1920:1080:flags=lanczos"

    cmd = [ffmpeg_exec, "-hide_banner", "-loglevel", "error"]
    cmd.append("-y" if overwrite else "-n")
    cmd += ["-i", str(video_path), "-vf", vf, "-start_number", str(start_number)]
    if use_jpg:
        cmd += ["-q:v", "2"]
    cmd += [out_pattern]

    _log("ffmpeg cmd: " + " ".join(cmd))
    subprocess.check_call(cmd)


def resolve_ffmpeg_path(ffmpeg_path: str) -> str:
    """
    Accepts input:
    - "ffmpeg" (PATH)
    - path to ffmpeg.exe
    - path to ffmpeg root folder (e.g. C:\\ffmpeg-8.0.1-full_build)
    """
    if not ffmpeg_path:
        return "ffmpeg"

    p = Path(ffmpeg_path)

    if p.is_dir():
        # Try common Windows build layout.
        candidates = [
            p / "bin" / "ffmpeg.exe",
            p / "ffmpeg.exe",
        ]
        for c in candidates:
            if c.exists():
                return str(c)
        return str(p)

    return str(p)


def find_ffmpeg_exe(base_dir: Path) -> Path:
    for candidate in base_dir.rglob("ffmpeg.exe"):
        return candidate
    return None


def get_deps_dir() -> Path:
    return Path(__file__).resolve().parent / "uvanimtools_deps"


def is_ffmpeg_available(ffmpeg_path: str) -> bool:
    try:
        resolved = resolve_ffmpeg_path(ffmpeg_path)
        resolved_path = Path(resolved)
        if resolved_path.exists():
            return True
        if resolved.lower() == "ffmpeg":
            return shutil.which("ffmpeg") is not None
        return False
    except Exception:
        return False


def download_file(url: str, dst: Path, progress_cb=None):
    _log("Downloading: " + url)
    with urllib.request.urlopen(url) as resp, open(str(dst), "wb") as f:
        total = resp.getheader("Content-Length")
        total_size = int(total) if total and total.isdigit() else 0
        downloaded = 0
        chunk_size = 1024 * 1024
        while True:
            chunk = resp.read(chunk_size)
            if not chunk:
                break
            f.write(chunk)
            downloaded += len(chunk)
            if progress_cb and total_size > 0:
                progress_cb(int(downloaded * 100 / total_size))


def setup_ffmpeg_windows(target_dir: Path, ffmpeg_url, progress_cb=None) -> Path:
    ensure_dir(target_dir)

    existing = find_ffmpeg_exe(target_dir)
    if existing:
        return existing

    urls = list(ffmpeg_url) if isinstance(ffmpeg_url, (list, tuple)) else [ffmpeg_url]
    last_err = None

    for url in urls:
        try:
            with tempfile.TemporaryDirectory(dir=str(target_dir.parent)) as tmpdir:
                tmpdir_path = Path(tmpdir)
                zip_path = tmpdir_path / "ffmpeg.zip"
                extract_dir = tmpdir_path / "extract"
                ensure_dir(extract_dir)

                download_file(url, zip_path, progress_cb=progress_cb)
                shutil.unpack_archive(str(zip_path), str(extract_dir))

                exe = find_ffmpeg_exe(extract_dir)
                if not exe:
                    raise RuntimeError("ffmpeg.exe not found in the archive.")

                # Copy to target for a stable path.
                dest_bin = target_dir / "bin"
                ensure_dir(dest_bin)
                shutil.copy2(str(exe), str(dest_bin / "ffmpeg.exe"))

                return dest_bin / "ffmpeg.exe"
        except Exception as e:
            last_err = e
            _log("FFmpeg download failed for {}: {}".format(url, e))

    raise RuntimeError("All FFmpeg download mirrors failed. Last error: {}".format(last_err))


def build_atlas_pillow(
    frames_dir: Path,
    output_file: Path,
    grid: int,
    atlas_size: int,
    fill_black: bool,
    max_frames: int,
    progress_cb=None,
):
    ok, err = try_import_pillow()
    if not ok:
        raise RuntimeError(
            "Pillow (PIL) is not installed.\n"
            "Click Install Pillow.\n"
            "Details: {}".format(err)
        )

    from PIL import Image

    if atlas_size % grid != 0:
        raise RuntimeError("Atlas Size must be divisible by Grid (e.g. 4096 and 32).")

    cell = atlas_size // grid
    max_slots = grid * grid
    max_frames = min(max_frames, max_slots)

    frame_files = list_frame_files(frames_dir)
    if not frame_files:
        raise RuntimeError("No frames found. Make sure ffmpeg generated the image sequence.")

    if fill_black:
        atlas = Image.new("RGBA", (atlas_size, atlas_size), (0, 0, 0, 255))
    else:
        atlas = Image.new("RGBA", (atlas_size, atlas_size), (0, 0, 0, 0))

    pos = 0
    total_to_fill = min(max_frames, len(frame_files))
    for fp in frame_files:
        if pos >= max_frames:
            break

        im = Image.open(str(fp)).convert("RGBA")
        im = im.resize((cell, cell), resample=Image.BILINEAR)

        x = (pos % grid) * cell
        y = (pos // grid) * cell
        atlas.paste(im, (x, y))

        pos += 1
        if progress_cb and total_to_fill > 0:
            progress_cb(int(pos * 100 / total_to_fill))

    ensure_dir(output_file.parent)
    atlas.save(str(output_file), "PNG", optimize=True)

    return pos, len(frame_files)


def get_logo_icon_id() -> int:
    pcoll = _preview_collections.get("uvanimtools")
    if not pcoll:
        pcoll = bpy.utils.previews.new()
        _preview_collections["uvanimtools"] = pcoll

    if "logo" not in pcoll:
        logo_path = Path(__file__).resolve().parent / "logo.png"
        if logo_path.exists():
            pcoll.load("logo", str(logo_path), 'IMAGE')

    if "logo" in pcoll:
        return pcoll["logo"].icon_id
    return 0


def clear_previews():
    for pcoll in _preview_collections.values():
        bpy.utils.previews.remove(pcoll)
    _preview_collections.clear()


def get_addon_prefs(context, package_name):
    if not context:
        return None
    prefs_owner = None
    if hasattr(context, "preferences"):
        prefs_owner = context.preferences
    elif hasattr(context, "user_preferences"):
        prefs_owner = context.user_preferences
    if not prefs_owner:
        return None
    addon = prefs_owner.addons.get(package_name)
    return addon.preferences if addon else None
