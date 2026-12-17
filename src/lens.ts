import { T, type XYZ } from './kit'

// A lens is optional. The source scene stays in linear light until after the
// focus blur, so bright metal and lamps can produce out-of-focus highlights.
export function lens(renderer: T.WebGLRenderer, scene: T.Scene, camera: T.PerspectiveCamera) {
  const size = renderer.getDrawingBufferSize(new T.Vector2())
  const hdr = renderer.extensions.has('EXT_color_buffer_float')
  const target = new T.WebGLRenderTarget(size.x, size.y, {
    type: hdr ? T.HalfFloatType : T.UnsignedByteType,
    samples: Math.min(4, renderer.capabilities.maxSamples),
    depthTexture: new T.DepthTexture(size.x, size.y),
  })
  const uniforms = {
    source: { value: target.texture },
    depth: { value: target.depthTexture },
    clip: { value: new T.Vector2(camera.near, camera.far) },
    aspect: { value: camera.aspect },
    focus: { value: 1 },
    aperture: { value: 0 },
  }
  const finish = new T.ShaderMaterial({
    uniforms,
    depthTest: false,
    depthWrite: false,
    vertexShader: `
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = vec4(position.xy, 0., 1.);
      }`,
    fragmentShader: `
      varying vec2 vUv;
      uniform sampler2D source;
      uniform sampler2D depth;
      uniform vec2 clip;
      uniform float focus, aperture, aspect;
      float metres(vec2 uv) {
        return clip.x*clip.y / mix(clip.y,clip.x,texture2D(depth,uv).x);
      }
      float coc(float z) {
        return min(.014, aperture * abs(1. - focus / z));
      }
      // Opposing taps cancel the slope of a flat surface. Reject distant
      // discontinuities to keep the sky and silhouette edges free of halos.
      float cavity(vec2 delta, float z) {
        vec2 h = 1. - vec2(metres(vUv+delta), metres(vUv-delta)) / z;
        vec2 amount = clamp(h * 55., -.95, .95) * (1. - smoothstep(.034,.092,abs(h)));
        return max(0., amount.x + amount.y - .025);
      }
      void main() {
        float z = metres(vUv);
        vec2 units = vec2(1.,aspect);
        float blur = coc(z);
        vec3 col = texture2D(source,vUv).rgb;
        if (blur > .00038) {
          float total = 1.;
          vec2 v = vec2(.0,1.);
          for (int i=0; i<16; ++i) {
            v = mat2(-.73737,.67549,-.67549,-.73737)*v;
            vec2 uv = vUv + units * v * (blur*sqrt((float(i)+.5)/16.));
            float d = metres(uv);
            float w = d < z ? smoothstep(0.,blur,coc(d)) : 1.;
            col += texture2D(source,uv).rgb * w;
            total += w;
          }
          col /= total;
        }
        if (z < 38. && blur < .004) {
          float ao = cavity(units*vec2(.006,0.),z) + cavity(units*vec2(0.,.006),z)
                   + cavity(units*vec2(.012,.012),z) + cavity(units*vec2(-.012,.012),z);
          col *= 1. - .095 * ao * (1. - smoothstep(.0,.004,blur));
        }
        vec2 edge = vUv-.5;
        col *= 1. - .4*dot(edge,edge);
        gl_FragColor = vec4(col,1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
        // Preserve contrast in the highlights and cool the shadow toe.
        vec3 rgb = gl_FragColor.rgb;
        float luma = dot(rgb,vec3(.2126,.7152,.0722));
        gl_FragColor.rgb = mix(vec3(luma),rgb,1.06) + vec3(-.014,.001,.019)*pow(1.-luma,2.);
      }`,
  })
  const screen = new T.Scene(), ortho = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1)
  screen.add(new T.Mesh(new T.PlaneGeometry(2, 2), finish))
  return (eye: XYZ, aim: XYZ, fov: number, aperture: number, focus: XYZ = aim) => {
    camera.position.set(...eye)
    camera.lookAt(...aim)
    camera.fov = fov
    camera.updateProjectionMatrix()
    uniforms.focus.value = new T.Vector3(...focus).sub(camera.position).dot(camera.getWorldDirection(new T.Vector3()))
    uniforms.aperture.value = aperture
    renderer.setRenderTarget(target)
    renderer.render(scene, camera)
    renderer.setRenderTarget(null)
    renderer.render(screen, ortho)
  }
}
