export type Target={model:string;precision:string;adapter:string|null;optimizations?:string[]}
export type Model={id:string;name:string;kind:string;ready:boolean;bytes:number;revision:string;repo:string;context:number;adapters:string[];fixed?:string;tags:string[];note:string;reason?:string;parent?:string;method?:string}
export type Graph={nodes:{id:string;label:string;kind:string;description:string;x:string;y:string}[];edges:{source:string;target:string;relation:string}[];digest:string}
export type Settings={targets:Target[];seed:number;temperature:number;limit:number;association:string;graph:boolean;usecase:string|null;org:string;member:string;techniques:string[]}
export type Payload=Settings&{op:"chat"|"load"|"unload";prompt:string;expected?:string;history:{role:string;content:string}[]}
export type Trace={label:string;detail:string;ms:number}
export type Run={id:string;index:number;answer:string;status:string;trace:Trace[];created:string;target:Target;request:Payload;judgement?:Verdict;metrics:Record<string,number|boolean|string|null>}
export async function get<T>(path:string):Promise<T>{
 const res=await fetch("/api/"+path)
 if(!res.ok)throw Error(await problem(res))
 return (res.headers?.get("content-type")?.startsWith("text/plain")?res.text():res.json()) as Promise<T>
}
async function problem(res:Response){
 const body=await res.json().catch(()=>null)
 return typeof body?.detail==="string"?body.detail:"API request failed"
}
export async function send<T>(method:string,path:string,body?:unknown):Promise<T>{
 const res=await fetch("/api/"+path,{method,headers:{"Content-Type":"application/json"},body:body===undefined?undefined:JSON.stringify(body)})
 if(!res.ok)throw Error(await problem(res))
 return res.json()
}
export type Check={name:string;ok:boolean;detail:string}
export type Verdict={error:string|null;checks:Check[];assisted?:{decision:string;reason:string}|null;score?:{total:boolean|null}|null;prediction?:{decision:string;reason:string}|null}
export type Field={name:string;label:string;kind:string;required?:boolean;default?:string|number;options?:string[];min?:number;max?:number;hint?:string}
export type Technique={id:string;name:string;summary:string;stage:string;runtime:string|null}
export type Catalog={pipelines:{id:string;name:string;group:string;summary:string;fields:Field[]}[];datasets:string[];sets:{id:string;name:string}[];techniques:Technique[];optimizations:{id:string;name:string;summary:string;status:string;where:string;runtime:string|null}[];usecases:{id:string;name:string;scopes:{id:string;name:string;members:{id:string;name:string}[]}[]}[]}
export type Job={id:string;name:string;pipeline:string;status:string;created:string;seconds?:number;values:Record<string,unknown>}
export type Devices={gpus:{index:number;name:string;total_mb:number;used_mb:number}[];torch:{name:string;usable:boolean}[];llama:{name:string}[]}
export type Rate={hits:number;total:number;rate:number|null}
export type Benchmark={id:string;label:string;created:string;status:string;model:string;set:string;techniques:string[];draft_keys:number;target:Target|null;summary?:{accuracy:number|null;correct:number;cases:number;performance?:{tokens_s_median:number;peak_gpu_mb:number};quality:Record<string,Rate>};rows?:(Verdict&{id:string;answer:string;expected?:unknown})[]}
export type Comparison={markdown:string;runs:{id:string;name:string}[];cases:{id:string;results:(boolean|null)[]}[]}
export type LayerReport={config:Record<string,number>;lineage:string[];pruning:{layer:number;removed:number[];score_share:number}[]|null;parts:{name:string;bytes:number;parameters:number}[];layers:{index:number;type:string|null;bytes:number;parameters:number;tensors:{name:string;shape:number[];dtype:string;bytes:number}[]}[]}
export const title=(t:Target,models:Model[])=>models.find(x=>x.id===t.model)?.name??"Gemma 4 "+t.model.toUpperCase()
export const precision=(p:string)=>p==="nf4"?"4-bit NF4":p.toUpperCase()
export const display=(t:Target,models:Model[])=>[title(t,models),precision(t.precision),t.adapter,...(t.optimizations??[]).map(o=>o.replace("_"," "))].filter(Boolean).join(" · ")
