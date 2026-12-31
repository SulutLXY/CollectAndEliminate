"""Replace standalone lettering sprites with editable Labels; preserve node IDs and layout."""
from pathlib import Path
import json,uuid,shutil,re
from asset_locations import ROOT,bundle_dir, feature_dir
BASE=bundle_dir('MainUI');BACK=ROOT/'.tmp/asset-reorganization-before-text'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
fonts={'title':read(feature_dir('ui-fonts')/'noto-serif-sc.ttf.meta')['uuid']}
def font_fields(role):return {'_font':{'__uuid__':fonts['title'],'__expectedType__':'cc.Font'} if role=='title' else None,'_isSystemFontUsed':role!='title','_fontFamily':'' if role=='title' else 'sans-serif','_isBold':role=='title'}
content={
'称号_搬家新人':'搬家新人','等级徽章_Lv12':'Lv.12','金币数量_1280':'1280','关卡标题_第12关夜班搬迁':'第12关 · 夜班搬迁',
'页面标题_收集道具':'收集道具','副标题_每一件旧物都有故事':'每一件旧物，都有一段未完的故事','收藏册_操作提示':'点击已收集道具，查看委托故事',
'订阅搬迁通知_主文案':'订阅搬迁通知，委托更新不迷路','首次订阅_说明文字':'首次订阅可领取以下奖励','订阅成功即可领取_说明':'订阅成功后即可领取',
'金币_奖励数量':'金币×300','提示券_奖励数量':'提示券×1','每日登录提示':'每日登录即可领取奖励','第7天_搬家礼箱数量':'搬家礼箱×1',
'已签到2天_文字':'已签到2天','奖励仅可领取一次_文字':'奖励仅可领取一次',
'提示正文_发现未登记遗物':'发现了未登记遗物',
}
for day,coins in enumerate([100,150,200,250,300,350],1):content[f'第{day}天_金币数量']=f'金币×{coins}'
for day in range(1,8):content[f'第{day}天_文字']=f'第{day}天'
for title in ['分享游戏','收藏游戏','七日签到','订阅有礼','开始游戏','排行榜','收集道具','关卡列表','返回','遗物收藏册','稍后再说','前往查看','领取奖励','订阅领取']:
    content[title+'_文字']=title
for title in ['七日签到','订阅有礼','消息提示']:content[title+'_标题']=title
conf=ROOT/'configs/ui/typography.json'
settings=read(conf) if conf.exists() else {'version':2,'fonts':{'title':{'asset':'ui-fonts/noto-serif-sc','bold':True},'body':{'system':True,'family':'sans-serif'}},'text':{}}
rows=[]
for p in BASE.rglob('*-layout.json'):
    module=p.parent.parent.name
    for row in read(p)['layers']:
        if row['name'] not in content:continue
        title='标题' in row['name'] or module=='ui-home' or (row['name'].endswith('_文字') and not row['name'].startswith(('第','已签到','首次订阅','奖励仅')))
        role='title' if title else 'body';color='#f0e5cf' if title or module=='ui-home' or row['name'].startswith('副标题') else '#34495b'
        settings['text'].setdefault(module+'/'+row['name'],{'text':content[row['name']],'role':role,'color':color})
        rows.append((module,row))
write(conf,settings)
byFrame={row['spriteFrame']:(module,row) for module,row in rows}
converted=[];updated=0
for p in [*BASE.rglob('*.prefab'),*(ROOT/'assets/bundles/ui-gameplay').rglob('*.prefab')]:
    a=read(p);old=json.dumps(a,ensure_ascii=False);changes=[]
    for i,obj in enumerate(a[:]):
        if obj.get('__type__')=='cc.Label':
            n=a[obj['node']['__id__']];module=p.relative_to(BASE).parts[0] if p.is_relative_to(BASE) else 'ui-gameplay';key=module+'/'+n['_name'];style=settings['text'].get(key)
            if style:
                color=style['color'].lstrip('#');obj.update({'_string':style['text'],'_fontSize':style.get('fontSize',obj['_fontSize']),**font_fields(style['role']),'_color':{'__type__':'cc.Color','r':int(color[:2],16),'g':int(color[2:4],16),'b':int(color[4:],16),'a':255}})
        if obj.get('__type__')=='cc.Sprite' and obj.get('_spriteFrame',{}).get('__uuid__') in byFrame:
            module,row=byFrame[obj['_spriteFrame']['__uuid__']];style=settings['text'][module+'/'+row['name']];n=a[obj['node']['__id__']]
            t=next(a[r['__id__']] for r in n['_components'] if a[r['__id__']]['__type__']=='cc.UITransform');size=t['_contentSize']
            # Honor edited node dimensions; text shrinks within the existing authored rectangle.
            count=sum(.55 if ord(c)<128 else 1 for c in style['text'])
            fontSize=style.get('fontSize',round(min(size['height']*.94,size['width']/max(1,count))))
            color=style['color'].lstrip('#');rgba={'__type__':'cc.Color',**dict(zip('rgb',[int(color[x:x+2],16) for x in [0,2,4]])),'a':255}
            a[i]={k:v for k,v in obj.items() if k in ['_name','_objFlags','__editorExtras__','node','_enabled','__prefab','_id']}
            a[i].update({'__type__':'cc.Label','_string':style['text'],'_fontSize':fontSize,'_lineHeight':fontSize*1.15,'_color':rgba,'_horizontalAlign':1,'_verticalAlign':1,'_overflow':2,'_enableWrapText':False,**font_fields(style['role'])})
            changes.append({'node':n['_name'],'text':style['text'],'role':style['role'],'oldTexture':row['path']+'.png'})
    for obj in a:
        if obj.get('__type__')=='cc.Label' and not obj.get('_font') and not obj.get('_isSystemFontUsed'):
            role='title' if re.search('title|chapter|heading',a[obj['node']['__id__']]['_name'],re.I) or obj.get('_fontSize',0)>=40 else 'body'
            obj.update(font_fields(role));updated+=1
    if json.dumps(a,ensure_ascii=False)!=old:
        backup=BACK/p.relative_to(ROOT);backup.parent.mkdir(parents=True,exist_ok=True)
        if not backup.exists():shutil.copy2(p,backup)
        write(p,a)
    if changes:converted.append({'prefab':p.relative_to(ROOT).as_posix(),'labels':changes})
report=ROOT/'docs/generated/font-review/text-migration.json'
previous=read(report) if report.exists() else {};merged={row['prefab']:row for row in previous.get('converted',[])}
for row in converted:
    old=merged.get(row['prefab'],{'labels':[]});row['labels']=list({item['node']:item for item in [*old['labels'],*row['labels']]}.values());merged[row['prefab']]=row
write(report,{'converted':list(merged.values()),'existingLabelsAssigned':updated or previous.get('existingLabelsAssigned',0),'preserved':'node IDs, transforms, component references, button actions','backup':BACK.relative_to(ROOT).as_posix()})
print(f'Converted {sum(len(r["labels"]) for r in converted)} image text nodes; assigned project fonts to {updated} existing Labels.')
