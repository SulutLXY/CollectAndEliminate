"""Turn the supplied seven-chapter script into data, without rewriting its dialogue."""
from pathlib import Path
import argparse,json,re,hashlib,uuid
ROOT=Path(__file__).resolve().parents[1]
NS=uuid.UUID('a7bc2816-dcfa-4622-9f28-764ee10fe368')
arg=argparse.ArgumentParser();arg.add_argument('--source',default=str(ROOT/'docs/story/拾遗司-剧情设定与剧本.md'));args=arg.parse_args()
text=Path(args.source).read_text(encoding='utf-8-sig')
source=ROOT/'docs/story/拾遗司-剧情设定与剧本.md';source.parent.mkdir(parents=True,exist_ok=True);source.write_text(text,encoding='utf-8')
def write(p,data):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def meta(p,importer,version):
 mp=Path(str(p)+'.meta')
 if not mp.exists():write(mp,{'ver':version,'importer':importer,'imported':True,'uuid':str(uuid.uuid5(NS,p.relative_to(ROOT).as_posix())),'files':[],'subMetas':{},'userData':{}})
def expression(speaker,direction,body):
 s=direction+body
 if speaker=='牛头':return 'bull-head:'+('stamp' if '盖章' in s or '封箱' in s else 'read_rulebook' if any(t in s for t in ['手册','司规','系统','查数']) else 'encourage' if '加油' in s else 'recite')
 if speaker=='马面':return 'horse-face:'+('shock' if '愣' in s or '嘶' in s else 'stifled_laugh' if any(t in s for t in ['笑','乐','坏了','牛马']) else 'helping' if '顿' in s or '郑重' in s else 'scratch_head')
 if speaker=='玩家':return 'player:'+('tear' if any(t in s for t in ['泪','迷眼','别过脸']) else 'surprised' if any(t in s for t in ['？！','？！','等等','怎么']) else 'check_order' if any(t in s for t in ['我看看','看着','票','资料']) else 'shrug')
 return None
def line(raw):
 raw=re.sub(r'^\d+\.\s*','',raw).strip()
 match=re.match(r'^\*\*([^*]+)\*\*(.*)$',raw)
 if not match:return {'speaker':'旁白','text':raw,'portrait':'none'}
 speaker,tail=match.groups();tail=tail.strip();direction=''
 if tail.startswith(('（','(')):
  end=tail.find('）' if tail[0]=='（' else ')')
  if end>=0:direction,tail=tail[1:end],tail[end+1:]
 tail=tail.lstrip('：:').strip()
 if tail.startswith(('（','(')) and tail.endswith(('）',')')):direction=tail[1:-1];tail=''
 out={'speaker':speaker,'text':tail or '（'+direction+'）','portrait':expression(speaker,direction,tail) or 'none'}
 if direction and tail:out['direction']=direction
 return out
chapters=[]
blocks=re.split(r'(?m)^## [^\n]*第 ([1-7]) 关[^\n]*\n',text)
assert len(blocks)==15,'Expected exactly seven chapter sections'
titles=['收拾细软','需求改完了吗','马上到','到站','给神搬家','一百年的愿望','只有人力']
rooms=[('玩家的出租屋','深夜','床铺 · 书桌 · 待搬纸箱'),('深夜写字楼 · 开放办公区','惨白灯光','加班工位 · 行军床 · 杂物柜'),('阿飞的出租屋 · 客厅','头七回魂夜','保温箱 · 充电柜 · 便签墙'),('阿飞的出租屋 · 卧室','窗外铁轨','窗台 · 单人床 · 未拆快递'),('城隍庙 · 外院','迁庙前夜','香炉 · 功德箱 · 许愿墙'),('城隍庙 · 内院','百年许愿陈列馆','抗战厅 · 建国厅 · 改开厅 · 当代厅'),('城隍庙 · 庙祝小屋','最后一间','单人床 · 油灯 · 城隍志')]
notes=['上岗培训：收拾自己家','赶上线，急','平台催太急','自己收','新办公室——解放路','这些，拜托了','慢点搬']
clients=['玩家','阿哲','阿飞','阿飞','城隍','城隍','城隍']
# Unspecified order lists in chapters 3–7 are provisional gameplay fixtures.
inventories=[[('cup','泡面',3),('hat','脏袜子',3)],[('cup','泡面',3),('hat','咖啡',3),('book','机械键盘',1)],
 [('cup','餐盒',3),('hat','充电宝',3),('book','备注便签',3)],[('cup','快递',3),('hat','旧衣',3),('book','车站手册',3)],
 [('cup','香炉',3),('hat','许愿签',3),('book','锦旗',3)],[('cup','平安符',3),('hat','粮票',3),('book','存折',4),('bag','许愿签',3)],
 [('cup','旧衣',3),('hat','账本',3),('book','灯盏',3)]]
essential={2:'自动喂食器',3:'空钱包',4:'单程火车票',7:'城隍庙钥匙'}
for pair in range(1,len(blocks),2):
 number=int(blocks[pair]);body=blocks[pair+1].split('\n## ')[0];groups={};current=None
 for raw in body.splitlines():
  if raw.startswith('### '):current=raw[4:];groups[current]=[]
  elif current and (re.match(r'^\d+\.\s',raw) or (raw.startswith('（') and '时刻' in current)):groups[current].append(line(raw))
 def get(prefix):return next((v for k,v in groups.items() if k.startswith(prefix)),[])
 intro=get('开场对话');awakening=get('觉醒时刻');ending=get('过关') or get('收尾')
 assert intro and (ending or awakening),number
 inv=inventories[number-1];items=[];orders=[];names={kind:name for kind,name,count in inv}
 for k,(kind,name,count) in enumerate(inv):
  orders.append({'id':kind+'-all','kind':kind,'required':count})
  for j in range(count):
   # Separate furniture clusters; the three objects within a pile overlap.
   x=[55,282,505,282][k]+j*13;y=[855,1015,855,1310][k]+j*29
   box=[x,y,142,102]
   items.append({'id':f'c{number}-{kind}-{j}','kind':kind,'name':name,'x':x+71,'y':y+51,'box':box,'scale':1,'angle':0,'order':20+j*4+k,'hitPolygons':[[{'x':x,'y':y},{'x':x+142,'y':y},{'x':x+142,'y':y+102},{'x':x,'y':y+102}]]})
 keyId=None
 if number in essential:
  # A closed bottom packing case spans every ordinary pile. Its actual rendered
  # rectangle is also its mask, so the final discovery cannot be clicked early.
  name=essential[number];keyId=f'c{number}-essential';x,y=40,835;w,h=675,445;box=[x,y,w,h];names['shoe']=name
  items.insert(0,{'id':keyId,'kind':'shoe','name':name,'x':x+w/2,'y':y+h/2,'box':box,'scale':1,'angle':0,'order':1,'hitPolygons':[[{'x':x,'y':y},{'x':x+w,'y':y},{'x':x+w,'y':y+h},{'x':x,'y':y+h}]]})
  orders.append({'id':'essential','kind':'shoe','required':1})
 specials=[]
 special=get('特殊对话')
 if special:specials.append({'id':f'c{number}-extra','title':'小鱼干' if number==3 else '庙祝遗物','box':[510,1445,170,75],'lines':special})
 if number==1:specials.append({'id':'c1-exam','title':'考研资料箱','box':[510,1445,170,75],'lines':intro[7:9]})
 room,atmosphere,furniture=rooms[number-1]
 chapters.append({'id':number,'title':titles[number-1],'room':room,'atmosphere':atmosphere,'furniture':furniture.split(' · '),'client':clients[number-1],
  'remark':notes[number-1],'chain': 'rider' if number in [3,4] else 'temple' if number>=5 else None,'phaseComplete':number in [3,5,6],
  'kindNames':names,'items':items,'orders':orders,'essentialId':keyId,'essentialName':essential.get(number),'intro':intro,'awakening':awakening,'ending':ending,'specials':specials,
  'relicId':{2:'feeder',4:'ticket',7:'temple-key'}.get(number),'provisionalInventory':number>=3})
failblock=text.split('## 四、统一失败吐槽')[1].split('\n---')[0]
failures=[line(raw) for raw in failblock.splitlines() if re.match(r'^\d+\.\s',raw)]
dest=ROOT/'configs/story/story-chapters.json'
write(dest,{'version':1,'campaign':'script-seven-v1','source':source.relative_to(ROOT).as_posix(),'sourceSHA256':hashlib.sha256(source.read_bytes()).hexdigest(),'failureLines':failures,'chapters':chapters})
for d in [ROOT/'assets/scripts/gameplay']:
 for p in [d]+list(d.parents):
  if p==ROOT/'assets':break
  if ROOT not in p.parents:break
  meta(p,'directory','1.2.0')
for script in (ROOT/'assets/scripts').rglob('*.ts'):meta(script,'typescript','4.0.24')
import runpy,sys
saved_args=sys.argv;sys.argv=['build-level-structure.py','--update-story'];runpy.run_path(str(ROOT/'tools/build-level-structure.py'),run_name='__main__');sys.argv=saved_args
print('Imported 7 chapters,',sum(len(c['intro'])+len(c['awakening'])+len(c['ending']) for c in chapters),'script cues,',len(failures),'failure lines; chapter map art is provisional.')
