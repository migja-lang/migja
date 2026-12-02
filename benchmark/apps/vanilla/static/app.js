"use strict";

function showMsg(text) {
  const m = document.getElementById("msg");
  if (m) m.textContent = text;
}

function val(placeholder) {
  const el = document.querySelector('[placeholder="' + placeholder + '"]');
  return el ? el.value : "";
}

function addCell(tr, text) {
  const td = document.createElement("td");
  td.textContent = text;
  tr.appendChild(td);
}

// ---- Inventory ----------------------------------------------------------
async function addProduct() {
  const name = val("new_name");
  const price = parseFloat(val("new_price") || "0");
  const stock = parseInt(val("new_stock") || "0", 10);
  const r = await fetch("/api/products", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name: name, price: price, stock: stock }),
  });
  if (r.ok) {
    const el = document.querySelector('[placeholder="new_name"]');
    if (el) el.value = "";
    showMsg("Product added");
    await refreshInventory();
  } else {
    showMsg("Product not added");
  }
}

async function refreshInventory() {
  const products = await (await fetch("/api/products")).json();
  const pb = document.querySelector("#products tbody");
  if (pb) {
    pb.innerHTML = "";
    for (const p of products) {
      const tr = document.createElement("tr");
      addCell(tr, p.name);
      addCell(tr, p.price);
      addCell(tr, p.stock);
      pb.appendChild(tr);
    }
  }
  const lb = document.querySelector("#low tbody");
  if (lb) {
    lb.innerHTML = "";
    for (const p of products.filter((x) => x.stock < 5)) {
      const tr = document.createElement("tr");
      addCell(tr, p.name);
      addCell(tr, p.stock);
      lb.appendChild(tr);
    }
  }
}

// ---- New sale (cart lives in the page session) --------------------------
let CART = [];

function addToCart() {
  const sel = document.getElementById("product");
  const id = sel ? sel.value : "";
  const qty = parseInt(val("pick_qty") || "0", 10);
  if (!id) {
    showMsg("Pick a product");
    return;
  }
  const p = (window.PRODUCTS || {})[id];
  if (!p || qty > p.stock) {
    showMsg("Not enough stock");
    return;
  }
  CART.push({ product: parseInt(id, 10), name: p.name, qty: qty, price: p.price });
  renderCart();
  showMsg("Added to cart");
}

function renderCart() {
  const tb = document.querySelector("#cart tbody");
  if (!tb) return;
  tb.innerHTML = "";
  let total = 0;
  for (const line of CART) {
    const tr = document.createElement("tr");
    addCell(tr, line.name);
    addCell(tr, line.qty);
    addCell(tr, line.price);
    tb.appendChild(tr);
    total += line.qty * line.price;
  }
  const t = document.getElementById("total");
  if (t) t.textContent = "Total: " + total;
}

async function checkout() {
  if (CART.length === 0) {
    showMsg("Cart is empty");
    return;
  }
  const r = await fetch("/api/sales", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      items: CART.map((l) => ({ product: l.product, qty: l.qty })),
    }),
  });
  if (r.ok) {
    CART = [];
    renderCart();
    showMsg("Sale saved");
  } else {
    showMsg("Checkout failed");
  }
}
