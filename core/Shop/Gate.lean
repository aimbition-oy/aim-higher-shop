import Shop.Proofs
/-! The gate. It says which promises count (those of `Contracts.lean`) and about which code (the `step` that runs).
`make proofs` prints what they rest on: Lean's three standard axioms and nothing else. -/
namespace Shop.Gate

theorem template : Boundary.Kept policy step := Shop.kept
theorem shop : Promises step := Shop.promises

/-! And so, for the whole life of the shop: -/

/-- Whatever anybody asks, in any order: every parcel on its way has an address, and no order number is used twice. -/
theorem always_sound (h : List (Caller × Ask)) : policy.sound (Boundary.after step policy.start h) :=
  Boundary.always_sound template h

/-- However many requests somebody makes, they learn nothing about a customer the policy doesn't let them know about. -/
theorem never_learns (who : Nat) (h : List (Caller × Ask)) (w v : World) (same : policy.without who w = policy.without who v)
    (no : Boundary.nobodyMayKnow policy step who w h) : Boundary.answers step w h = Boundary.answers step v h :=
  Boundary.never_learns template who h w v same no

/-- The whole log, from the first line to the last, tells nothing personal about anybody. -/
theorem log_never_tells (who : Nat) (h : List (Caller × Ask)) (w v : World) (same : policy.without who w = policy.without who v) :
    Boundary.logged step w h = Boundary.logged step v h :=
  Boundary.log_never_tells template who h w v same

/-! The promises aren't empty: a shop where the policy forbids something, and one where the log could have told. -/
example : ¬ policy.mayKnow { people := [], orders := [], next := 1 } (.customer 2) ⟨0, .see 1⟩ 1 := by rintro (h | ⟨_, _, h, _⟩) <;> cases h
example : (step { people := [(1, ⟨"Anna", "anna@example.com", "Kotikatu 1"⟩)], orders := [⟨1, 1, 8490, 3, none⟩], next := 2 } (.customer 2) ⟨4, .see 1⟩).2.1 = .refused .unknown := by decide
example : (step { people := [(1, ⟨"Anna", "anna@example.com", "Kotikatu 1"⟩)], orders := [⟨1, 1, 8490, 3, none⟩], next := 2 } (.customer 1) ⟨4, .see 1⟩).2.1 = .order ⟨1, 1, 8490, 3, none⟩ := by decide

end Shop.Gate
