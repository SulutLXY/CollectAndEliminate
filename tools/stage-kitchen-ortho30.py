"""Prepare selective orthographic camera corrections from the current live prefab."""
from pathlib import Path
import json,math
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];O=R/'outputs/Level004_预设整理与30度正交修正'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
inventory=read(O/'当前预设与素材清单.json');rows={int(r['id'].split('-')[-1]):r for r in inventory['rows'] if r['role']=='item'}
groups={'roundware_01':[13,73,86,120,123,133,139,218], 'foodware_01':[72,87,93,95,99,153,232],
        'paper_01':[100,101,105,148,151,177,188], 'paper-tools_01':[189,207,211,217,161,82,213]}
notes={
13:'A complete small brown/cream botanical ceramic saucer. Its HORIZONTAL rim is too round in the old art: use an un-tilted horizontal ellipse with minor/major axis ratio approximately 0.50, retaining the small floral marks.',
73:'One cream plate with a few food crumbs. Keep the complete circular plate horizontal; reduce its overly exposed top to a true 2:1 ellipse. No separate table or utensils.',
86:'One shallow round stainless steamer tray, EMPTY. Reduce the overhead view, show a narrow front sidewall and a complete horizontal 2:1 elliptical rim, parallel top/base.',
120:'One whole black frying pan with attached long handle pointing upper-right as before. Pan lies FLAT on the ground. Its old bowl looks almost circular/top-down; correct the rim to a horizontal 2:1 ellipse, with handle lying in the same ground plane. Keep the handle complete and connected.',
123:'One small terracotta-red bowl. Keep it upright on a horizontal base; narrow the too-round mouth to a horizontal 2:1 ellipse and retain the whole curved outer wall and foot.',
133:'One coherent complete stainless colander with a nested mesh sieve, its long handle extending upper-right. Both circular horizontal mouths share a consistent 2:1 ellipse and the same 30-degree camera. Keep perforations, sieve wire and both side grips, do not tilt it toward camera.',
139:'One whole small brown ceramic sauce bowl with a spoon inside. The old opening is overly round; use an upright bowl, horizontal 2:1 elliptical mouth, full foot, and a complete sensible spoon.',
218:'One whole stainless ladle with long complete handle pointing upper-right. Lay it naturally on the horizontal ground with its scoop facing up. Correct the overly face-on round scoop to the same low 30-degree orthographic view, showing the outer scoop wall. Do not stand it upright.',
72:'One whole small golden scalloped biscuit with a simple seed/floral mark. The biscuit lies FLAT on the horizontal table, not propped upright. Project its circular face as a 2:1 ellipse. NO plate or other objects.',
87:'One upright cream bowl holding FOUR steamed dumplings. Restore a lower camera view: horizontal bowl rim as 2:1 ellipse, visible front wall, and dumplings rising naturally above the back rim. Same four bun identities and muted colors.',
93:'One whole open kraft SIX-EGG carton with a hinged raised lid and six brown eggs. The base sits flat in the scene. Correct the too-high camera: base opening and carton edges share the 30-degree orthographic ground plane, parallel front/back edges, no widening into foreground. Lid remains raised, all flaps and eggs complete.',
95:'One whole small cream plate of green vegetables and little garlic pieces. Its plate is horizontal, with a 2:1 elliptical rim at 30-degree orthographic elevation; retain food volume without tilting the whole plate toward camera.',
99:'One small cream bowl of dark brown chili sauce, upright. Correct the too-round lip to a horizontal 2:1 ellipse, with full front bowl wall and coherent base. Dark sauce remains inside.',
153:'One small cream/brown bowl filled with RED chili sauce, upright. Correct the overly overhead rim to a 2:1 horizontal ellipse. Retain complete front sidewall and foot and red food identity.',
232:'One whole cream soup cup/bowl with ONE complete side handle and soup. Narrow its overexposed mouth to a horizontal 2:1 ellipse, full front wall and complete base, handle in a coherent vertical side plane.',
100:'One whole cream handwritten kitchen order sheet lying FLAT on the island. Its old face is too upright/front-facing. Project its full rectangle onto the 30-degree orthographic ground plane, opposing edges exactly parallel. Preserve scribbled table layout and curled corner.',
101:'One whole brown clipboard carrying a cream checklist with a metal clip at the far/top end. It lies FLAT on the worktop, not standing like a sign. Lower the camera to 30 degrees, keep all opposite backing/page edges parallel, preserve complete board and clip.',
105:'One complete little stack of TWO cream recipe notebooks with a spiral-bound top notebook. Stack lies FLAT on the island. Reproject the covers, pages and wire binding consistently to the low 30-degree orthographic plane, not a frontal cover illustration.',
148:'One coherent set of TWO whole cream handwritten recipe sheets lying flat beside each other. Both share the 30-degree horizontal ground plane, complete parallelogram outlines, no almost-frontal rectangular pages. Small natural curls allowed.',
151:'One whole portrait cream spiral recipe notebook, brown back cover and binding at its far/top short edge. It lies FLAT on the floor. The old art reads as a standing frontal notepad: correct to a clearly foreshortened orthographic30 horizontal notebook, with full page corners and side thickness.',
177:'One whole cream checklist/order form on a carton lid, lying FLAT. Its full rectangular printed surface must follow the same orthographic30 plane as the carton and table, no overhead/standing frontal page.',
188:'One small complete cream printed receipt slip lying FLAT on the floor. The old near-frontal rectangular sheet must become an orthographic30 ground-plane parallelogram with full corners and light writing.',
189:'One whole golden-yellow menu booklet with small food motif, lying FLAT. Correct its too-steep cover view to the same orthographic30 plane; parallel cover edges, visible page block, complete spine.',
207:'One large complete cream order form sheet lying FLAT on the floor. Correct its near-frontal top surface to the horizontal orthographic30 plane with parallel opposite edges, intact corners and printed table marks.',
211:'One whole cream rectangular checklist sheet lying FLAT. Its old face is almost a standing sign. Make its rectangle genuinely foreshortened by the orthographic30 ground plane, preserving grid and writing, no stand or board added.',
217:'One whole LARGE warm-brown menu clipboard carrying cream handwritten pages and a small metal top clip. It lies FLAT on the floor. Correct its overly frontal page to the same orthographic30 plane, full backing corners and page thickness, parallel opposite edges. NO ladle or neighboring papers.',
161:'One whole open brown packing crate containing neat red, cream and tan food packets. The old opening is viewed too steeply. Reproject the level upper rim, rectangular base and complete sidewalls to orthographic30, with exactly parallel long edges and parallel depth edges. Keep all original packets, handhold slot and label; no new objects.',
82:'One whole narrow cream/gray desktop calculator with green LCD, cream/dark keys and two muted orange keys. It rests FLAT on the worktop. The old keyboard reads nearly front-facing/top-down; reproject its complete casing, LCD and ALL keys onto the lower orthographic30 plane. Parallel opposite casing edges, full side thickness.',
213:'One whole wide cream/gray pocket calculator with green LCD and brown-gray keys. It lies FLAT on the floor. Correct the overexposed keyboard to an orthographic30 horizontal plane, keeping coherent key layout, full casing corners and visible thin front sidewall.'}
reason=lambda i:'平放纸本/键盘面过度朝向镜头' if i in groups['paper_01']+groups['paper-tools_01'] and i!=161 else ('箱口俯视过陡、纵深方向不一致' if i==161 else '水平圆面过圆、俯视程度高于场景')
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
guide=Image.new('RGB',(1500,600),(240,244,247));d=ImageDraw.Draw(guide);f=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23)
d.text((25,20),'GEOMETRY ONLY: ORTHOGRAPHIC CAMERA 30 DEGREES ABOVE HORIZONTAL',font=f,fill=(25,50,75))
d.ellipse((80,205,460,395),outline=(30,100,160),width=5);d.line((80,300,460,300),fill=(100,150,185),width=2);d.line((270,205,270,395),fill=(100,150,185),width=2)
d.text((70,430),'Horizontal circle -> ellipse 2:1',font=f,fill=(25,65,95));d.text((90,470),'minor / major = sin(30) = 0.5',font=f,fill=(25,65,95))
def iso(x,y,z):return (int(790+(x-y)*100),int(285+(x+y)*50-z*145))
for z in [0,1.2]:
 pts=[iso(x,y,z) for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]];d.line(pts+[pts[0]],fill=(30,100,160),width=4)
for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]:d.line([iso(x,y,0),iso(x,y,1.2)],fill=(30,100,160),width=4)
d.text((600,470),'Opposite edges stay PARALLEL',font=f,fill=(25,65,95))
pts=[(1080,305),(1280,205),(1430,280),(1230,380)];d.polygon(pts,fill=(220,231,238),outline=(30,100,160),width=4);d.text((1100,430),'Flat page on floor',font=f,fill=(25,65,95));d.text((1080,470),'Not a frontal standing card',font=f,fill=(25,65,95))
guide.save(O/'正交30度_几何基准.png')
jobs={};chosen=[]
for key,indices in groups.items():
    ref=Image.new('RGB',(1200,1200),(232,237,241));draw=ImageDraw.Draw(ref);context=Image.new('RGB',(1200,1200),(232,237,241));dc=ImageDraw.Draw(context);slots=[];scene=Image.open(O/'用户当前预设_实际摆放.png').convert('RGB')
    for cell,index in enumerate(indices):
        row=rows[index];asset=row['asset'];path=R/asset.get('masterPNG',row['file']);im=Image.open(path).convert('RGBA');scale=min(335/im.width,315/im.height);im=im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.LANCZOS);x=cell%3*400;y=cell//3*400
        ref.paste(im,(x+(400-im.width)//2,y+32+(340-im.height)//2),im);draw.text((x+6,y+5),f'{index:03d} '+row['nodeName'][4:20],font=font,fill=(30,40,45))
        bx,by,bw,bh=row['box'];pad=max(30,.25*max(bw,bh));crop=scene.crop((max(0,round(bx-pad)),max(0,round(by-pad)),min(2000,round(bx+bw+pad)),min(2000,round(by+bh+pad))));scale=min(380/crop.width,335/crop.height);crop=crop.resize((round(crop.width*scale),round(crop.height*scale)),Image.Resampling.LANCZOS);context.paste(crop,(x+(400-crop.width)//2,y+35+(340-crop.height)//2));dc.text((x+6,y+5),f'{index:03d} '+row['nodeName'][4:20],font=font,fill=(30,40,45))
        slot=dict(id=row['id'],index=index,name=row['nodeName'][4:],cell=cell,kind=row['assetKey'].split('/')[1],oldAssetKey=row['assetKey'],oldFile=row['file'],oldFrame=row['frame'],oldTextureSize=row['textureSize'],authoredSize=row['size'],description=notes[index],issue=reason(index),
                  registration='baseline' if index in [123,133,139,87,93,99,153,232,161] else 'center')
        slots.append(slot);chosen.append(slot)
    ref.save(O/(key+'_旧素材参考.png'));context.save(O/(key+'_当前场景局部.jpg'),quality=94)
    prompt='''Use case: precise-object-edit. Asset type: selective game prop perspective correction atlas.
Image 1 = exact EXISTING objects and cell identities, preserve their appearance and materials. Image 2 = GEOMETRY ONLY, a correct orthographic camera 30 degrees ABOVE the horizontal ground, NOT 30 degrees from straight overhead. Image 3 = the current kitchen STYLE and integration reference; preserve warm muted hand-painted rendering, fine dark-brown linework, existing colors, wear, botanical marks, labels and material feel.
CHANGE ONLY each listed object's VIEW PROJECTION. Repaint its complete geometry from orthographic camera elevation30. A truly horizontal circular rim/plate/cookie projects to an ellipse with vertical minor axis / horizontal major axis ~0.50. Never draw nearly circular top-down mouths. Cylinders remain upright, verticals parallel; top and base planes consistent. For a flat rectangle on the floor, opposite edges remain exactly parallel, visibly foreshorten the surface and show thin front/side edges. Flat pages and keyboards must NOT look like frontal standing cards. A box on the floor must share the same horizontal plane. Preserve complete bodies, coherent assemblies, object identity and broad heading; do not simply squash the old bitmap vertically. Do not change a legitimately raised handle, hinged lid or spoon into a flat printed shape. Keep original hand-painted shading and outlines, without adding heavier lines or changing art style.
OUTPUT one SQUARE transparent high-resolution PNG atlas, exactly 3 equal columns x 3 equal rows, row-major cells listed below. Each COMPLETE object or coherent set is centered in the middle 74% of its cell with wide alpha gutters. Fill similar cell area for readable detail; final game sizing handled later. Objects may not overlap or touch. NO labels, cell numbers, grid lines, room, floor, cast floor shadows, white background, checkerboard pixels, or additional objects. Genuine alpha transparency, including handle holes. Empty slots fully transparent.
'''
    prompt+='\n'.join(f'CELL {s["cell"]+1}, ID {s["index"]:03d}: {s["description"]}' for s in slots)
    if len(indices)<9:prompt+=f'\nCells {len(indices)+1} through 9 completely EMPTY/transparent.'
    (O/(key+'_prompt.txt')).write_text(prompt,encoding='utf-8');jobs[key]=dict(columns=3,rows=3,count=len(indices),slots=slots,prompt=prompt)
write(O/'透视修正计划.json',dict(version='kitchen-ortho30-v2',targetElevation=30,orthographic=True,prefabSHA256=inventory['prefabSHA256'],activeItems=inventory['collectibles'],selected=len(chosen),unchanged=inventory['collectibles']-len(chosen),jobs=jobs))
(O/'透视异常与修正说明.md').write_text('本轮按用户当前预设逐件检查，保留179个道具；其中29件做局部投影修正，150件保持原PNG。\n\n以正交投影、30度俯视为统一基准。主要问题是水平圆面过圆、平放纸本或键盘过度正面化、个别箱口俯视过陡。摆放朝向、真实弯折、提手、盖子或倒放器物的竖直圆口，不单凭圆面比例判断为错误。\n\n'+'\n'.join(f'- {s["index"]:03d} {s["name"]}：{s["issue"]}。' for s in chosen)+'\n',encoding='utf-8')
print('Prepared',len(jobs),'selective atlases for',len(chosen),'props;',inventory['collectibles']-len(chosen),'unchanged.',flush=True)
