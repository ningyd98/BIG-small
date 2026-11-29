"""Apply the isolated generation's lossless pixel reuse to its frozen sources."""
def modified(parent):
    changed = {}
    def edit(file, before, after):
        source = changed.get(file, (parent/file).read_text())
        assert source.count(before)==1, (file,before[:70])
        changed[file]=source.replace(before,after)
    obs="src/cloud_edge_robot_arm/vision/observations.py"
    anchor="def observation_from_sensor_frame("
    edit(obs,anchor,'''_last_native_pixels = ContextVar("last_native_pixels", default=None)


def current_native_pixels(source, checked):
    cached = _last_native_pixels.get()
    if cached is None or cached[0] is not source:
        return None
    if (source.checksum_sha256 != checked.checksum_sha256
            or source.rgb_png_base64 is not checked.rgb_png_base64
            or source.depth_float32_base64 is not checked.depth_float32_base64
            or (source.width, source.height) != (checked.width, checked.height)):
        return None
    return cached[1:]


'''+anchor)
    edit(obs,'token = _native_channels.set(channels)\n    try:\n        return RGBDObservation.model_validate(','token = _native_channels.set(channels)\n    try:\n        observation = RGBDObservation.model_validate(')
    edit(obs,'    finally:\n        _native_channels.reset(token)','''        if type(frame.rgb) is bytes and source == "mujoco_camera":
            _last_native_pixels.set((observation, frame.rgb, raw[1]))
        return observation
    finally:
        _native_channels.reset(token)''')
    stage="scripts/graduation/"
    call='from cloud_edge_robot_arm.vision.observations import current_native_pixels\n'
    v=stage+"g1_visibility_vision.py"
    edit(v,'def measure_frame(observation, geometry):',call+'\ndef measure_frame(observation, geometry, *, native_source=None):')
    start='    with Image.open(io.BytesIO(base64.b64decode(frame.rgb_png_base64))) as im:'
    text=changed[v]
    block=text[text.index(start):text.index('    candidates, ambiguous, rejected_count = find_grids(',text.index(start))]
    edit(v,block,'''    pixels = current_native_pixels(native_source, frame)
    if pixels is not None:
        rgb, depth_bytes = pixels
        gray = cv2.cvtColor(np.frombuffer(rgb,np.uint8).reshape(frame.height,frame.width,3),cv2.COLOR_RGB2GRAY)
        depth = np.frombuffer(depth_bytes,"<f4").reshape(frame.height,frame.width)
    else:
'''+''.join('    '+s for s in block.splitlines(keepends=True)))
    edit(stage+'g1_dual_observer.py','result = visibility.measure_frame(frame, geometry)','result = visibility.measure_frame(frame, geometry, native_source=observation)')
    v=stage+"g1_complete_cv_payload_observation.py"
    edit(v,"import base64",call+"import base64")
    text=changed[v]
    start=text.index('    rgb = cv2.imdecode(')
    end=text.index('    if optical and',start)
    edit(v,text[start:end],'''    pixels = current_native_pixels(frame,frame)
    if pixels is None:
        bgr = cv2.imdecode(np.frombuffer(base64.b64decode(frame.rgb_png_base64), np.uint8),cv2.IMREAD_COLOR)
        if bgr is None:
            return failed("missing_current_depth")
        rgb = bgr[:, :, ::-1]
    else:
        rgb = np.frombuffer(pixels[0],np.uint8).reshape(frame.height,frame.width,3)
    if not np.isfinite(depth).all():
        return failed("missing_current_depth")
''')
    v=stage+'g1_complete_cv_calibrate.py'
    edit(v,'_frame_depth = ContextVar',call+'\n_frame_depth = ContextVar')
    edit(v,'token = _frame_depth.set((frame, base64.b64decode(frame.depth_float32_base64)))','pixels = current_native_pixels(frame,frame)\n    token = _frame_depth.set((frame,pixels[1] if pixels is not None else base64.b64decode(frame.depth_float32_base64)))')
    return {k:s.encode() for k,s in changed.items()}
