"""Read each hardware depth sample before the original framebuffer resolve."""
import json
import runpy
import sys
from pathlib import Path
from unittest.mock import patch

import mujoco
import numpy as np
from mujoco import renderer as impl
from OpenGL import GL as gl
from OpenGL.GL import shaders
from hashlib import sha256

here = Path(__file__).resolve().parent
plan = json.loads((here / 'plan.json').read_bytes())
for path, digest in plan['inputs'].items():
    assert sha256(Path(path).read_bytes()).hexdigest() == digest
previous = Path(plan['previous'])
env = runpy.run_path(str(previous / 'isolate.py'))
out = Path(plan['out'])
width, height = 320, 240
pixel = (187, 120)
query = """#version 430
layout(local_size_x=4) in;
layout(binding=0) uniform sampler2DMS z;
layout(std430,binding=0) buffer Result {float sampleDepth[4];};
void main() {
 int i=int(gl_LocalInvocationID.x);
 sampleDepth[i]=texelFetch(z,ivec2(187,119),i).r;
}
"""


def sample_depth(ctx):
    read, draw, program, unit = [int(gl.glGetIntegerv(key)) for key in (
        gl.GL_READ_FRAMEBUFFER_BINDING, gl.GL_DRAW_FRAMEBUFFER_BINDING,
        gl.GL_CURRENT_PROGRAM, gl.GL_ACTIVE_TEXTURE)]
    gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, ctx.offFBO)
    positions = [gl.glGetMultisamplefv(gl.GL_SAMPLE_POSITION, i).tolist() for i in range(4)]
    gl.glBindRenderbuffer(gl.GL_RENDERBUFFER, ctx.offDepthStencil)
    fmt = int(gl.glGetRenderbufferParameteriv(gl.GL_RENDERBUFFER, gl.GL_RENDERBUFFER_INTERNAL_FORMAT))
    assert fmt in (gl.GL_DEPTH24_STENCIL8, gl.GL_DEPTH32F_STENCIL8)
    tex = gl.glGenTextures(1)
    gl.glActiveTexture(gl.GL_TEXTURE0)
    gl.glBindTexture(gl.GL_TEXTURE_2D_MULTISAMPLE, tex)
    gl.glTexImage2DMultisample(gl.GL_TEXTURE_2D_MULTISAMPLE, 4, fmt, width, height, True)
    dst = gl.glGenFramebuffers(1)
    gl.glBindFramebuffer(gl.GL_DRAW_FRAMEBUFFER, dst)
    gl.glFramebufferTexture2D(gl.GL_DRAW_FRAMEBUFFER, gl.GL_DEPTH_STENCIL_ATTACHMENT,
                              gl.GL_TEXTURE_2D_MULTISAMPLE, tex, 0)
    gl.glDrawBuffer(gl.GL_NONE)
    assert gl.glCheckFramebufferStatus(gl.GL_DRAW_FRAMEBUFFER) == gl.GL_FRAMEBUFFER_COMPLETE
    gl.glBlitFramebuffer(0,0,width,height,0,0,width,height,gl.GL_DEPTH_BUFFER_BIT,gl.GL_NEAREST)
    gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, 0)
    shader = shaders.compileShader(query, gl.GL_COMPUTE_SHADER)
    handle = shaders.compileProgram(shader, validate=False)
    gl.glUseProgram(handle)
    buf = gl.glGenBuffers(1)
    gl.glBindBuffer(gl.GL_SHADER_STORAGE_BUFFER, buf)
    gl.glBufferData(gl.GL_SHADER_STORAGE_BUFFER, 16, None, gl.GL_STREAM_READ)
    gl.glBindBufferBase(gl.GL_SHADER_STORAGE_BUFFER, 0, buf)
    gl.glDispatchCompute(1,1,1)
    gl.glMemoryBarrier(gl.GL_BUFFER_UPDATE_BARRIER_BIT)
    values = np.frombuffer(gl.glGetBufferSubData(gl.GL_SHADER_STORAGE_BUFFER,0,16),np.float32).tolist()
    gl.glUseProgram(program)
    gl.glDeleteProgram(handle)
    gl.glDeleteBuffers(1,[buf])
    gl.glDeleteFramebuffers(1,[dst])
    gl.glDeleteTextures([tex])
    gl.glActiveTexture(unit)
    gl.glBindFramebuffer(gl.GL_READ_FRAMEBUFFER,read)
    gl.glBindFramebuffer(gl.GL_DRAW_FRAMEBUFFER,draw)
    return dict(positions=positions, normalized=values, format=fmt)


def geometry(data, model, optical, uv):
    geom = data.geom('g1_dual_id8_crossbar')
    axes = geom.xmat.reshape(3,3)
    half = model.geom('g1_dual_id8_crossbar').size
    fx, fy, cx, cy = env['allocation']['geometry']['camera']['intrinsics']
    direction = optical[:3,:3] @ [(uv[0]-cx)/fx,(uv[1]-cy)/fy,1.]
    start = (optical[:3,3]-geom.xpos) @ axes
    travel = direction @ axes
    faces = ((np.array([-half,half])-start)/travel).tolist()
    hit = env['rays'].ray_interval(optical[:3,3],direction,geom.xpos,half,axes)
    return dict(uv=uv, planes_m=faces, finite_entry_m=None if hit is None else hit[0])


def project():
    with env['device'](Path('experiments/results/g1-visibility-pose-repair-20261124')):
        out.mkdir()
        model = mujoco.MjModel.from_xml_path(str(env['asset']))
        camera = env['allocation']['geometry']['camera']
        records = {}
        with mujoco.Renderer(model,width=width,height=height) as renderer:
            assert b'NVIDIA' in gl.glGetString(gl.GL_VENDOR) and renderer._mjr_context.offSamples == 4
            for step in env['steps']:
                frame, = [f for f in env['index']['frames'] if f['physics_step']==step and f['label']=='LIFT/feedback']
                row, = [r for r in env['rows'] if r['frame_id']==frame['frame_id'] and r['phase']=='FEEDBACK']
                physical = env['truth'][step]
                assert row['robot']['camera_encoder_sim_time_s']==physical['sim_time_s']
                data,optical = env['rays'].restore(model,dict(robot=row['robot'],physical=physical,time_s=physical['sim_time_s']),camera)
                renderer.disable_depth_rendering()
                renderer.update_scene(data,camera='rgbd')
                rgb = renderer.render()
                original = impl._render.mjr_readPixels
                record = {}
                def capture(color,depth,rect,ctx):
                    record.update(sample_depth(ctx))
                    original(color,depth,rect,ctx)
                    record['resolved_normalized'] = float(depth[119,187])
                renderer.enable_depth_rendering()
                with patch.object(impl._render,'mjr_readPixels',capture):
                    metric = renderer.render()
                target = env['out']/f'{step}-full.npz'
                frozen = env['read'](previous/'result.public.json')
                assert env['sha'](target)==frozen['files'][target.name]
                with np.load(target) as z:
                    assert np.array_equal(rgb,z['rgb']) and np.array_equal(metric,z['depth'])
                record['center_m'] = float(metric[120,187])
                record['geometry'] = [geometry(data,model,optical,pixel)]
                for x,y in record['positions']:
                    record['geometry'].append(geometry(data,model,optical,(187+x-.5,120+.5-y)))
                record['near_far'] = [model.stat.extent*v for v in (model.vis.map.znear,model.vis.map.zfar)]
                file = out/f'{step}.json'
                env['write'](file,record)
                records[file.name]=env['sha'](file)
        env['write'](out/'seal.json',records)


def readback():
    seal=env['read'](out/'seal.json')
    rows=[]
    for step in env['steps']:
        file=out/f'{step}.json'
        r=env['pinned'](file,seal[file.name])
        near,far=np.array(r['near_far'],np.float32)
        c=np.float32(.5)*((far+near)/(far-near))-np.float32(.5)
        d=(np.float32(2)*far*near)/(far-near)*np.float32(.5)
        def meters(raw):
            return float(np.float32(float(d)/(raw+float(c))))
        assert meters(r['resolved_normalized'])==r['center_m']
        rows.append(dict(step=step,**r,sample_depth_m=[meters(x) for x in r['normalized']],
                         resolved_matching_samples=[i for i,x in enumerate(r['normalized']) if x==r['resolved_normalized']]))
    print(json.dumps(dict(files=seal,rows=rows),indent=2))


if __name__=='__main__':
    {'project':project,'read':readback}[sys.argv[1]]()
