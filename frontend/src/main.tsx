import React, {useEffect, useState} from 'react'
import {createRoot} from 'react-dom/client'
import './style.css'

type Product = {code:string,name:string,stock:number,price:number}
type Order = {id:number,customer:string}
type Item = {code:string,qty:number,price:number}
type Detail = Order & {items:Item[],total:number,delivery:number|null,invoice:{id:number,amount:number}|null,payment:string|null}
const money = (n:number) => n.toLocaleString('vi-VN')+' ₫'
const doc = (s:string,n:number) => s+'-'+String(n).padStart(3,'0')
async function api<T>(path:string, method='GET', body?:unknown):Promise<T> {
  const r = await fetch('/api/'+path,{method,headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
  if(!r.ok){ const e=await r.json(); throw Error(typeof e.detail==='string'?e.detail:'Kiểm tra lại dữ liệu nhập.') }
  return r.json()
}

function App(){
  const [products,setProducts]=useState<Product[]>([]), [orders,setOrders]=useState<Order[]>([])
  const [current,select]=useState<Detail|null>(null), [customer,setCustomer]=useState('')
  const [qty,quantities]=useState<Record<string,number>>({SP01:3})
  const [reference,ref]=useState(''),[amount,amt]=useState(''),[error,fail]=useState(''),[busy,lock]=useState(false)
  async function refresh(){
    const [p,o]=await Promise.all([api<Product[]>('products'),api<Order[]>('orders')])
    setProducts(p);setOrders(o)
  }
  async function show(id:number){
    const order=await api<Detail>('orders/'+id)
    select(order);ref('');amt(String(order.total));location.hash=String(id)
  }
  async function run(action:()=>Promise<void>){
    lock(true);fail('')
    try{await action()}catch(e){fail(e instanceof Error?e.message:'Không kết nối được máy chủ.')}finally{lock(false)}
  }
  useEffect(()=>{void run(async()=>{await refresh();if(Number(location.hash.slice(1)))await show(Number(location.hash.slice(1)))})},[])
  function newOrder(){select(null);location.hash='';fail('');setCustomer('');quantities({SP01:3})}
  const total=products.reduce((sum,p)=>sum+p.price*(qty[p.code]||0),0)
  async function transact(path:string,body?:unknown){
    await api(path,'POST',body);await show(current!.id);await refresh()
  }
  return <><header><b>Sổ hàng</b><span>Điều hành bán hàng</span></header><div className="layout"><aside>
    <button disabled={busy} onClick={newOrder}>＋ Tạo đơn hàng</button><h2>Danh sách đơn <small>{orders.length}</small></h2>
    {orders.length===0&&<p>Chưa có đơn hàng.</p>}
    {orders.map(o=><button className={'order '+(current?.id===o.id?'selected':'')} key={o.id} disabled={busy} onClick={()=>run(()=>show(o.id))}><strong>{doc('SO',o.id)}</strong><span>{o.customer}</span></button>)}
    </aside><main aria-busy={busy}><div className="top"><div><small>{current?'Chi tiết đơn bán':'Bán hàng'}</small><h1>{current?doc('SO',current.id):'Lập đơn hàng'}</h1></div>{current&&<strong>{current.customer}</strong>}</div>
    {error&&<p role="alert">{error}</p>}
    {!current?<form onSubmit={e=>{e.preventDefault();void run(async()=>{
      const order=await api<Order>('orders','POST',{customer,items:products.filter(p=>qty[p.code]>0).map(p=>({code:p.code,qty:qty[p.code]}))})
      await show(order.id);await refresh()
    })}}><label>Khách hàng<input required maxLength={100} placeholder="Tên khách hàng giả lập" value={customer} onChange={e=>setCustomer(e.target.value)}/></label>
    <h2>Sản phẩm</h2><div className="scroll"><table><thead><tr><th>Mặt hàng</th><th>Tồn kho</th><th>Đơn giá</th><th>Số lượng</th></tr></thead><tbody>
    {products.map(p=><tr key={p.code}><td><b>{p.name}</b><small>{p.code}</small></td><td>{p.stock}</td><td>{money(p.price)}</td><td><input aria-label={'Số lượng '+p.code} type="number" min="0" max="100000" value={qty[p.code]||0} onChange={e=>quantities({...qty,[p.code]:Number(e.target.value)})}/></td></tr>)}</tbody></table></div>
    <footer><div><small>Giá trị đơn</small><strong>{money(total)}</strong></div><button className="primary" disabled={busy||!total}>Tạo đơn</button></footer></form>:<>
    <h2>Hàng trên đơn</h2><div className="scroll"><table><thead><tr><th>Sản phẩm</th><th>SL đặt</th><th>Tồn hiện tại</th><th>Thành tiền</th></tr></thead><tbody>{current.items.map(i=><tr key={i.code}><td><b>{products.find(p=>p.code===i.code)?.name}</b><small>{i.code} · {money(i.price)}</small></td><td>{i.qty}</td><td>{products.find(p=>p.code===i.code)?.stock}</td><td>{money(i.qty*i.price)}</td></tr>)}</tbody></table></div>
    <h2>Chứng từ liên kết</h2>
    <section><div><strong>Phiếu xuất kho</strong><small>{current.delivery?doc('PX',current.delivery):'Chờ xuất kho'}</small></div>{!current.delivery&&<button disabled={busy} onClick={()=>run(()=>transact('orders/'+current.id+'/delivery'))}>Xuất kho</button>}</section>
    <section><div><strong>Hóa đơn</strong><small>{current.invoice?doc('HD',current.invoice.id)+' · '+money(current.invoice.amount):'Chờ lập hóa đơn'}</small></div>{current.delivery&&!current.invoice&&<button disabled={busy} onClick={()=>run(()=>transact('orders/'+current.id+'/invoice'))}>Lập hóa đơn</button>}</section>
    <section><div><strong>{current.payment?'Đã thanh toán':'Chưa thanh toán'}</strong><small>{current.payment||'Xác nhận theo chứng từ thu tiền giả lập'}</small></div></section>
    {current.invoice&&!current.payment&&<form className="payment" onSubmit={e=>{e.preventDefault();void run(()=>transact('invoices/'+current.invoice!.id+'/payments',{reference,amount:Number(amount)}))}}>
    <label>Mã giao dịch<input required value={reference} onChange={e=>ref(e.target.value)} /></label><label>Số tiền đã thu (₫)<input type="number" required min="1" value={amount} onChange={e=>amt(e.target.value)}/></label><button className="primary" disabled={busy}>Xác nhận thu tiền</button></form>}</>}
    </main></div></>
}
createRoot(document.getElementById('root')!).render(<App/>)
