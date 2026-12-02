import React, { useEffect, useState } from 'react'
import { Link, Routes, Route } from 'react-router-dom'

function Nav() {
  return (
    <nav>
      <Link to="/">Inventory</Link>{' | '}
      <Link to="/sales">Sales</Link>{' | '}
      <Link to="/report">Report</Link>
    </nav>
  )
}

function Inventory() {
  const [products, setProducts] = useState([])
  const [name, setName] = useState('')
  const [price, setPrice] = useState('')
  const [stock, setStock] = useState('')
  const [msg, setMsg] = useState('')

  const load = () =>
    fetch('/api/products')
      .then((r) => r.json())
      .then(setProducts)

  useEffect(() => {
    load()
  }, [])

  const add = async () => {
    await fetch('/api/products', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, price: Number(price), stock: Number(stock) }),
    })
    setName('')
    setMsg('Product added')
    load()
  }

  const low = products.filter((p) => p.stock < 5)

  return (
    <div>
      <h1>Inventory</h1>
      <table>
        <thead>
          <tr>
            <th>name</th>
            <th>price</th>
            <th>stock</th>
          </tr>
        </thead>
        <tbody>
          {products.map((p) => (
            <tr key={p.id}>
              <td>{p.name}</td>
              <td>{p.price}</td>
              <td>{p.stock}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <h2>Low stock</h2>
      <table>
        <thead>
          <tr>
            <th>name</th>
            <th>stock</th>
          </tr>
        </thead>
        <tbody>
          {low.map((p) => (
            <tr key={p.id}>
              <td>{p.name}</td>
              <td>{p.stock}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <div>
        <input
          placeholder="new_name"
          value={name}
          onChange={(e) => setName(e.target.value)}
        />
        <input
          type="number"
          placeholder="new_price"
          value={price}
          onChange={(e) => setPrice(e.target.value)}
        />
        <input
          type="number"
          placeholder="new_stock"
          value={stock}
          onChange={(e) => setStock(e.target.value)}
        />
        <button onClick={add}>Add</button>
      </div>
      {msg && <p>{msg}</p>}
    </div>
  )
}

function Sales() {
  const [products, setProducts] = useState([])
  const [sel, setSel] = useState('')
  const [qty, setQty] = useState('1')
  const [cart, setCart] = useState([])
  const [msg, setMsg] = useState('')

  useEffect(() => {
    fetch('/api/products')
      .then((r) => r.json())
      .then(setProducts)
  }, [])

  const addToCart = () => {
    if (!sel) {
      setMsg('Pick a product')
      return
    }
    const p = products.find((x) => String(x.id) === String(sel))
    const q = Number(qty)
    if (!p || q > p.stock) {
      setMsg('Not enough stock')
      return
    }
    setCart([...cart, { product: p.id, name: p.name, qty: q, price: p.price }])
    setMsg('')
  }

  const total = cart.reduce((s, l) => s + l.qty * l.price, 0)

  const checkout = async () => {
    if (cart.length === 0) {
      setMsg('Cart is empty')
      return
    }
    await fetch('/api/checkout', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        items: cart.map((l) => ({ product: l.product, qty: l.qty, price: l.price })),
      }),
    })
    setCart([])
    setMsg('Sale saved')
  }

  return (
    <div>
      <h1>New sale</h1>
      <div>
        <select value={sel} onChange={(e) => setSel(e.target.value)}>
          <option value=""></option>
          {products.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name}
            </option>
          ))}
        </select>
        <input
          type="number"
          placeholder="pick_qty"
          value={qty}
          onChange={(e) => setQty(e.target.value)}
        />
        <button onClick={addToCart}>Add to cart</button>
      </div>

      <table>
        <thead>
          <tr>
            <th>name</th>
            <th>qty</th>
            <th>price</th>
          </tr>
        </thead>
        <tbody>
          {cart.map((l, i) => (
            <tr key={i}>
              <td>{l.name}</td>
              <td>{l.qty}</td>
              <td>{l.price}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <p>Total: {total}</p>
      <button onClick={checkout}>Checkout</button>
      {msg && <p>{msg}</p>}
    </div>
  )
}

function Report() {
  const [sales, setSales] = useState([])

  useEffect(() => {
    fetch('/api/sales')
      .then((r) => r.json())
      .then(setSales)
  }, [])

  return (
    <div>
      <h1>Sales</h1>
      <table>
        <thead>
          <tr>
            <th>day</th>
            <th>total</th>
          </tr>
        </thead>
        <tbody>
          {sales.map((s, i) => (
            <tr key={i}>
              <td>{s.day}</td>
              <td>{s.total}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export default function App() {
  return (
    <div>
      <Nav />
      <Routes>
        <Route path="/" element={<Inventory />} />
        <Route path="/sales" element={<Sales />} />
        <Route path="/report" element={<Report />} />
      </Routes>
    </div>
  )
}
