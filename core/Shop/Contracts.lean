import Shop.Words
/-! What the shop promises. People read and approve this file; the code only gets on trunk with a proof of every line of it. -/
namespace Shop

/-- Blacked out: the details, what was paid, and the preferred way to pay, even that there is one. -/
def policy : Boundary.Policy shape where
  start := ⟨[], [], 1, []⟩
  sound w :=
    (∀ o ∈ w.orders, o.delivered = none → (detailsOf o.buyer w.people).isSome) ∧      -- a parcel on its way has an address
    (∀ o ∈ w.orders, ∀ d, o.delivered = some d → o.placed ≤ d) ∧                      -- nothing arrives before it's ordered
    (∀ o ∈ w.orders, o.number < w.next) ∧ (w.orders.map Order.number).Nodup ∧         -- an order number is used once
    (w.ways.map Prod.fst).Nodup                                                       -- a customer has one way to pay at most
  without who w := { w with
    people := w.people.map fun (p, d) => if p = who then (p, ⟨"", "", ""⟩) else (p, d)
    orders := w.orders.map fun o => if o.buyer = who then { o with total := 0 } else o
    ways := w.ways.filter (·.1 ≠ who) }
  blank a := match a.want with
    | .register _ => { a with want := .register ⟨"", "", ""⟩ }
    | .choose (some _) => { a with want := .choose (some .invoice) }                   -- which way is personal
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
    (step w (.customer p) ⟨day, .myData⟩).2.1 = .myData (detailsOf p w.people) (w.orders.filter (·.buyer = p)) (wayOf p w.ways)
  /-- A customer can choose, change and remove one preferred way to pay, which is invoice, card or MobilePay: choosing and changing -/
  choice_is_saved : ∀ (w : World) p day way,
    (step w (.customer p) ⟨day, .choose (some way)⟩).2.1 = .done ∧
    wayOf p (step w (.customer p) ⟨day, .choose (some way)⟩).1.ways = some way ∧
    ∀ q, q ≠ p → wayOf q (step w (.customer p) ⟨day, .choose (some way)⟩).1.ways = wayOf q w.ways
  /-- A customer can choose, change and remove one preferred way to pay, which is invoice, card or MobilePay: removing, also when there is nothing -/
  choice_is_removed : ∀ (w : World) p day,
    (step w (.customer p) ⟨day, .unchoose⟩).2.1 = .done ∧
    wayOf p (step w (.customer p) ⟨day, .unchoose⟩).1.ways = none ∧
    ∀ q, q ≠ p → wayOf q (step w (.customer p) ⟨day, .unchoose⟩).1.ways = wayOf q w.ways
  /-- Anything other than invoice, card or MobilePay is refused, and what was saved before stays -/
  no_other_way : ∀ w p day,
    step w (.customer p) ⟨day, .choose none⟩ = (w, .refused .noSuchWay, [⟨day, .refused, none⟩])
  /-- Only the customer sees their way to pay: whatever anybody else asks, the answer is the same whatever it is -/
  only_customer_sees_way : ∀ (w : World) (ways : List (Nat × Way)) p (c : Caller) (a : Ask), c ≠ .customer p →
    (∀ q, q ≠ p → wayOf q ways = wayOf q w.ways) →
    (step { w with ways := ways } c a).2.1 = (step w c a).2.1
  /-- The log may say that a choice was saved, but not which one and not whose -/
  log_of_a_choice : ∀ w p day way,
    (step w (.customer p) ⟨day, .choose (some way)⟩).2.2 = [⟨day, .choiceSaved, none⟩]
  /-- The log may say that a choice was removed, but not whose -/
  log_of_a_removal : ∀ w p day,
    (step w (.customer p) ⟨day, .unchoose⟩).2.2 = [⟨day, .choiceRemoved, none⟩]
  /-- The way to pay and the delivery address are independent: choosing and removing leave addresses and orders alone -/
  choice_leaves_the_rest : ∀ (w : World) p day (want : Want), (want = .unchoose ∨ ∃ way, want = .choose way) →
    (step w (.customer p) ⟨day, want⟩).1.people = w.people ∧
    (step w (.customer p) ⟨day, want⟩).1.orders = w.orders ∧
    (step w (.customer p) ⟨day, want⟩).1.next = w.next
  /-- The way to pay and the delivery address are independent: a new address leaves every choice alone -/
  address_leaves_the_choice : ∀ (w : World) p day d,
    (step w (.customer p) ⟨day, .register d⟩).1.ways = w.ways
  /-- Ordering works as it does today: the same order, answer and log whatever is chosen, and the choice stays -/
  ordering_ignores_the_choice : ∀ (w : World) (ways : List (Nat × Way)) p day total,
    (step { w with ways := ways } (.customer p) ⟨day, .order total⟩).1.people = (step w (.customer p) ⟨day, .order total⟩).1.people ∧
    (step { w with ways := ways } (.customer p) ⟨day, .order total⟩).1.orders = (step w (.customer p) ⟨day, .order total⟩).1.orders ∧
    (step { w with ways := ways } (.customer p) ⟨day, .order total⟩).1.next = (step w (.customer p) ⟨day, .order total⟩).1.next ∧
    (step { w with ways := ways } (.customer p) ⟨day, .order total⟩).1.ways = ways ∧
    (step { w with ways := ways } (.customer p) ⟨day, .order total⟩).2 = (step w (.customer p) ⟨day, .order total⟩).2

end Shop
