"""RekaCAD feasibility specimen RC-001. Run in this folder."""
import json
import math

import cadquery as cq
import plotly.graph_objects as go
import trimesh

part=(cq.Workplane('XY').circle(75).extrude(16)
      .faces('>Z').workplane().circle(40).extrude(12)
      .faces('>Z').workplane().hole(50)
      .faces('>Z').workplane().polarArray(57,0,360,6).hole(12))
part.val().exportStep('RC-001.step')
s=cq.importers.importStep('RC-001.step').val()
volume=math.pi*((75**2-25**2-6*6**2)*16+(40**2-25**2)*12)
box=s.BoundingBox()
assert s.isValid() and len(s.Solids())==1
assert abs(s.Volume()-volume)<0.001
assert all(abs(a-b)<1e-4 for a,b in zip([box.xlen,box.ylen,box.zlen],[150,150,28]))
holes=[f for f in s.Faces() if f.geomType()=='CYLINDER' and abs(f.Area()-math.pi*12*16)<.001]
assert len(holes)==6 and all(abs(math.hypot(f.Center().x,f.Center().y)-57)<.001 for f in holes)
s.exportStl('RC-001.stl', tolerance=.02, angularTolerance=.06)
m=trimesh.load('RC-001.stl')
assert m.is_watertight
m.apply_scale(.001)
m.export('RC-001.glb')
print(json.dumps(dict(version=cq.__version__,volume_mm3=s.Volume(),mass_kg_at_2700=s.Volume()*2.7e-6,holes=len(holes),mesh_closed=m.is_watertight),indent=2))
x,y,z=(m.vertices*1000).T
i,j,k=m.faces.T
fig=go.Figure(go.Mesh3d(x=x,y=y,z=z,i=i,j=j,k=k,flatshading=True,facecolor=['rgb(%d,%d,%d)'%(153*t,207*t,233*t) for t in (.57+.42*(m.face_normals@[-.5,-.58,.72]))],lighting=dict(ambient=1,diffuse=0,specular=0,fresnel=0),hoverinfo='skip'))
ax=dict(visible=False)
fig.update_layout(paper_bgcolor='#0b1926',font_color='#d8eeff',title='RekaCAD   /   RC-001     ·     Flange<br><sup>Ø150 × 28 mm     |     6 × Ø12 on PCD 114     |     Drag to rotate</sup>',margin=dict(l=0,r=0,b=0,t=90),scene=dict(aspectmode='data',xaxis=ax,yaxis=ax,zaxis=ax,camera=dict(eye=dict(x=1.25,y=-1.5,z=1.45),projection=dict(type='orthographic'))))
fig.write_html('preview.html',config={'displaylogo':False,'scrollZoom':True})
