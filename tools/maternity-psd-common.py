"""Shared source-layer selection and logical inventory for level six."""
import re
CATEGORY_NAMES={'package':'包装收纳','bedding':'床品毛毯','textile':'衣物布艺','food':'母婴饮具','toy':'儿童玩具','care':'护理用品','tool':'随身器具','paper':'登记纸件'}
def classify(name):
    if any(w in name for w in ('消毒液','纸巾盒','围兜')):return 'care'
    if any(w in name for w in ('奶嘴','摇铃','玩偶','玩具')):return 'toy'
    if any(w in name for w in ('奶瓶','保温','水杯','储物罐')):return 'food'
    if any(w in name for w in ('安全座椅','手机','读卡器','卷尺','钥匙','电器','雨伞')):return 'tool'
    if any(w in name for w in ('包','袋','盒','箱','收纳篮','肩带','礼物')):return 'package'
    if any(w in name for w in ('票','纸','表格','登记板','说明单')):return 'paper'
    if any(w in name for w in ('毯','枕','软垫')):return 'bedding'
    if any(w in name for w in ('布','织物','毛巾','方巾','袜','鞋','帽','围巾','围脖','叠巾','卷巾','针织巾')):return 'textile'
    raise ValueError('Unclassified prop: '+name)
def numbered_layers(psd):
    rows=[];hidden=[]
    def walk(parent,path=(),active=True):
        for j,layer in enumerate(parent):
            p=path+(j,);live=active and layer.visible
            if layer.is_group():walk(layer,p,live)
            elif not live:hidden.append(dict(name=layer.name,path=list(p)))
            elif len(p)>1:
                match=re.match(r'^(\d{3})\s+(.+)$',layer.name);assert match,layer.name
                rows.append(dict(index=int(match[1]),name=match[2],sourceLayer=layer.name,sourcePath=list(p),kind=classify(match[2]),layer=layer))
    walk(psd);return rows,hidden
