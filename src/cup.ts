import { T, block, mesh, material, texture, group, type XYZ } from './kit'
import { angle, length, wide, narrow, orbit, rollingRadius, rollingCup } from './rolling'

function print() {
  return texture(1024, (c, n, rng) => {
    c.fillStyle = '#fff8e3'
    c.fillRect(0,0,n,n)
    c.fillStyle = '#eb4616'
    c.fillRect(0,101,n,819)
    for (let i=0; i<3; i++) {
      c.save()
      c.translate((i+.5)*n/3,510)
      c.scale(1,2.13)
      c.fillStyle = '#fff6d9'
      c.beginPath()
      c.arc(0,0,115,0,2*Math.PI)
      c.fill()
      c.clip()
      c.fillStyle = '#fcb220'
      c.beginPath()
      c.arc(43,-41,43,0,2*Math.PI)
      c.fill()
      c.fillStyle = '#124559'
      c.beginPath()
      c.moveTo(-138,57)
      c.lineTo(-32,-79)
      c.lineTo(34,17)
      c.lineTo(67,-22)
      c.lineTo(145,65)
      c.lineTo(140,140)
      c.lineTo(-138,140)
      c.fill()
      c.fillStyle = '#fff6d9'
      c.beginPath()
      c.moveTo(-62,-22)
      c.lineTo(-32,-62)
      c.lineTo(-6,-21)
      c.lineTo(-27,-36)
      c.lineTo(-32,-25)
      c.lineTo(-40,-37)
      c.fill()
      c.restore()
    }
    for(let i=0;i<54000;i++) {
      c.fillStyle = rng()>.5 ? '#34151c19' : '#ffffed31'
      c.fillRect(rng()*n,rng()*n,1+rng(),1+rng()*3)
    }
  })
}

function draftingTable(parent: T.Group) {
  const mat = texture(1024, (c,n,r) => {
    c.fillStyle = '#196273'
    c.fillRect(0,0,n,n)
    for (let j=0; j<40; j++) {
      c.fillStyle = j % 5 ? '#b0edfd27' : '#cef8ff57'
      c.fillRect(0,n*j/40,n,1.6)
      c.fillRect(n*j/40,0,1.6,n)
    }
    for(let j=0;j<48000;j++) {
      c.fillStyle = r()>.5 ? '#00000014' : '#ffffff0f'
      c.fillRect(r()*n,r()*n,r()*4,r()*2)
    }
  }, [5,5])
  const table = mesh(parent,new T.PlaneGeometry(40,40),material(0xffffff,0,.82,mat),0,0,0,false)
  table.rotation.x = -Math.PI/2
  const pencil = group(parent, 2.61,.085,-.38)
  pencil.rotation.y = -.69
  for (const [r, r2, h, y, color] of [
    [.093,.093,2.61,0,0xffad0c],[.086,.086,.16,-1.375,0xc1ccd8],[.08,.08,.16,-1.535,0xcb4558],
    [.023,.09,.24,1.42,0xf3c48c],[.004,.024,.08,1.58,0x16181c],
  ]) {
    mesh(pencil,new T.CylinderGeometry(r,r2,h,6),material(color),0,0,y).rotation.x = Math.PI/2
  }
  const rule = group(parent, -1.82,.035,1.7)
  rule.rotation.y = .24
  block(rule,material(0xf6cd85),.49,.07,6,0,0,0,.016)
  const ink = material(0x452823)
  for(let i=0; i<=56; i++){
    const w = i%10 === 0 ? .265 : i%5 === 0 ? .18 : .092
    block(rule,ink,w,.002,.012,.24-w/2,.036,-2.8+i*.1)
  }
}

export function paperCup(parent: T.Object3D) {
  const desk = group(parent)
  draftingTable(desk)
  const pivot = group(desk), tilt = group(pivot), spin = group(tilt)
  tilt.rotation.z = -angle
  // Local +Y points toward the open rim, then the cup lies along -X.
  const cup = group(spin)
  cup.rotation.z = Math.PI/2
  const ivory = material(0xfff4da,0,.76)
  const skin = material(0xffffff,0,.68,print())
  mesh(cup,new T.CylinderGeometry(wide-.018,narrow-.012,length,112,1,true),skin)
  const lining = material(0xffeed8,0,.9)
  lining.side = T.BackSide
  mesh(cup,new T.CylinderGeometry(wide-.026,narrow-.02,length,112,1,true),lining)
  mesh(cup,new T.CylinderGeometry(narrow-.006,narrow-.01,.031,112),ivory,0,-length/2+.034)
  for(const [r,d] of [[wide,1],[narrow,-1]]) {
    const w = d>0 ? .023 : .013
    const ring = mesh(cup,new T.TorusGeometry(r-w,w,12,112),ivory,0,d*length/2)
    ring.rotation.x = Math.PI/2
  }
  // Reveal real strips on the work surface. Depth testing hides the traces
  // behind the moving cup even in the low, three-quarter tracking shot.
  const sweep = 1.62
  const trails = [wide,narrow].map((r,i)=>{
    const path = rollingRadius(r)
    const strip = new T.RingGeometry(path-.042,path+.042,240,1,Math.PI,sweep)
    strip.rotateX(-Math.PI/2)
    mesh(desk,strip,new T.MeshBasicMaterial({color:i ? 0x35f8ff : 0xffa220, toneMapped:false}),orbit,.003,0,false)
    return strip
  })
  return (progress: number) => {
    const yaw = sweep * progress
    const {x,z,height,spin:phase} = rollingCup(yaw)
    pivot.position.set(x,height,z)
    pivot.rotation.y = yaw
    spin.rotation.x = phase
    for(const geo of trails) geo.setDrawRange(0,6*Math.floor(progress*240))
    const center: XYZ = [x,height,z]
    return center
  }
}
