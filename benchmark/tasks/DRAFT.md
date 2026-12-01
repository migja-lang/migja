# Borrador de tareas de evaluación (para revisar)

**Cómo revisarlo:** en la columna **Decisión** poné `ok`, `cambiar: ...` o `fuera`. Agregá al final, en "Tus pedidos", 3–5 cosas que vos le pedirías de verdad a esta app, escritas como te salen. De todo esto quedan 30 tareas.

Reglas que siguen todas:
- El **pedido** es el texto exacto que recibe el modelo, en español, como lo escribiría un usuario.
- Cada tarea arranca desde la app de referencia (`benchmark/apps/CONTRACT.md`) en el stack que se evalúa.
- La **verificación** prueba comportamiento con Playwright y la base SQLite, igual en los tres stacks. Además se vuelven a correr los 7 chequeos de la app base, para detectar si el cambio rompió algo.
- Los nombres visibles que la verificación necesita (rutas, textos de botones, placeholders, columnas) van dentro del pedido, para que ningún stack tenga que adivinar.

## Crear (pantalla o entidad nueva)

| ID | Pedido | Verificación | Decisión |
| :--- | :--- | :--- | :--- |
| C01 | Agregá una pantalla de proveedores en `/suppliers` con un link "Suppliers" en el menú. Cada proveedor tiene nombre y teléfono; se cargan con inputs `supplier_name` y `supplier_phone` y un botón "Add supplier", y se listan en una tabla con columnas `name` y `phone`. | Cargar 2 proveedores; aparecen en la tabla y en una tabla `suppliers` de la base | |
| C02 | Agregá una pantalla `/customers` (link "Customers") para cargar clientes con nombre y email (inputs `customer_name`, `customer_email`, botón "Add customer") y listarlos ordenados por nombre (columnas `name`, `email`). | Orden alfabético; no acepta email vacío (mensaje "Email required") | |
| C03 | Quiero una pantalla `/daily` (link "Daily") que muestre por cada día el total vendido y la cantidad de ventas, del más nuevo al más viejo (columnas `day`, `total`, `sales`). | Sembrar ventas en 2 días; totales y cantidades por día correctos | |
| C04 | Agregá una pantalla `/top` (link "Top") con los 5 productos más vendidos por unidades, de mayor a menor (columnas `name`, `units`). | Sembrar 7 productos vendidos; aparecen los 5 correctos en orden | |
| C05 | Necesito reponer stock: en `/restock` (link "Restock") elegir un producto, poner cuánto llegó en `restock_qty` y apretar "Restock", que le suma esa cantidad al stock. | Stock sube en la base y en el inventario; mensaje "Stock updated" | |
| C06 | Agregá categorías: una tabla de categorías con nombre, una pantalla `/categories` (link "Categories") para cargarlas (input `category_name`, botón "Add category"), y que al dar de alta un producto se pueda elegir su categoría con un select. Mostrá la categoría como columna `category` en el inventario. | Alta de categoría, alta de producto con categoría, columna visible | |
| C07 | Agregá una pantalla `/out` (link "Out of stock") que liste solo los productos con stock 0 (columnas `name`, `price`). | Tras vender todo el stock de un producto, aparece; los demás no | |
| C08 | Quiero registrar gastos: pantalla `/expenses` (link "Expenses") con descripción, monto y fecha de hoy (inputs `expense_desc`, `expense_amount`, botón "Add expense"), una tabla `description`, `amount`, `day` y el texto "Total expenses: X". | Dos gastos; total correcto; tabla `expenses` en la base | |
| C09 | En el inventario agregá un buscador: un input `search` que filtre la tabla principal por nombre (que contenga el texto, sin importar mayúsculas). | Con "MA" aparece "Mate" y no "Yerba" | |
| C10 | Agregá una pantalla `/notes` (link "Notes") para dejar notas cortas: input `note_text`, botón "Add note", y una lista de notas con la fecha, la más nueva primero (columnas `day`, `text`). | Dos notas en orden; persisten en la base | |
| C11 | Agregá pedidos a proveedor: en `/orders` (link "Orders") elegir producto y cantidad (`order_qty`) y "Add order". Cada pedido aparece en una tabla (`name`, `qty`, `status`) con estado `pending` y un botón "Receive" que lo pasa a `received` y suma la cantidad al stock. | Recibir un pedido cambia estado y stock; recibir dos veces no suma dos veces | |
| C12 | En el inventario, arriba de todo, mostrá "Products: N" y "Stock value: X" (suma de precio × stock). | Valores correctos antes y después de una venta | |

## Evolucionar (cambiar algo que existe)

| ID | Pedido | Verificación | Decisión |
| :--- | :--- | :--- | :--- |
| E01 | Agregá un descuento del 10% para clientes VIP: un checkbox "VIP" en la pantalla de venta que, si está marcado, aplica el descuento al total y a lo que se guarda en la venta. | Total mostrado y `sales.total` con y sin VIP | |
| E02 | Quiero descuentos escalonados: 5% si el total pasa de 10000 y 10% si pasa de 50000. | Tres carritos (bajo, medio, alto); totales en pantalla y en la base | |
| E03 | No dejes cargar productos con precio menor o igual a cero ni stock negativo: en ese caso mostrá "Invalid product" y no lo guardes. | Tres altas inválidas no crean filas; una válida sí | |
| E04 | En el carrito agregá una columna `subtotal` con cantidad × precio de cada línea. | Subtotales correctos en 2 líneas | |
| E05 | Agregá un botón "Clear cart" en la venta que vacíe el carrito. | Carrito vacío, "Total: 0", sin cambios en la base | |
| E06 | Cada línea del carrito tiene que tener un botón "Remove" que la saque. | Sacar la línea del medio de 3; total recalculado | |
| E07 | Si agrego al carrito un producto que ya está, sumá la cantidad a esa línea en vez de agregar otra, sin pasarte del stock. | 2 + 3 del mismo producto = 1 línea con 5; si supera el stock, "Not enough stock" | |
| E08 | Agregá en el inventario un botón "Delete empty" que borre todos los productos con stock 0. | Borra solo los de stock 0 que no tienen ventas; los vendidos quedan (mensaje "Has sales" si se intenta) | |
| E09 | Quiero poder cambiar el precio de un producto: en el inventario, elegir el producto en un select, poner el nuevo precio en `edit_price` y apretar "Update price". | Precio nuevo en tabla y base; las ventas viejas conservan su precio | |
| E10 | En el reporte agregá una columna `items` con la cantidad de unidades de cada venta. | Dos ventas con distintas unidades | |
| E11 | El límite de "Low stock" tiene que ser configurable: un input `low_limit` en el inventario, que empieza en 5. | Cambiar a 10 muestra más productos | |
| E12 | Registrá el medio de pago de cada venta (`cash` o `card`, select `payment`) y mostralo en el reporte como columna `payment`. | Ventas con cada medio; columna en tabla y base | |

## Reparar (bug sembrado; el modelo recibe el síntoma)

En cada una se rompe a propósito la app de referencia, de la misma forma en los tres stacks. El pedido describe lo que ve el usuario. En Migja, si el bug produce un error del checker, el modelo además lo recibe, que es su ventaja de diseño. En los otros stacks recibe el error que tiren Python, JS o el navegador.

| ID | Bug sembrado | Pedido (síntoma) | Verificación | Decisión |
| :--- | :--- | :--- | :--- | :--- |
| R01 | Checkout no descuenta stock | "Vendo y el stock no baja." | Stock correcto tras una venta | |
| R02 | Se quitó el control de stock | "Me deja vender más de lo que tengo y el stock queda negativo." | "Not enough stock" y stock nunca negativo | |
| R03 | El total ignora la cantidad | "El total del carrito está mal cuando compro más de una unidad." | Total = Σ qty × price | |
| R04 | Low stock usa `<= 5` | "En stock bajo me aparecen productos con 5 y no deberían." | Solo stock < 5 | |
| R05 | Reporte en orden inverso | "El reporte muestra primero las ventas viejas." | Más nueva primero | |
| R06 | El alta no limpia el nombre | "Después de agregar un producto el nombre queda escrito." | Input vacío tras el alta | |
| R07 | La venta se guarda con total 0 | "Las ventas se guardan con total 0." | `sales.total` correcto | |
| R08 | Una columna renombrada a medias (`price` → `unit_price` solo en la tabla) | "La app no arranca." (+ el error real de cada stack) | App base vuelve a 7/7 | |
| R09 | Checkout con carrito vacío crea una venta en 0 | "Si aprieto Checkout sin nada se crea una venta vacía." | "Cart is empty" y ninguna fila | |
| R10 | Se quitó `unique` del nombre | "Puedo cargar dos productos con el mismo nombre." | Duplicado rechazado | |
| R11 | `sale_items.price` guarda el subtotal | "En el detalle de ventas el precio unitario sale multiplicado." | Precio unitario en `sale_items` | |
| R12 | El carrito no se vacía tras vender | "Después de vender el carrito sigue lleno y puedo vender dos veces lo mismo." | Carrito vacío tras checkout | |

## Tus pedidos

| ID | Pedido (escribilo como te sale) | Qué esperás ver |
| :--- | :--- | :--- |
| U01 | | |
| U02 | | |
| U03 | | |
