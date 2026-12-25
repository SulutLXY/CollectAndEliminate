"""Prepare all current Level002 props for complete-object repainting."""
from pathlib import Path
import json,math,shutil
from PIL import Image
R=Path(__file__).resolve().parents[1];O=R/'outputs/Level002_新版餐厅_全道具重绘';O.mkdir(parents=True,exist_ok=True)
def read(p):return json.loads(p.read_text(encoding='utf-8'))
report=read(R/'docs/generated/restaurant-import.json');B=R/report['scenePrefab'];B=B.parents[2];assets={a['assetKey']:a for a in report['assets']}
snapshot=O/'替换前快照'
if not snapshot.exists():
 snapshot.mkdir();shutil.copytree(B,snapshot/'level-restaurant')
 for path in ['docs/generated/restaurant-import.json','configs/levels/chapters/chapter-02.json','configs/levels/restaurant-collection.json','configs/art/restaurant-sprite-revision.json','configs/campaigns/human-unclaimed-v2/assets.json']:
  d=snapshot/path;d.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(R/path,d)
 shutil.copytree(R/'configs/campaigns/human-unclaimed-v2/levels/level-002',snapshot/'production-level-002')
specs='''complete lush pothos plant with its round cream ceramic pot, cascading leafy vines, preserve original trailing silhouette
whole small transparent seasoning bottle with beige cap, cylindrical continuous walls and intact base
whole small transparent condiment jar with folded paper sachets inside, full jar base and complete rim
the pair of brown kraft takeout carrier bags as one complete coherent set, both full handles, all sidewalls and complete bag bottoms, no bowl-shaped missing sections
whole stainless mixing bowl, smooth continuous oval rim, full curved sides and bottom, no green board or tabletop scraps
whole small beige shallow sauce dish, complete rim and bottom
one whole little crumpled white tissue wad, no countertop
whole clear plastic graduated measuring jug with spout, full handle and complete base; transparent handle opening
complete green rectangular chopping board with chopped spring onions, sliced braised meat and half egg, intact corners, remove cup-shaped missing areas, board and food are one object
whole stainless utensil cylinder with long red spatula and metal spoon together as one object, complete cylinder base and complete utensil handles
whole cream electric rice cooker with OPEN raised lid and rice inside, complete side handles and base, no holes or missing wall from other objects
whole small red electric rice cooker with CLOSED red lid, black handles and control panel, intact feet/base, no counter fragments
whole small stack of blue-and-white patterned bowls, continuous oval rims and all lower bowl bases
one complete rectangular yellow sponge with green scrub layer, crisp intact edges
whole translucent blue cleaner spray bottle with complete white/blue trigger, full bottle base, preserve original upright pose
whole little group of crumpled white receipt slips, complete paper edges, no metal sink or counter pixels
whole cream dish towel with green stripes draped in a bent hanging shape, full cloth edges and hem; remove all gray cabinet fragments behind it
whole small stainless cylindrical seasoning shaker with perforated lid and full round base
whole dark soy sauce bottle with glass body, golden pour spout and full base, retain small side grip loop if present
whole short transparent spice jar filled with chili flakes, complete silver lid and full glass base
whole golden-yellow plastic squeeze bottle, long nozzle and complete base
whole round fine-wire kitchen strainer with long wooden handle, coherent bowl mesh and complete handle, empty mesh holes transparent; no countertop
whole countertop payment keypad terminal with all keys and full body, no screen stand or counter fragments
one whole curled white thermal receipt emerging in an arched fold, PAPER ONLY, remove every black printer-body piece
whole black handheld card payment terminal, blue screen, colored keypad buttons, full lower body
whole pink curled receipt paper strip, all corners, no printer or tabletop
whole brown order clipboard with full cream printed grid paper and metal clip, complete rectangular corners, no pen or other receipt fragments
whole long narrow white thermal receipt hanging in a curled vertical strip, paper only, no clipboard/wooden clip at top
whole thin black marker pen lying diagonally up-right, complete cap and tip, no counter wedge
whole loose stack of folded white napkins with a few crumpled corners, complete paper edges, no shelf wood
whole little stack of flat folded cream napkins, all corners and full stack bottom, no dark shelf slivers
whole little stack of flat folded cream napkins, all corners and full stack bottom, no dark shelf slivers
whole little stack of flat folded cream napkins, all corners and full stack bottom, no dark shelf slivers
whole tall brown kraft takeout bag with full loop handles and complete bottom/side panels, restore all missing sections from pot or box
whole sealed brown cardboard parcel box, complete taped top, all sidewalls and bottom corners, no cling-film roll scraps
whole tan cling-film or wrapping-paper roll lying diagonally, complete cylindrical body and two round ends, no carton pixels
whole large stainless stockpot with round fitted lid and TWO full side handles, intact full lower pot body and base, no box-shaped bite or floor scraps
whole small sealed cardboard box with crossed cream tape, complete rectangular corners and sidewalls
whole large brown takeaway shipping carton with bowl logo on front, complete taped top and sidewalls/base, no open-box or metal-bowl shaped gaps
whole open brown cardboard carton containing crumpled white paper, FOUR complete flaps, full box body and base; do not include the lower box
whole green plastic dish transport crate, full rectangular rim and four complete lattice sidewalls and bottom, NO bowl-shaped holes in the crate; lattice openings transparent
whole stack of cream ceramic bowls, complete oval rims, full bowl sides and feet, no missing section from adjacent blue bowls
whole stack of blue-and-white patterned bowls, complete rims and bottom feet, no green crate scraps
one whole white crumpled tissue wad, complete paper silhouette, no floor fragments
whole green kraft takeout bag with cream bowl logo and two complete brown paper loop handles, full side folds and intact bottom, no carton-shaped gaps
whole stainless perforated colander bowl with full continuous oval rim, curved perforated sides and full foot/base; no floor wedge
whole clear rectangular food container with green chopped spring onions, complete clear lid, all sidewalls and base corners
whole clear rectangular food container with brown braised meat, full lid, complete transparent sidewalls and base corners, remove other container pieces
whole clear rectangular food container with sliced eggs, complete lid and all walls and base, no extra food-box fragments
whole brown kraft food carrier bag with bowl logo, two complete paper handles and full sidewalls/base, remove green bag and box fragments
whole brown sealed cardboard carton, complete top face and all sidewall/base corners, no takeout-bowl shaped missing top
whole closed cream clamshell takeaway food bowl with fitted ribbed lid, full container body and base, no carton pixels
whole folded green kraft takeaway bag with pale bowl logo, full folded top and intact bottom/side folds
whole tall gray trash bin with black folded liner and crumpled white papers inside, complete bin base/sidewalls; no broom or floor fragments
whole short wooden-handled round straw broom, complete handle and full bound bristle fan, no bin fragments
whole nested set of stainless basins with perforated colander on top, full rims, coherent handles, full lower bowl base; one coherent set
whole translucent blue spray bottle with complete white trigger and intact full body/base, original upright pose
whole rectangular yellow wooden scrub brush with full bristle bed and intact base
whole set of TWO shallow rectangular baking trays nested/overlapped as in reference, complete rims and bottom corners, one tray with sauce residue, no floor wedge
whole folded blue-and-cream checked dish cloth on top of a plain cream cloth, both complete cloth edges and folds, no floor fragments
whole soft pink striped dish towel folded/draped over an invisible stool edge, complete cloth corners, no green stool pixels
whole cream dish towel with green stripes folded/draped over an invisible stool edge, all cloth edges intact, no green stool pixels
whole small group of overlapping printed delivery flyers/receipts, all pages complete, no floor fragments
whole pair of little curled white receipts, complete paper corners, no floor backing
one whole small white receipt lying diagonally, all corners, paper only
one whole little crumpled receipt slip lying diagonally, paper only, no floor scraps
whole little pair of white receipts lying folded side by side, complete corners, no floor wedge
whole cream and green-striped kitchen towel draped downward with a folded top, complete cloth edges/hem, no table-board or leg fragments
whole closed cream clamshell takeout box, complete lid/body/base/corners, no towel or table pixels
whole little stack of cream paper receipts, each exposed sheet with complete corners, remove red chopstick wrapper and tabletop bits
whole blue-and-white patterned ceramic bowl, continuous oval rim, complete body and foot
whole small reddish-brown sauce bowl with continuous rim and complete round body/base, no cream bowl-shaped missing area
whole large cream noodle bowl with TWO wooden chopsticks naturally placed inside as ONE coherent object; full rim, curved body and foot; entire chopsticks, remove black wedges between sticks
whole small glossy black food bowl with a few green onion pieces inside, complete rim and round body/foot, no table shadow chunks
whole small shallow brown sauce dish, complete oval rim and base, no white takeout box fragments
whole cream two-compartment takeaway tray containing food remnants, full divider and complete walls/base/corners
whole upright brown paper takeaway cup with printed bowl logo, complete rim, sidewall and round base
one whole crumpled white tissue wad, complete silhouette, no tabletop or cup fragments
one whole small crumpled white tissue wad, complete silhouette, no tabletop or cup fragments
whole little curled white receipt with intact corners, paper only, no tissue fragments
whole slim pair of chopsticks in a cream/red paper sleeve lying diagonally up-right, complete ends, no table scraps
whole slim pair of chopsticks in a cream/red paper sleeve lying diagonally down-right, complete ends, no table scraps
one whole white printed receipt paper, all corners intact, no pink paper or tabletop fragments
one whole rectangular pink order slip, complete four corners, small printed grid, no other paper fragments'''.splitlines()
assert len(specs)==84
rows=report['layers'];assert len(rows)==84
# Greenery goes with the six condiment bottles in one visual reference board;
# collection category and IDs remain unchanged.
clusters=[('greenery-condiments',[r for r in rows if r['index']==1 or r['kind']=='condiment']),('paper',[r for r in rows if r['kind']=='misc' and r['index']!=1]),*[(k,[r for r in rows if r['kind']==k]) for k in ['dish','package','cookware','cleaning']]];jobs={}
for category,rr in clusters:
 count=math.ceil(len(rr)/9);a,b=divmod(len(rr),count);start=0
 for j in range(count):
  n=a+(j<b);chunk=rr[start:start+n];start+=n;nr=math.ceil(n/3);batch=f'{category}_{j+1:02d}';board=Image.new('RGBA',(1200,nr*400));slots=[]
  for cell,row in enumerate(chunk):
   im=Image.open(B/(assets[row['assetKey']]['path']+'.png')).convert('RGBA');im.thumbnail((325,325));s=min(325/im.width,325/im.height);im=im.resize((max(1,round(im.width*s)),max(1,round(im.height*s))),Image.Resampling.LANCZOS);board.alpha_composite(im,(cell%3*400+(400-im.width)//2,cell//3*400+(400-im.height)//2));slots.append(dict(index=row['index'],id=row['id'],name=row['displayName'],kind=row['kind'],assetKey=row['assetKey'],cell=cell,description=specs[row['index']-1]))
  board.save(O/(batch+'_原切片参考.png'));jobs[batch]=dict(columns=3,rows=nr,count=n,slots=slots)
(O/'重绘分组.json').write_text(json.dumps(dict(items=84,jobs=jobs),ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print('Prepared',len(jobs),'reference sheets; 84 props.')
