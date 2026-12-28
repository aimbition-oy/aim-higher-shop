import Shop.Words
/-! What the shop promises. People read and approve this file; the code only gets on trunk with a proof of every line of it. -/
namespace Shop

/-- Blacked out: the details, and what was paid. -/
def policy : Boundary.Policy shape where
  start := ⟨[], [], 1⟩
  sound w :=
    (∀ o ∈ w.orders, o.delivered = none → (detailsOf o.buyer w.people).isSome) ∧      -- a parcel on its way has an address
    (∀ o ∈ w.orders, ∀ d, o.delivered = some d → o.placed ≤ d) ∧                      -- nothing arrives before it's ordered
    (∀ o ∈ w.orders, o.number < w.next) ∧ (w.orders.map Order.number).Nodup           -- an order number is used once
  without who w := { w with
    people := w.people.map fun (p, d) => if p = who then (p, ⟨"", "", ""⟩) else (p, d)
    orders := w.orders.map fun o => if o.buyer = who then { o with total := 0 } else o }
  blank a := match a.want with
    | .register _ => { a with want := .register ⟨"", "", ""⟩ }
    | _ => a
  mayKnow w c a who :=
    c = .customer who ∨                                                                -- you, about yourself
    ∃ n o, c = .warehouse ∧ a.want = .label n ∧ orderNo n w.orders = some o ∧ o.buyer = who ∧ o.delivered = none
                                                                                       -- the warehouse, for a parcel on its way

/-- The rules of features/, one line each. -/
structure Promises (step : Boundary.Step shape) : Prop where
  /-- Only the buyer sees an order -/
  only_buyer_sees : ∀ w p day n o, orderNo n w.orders = some o → o.buyer ≠ p →
    (step w (.customer p) ⟨day, .see n⟩).2.1 = .refused .unknown
  /-- Only the buyer sees an order: not even that it exists -/
  no_hint : ∀ w p day n m o, orderNo n w.orders = some o → o.buyer ≠ p → orderNo m w.orders = none →
    (step w (.customer p) ⟨day, .see n⟩).2.1 = (step w (.customer p) ⟨day, .see m⟩).2.1
  /-- A parcel always has an address -/
  no_order_without_address : ∀ w p day total, detailsOf p w.people = none →
    step w (.customer p) ⟨day, .order total⟩ = (w, .refused .noAddress, [⟨day, .refused, none⟩])
  /-- The warehouse sees an address only while the parcel is on its way -/
  no_label_after_delivery : ∀ w day n o, orderNo n w.orders = some o → o.delivered ≠ none →
    (step w .warehouse ⟨day, .label n⟩).2.1 = .refused .notForYou
  /-- You can take your data with you -/
  all_my_data : ∀ w p day,
    (step w (.customer p) ⟨day, .myData⟩).2.1 = .myData (detailsOf p w.people) (w.orders.filter (·.buyer = p))

end Shop
