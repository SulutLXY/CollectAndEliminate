"""Measure source reuse and build size; separate findings from proposed budgets."""
from pathlib import Path
import collections,json
R=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text('utf8'))
c=read(R/'configs/assets/prop-catalog.json');a=[x for x in c['assets'] if not x['retired']];groups=collections.defaultdict(list)
for x in a:groups[x['pixelSHA256']].append(x)
builds={}
for platform,subdir in [('web-mobile','assets'),('bytedance-mini-game','subpackages')]:
    base=R/'build'/platform/subdir
    if base.exists():builds[platform]={p.name:sum(f.stat().st_size for f in p.rglob('*') if f.is_file()) for p in base.iterdir() if p.is_dir()}
font=R/'assets/bundles/Main_UI/ui-fonts/noto-serif-sc.ttf';uid=read(Path(str(font)+'.meta'))['uuid'];refs=[]
for p in (R/'assets').rglob('*'):
    if p.suffix in ('.prefab','.scene','.json','.ts','.anim') and uid in p.read_text('utf8',errors='replace'):refs.append(p.relative_to(R).as_posix())
result=dict(propFiles=len(a),styles=len(groups),sourceBytes=sum(x['bytes'] for x in a),exactDuplicateSavingsBytes=sum(sum(x['bytes'] for x in v)-v[0]['bytes'] for v in groups.values()),stylesPlacedInMultipleLevels=sum(len({x['level'] for x in v if x['placedCount']})>1 for v in groups.values()),baseRGBAEstimateBytes=sum(x['width']*x['height']*4 for x in a),RGBAEstimateNote='Dimension-based base-level RGBA estimate only; excludes backgrounds, UI, mipmaps, CPU/GPU copies and runtime overhead. Not a measured memory peak.',buildDirectoryBytes=builds,originalFont=dict(path=font.relative_to(R).as_posix(),bytes=font.stat().st_size,references=refs),completed=['Centralized editor source library under assets/Props','Preserved image pixels, UUIDs and authored transforms','No startup whole-library load added'],notImplemented=['Cross-level canonical sprite deduplication','Theme/common runtime resource packs','Reference-counted asset eviction and bounded prefetch','Font substitution and UI package split'])
result['successfulPrefabCacheHasEviction']=False
result['cacheEvidence']='assets/scripts/services/BundleLoader.ts: successful prepare() stores the Prefab promise in a Map; only failures remove it. No release/eviction API currently exists.'
source_font=R/'sources/fonts/noto-serif-sc-full.ttf'
if source_font.exists():
    result['originalFont'].update(path=source_font.relative_to(R).as_posix(),bytes=source_font.stat().st_size,outsideRuntimeAssets=True,references=[])
    result['runtimeFont']=dict(path=font.relative_to(R).as_posix(),bytes=font.stat().st_size,bodySystemFont=True,serifLabelBold=True,references=refs)
    result['completed'].append('Removed both Relic UI fonts; system body and subset Noto serif are bound and glyph-checked')
    result['notImplemented']=[x.replace('Font substitution and UI package split','UI package split') for x in result['notImplemented']]
(R/'docs/generated/prop-library-budget.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
mib=lambda n:f'{n/1048576:.2f}'
lines=['# 百关资源体量与复用方案','','## 已确认的数据','','|指标|当前值|','|---|---:|',f'|道具PNG文件|{len(a)}|',f'|同尺寸像素去重款式|{len(groups)}|',f'|已跨关摆放的同款|{result["stylesPlacedInMultipleLevels"]}|',f'|源PNG合计（MiB）|{mib(result["sourceBytes"])}|',f'|完全同图去重可省（MiB）|{mib(result["exactDuplicateSavingsBytes"])}|',f'|原始 Noto 字体（MiB）|{mib(font.stat().st_size)}|','','这里只按尺寸和像素判定完全同款。外形相似但图像不同的素材尚未归并。同图去重空间有限，长期收益主要来自设计阶段复用已有美术。原始字体仍有预设引用，不能直接删除；需先验证字符覆盖并替换绑定。','','构建体积为本地生成目录统计，不是网络耗时或真机内存实测。PNG压缩体积也不能代表纹理解码后的内存占用。']
for platform,rows in builds.items():
    lines+=['',f'### {platform} 构建目录','','|分包|MiB|','|---|---:|']+[f'|{key}|{mib(value)}|' for key,value in sorted(rows.items())]
lines+=['','## 百关结构建议','','保留预设编辑物件摆放的工作流。每关记录场景背景、公共道具ID、位置、缩放、旋转、层级和工单规则；道具图片与碰撞轮廓由共享库维护。道具大小和透视规格应在公共库内统一，避免每关重画同一种杯子或纸箱。','','统一源目录是编辑管理的基础。运行时建议划分公共资源包和主题资源包（例如仓库、餐饮、居家、母婴），每个主题服务多关；按当前关所需包加载。禁止把整套百关图集列入首屏预加载。','','初始美术目标可设为：同主题新关优先复用70%—80%的现有道具，新增部分用于主题识别、故事和特殊交互。这是建议目标，需按实际关卡审美验证，不能仅靠换色或重复摆放充数。','','图集按共同使用与生命周期拆分，背景单独管理。加载状态应包含共享包引用计数、当前关所需资源、下一关有限预取；离开关卡后释放不再被页面和其他场景使用的纹理。避免既全量常驻又频繁重复下载。','','## 执行顺序','','1. 先确定哪些道具值得作为标准件保留；统一风格、透视、显示尺寸和轮廓。当前43类图鉴可用于这次美术筛选。','2. 规范共享道具ID，合并完全相同图片的引用，再将新关改为选用标准道具搭建。','3. 整理公共UI与字体引用；替换仍绑定大原始字体的标签，验证文字覆盖后再移出运行包。','4. 按复用关系安排公共/主题分包，补充缓存、有限预取和释放逻辑。','5. 用冷启动首关、连续切换10关、返回主页三类真机测试制定预算；记录下载字节、进入关卡时间、内存峰值和回落，不以包体大小代替实测。','','## 本次状态','','已完成统一源图库与引用迁移，所有道具位于 `assets/Props/<类型>/`，场景布局未变。当前编辑源文件集中存放，构建仍按场景静态引用收集所需道具，未将全部536张道具放入启动包。','','跨关去重、公共/主题分包、资源释放、字体替换属于后续性能改造，本次没有声称这些已经完成。第四关7件、第六关22件的配置缺项仍待关卡设计确认。','']
lines+=['## 当前缓存代码问题','','`assets/scripts/services/BundleLoader.ts` 将成功加载的 Prefab Promise 保存在Map中，仅在加载失败时删除，没有容量上限、淘汰或释放接口。`AppRoot` 也记录已预热关卡。连续游玩的资源生命周期需要补齐；本次没有将潜在累积量当作真机实测内存峰值。','']
if source_font.exists():
    lines=[x.replace('原始 Noto 字体（MiB）','当前裁切 Noto 字体（MiB）').replace('原始字体仍有预设引用，不能直接删除；需先验证字符覆盖并替换绑定。','字体调整已完成：正文改为系统字体，原ExtraBold绑定统一改为Noto并加粗，运行字体约340KiB；完整源字库位于assets之外。').replace('整理公共UI与字体引用；替换仍绑定大原始字体的标签，验证文字覆盖后再移出运行包。','字体裁切与旧字体清理已完成，继续评估公共UI的分包边界。').replace('跨关去重、公共/主题分包、资源释放、字体替换属于后续性能改造，本次没有声称这些已经完成。','字体替换与裁切已完成；跨关去重、公共/主题分包、资源释放仍属后续性能改造。') for x in lines]
(R/'docs/百关资源体量与复用方案.md').write_text('\n'.join(lines),'utf8')
print(json.dumps({k:result[k] for k in ['propFiles','styles','sourceBytes','exactDuplicateSavingsBytes','stylesPlacedInMultipleLevels']},ensure_ascii=False))
