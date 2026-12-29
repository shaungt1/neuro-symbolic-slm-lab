export type Target={model:string;precision:string;adapter:string|null}
export type Model={id:string;name:string;kind:string;ready:boolean;bytes:number;revision:string;repo:string;context:number;adapters:string[];fixed?:string}
export type Graph={nodes:{id:string;label:string;kind:string;description:string;x:string;y:string}[];edges:{source:string;target:string;relation:string}[];digest:string}
export type Settings={targets:Target[];seed:number;temperature:number;limit:number;association:string;graph:boolean}
export type Payload=Settings&{op:"chat"|"load"|"unload";prompt:string;expected?:string;history:{role:string;content:string}[]}
export type Trace={label:string;detail:string;ms:number}
export type Run={id:string;index:number;answer:string;status:string;trace:Trace[];created:string;target:Target;request:Payload;metrics:Record<string,number|boolean|string|null>}
export async function get<T>(path:string):Promise<T>{
 const res=await fetch("/api/"+path)
 if(!res.ok)throw Error("API request failed")
 return res.json()
}
export const title=(t:Target,models:Model[])=>models.find(x=>x.id===t.model)?.name??"Gemma 4 "+t.model.toUpperCase()
export const precision=(p:string)=>p==="nf4"?"4-bit NF4":p.toUpperCase()
export const display=(t:Target,models:Model[])=>[title(t,models),precision(t.precision),t.adapter].filter(Boolean).join(" · ")
