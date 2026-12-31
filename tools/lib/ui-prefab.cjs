const fs=require('node:fs'),crypto=require('node:crypto');
module.exports=function author(base,scriptDir,layout){
 const typography=require('./ui-typography.cjs'),layers=typography.layers(base.split('/').pop(),JSON.parse(fs.readFileSync(layout,'utf8')).layers);
 const vec=(x=0,y=0,z=0)=>({__type__:'cc.Vec3',x,y,z});
 function meta(file,importer,ver){const p=file+'.meta';if(!fs.existsSync(p))fs.writeFileSync(p,JSON.stringify({ver,importer,imported:true,uuid:crypto.randomUUID(),files:[],subMetas:{},userData:{}},null,2)+'\n');return JSON.parse(fs.readFileSync(p)).uuid;}
 function tag(name){const u=meta(scriptDir+'/'+name+'.ts','typescript','4.0.24').replaceAll('-',''),b='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';let s=u.slice(0,5);for(let i=5;i<32;i+=3){const n=parseInt(u.slice(i,i+3),16);s+=b[n>>6]+b[n&63];}return s;}
 function frame(name){const row=layers.find(l=>l.name===name);if(!row)throw Error('Missing source layer '+name);return {__uuid__:row.spriteFrame,__expectedType__:'cc.SpriteFrame'};}
 const rgba=hex=>({__type__:'cc.Color',r:parseInt(hex.slice(0,2),16),g:parseInt(hex.slice(2,4),16),b:parseInt(hex.slice(4,6),16),a:255});
 class Prefab {
  constructor(name,w,h){this.data=[{__type__:'cc.Prefab',_name:name,_objFlags:0,_native:'',data:{__id__:1},optimizationPolicy:0,persistent:false}];this.root=this.node(name,null,0,0,w,h);}
  add(v){this.data.push(v);return this.data.length-1;}
  ref(i){return {__id__:i};}
  component(i,v){const c=this.add({_name:'',_objFlags:0,node:this.ref(i),_enabled:true,__prefab:null,_id:'',...v});this.data[i]._components.push(this.ref(c));return c;}
  node(name,parent,x,y,w,h){const i=this.add({__type__:'cc.Node',_name:name,_objFlags:0,__editorExtras__:{},_parent:parent===null?null:this.ref(parent),_children:[],_active:true,_components:[],_prefab:null,_lpos:vec(x,y),_lrot:{__type__:'cc.Quat',x:0,y:0,z:0,w:1},_lscale:vec(1,1,1),_mobility:0,_layer:33554432,_euler:vec(),_id:''});if(parent!==null)this.data[parent]._children.push(this.ref(i));this.component(i,{__type__:'cc.UITransform',_contentSize:{__type__:'cc.Size',width:w,height:h},_anchorPoint:{__type__:'cc.Vec2',x:.5,y:.5}});const info=this.add({__type__:'cc.PrefabInfo',root:this.ref(1),asset:this.ref(0),fileId:crypto.randomUUID().replaceAll('-','').slice(0,22),instance:null,targetOverrides:null,nestedPrefabInstanceRoots:null});this.data[i]._prefab=this.ref(info);return i;}
  sprite(name,parent,x,y,w,h,source){const text=layers.find(l=>l.name===source)?.textStyle;if(text){const result=this.label(name,parent,x,y,w,h,text.text,text.fontSize,text.color.slice(1));this.data[result.component]._font=typography.font(text.role);return result;}const n=this.node(name,parent,x,y,w,h);const component=this.component(n,{__type__:'cc.Sprite',_customMaterial:null,_srcBlendFactor:2,_dstBlendFactor:4,_color:rgba('ffffff'),_spriteFrame:frame(source),_type:0,_fillType:0,_sizeMode:0,_fillCenter:{__type__:'cc.Vec2',x:0,y:0},_fillStart:0,_fillRange:0,_isTrimmedMode:false,_useGrayscale:false,_atlas:null});return {node:n,component};}
  label(name,parent,x,y,w,h,text,size=29,hex='34495b'){const n=this.node(name,parent,x,y,w,h);const component=this.component(n,{__type__:'cc.Label',_string:text,_fontSize:size,_lineHeight:size*1.2,_fontFamily:'',_font:typography.font(typography.role(name,size)),_color:rgba(hex),_horizontalAlign:1,_verticalAlign:1,_overflow:2,_enableWrapText:false,_isSystemFontUsed:false});return {node:n,component};}
  save(file){for(const o of this.data)if(o.__type__==='cc.Label')Object.assign(o,typography.labelSettings(o._font?'title':'body'));fs.writeFileSync(file,JSON.stringify(this.data,null,2)+'\n');return meta(file,'prefab','1.1.50');}
 }
 return {Prefab,frame,tag,meta,layers};
};
