# Data

Made by `walksaver extract` from files published by Rodrigo Furlan de Assis, [Mendeley Data, V1](https://doi.org/10.17632/pf2w725pw3.1), CC BY 4.0.

| File | One row is | Source files |
|---|---|---|
| `picks.csv.gz` | pairs of one item taken from one shelf for one order, in pick list order | `Picking_Wave.csv`, `Customer_Order.csv` |
| `shelves.csv` | one shelf slot; `used` is 1 if anything was picked there | `Storage_Location.csv` |

Changes made:

- Each picked pair is tied to an order line on the same cart with the same item and size. 201,812 of 215,192 pairs could be tied. The rest have order 0 and stay together on their cart.
- Order sizes above 20 had lost their decimal point, so 105 became 10.5.
- `shelf` is empty for 23,609 pairs picked in areas that are not on the shelf map.
- `planned_at` is when the last order on the cart was created.
- Customer codes and operator names were left out.
