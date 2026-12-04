import {useEffect, useState} from 'react'
import type {FormEvent} from 'react'
import {createRoot} from 'react-dom/client'
import '@fontsource-variable/ibm-plex-sans'
import './style.css'

type Product = {code: string; name: string; price: number; stock: number}
type Order = {id: number; customer: string}
type Detail = Order & {
  items: {code: string; qty: number; price: number}[]
  total: number
  delivery: number | null
  invoice: {id: number; amount: number} | null
  payment: string | null
}
type Action = 'load' | 'order' | 'create' | 'delivery' | 'invoice' | 'payment'
type Issue = {action: Action; text: string}
const vnd = new Intl.NumberFormat('vi-VN', {style: 'currency', currency: 'VND'})
const money = (n: number) => vnd.format(n)
const code = (prefix: string, n: number) => prefix + '-' + String(n).padStart(3, '0')

async function request<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const result = await fetch('/api/' + path, {
    method,
    headers: body === undefined ? undefined : {'Content-Type': 'application/json'},
    body: JSON.stringify(body),
  })
  if (!result.ok) {
    const error = await result.json().catch(() => null)
    throw Error(typeof error?.detail === 'string' ? error.detail :
      result.status === 422 ? 'Kiểm tra lại thông tin đã nhập.' : 'Máy chủ chưa xử lý được yêu cầu.')
  }
  return result.json()
}

function App() {
  const [catalog, setCatalog] = useState<Product[]>([])
  const [orders, setOrders] = useState<Order[]>([])
  const [detail, setDetail] = useState<Detail | null>(null)
  const [creating, setCreating] = useState(false)
  const [customer, setCustomer] = useState('')
  const [quantities, setQuantities] = useState<Record<string, string>>({})
  const [search, setSearch] = useState('')
  const [listOpen, setListOpen] = useState(false)
  const [receipt, setReceipt] = useState('')
  const [amount, setAmount] = useState('')
  const [issue, setIssue] = useState<Issue | null>(null)
  const [busy, setBusy] = useState<Action | null>('load')

  async function sync() {
    const [products, list] = await Promise.all([request<Product[]>('products'), request<Order[]>('orders')])
    setCatalog(products)
    setOrders(list)
    return list
  }

  async function open(id: number) {
    const value = await request<Detail>('orders/' + id)
    setDetail(value)
    setCreating(false)
    setListOpen(false)
    setReceipt('')
    setAmount(value.invoice ? String(value.invoice.amount) : '')
    history.replaceState(null, '', '#' + id)
  }

  async function run(action: Action, update: () => Promise<void>) {
    setBusy(action)
    setIssue(null)
    try {
      await update()
    } catch (error) {
      setIssue({action, text: error instanceof TypeError ? 'Không kết nối được máy chủ.' :
        error instanceof Error ? error.message : 'Thao tác chưa hoàn tất.'})
    } finally {
      setBusy(null)
    }
  }

  function startOrder() {
    setCreating(true)
    setDetail(null)
    setListOpen(false)
    setIssue(null)
    setCustomer('')
    setQuantities({})
    history.replaceState(null, '', location.pathname + location.search)
  }

  function load() {
    return run('load', async () => {
      const list = await sync()
      const id = /^#\d+$/.test(location.hash) ? Number(location.hash.slice(1)) : list[0]?.id
      if (id) await open(id)
      else startOrder()
    })
  }

  useEffect(() => { void load() }, [])

  function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    void run('create', async () => {
      const items = catalog.flatMap(product => Number(quantities[product.code]) > 0 ?
        [{code: product.code, qty: Number(quantities[product.code])}] : [])
      const order = await request<{id: number}>('orders', 'POST', {customer, items})
      await open(order.id)
      await sync()
    })
  }

  function act(action: 'delivery' | 'invoice' | 'payment', path: string, data?: unknown) {
    if (!detail) return
    const id = detail.id
    void run(action, async () => {
      await request(path, 'POST', data)
      await open(id)
      await sync()
    })
  }

  function errorAt(action: Action) {
    return issue?.action === action ? <p className="error" role="alert">{issue.text}</p> : null
  }

  const term = search.trim().toLocaleLowerCase('vi')
  const visible = orders.filter(order => (code('SO', order.id) + ' ' + order.customer).toLocaleLowerCase('vi').includes(term))
  const estimate = catalog.reduce((sum, product) => sum + product.price * (Number(quantities[product.code]) || 0), 0)
  const stage = detail?.payment ? 'Đã thanh toán' :
    detail?.invoice ? 'Chờ thu tiền' : detail?.delivery ? 'Chờ lập hóa đơn' : 'Chờ xuất kho'

  return <>
    <header className="masthead">
      <div className="brand"><img src="/ptit-logo.png" alt="PTIT" width="30" height="38" /><span>Sổ hàng</span></div>
      <span className="workspace">Điều hành bán hàng</span>
      <button className="new" disabled={busy !== null} onClick={startOrder}><span aria-hidden="true">+</span> Tạo đơn hàng</button>
    </header>
    <div className="workbench">
      <aside aria-label="Tra cứu đơn hàng">
        <button className="list-toggle" aria-controls="order-index" aria-expanded={listOpen}
          onClick={() => setListOpen(!listOpen)}>Danh sách đơn <span>{orders.length}</span></button>
        <div className={'index' + (listOpen ? ' expanded' : '')} id="order-index">
          <div className="index-heading"><h2>Đơn bán</h2><span>{orders.length}</span></div>
          <label className="search"><span className="sr-only">Tìm đơn hàng</span>
            <input placeholder="Mã đơn hoặc tên khách" value={search} onChange={e => setSearch(e.target.value)} /></label>
          {visible.map(order => <button className="record" key={order.id} disabled={busy !== null}
            aria-current={detail?.id === order.id ? 'true' : undefined} onClick={() => run('order', () => open(order.id))}>
            <span><strong>{code('SO', order.id)}</strong><small>{order.customer}</small></span>
            <span className="chevron" aria-hidden="true">›</span>
          </button>)}
          {busy !== 'load' && !visible.length && <p className="muted">{orders.length ? 'Không tìm thấy đơn.' : 'Chưa có đơn bán.'}</p>}
          {errorAt('order')}
        </div>
      </aside>

      <main>
        {busy && <p className="sr-only" role="status">Đang xử lý…</p>}
        {errorAt('load')}
        {issue?.action === 'load' && <button className="secondary" onClick={load}>Tải lại dữ liệu</button>}
        {!detail && !creating && <h1>{busy === 'load' ? 'Đang tải đơn hàng…' : 'Đơn bán'}</h1>}
        {creating && <>
          <div className="sheet-title"><div><h1>Lập đơn hàng</h1></div></div>
          <form className="document" onSubmit={create}>
            <label className="field customer">Khách hàng<input required maxLength={100} value={customer}
              onChange={e => setCustomer(e.target.value)} placeholder="Nhập tên khách hàng" /></label>
            <h2>Chọn mặt hàng</h2>
            <table aria-label="Mặt hàng để lập đơn"><thead><tr><th>Mặt hàng</th><th>Tồn kho</th><th>Đơn giá</th><th>Số lượng</th></tr></thead>
              <tbody>{catalog.map(product => <tr key={product.code}>
                <td><strong>{product.name}</strong><small>{product.code}</small></td>
                <td><span className="cell-label">Tồn kho</span>{product.stock}</td>
                <td><span className="cell-label">Đơn giá</span>{money(product.price)}</td>
                <td><span className="cell-label">Số lượng</span><input className="quantity" type="number" min="0" max="100000"
                  aria-label={'Số lượng ' + product.code} value={quantities[product.code] ?? ''}
                  onChange={e => setQuantities({...quantities, [product.code]: e.target.value})} /></td>
              </tr>)}</tbody></table>
            {errorAt('create')}
            <div className="form-total"><div><small>Tổng dự kiến</small><strong>{money(estimate)}</strong></div>
              <button className="action" disabled={busy !== null || !Object.values(quantities).some(qty => Number(qty) > 0)}>Tạo đơn</button></div>
          </form>
        </>}
        {detail && <>
          <div className="sheet-title">
            <div><span className="type-label">Đơn bán</span><h1>{code('SO', detail.id)}</h1><p>{detail.customer}</p></div>
            <span className={'stage' + (detail.payment ? ' complete' : '')}><i aria-hidden="true" />{stage}</span>
          </div>
          <div className="dossier">
            <section className="document manifest" aria-labelledby="manifest-title">
              <h2 id="manifest-title">Hàng trên đơn</h2>
              <table aria-labelledby="manifest-title"><thead><tr><th>Mặt hàng</th><th>SL đặt</th><th>Tồn hiện tại</th><th>Thành tiền</th></tr></thead>
                <tbody>{detail.items.map(item => {
                  const product = catalog.find(entry => entry.code === item.code)
                  return <tr key={item.code}>
                    <td><strong>{product?.name ?? item.code}</strong><small>{item.code} · {money(item.price)}</small></td>
                    <td><span className="cell-label">SL đặt</span>{item.qty}</td>
                    <td><span className="cell-label">Tồn hiện tại</span>{product?.stock ?? '—'}</td>
                    <td><span className="cell-label">Thành tiền</span>{money(item.qty * item.price)}</td>
                  </tr>
                })}</tbody></table>
              <div className="form-total"><small>Giá trị đơn</small><strong>{money(detail.total)}</strong></div>
            </section>
            <section className="documents" aria-labelledby="documents-title">
              <h2 id="documents-title">Chứng từ liên kết</h2>
              <ol className="timeline">
                <li data-state={detail.delivery ? 'done' : 'active'}>
                  <h3>Xuất kho</h3><p>{detail.delivery ? code('PX', detail.delivery) : 'Chưa có phiếu xuất'}</p>
                  {!detail.delivery && <button className="action" disabled={busy !== null}
                    onClick={() => act('delivery', 'orders/' + detail.id + '/delivery')}>Xuất kho</button>}
                  {errorAt('delivery')}
                </li>
                <li data-state={detail.invoice ? 'done' : detail.delivery ? 'active' : 'waiting'}>
                  <h3>Hóa đơn</h3><p>{detail.invoice ? code('HD', detail.invoice.id) + ' · ' + money(detail.invoice.amount) : 'Chưa lập hóa đơn'}</p>
                  {detail.delivery && !detail.invoice && <button className="action" disabled={busy !== null}
                    onClick={() => act('invoice', 'orders/' + detail.id + '/invoice')}>Lập hóa đơn</button>}
                  {errorAt('invoice')}
                </li>
                <li data-state={detail.payment ? 'done' : detail.invoice ? 'active' : 'waiting'}>
                  <h3>Thu tiền</h3><p>{detail.payment ?? 'Chưa có xác nhận thu'}</p>
                  {detail.invoice && !detail.payment && <form className="receipt" onSubmit={event => {
                    event.preventDefault()
                    if (detail.invoice) act('payment', 'invoices/' + detail.invoice.id + '/payments',
                      {reference: receipt, amount: Number(amount)})
                  }}>
                    <label className="field">Mã giao dịch giả lập<input required maxLength={100} value={receipt}
                      onChange={e => setReceipt(e.target.value)} /></label>
                    <label className="field">Số tiền đã thu (₫)<input required type="number" min="1" value={amount}
                      onChange={e => setAmount(e.target.value)} /></label>
                    <button className="action" disabled={busy !== null}>Xác nhận thu tiền</button>
                    {errorAt('payment')}
                  </form>}
                </li>
              </ol>
            </section>
          </div>
        </>}
      </main>
    </div>
  </>
}

createRoot(document.getElementById('root')!).render(<App />)
