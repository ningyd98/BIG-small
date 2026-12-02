"""Inspect EGL device identity without loading a planner or advancing simulation."""

import ctypes as c
import json
import os
import sys
from pathlib import Path

SOFTWARE = {"EGL_MESA_device_software", "EGL_EXT_device_software"}


def egl():
    api = c.CDLL("libEGL.so.1")
    api.eglGetProcAddress.restype = c.c_void_p
    api.eglGetProcAddress.argtypes = [c.c_char_p]
    return api


def extension(api, name, result, *args):
    ptr = api.eglGetProcAddress(name.encode())
    if not ptr:
        raise ValueError(f"Missing EGL entry point {name}")
    return c.CFUNCTYPE(result, *args)(ptr)


def devices():
    api = egl()
    query = extension(
        api, "eglQueryDevicesEXT", c.c_uint, c.c_int, c.POINTER(c.c_void_p), c.POINTER(c.c_int)
    )
    value = extension(api, "eglQueryDeviceStringEXT", c.c_char_p, c.c_void_p, c.c_int)
    handles = (c.c_void_p * 32)()
    count = c.c_int()
    if not query(len(handles), handles, c.byref(count)) or not 0 < count.value < len(handles):
        raise ValueError("EGL device enumeration unavailable or incomplete")
    result = []
    for index in range(count.value):
        handle = handles[index]
        extensions = (value(handle, 0x3055) or b"").decode().split()
        result.append(
            {
                "ordinal": index,
                "extensions": sorted(extensions),
                "software": bool(SOFTWARE.intersection(extensions)),
                "drm_device": (value(handle, 0x3233) or b"").decode() or None
                if "EGL_EXT_device_drm" in extensions
                else None,
                "drm_render_node": (value(handle, 0x3377) or b"").decode() or None
                if "EGL_EXT_device_drm_render_node" in extensions
                else None,
            }
        )
    return result, list(handles)[: count.value]


def selected_software():
    selection = os.environ.get("MUJOCO_EGL_DEVICE_ID", "")
    if not selection.isdecimal():
        raise ValueError("An enumerated software EGL ordinal is required")
    rows, handles = devices()
    index = int(selection)
    if index >= len(rows) or not rows[index]["software"]:
        raise ValueError("The selected EGL device is not advertised as software")
    return rows[index], handles[index]


def current_fingerprint():
    from OpenGL import GL

    device, handle = selected_software()
    api = egl()
    api.eglGetCurrentDisplay.restype = c.c_void_p
    display = api.eglGetCurrentDisplay()
    if not display:
        raise ValueError("No current EGL display")
    query = extension(
        api, "eglQueryDisplayAttribEXT", c.c_uint, c.c_void_p, c.c_int, c.POINTER(c.c_ssize_t)
    )
    bound = c.c_ssize_t()
    if not query(display, 0x322C, c.byref(bound)) or bound.value != handle:
        raise ValueError("Current EGL display does not bind the software device")
    api.eglQueryString.argtypes = [c.c_void_p, c.c_int]
    api.eglQueryString.restype = c.c_char_p
    fields = {
        "renderer": GL.glGetString(GL.GL_RENDERER).decode(),
        "gl_vendor": GL.glGetString(GL.GL_VENDOR).decode(),
        "gl_version": GL.glGetString(GL.GL_VERSION).decode(),
        "egl_vendor": api.eglQueryString(display, 0x3053).decode(),
        "egl_version": api.eglQueryString(display, 0x3054).decode(),
    }
    if "llvmpipe" not in fields["renderer"].lower():
        raise ValueError("The current OpenGL renderer is outside the qualified llvmpipe scope")
    libraries = {
        line[line.index("/") :]
        for line in Path("/proc/self/maps").read_text().splitlines()
        if "/" in line
        and any(tag in line for tag in ("libEGL", "libGLdispatch", "libgallium", "swrast"))
    }
    return {"device": device, **fields, "libraries": sorted(libraries)}


def minimal_context():
    selected_software()
    from mujoco.egl import GLContext

    context = GLContext(1, 1)
    try:
        context.make_current()
        return current_fingerprint()
    finally:
        context.free()


if __name__ == "__main__":
    action = sys.argv[1]
    if action == "enumerate":
        record = {"devices": devices()[0]}
    elif action == "context":
        record = minimal_context()
    else:
        raise ValueError("Expected enumerate or context")
    print(json.dumps(record, indent=2, sort_keys=True))
