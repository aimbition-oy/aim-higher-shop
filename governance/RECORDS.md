# What the shop stores

| Data | Where | Why | Who sees it | Until |
|---|---|---|---|---|
| Name, email, address | `people` | Delivering an order | The customer. The warehouse: name and address, while a parcel is on its way | The customer changes it |
| Preferred way to pay (invoice, card or MobilePay), customer number | `ways` | Remembering how the customer prefers to pay | The customer | The customer changes or removes it |
| Order number, customer number, amount, days | `orders` | The order, and the books | The customer. The warehouse: that the order exists | Not decided yet |
| Log: day, what happened, order number | Standard output | Finding faults | Whoever runs the shop | Set by whoever runs it |

Signing in is another service's job. The shop only checks its signature.
