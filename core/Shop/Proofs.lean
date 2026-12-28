import Shop.Contracts
import Shop.Core
/-! Why the core keeps its promises. Lean's kernel checks every step; nobody has to read this file. -/
namespace Shop

/-! ## Blacking out and looking things up -/

abbrev hideP (who : Nat) := fun ((p, d) : Nat × Details) => if p = who then (p, (⟨"", "", ""⟩ : Details)) else (p, d)
abbrev hideO (who : Nat) := fun (o : Order) => if o.buyer = who then { o with total := 0 } else o

theorem details_hidden (who p) : ∀ l, detailsOf p (l.map (hideP who)) = if p = who then (detailsOf p l).map (fun _ => ⟨"", "", ""⟩) else detailsOf p l
  | [] => by simp [detailsOf]
  | (q, d) :: rest => by
    have ih := details_hidden who p rest
    simp only [List.map_cons]
    by_cases hq : q = who
    · subst hq
      by_cases hp : q = p
      · subst hp; simp [detailsOf]
      · simp [detailsOf, hp, Ne.symm hp] at ih ⊢; exact ih
    · by_cases hp : q = p
      · subst hp; simp [detailsOf, hq]
      · simp [detailsOf, hq, hp]; exact ih

theorem order_hidden (who n) : ∀ l, orderNo n (l.map (hideO who)) = (orderNo n l).map (hideO who)
  | [] => rfl
  | o :: rest => by
    have ih := order_hidden who n rest
    have hn : (hideO who o).number = o.number := by unfold hideO; split <;> rfl
    simp only [List.map_cons, orderNo, hn]
    split <;> simp_all

theorem details_same {who p l m} (h : l.map (hideP who) = m.map (hideP who)) : (detailsOf p l).isSome = (detailsOf p m).isSome := by
  have := congrArg (detailsOf p) h
  rw [details_hidden, details_hidden] at this
  split at this
  · have := congrArg Option.isSome this; simpa using this
  · rw [this]

theorem details_eq {who p l m} (h : l.map (hideP who) = m.map (hideP who)) (n : p ≠ who) : detailsOf p l = detailsOf p m := by
  have := congrArg (detailsOf p) h
  simpa [details_hidden, n] using this

theorem order_same {who n l m} (h : l.map (hideO who) = m.map (hideO who)) : (orderNo n l).map (hideO who) = (orderNo n m).map (hideO who) := by
  have := congrArg (orderNo n) h
  simpa [order_hidden] using this

theorem hideO_fields {who} {o q : Order} (h : hideO who o = hideO who q) :
    o.number = q.number ∧ o.buyer = q.buyer ∧ o.placed = q.placed ∧ o.delivered = q.delivered ∧ (o.buyer ≠ who → o = q) := by
  cases o; cases q; unfold hideO at h; split at h <;> split at h <;> simp_all

theorem mine_same {who p : Nat} (n : p ≠ who) : ∀ l : List Order, (l.map (hideO who)).filter (fun o => decide (o.buyer = p)) = l.filter (fun o => decide (o.buyer = p))
  | [] => rfl
  | o :: rest => by
    have ih := mine_same n rest
    by_cases hb : o.buyer = who
    · have : (hideO who o).buyer ≠ p := by simp [hideO, hb]; exact fun h => n h.symm
      have h2 : o.buyer ≠ p := by rw [hb]; exact fun h => n h.symm
      simp [this, h2, ih]
    · have : hideO who o = o := by simp [hideO, hb]
      simp [List.filter_cons, this, ih]

theorem mine_eq {who p : Nat} {l m : List Order} (h : l.map (hideO who) = m.map (hideO who)) (n : p ≠ who) :
    l.filter (fun o => decide (o.buyer = p)) = m.filter (fun o => decide (o.buyer = p)) := by
  rw [← mine_same n l, ← mine_same n m, h]

theorem store_same {who p} (d : Details) {l m} (h : l.map (hideP who) = m.map (hideP who)) : (store p d l).map (hideP who) = (store p d m).map (hideP who) := by
  have key : ∀ l : List (Nat × Details), (l.filter (·.1 ≠ p)).map (hideP who) = (l.map (hideP who)).filter (·.1 ≠ p) := by
    intro l; rw [List.filter_map]; congr 1; apply List.filter_congr; intro x _
    obtain ⟨q, e⟩ := x; simp only [Function.comp, hideP]; split <;> rfl
  simp only [store, List.map_cons, key, h]

theorem deliver_same {who n day} {l m} (h : l.map (hideO who) = m.map (hideO who)) :
    (deliver n day l).map (hideO who) = (deliver n day m).map (hideO who) := by
  have key : ∀ l : List Order, (deliver n day l).map (hideO who) = deliver n day (l.map (hideO who)) := by
    intro l; simp only [deliver, List.map_map]; apply List.map_congr_left; intro o _
    simp only [Function.comp, hideO]; split <;> split <;> simp_all
  rw [key, key, h]

theorem details_store_same (p d l) : detailsOf p (store p d l) = some d := by simp [store, detailsOf]

theorem details_filter {p q} (n : q ≠ p) : ∀ l, detailsOf q (l.filter (·.1 ≠ p)) = detailsOf q l
  | [] => rfl
  | (r, e) :: rest => by
    have ih := details_filter n rest
    by_cases h : r = p
    · subst h; simp [detailsOf, Ne.symm n]; simpa using ih
    · simp [h, detailsOf]; split <;> simp_all

theorem details_store_other {p q d l} (n : q ≠ p) : detailsOf q (store p d l) = detailsOf q l := by
  simp only [store, detailsOf, Ne.symm n, if_false]; exact details_filter n l

theorem orderNo_mem {n} : ∀ {l o}, orderNo n l = some o → o ∈ l ∧ o.number = n
  | [], _, h => by simp [orderNo] at h
  | q :: rest, o, h => by
    simp only [orderNo] at h
    split at h
    · cases h; exact ⟨List.mem_cons_self, by assumption⟩
    · exact ⟨List.mem_cons_of_mem _ (orderNo_mem h).1, (orderNo_mem h).2⟩

/-! ## Ways to pay -/

theorem way_forget_self (p) : ∀ l, wayOf p (forget p l) = none
  | [] => rfl
  | (q, x) :: rest => by
    have ih := way_forget_self p rest
    unfold forget at ih ⊢
    by_cases h : q = p
    · rw [List.filter_cons_of_neg (by simp [h])]; exact ih
    · rw [List.filter_cons_of_pos (by simp [h])]; simp only [wayOf, if_neg h]; exact ih

theorem way_forget_other {p q} (n : q ≠ p) : ∀ l, wayOf q (forget p l) = wayOf q l
  | [] => rfl
  | (r, x) :: rest => by
    have ih := way_forget_other n rest
    unfold forget at ih ⊢
    by_cases h : r = p
    · rw [List.filter_cons_of_neg (by simp [h])]; simp only [wayOf, h, if_neg (Ne.symm n)]; exact ih
    · rw [List.filter_cons_of_pos (by simp [h])]; simp only [wayOf]; rw [ih]

theorem way_prefer_other {p q} (n : q ≠ p) (way l) : wayOf q (prefer p way l) = wayOf q l := by
  simp only [prefer, wayOf, if_neg (Ne.symm n)]; exact way_forget_other n l

theorem forget_once {p l} (h : (l.map Prod.fst).Nodup) : ((forget p l).map Prod.fst).Nodup :=
  List.Pairwise.sublist (List.filter_sublist.map Prod.fst) h

theorem prefer_once {p way l} (h : (l.map Prod.fst).Nodup) : ((prefer p way l).map Prod.fst).Nodup := by
  refine List.nodup_cons.2 ⟨fun hm => ?_, forget_once h⟩
  obtain ⟨x, hx, e⟩ := List.mem_map.1 hm
  have := (List.mem_filter.1 hx).2
  simp [e] at this

theorem forget_same {who p l m} (h : forget who l = forget who m) : forget who (forget p l) = forget who (forget p m) := by
  have key : ∀ l, forget who (forget p l) = forget p (forget who l) := by
    intro l; simp only [forget, List.filter_filter]; exact List.filter_congr (fun _ _ => Bool.and_comm _ _)
  rw [key, key, h]

theorem prefer_same {who p l m} (way : Way) (h : forget who l = forget who m) : forget who (prefer p way l) = forget who (prefer p way m) := by
  have := forget_same (p := p) h
  unfold forget at this
  unfold prefer forget
  simp only [List.filter_cons, this]

theorem way_eq {who p l m} (h : forget who l = forget who m) (n : p ≠ who) : wayOf p l = wayOf p m := by
  rw [← way_forget_other n l, ← way_forget_other n m, h]

/-! ## Two worlds that differ only in one person's data -/

theorem apart {who} {w v : World} (h : policy.without who w = policy.without who v) :
    w.people.map (hideP who) = v.people.map (hideP who) ∧ w.orders.map (hideO who) = v.orders.map (hideO who) ∧ w.next = v.next ∧
    forget who w.ways = forget who v.ways := by
  simpa [policy, forget, World.mk.injEq] using h

theorem together {who} {w v : World} (h1 : w.people.map (hideP who) = v.people.map (hideP who))
    (h2 : w.orders.map (hideO who) = v.orders.map (hideO who)) (h3 : w.next = v.next) (h4 : forget who w.ways = forget who v.ways) :
    policy.without who w = policy.without who v := by
  simp only [forget, ne_eq, decide_not] at h4
  simpa [policy, World.mk.injEq] using ⟨h1, h2, h3, h4⟩

/-- An order found in one world is found in the other, and is the same but for what its buyer paid. -/
theorem found {who n} {w v : World} (h : policy.without who w = policy.without who v) :
    (orderNo n w.orders = none ∧ orderNo n v.orders = none) ∨
    ∃ o q, orderNo n w.orders = some o ∧ orderNo n v.orders = some q ∧ o.buyer = q.buyer ∧ o.placed = q.placed ∧ o.delivered = q.delivered ∧ (o.buyer ≠ who → o = q) := by
  have := order_same (n := n) (apart h).2.1
  cases h1 : orderNo n w.orders <;> cases h2 : orderNo n v.orders <;> simp_all
  have := hideO_fields this; simp_all

/-! ## The five proofs of the template -/

theorem sound_step (w c a) (s : policy.sound w) : policy.sound (step w c a).1 := by
  obtain ⟨s1, s2, s3, s4, s5⟩ := s
  obtain ⟨day, want⟩ := a
  cases c <;> cases want <;> simp only [step] <;> (try exact ⟨s1, s2, s3, s4, s5⟩)
  case customer.choose p way =>
    cases way
    · exact ⟨s1, s2, s3, s4, s5⟩
    · exact ⟨s1, s2, s3, s4, prefer_once s5⟩
  case customer.unchoose p => exact ⟨s1, s2, s3, s4, forget_once s5⟩
  case customer.register p d =>
    refine ⟨fun o ho hd => ?_, s2, s3, s4, s5⟩
    by_cases h : o.buyer = p
    · simp [h, details_store_same]
    · show (detailsOf o.buyer (store p d w.people)).isSome
      rw [details_store_other h]; exact s1 o ho hd
  case customer.order p total =>
    split
    · exact ⟨s1, s2, s3, s4, s5⟩
    · rename_i hs
      refine ⟨?_, ?_, ?_, ?_, s5⟩
      · intro o ho hd
        rcases List.mem_cons.1 ho with rfl | ho
        · show (detailsOf p w.people).isSome
          cases h : detailsOf p w.people <;> simp_all
        · exact s1 o ho hd
      · intro o ho d hd
        rcases List.mem_cons.1 ho with rfl | ho
        · cases hd
        · exact s2 o ho d hd
      · intro o ho
        rcases List.mem_cons.1 ho with rfl | ho
        · exact Nat.lt_succ_self _
        · exact Nat.lt_succ_of_lt (s3 o ho)
      · show ((w.next :: w.orders.map Order.number)).Nodup
        refine List.nodup_cons.2 ⟨fun hm => ?_, s4⟩
        obtain ⟨o, ho, e⟩ := List.mem_map.1 hm
        exact absurd (s3 o ho) (by omega)
  case customer.see p n => split <;> (try split) <;> exact ⟨s1, s2, s3, s4, s5⟩
  case warehouse.label n => split <;> (try split) <;> (try split) <;> exact ⟨s1, s2, s3, s4, s5⟩
  case warehouse.delivered n =>
    split
    · rename_i o hf
      split
      · rename_i ok
        have back : ∀ q ∈ deliver n day w.orders, ∃ o' ∈ w.orders, q.number = o'.number ∧ q.buyer = o'.buyer ∧ q.placed = o'.placed ∧
            (q.delivered = o'.delivered ∨ (o'.number = n ∧ q.delivered = some day)) := by
          intro q hq
          obtain ⟨o', ho', e⟩ := List.mem_map.1 hq
          refine ⟨o', ho', ?_⟩
          subst e; split <;> simp_all
        have one : ∀ o' ∈ w.orders, o'.number = n → o' = o := by
          intro o' ho' e
          have ⟨hm, hn⟩ := orderNo_mem hf
          have inj : ∀ l : List Order, (l.map Order.number).Nodup → ∀ x ∈ l, ∀ y ∈ l, x.number = y.number → x = y := by
            intro l
            induction l with
            | nil => intro _ x hx; cases hx
            | cons z rest ih =>
              intro nd x hx y hy e
              have nd' := List.nodup_cons.1 nd
              rcases List.mem_cons.1 hx with rfl | hx <;> rcases List.mem_cons.1 hy with rfl | hy
              · rfl
              · exact absurd (List.mem_map.2 ⟨y, hy, e.symm⟩) nd'.1
              · exact absurd (show _ ∈ List.map Order.number rest from List.mem_map.2 ⟨x, by assumption, e⟩) nd'.1
              · exact ih nd'.2 x hx y hy e
          exact inj _ s4 o' ho' o hm (by rw [e, hn])
        refine ⟨?_, ?_, ?_, ?_, s5⟩
        · intro q hq hd
          obtain ⟨o', ho', _, hb, _, h | h⟩ := back q hq
          · show (detailsOf q.buyer w.people).isSome
            rw [hb]; exact s1 o' ho' (h ▸ hd)
          · rw [h.2] at hd; cases hd
        · intro q hq d hd
          obtain ⟨o', ho', _, _, hp, h | h⟩ := back q hq
          · rw [hp]; exact s2 o' ho' d (h ▸ hd)
          · rw [h.2] at hd; cases hd
            rw [hp, one o' ho' h.1]; exact ok.2
        · intro q hq
          obtain ⟨o', ho', hn, _⟩ := back q hq
          show q.number < w.next
          rw [hn]; exact s3 o' ho'
        · show ((deliver n day w.orders).map Order.number).Nodup
          have : (deliver n day w.orders).map Order.number = w.orders.map Order.number := by
            simp only [deliver, List.map_map]; apply List.map_congr_left; intro x _; simp only [Function.comp]; split <;> rfl
          rw [this]; exact s4
      · exact ⟨s1, s2, s3, s4, s5⟩
    · exact ⟨s1, s2, s3, s4, s5⟩

theorem contained (w v : World) (c a who) (h : policy.without who w = policy.without who v) :
    policy.without who (step w c a).1 = policy.without who (step v c a).1 := by
  obtain ⟨hp, ho, hn, hw⟩ := apart h
  obtain ⟨day, want⟩ := a
  cases c <;> cases want <;> simp only [step] <;> (try exact h)
  case customer.choose p way =>
    cases way
    · exact h
    · exact together hp ho hn (prefer_same _ hw)
  case customer.unchoose p => exact together hp ho hn (forget_same hw)
  case customer.register p d => exact together (store_same d hp) ho hn hw
  case customer.order p total =>
    have := details_same (p := p) hp
    cases h1 : detailsOf p w.people <;> cases h2 : detailsOf p v.people <;> simp_all
    exact together hp (by simp [ho]) (by simp) hw
  case customer.see p n =>
    rcases found (n := n) h with ⟨h1, h2⟩ | ⟨o, q, h1, h2, hb, -⟩ <;> simp only [h1, h2]
    · exact h
    · split <;> split <;> exact h
  case warehouse.label n =>
    rcases found (n := n) h with ⟨h1, h2⟩ | ⟨o, q, h1, h2, hb, -⟩ <;> simp only [h1, h2]
    · exact h
    · split <;> split <;> (try split) <;> (try split) <;> exact h
  case warehouse.delivered n =>
    rcases found (n := n) h with ⟨h1, h2⟩ | ⟨o, q, h1, h2, hb, hpl, hd, -⟩ <;> simp only [h1, h2]
    · exact h
    · rw [hd, hpl]; split
      · exact together hp (deliver_same ho) hn hw
      · exact h

theorem secret (w v : World) (c a who) (no : ¬ policy.mayKnow w c a who) (h : policy.without who w = policy.without who v) :
    (step w c a).2.1 = (step v c a).2.1 := by
  obtain ⟨hp, ho, hn, hw⟩ := apart h
  obtain ⟨day, want⟩ := a
  cases c with
  | customer p =>
    have n : p ≠ who := fun e => no (.inl (by rw [e]))
    cases want <;> simp only [step]
    case order total =>
      rw [details_eq hp n]; split <;> simp [hn]
    case see k =>
      rcases found (n := k) h with ⟨h1, h2⟩ | ⟨o, q, h1, h2, hb, -, -, he⟩ <;> simp only [h1, h2]
      by_cases e : o.buyer = p
      · have : o = q := he (e ▸ n)
        subst this; simp [e]
      · simp [e, hb ▸ e]
    case myData => rw [details_eq hp n, mine_eq ho n, way_eq hw n]
    case choose way => cases way <;> rfl
  | warehouse =>
    cases want <;> simp only [step]
    case label k =>
      rcases found (n := k) h with ⟨h1, h2⟩ | ⟨o, q, h1, h2, hb, -, hd, he⟩ <;> simp only [h1, h2]
      rw [← hd]
      by_cases e : o.delivered = none
      · have nb : o.buyer ≠ who := fun b => no (.inr ⟨k, o, rfl, rfl, h1, b, e⟩)
        simp only [e, if_true]
        rw [← hb, details_eq hp nb]; split <;> rfl
      · simp [e]
    case delivered k =>
      rcases found (n := k) h with ⟨h1, h2⟩ | ⟨o, q, h1, h2, hb, hpl, hd, -⟩ <;> simp only [h1, h2]
      rw [hd, hpl]; split <;> rfl

theorem silent (w v : World) (c a b who) (hab : policy.blank a = policy.blank b) (h : policy.without who w = policy.without who v) :
    (step w c a).2.2 = (step v c b).2.2 := by
  obtain ⟨hp, ho, hn, -⟩ := apart h
  obtain ⟨day, want⟩ := a
  obtain ⟨day', want'⟩ := b
  have eq : (∃ d e, want = .register d ∧ want' = .register e ∧ day = day') ∨
      (∃ x y, want = .choose (some x) ∧ want' = .choose (some y) ∧ day = day') ∨ (want = want' ∧ day = day') := by
    rcases want with d | t | k | _ | (_ | x) | _ | k | k <;> rcases want' with e | t' | k' | _ | (_ | y) | _ | k' | k' <;>
      simp [policy] at hab <;> simp [hab]
  rcases eq with ⟨d, e, rfl, rfl, rfl⟩ | ⟨x, y, rfl, rfl, rfl⟩ | ⟨rfl, rfl⟩
  · cases c <;> rfl
  · cases c <;> rfl
  · cases c <;> cases want <;> simp only [step] <;> (try rfl)
    case customer.choose p way => cases way <;> rfl
    case customer.order p total =>
      have := details_same (p := p) hp
      cases h1 : detailsOf p w.people <;> cases h2 : detailsOf p v.people <;> simp_all
    case customer.see p n =>
      rcases found (n := n) h with ⟨h1, h2⟩ | ⟨o, q, h1, h2, hb, -⟩ <;> simp only [h1, h2]
      split <;> split <;> rfl
    case warehouse.label n =>
      rcases found (n := n) h with ⟨h1, h2⟩ | ⟨o, q, h1, h2, hb, -, hd, -⟩ <;> simp only [h1, h2]
      rw [← hd, ← hb]
      have := details_same (p := o.buyer) hp
      cases h3 : detailsOf o.buyer w.people <;> cases h4 : detailsOf o.buyer v.people <;> simp_all <;> split <;> rfl
    case warehouse.delivered n =>
      rcases found (n := n) h with ⟨h1, h2⟩ | ⟨o, q, h1, h2, hb, hpl, hd, -⟩ <;> simp only [h1, h2]
      rw [hd, hpl]; split <;> rfl

theorem kept : Boundary.Kept policy step where
  sound_start := by simp [policy]
  sound_step := sound_step
  contained := contained
  secret := secret
  silent := silent

/-! ## The shop's own promises -/

theorem promises : Promises step where
  only_buyer_sees w p day n o h hb := by simp [step, h, hb]
  no_hint w p day n m o h hb hm := by simp [step, h, hb, hm]
  no_order_without_address w p day total h := by simp [step, h]
  no_label_after_delivery w day n o h hd := by simp [step, h, hd]
  all_my_data w p day := by simp [step]
  choice_is_saved w p day way :=
    ⟨rfl, by simp [step, prefer, wayOf], fun _ n => way_prefer_other n way w.ways⟩
  choice_is_removed w p day :=
    ⟨rfl, way_forget_self p w.ways, fun _ n => way_forget_other n w.ways⟩
  no_other_way _ _ _ := rfl
  only_customer_sees_way w ways p c a hc hw := by
    obtain ⟨day, want⟩ := a
    cases c <;> cases want <;> simp only [step]
    case customer.myData q => rw [hw q (fun e => hc (by rw [e]))]
    case customer.choose q way => cases way <;> rfl
    case customer.order q total => split <;> rfl
    case customer.see q n => split <;> (try split) <;> rfl
    case warehouse.label n => split <;> (try split) <;> (try split) <;> rfl
    case warehouse.delivered n => split <;> (try split) <;> rfl
  log_of_a_choice _ _ _ _ := rfl
  log_of_a_removal _ _ _ := rfl
  choice_leaves_the_rest w p day want h := by
    rcases h with rfl | ⟨way, rfl⟩
    · exact ⟨rfl, rfl, rfl⟩
    · cases way <;> exact ⟨rfl, rfl, rfl⟩
  address_leaves_the_choice _ _ _ _ := rfl
  ordering_ignores_the_choice w ways p day total := by
    simp only [step]; split <;> exact ⟨rfl, rfl, rfl, rfl, rfl⟩

end Shop
