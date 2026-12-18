"""Read-only image analysis: report long-line orientation, never edit art pixels."""
import json,math
from pathlib import Path
import cv2
import numpy as np

ROOT=Path('output/imagegen/non-q-horror-20261211-perspective-v2')
OLD=Path('output/imagegen/non-q-horror-20261211')
target=math.degrees(math.atan(.5))
def analyze(path):
    im=cv2.imread(str(path)); gray=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
    # Contrast normalization is only an in-memory edge-detection input.
    gray=cv2.createCLAHE(clipLimit=3.0,tileGridSize=(8,8)).apply(gray)
    edges=cv2.Canny(gray,30,100)
    lines=cv2.HoughLinesP(edges,1,np.pi/1800,threshold=75,minLineLength=95,maxLineGap=8)
    selected=[]
    for x1,y1,x2,y2 in [] if lines is None else lines.reshape(-1,4):
        dx,dy=int(x2-x1),int(y2-y1)
        if dx==0:continue
        angle=math.degrees(math.atan2(dy,dx))
        while angle>90:angle-=180
        while angle<-90:angle+=180
        if not 7<abs(angle)<75:continue
        length=math.hypot(dx,dy); delta=abs(abs(angle)-target)
        selected.append({'endpoints':[[int(x1),int(y1)],[int(x2),int(y2)]],'angle':round(angle,3),'length':round(length,2),'axis_deviation_degrees':round(delta,3)})
    total=sum(x['length'] for x in selected)
    ratio=sum(x['length'] for x in selected if x['axis_deviation_degrees']<=2)/max(total,1)
    return {'path':str(path),'size':[im.shape[1],im.shape[0]],'detected_long_diagonal_segments':len(selected),'length_weighted_share_within_2_degrees':round(ratio,4),'segments':selected}

results={'scope':'Long detected diagonal strokes only; includes duplicate edges and rotated props, can miss edges. Not a complete perspective or art pass. Image files are only read.','target_degrees_from_horizontal':target,'scenes':{}}
for name in ['hospital','paper_shop','laundry']:
    results['scenes'][name]={
        'rejected_old_line':analyze(OLD/name/'05-lineart-repaired.png'),
        'corrected_new_line':analyze(ROOT/name/'04-lineart-corrected.png'),
        'new_final_color':analyze(ROOT/name/'07-final.png')}
    wanted={'hospital':['left_shelf4','rear_worktop','trolley_top'],'paper_shop':['left_shelf4','rear_worktop','foreground_workbench'],'laundry':['left_shelf4','washer_0','washer_1','folding_table']}[name]
    construction=json.loads((ROOT/name/'construction-checks.json').read_text())
    matches=[]
    segments=results['scenes'][name]['new_final_color']['segments']
    for item in construction['projected_furniture']:
        if item['tag'] not in wanted:continue
        q=np.array(item['top_corners'])*1254/1024
        for a,b in [(1,2),(2,3)]:
            expected=np.array([q[a],q[b]])
            def spatial_cost(seg):
                found=np.array(seg['endpoints'])
                return min(np.linalg.norm(found-expected,axis=1).mean(),np.linalg.norm(found[::-1]-expected,axis=1).mean())
            found=min(segments,key=spatial_cost)
            cost=spatial_cost(found)
            match={'object':item['tag'],'edge':[a,b],'expected_endpoints':expected.tolist(),'spatial_endpoint_error_px':round(float(cost),2),'nearest_detected_segment':found,'matched_within_30px':bool(cost<=30)}
            matches.append(match)
    results['scenes'][name]['furniture_spatial_matches']=matches
    print(name, {key:(v['detected_long_diagonal_segments'],v['length_weighted_share_within_2_degrees']) for key,v in results['scenes'][name].items() if isinstance(v,dict)})
    print('furniture',[(x['object'],x['edge'],x['spatial_endpoint_error_px'],x['nearest_detected_segment']['angle']) for x in matches])
(ROOT/'artwork-axis-checks.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
