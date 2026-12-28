import Shop.Words
/-! Every decision the shop makes. This is the code that runs, not a model of it. -/
namespace Shop

def store (p : Nat) (d : Details) (people : List (Nat × Details)) : List (Nat × Details) :=
  (p, d) :: people.filter (·.1 ≠ p)

def forget (p : Nat) (ways : List (Nat × Way)) : List (Nat × Way) :=
  ways.filter (·.1 ≠ p)

def prefer (p : Nat) (way : Way) (ways : List (Nat × Way)) : List (Nat × Way) :=
  (p, way) :: forget p ways

def deliver (n day : Nat) (orders : List Order) : List Order :=
  orders.map fun o => if o.number = n then { o with delivered := some day } else o

def step : Boundary.Step shape := fun w c a =>
  match c, a.want with
  | .customer p, .register d => ({ w with people := store p d w.people }, .done, [⟨a.day, .registered, none⟩])
  | .customer p, .order total =>
    if (detailsOf p w.people).isNone then (w, .refused .noAddress, [⟨a.day, .refused, none⟩])
    else ({ w with orders := ⟨w.next, p, total, a.day, none⟩ :: w.orders, next := w.next + 1 }, .placed w.next, [⟨a.day, .placed, some w.next⟩])
  | .customer p, .see n =>
    match orderNo n w.orders with
    | some o => if o.buyer = p then (w, .order o, []) else (w, .refused .unknown, [])
    | none => (w, .refused .unknown, [])
  | .customer p, .myData => (w, .myData (detailsOf p w.people) (w.orders.filter (·.buyer = p)) (wayOf p w.ways), [⟨a.day, .exported, none⟩])
  | .customer p, .choose way =>
    match way with
    | some way => ({ w with ways := prefer p way w.ways }, .done, [⟨a.day, .choiceSaved, none⟩])
    | none => (w, .refused .noSuchWay, [⟨a.day, .refused, none⟩])
  | .customer p, .unchoose => ({ w with ways := forget p w.ways }, .done, [⟨a.day, .choiceRemoved, none⟩])
  | .warehouse, .label n =>
    match orderNo n w.orders with
    | some o =>
      if o.delivered = none then
        match detailsOf o.buyer w.people with
        | some d => (w, .label d.name d.address, [⟨a.day, .labelled, some n⟩])
        | none => (w, .refused .noAddress, [⟨a.day, .refused, some n⟩])
      else (w, .refused .notForYou, [⟨a.day, .refused, some n⟩])
    | none => (w, .refused .unknown, [])
  | .warehouse, .delivered n =>
    match orderNo n w.orders with
    | some o =>
      if o.delivered = none ∧ o.placed ≤ a.day then ({ w with orders := deliver n a.day w.orders }, .done, [⟨a.day, .delivered, some n⟩])
      else (w, .refused .unknown, [⟨a.day, .refused, some n⟩])
    | none => (w, .refused .unknown, [])
  | _, _ => (w, .refused .notForYou, [⟨a.day, .refused, none⟩])

end Shop
