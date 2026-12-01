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
| C01 | Agregá una pantalla de proveedores en `/suppliers` con un link "Suppliers" en el menú. Cada proveedor tiene nombre y teléfono; se cargan con inputs `supplier_name` y `supplier_phone` y un botón "Add supplier", y se listan en una tabla con columnas `name` y `phone`. | Cargar 2 proveedores; aparecen en la tabla y en una tabla `suppliers` de la base | ok |
| C02 | Agregá una pantalla `/customers` (link "Customers") para cargar clientes con nombre y email (inputs `customer_name`, `customer_email`, botón "Add customer") y listarlos ordenados por nombre (columnas `name`, `email`). | Orden alfabético; no acepta email vacío (mensaje "Email required") | ok |
| C03 | Quiero una pantalla `/daily` (link "Daily") que muestre por cada día el total vendido y la cantidad de ventas, del más nuevo al más viejo (columnas `day`, `total`, `sales`). | Sembrar ventas en 2 días; totales y cantidades por día correctos | ok |
| C04 | Agregá una pantalla `/top` (link "Top") con los 5 productos más vendidos por unidades, de mayor a menor (columnas `name`, `units`). | Sembrar 7 productos vendidos; aparecen los 5 correctos en orden | ok |
| C05 | Necesito reponer stock: en `/restock` (link "Restock") elegir un producto, poner cuánto llegó en `restock_qty` y apretar "Restock", que le suma esa cantidad al stock. | Stock sube en la base y en el inventario; mensaje "Stock updated" | ok |
| C06 | Agregá categorías: una tabla de categorías con nombre, una pantalla `/categories` (link "Categories") para cargarlas (input `category_name`, botón "Add category"), y que al dar de alta un producto se pueda elegir su categoría con un select. Mostrá la categoría como columna `category` en el inventario. | Alta de categoría, alta de producto con categoría, columna visible | ok |
| C07 | Agregá una pantalla `/out` (link "Out of stock") que liste solo los productos con stock 0 (columnas `name`, `price`). | Tras vender todo el stock de un producto, aparece; los demás no | ok |
| C08 | Quiero registrar gastos: pantalla `/expenses` (link "Expenses") con descripción, monto y fecha de hoy (inputs `expense_desc`, `expense_amount`, botón "Add expense"), una tabla `description`, `amount`, `day` y el texto "Total expenses: X". | Dos gastos; total correcto; tabla `expenses` en la base | ok |
| C09 | En el inventario agregá un buscador: un input `search` que filtre la tabla principal por nombre (que contenga el texto, sin importar mayúsculas). | Con "MA" aparece "Mate" y no "Yerba" | ok |
| C10 | Agregá una pantalla `/notes` (link "Notes") para dejar notas cortas: input `note_text`, botón "Add note", y una lista de notas con la fecha, la más nueva primero (columnas `day`, `text`). | Dos notas en orden; persisten en la base | ok |
| C11 | Agregá pedidos a proveedor: en `/orders` (link "Orders") elegir producto y cantidad (`order_qty`) y "Add order". Cada pedido aparece en una tabla (`name`, `qty`, `status`) con estado `pending` y un botón "Receive" que lo pasa a `received` y suma la cantidad al stock. | Recibir un pedido cambia estado y stock; recibir dos veces no suma dos veces | ok |
| C12 | En el inventario, arriba de todo, mostrá "Products: N" y "Stock value: X" (suma de precio × stock). | Valores correctos antes y después de una venta | ok |

## Evolucionar (cambiar algo que existe)

| ID | Pedido | Verificación | Decisión |
| :--- | :--- | :--- | :--- |
| E01 | Agregá un descuento del 10% para clientes VIP: un checkbox "VIP" en la pantalla de venta que, si está marcado, aplica el descuento al total y a lo que se guarda en la venta. | Total mostrado y `sales.total` con y sin VIP | ok |
| E02 | Quiero descuentos escalonados: 5% si el total pasa de 10000 y 10% si pasa de 50000. | Tres carritos (bajo, medio, alto); totales en pantalla y en la base | ok |
| E03 | No dejes cargar productos con precio menor o igual a cero ni stock negativo: en ese caso mostrá "Invalid product" y no lo guardes. | Tres altas inválidas no crean filas; una válida sí | ok |
| E04 | En el carrito agregá una columna `subtotal` con cantidad × precio de cada línea. | Subtotales correctos en 2 líneas | ok |
| E05 | Agregá un botón "Clear cart" en la venta que vacíe el carrito. | Carrito vacío, "Total: 0", sin cambios en la base | ok |
| E06 | Cada línea del carrito tiene que tener un botón "Remove" que la saque. | Sacar la línea del medio de 3; total recalculado | ok |
| E07 | Si agrego al carrito un producto que ya está, sumá la cantidad a esa línea en vez de agregar otra, sin pasarte del stock. | 2 + 3 del mismo producto = 1 línea con 5; si supera el stock, "Not enough stock" | ok |
| E08 | Agregá en el inventario un botón "Delete empty" que borre todos los productos con stock 0. | Borra solo los de stock 0 que no tienen ventas; los vendidos quedan (mensaje "Has sales" si se intenta) | ok |
| E09 | Quiero poder cambiar el precio de un producto: en el inventario, elegir el producto en un select, poner el nuevo precio en `edit_price` y apretar "Update price". | Precio nuevo en tabla y base; las ventas viejas conservan su precio | ok |
| E10 | En el reporte agregá una columna `items` con la cantidad de unidades de cada venta. | Dos ventas con distintas unidades | ok |
| E11 | El límite de "Low stock" tiene que ser configurable: un input `low_limit` en el inventario, que empieza en 5. | Cambiar a 10 muestra más productos | ok |
| E12 | Registrá el medio de pago de cada venta (`cash` o `card`, select `payment`) y mostralo en el reporte como columna `payment`. | Ventas con cada medio; columna en tabla y base | ok |

## Reparar (bug sembrado; el modelo recibe el síntoma)

En cada una se rompe a propósito la app de referencia, de la misma forma en los tres stacks. El pedido describe lo que ve el usuario. En Migja, si el bug produce un error del checker, el modelo además lo recibe, que es su ventaja de diseño. En los otros stacks recibe el error que tiren Python, JS o el navegador.

| ID | Bug sembrado | Pedido (síntoma) | Verificación | Decisión |
| :--- | :--- | :--- | :--- | :--- |
| R01 | Checkout no descuenta stock | "Vendo y el stock no baja." | Stock correcto tras una venta | ok |
| R02 | Se quitó el control de stock | "Me deja vender más de lo que tengo y el stock queda negativo." | "Not enough stock" y stock nunca negativo | ok |
| R03 | El total ignora la cantidad | "El total del carrito está mal cuando compro más de una unidad." | Total = Σ qty × price | ok |
| R04 | Low stock usa `<= 5` | "En stock bajo me aparecen productos con 5 y no deberían." | Solo stock < 5 | ok |
| R05 | Reporte en orden inverso | "El reporte muestra primero las ventas viejas." | Más nueva primero | ok |
| R06 | El alta no limpia el nombre | "Después de agregar un producto el nombre queda escrito." | Input vacío tras el alta | ok |
| R07 | La venta se guarda con total 0 | "Las ventas se guardan con total 0." | `sales.total` correcto | ok |
| R08 | Una columna renombrada a medias (`price` → `unit_price` solo en la tabla) | "La app no arranca." (+ el error real de cada stack) | App base vuelve a 7/7 | ok |
| R09 | Checkout con carrito vacío crea una venta en 0 | "Si aprieto Checkout sin nada se crea una venta vacía." | "Cart is empty" y ninguna fila | ok |
| R10 | Se quitó `unique` del nombre | "Puedo cargar dos productos con el mismo nombre." | Duplicado rechazado | ok |
| R11 | `sale_items.price` guarda el subtotal | "En el detalle de ventas el precio unitario sale multiplicado." | Precio unitario en `sale_items` | ok |
| R12 | El carrito no se vacía tras vender | "Después de vender el carrito sigue lleno y puedo vender dos veces lo mismo." | Carrito vacío tras checkout | ok |

## Tus pedidos

| ID | Pedido (escribilo como te sale) | Qué esperás ver |
| :--- | :--- | :--- |
| U01 | la gente de producto quiere que los vendedores sean "partners" mientras paguen una suscripcion mensual... se puede activar con un boton que dice "volverse socio" y cuando se activa ese boton se pone en color rojo y dice "cancelar sociedad" | quiero ver el boton y que cambie el estado |
| U02 | los vendedores ahora pueden poner productos destacados por un 5% de comision, pueden hacerlo sobre el producto y con el boton de "destacar producto", el monto sigue siendo el mismo pero en la ganancia se descuenta el 5% | ver el boton de destacado y la leyenda de que se le cobrara un 5% |
| U03 | en el subtotal de la venta se le cobra un 10% de costo de servicio | ver el total de la venta que seria la suma del subtotal mas el 10% |

### Cómo se verifican tus pedidos (propuesta, a confirmar)

Tus pedidos traen el contexto de negocio y los textos exactos de los botones, pero dejan abiertas cosas que el verificador necesita decidir. Esta es la interpretación propuesta. El modelo recibe solo tu texto; esta tabla es para el verificador.

| ID | Interpretación propuesta | Qué chequea el verificador |
| :--- | :--- | :--- |
| U01 | La app es de un solo vendedor (el usuario), así que "ser socio" es un estado de la app, guardado en la base. El pago de la suscripción no se modela. | Hay un botón "Volverse socio"; al apretarlo pasa a "Cancelar sociedad" en rojo; al apretarlo otra vez vuelve. El estado se mantiene al recargar la página |
| U02 | Cada producto del inventario tiene su botón "Destacar producto". Al destacarlo el precio no cambia, se muestra una leyenda con el 5% y la venta de ese producto registra la comisión. | El botón está en cada producto; al apretarlo aparece una leyenda que contiene "5%"; el precio de venta sigue igual |
| U03 | El total de la venta pasa a ser subtotal + 10%. Se muestran los dos, y lo que se guarda en la venta es el total con el 10%. | "Total" en pantalla = 1,1 × Σ cantidad × precio, y `sales.total` igual |
