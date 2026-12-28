/-!
# The template every module follows

A module is one pure function, `step`: the world, a caller and what they ask for go in; the new world, an answer and log lines
come out. It writes to no disk and no network. Around it comes a `Policy`, short enough for people to read and approve, and five
proofs that `step` keeps it. A module without the proofs doesn't compile, so it can't be shipped.

What follows for the whole life of a system, for any number of requests, is proved once, at the end of this file.
-/

namespace Boundary

/-- The types that cross a module's boundary. -/
structure Shape where
  World : Type
  Caller : Type
  Ask : Type
  Answer : Type
  Line : Type
  Person : Type

abbrev Step (S : Shape) := S.World → S.Caller → S.Ask → S.World × S.Answer × List S.Line

/-- What people decide about a module. -/
structure Policy (S : Shape) where
  /-- The world on the first day. -/
  start : S.World
  /-- What is true at all times. -/
  sound : S.World → Prop
  /-- The world with everything personal about one person blacked out. -/
  without : S.Person → S.World → S.World
  /-- A request with everything personal blacked out. -/
  blank : S.Ask → S.Ask
  /-- Who may learn something about whom, and with which request. Everything else is forbidden. -/
  mayKnow : S.World → S.Caller → S.Ask → S.Person → Prop

/-- What a module has to prove. Two worlds that are equal `without who` differ in nothing but who's personal data,
so "the answers are equal" means: the answer gives nothing about them away. -/
structure Kept {S : Shape} (P : Policy S) (step : Step S) : Prop where
  sound_start : P.sound P.start
  sound_step : ∀ w c a, P.sound w → P.sound (step w c a).1
  /-- Personal data stays where it belongs: it never seeps into the rest of the world. -/
  contained : ∀ w v c a who, P.without who w = P.without who v → P.without who (step w c a).1 = P.without who (step v c a).1
  /-- Whoever the policy doesn't name learns nothing. -/
  secret : ∀ w v c a who, ¬ P.mayKnow w c a who → P.without who w = P.without who v → (step w c a).2.1 = (step v c a).2.1
  /-- The log tells nothing personal, neither what is stored nor what was just typed in. -/
  silent : ∀ w v c a b who, P.blank a = P.blank b → P.without who w = P.without who v → (step w c a).2.2 = (step v c b).2.2

/-! ## What follows, for any history -/

section
variable {S : Shape} {P : Policy S} {step : Step S}

/-- The world after a history of requests. -/
def after (step : Step S) : S.World → List (S.Caller × S.Ask) → S.World
  | w, [] => w
  | w, (c, a) :: rest => after step (step w c a).1 rest

/-- Every answer that a history gave. -/
def answers (step : Step S) : S.World → List (S.Caller × S.Ask) → List S.Answer
  | _, [] => []
  | w, (c, a) :: rest => (step w c a).2.1 :: answers step (step w c a).1 rest

/-- Everything that was logged. -/
def logged (step : Step S) : S.World → List (S.Caller × S.Ask) → List S.Line
  | _, [] => []
  | w, (c, a) :: rest => (step w c a).2.2 ++ logged step (step w c a).1 rest

/-- Nobody in this history was allowed to learn about `who`. -/
def nobodyMayKnow (P : Policy S) (step : Step S) (who : S.Person) : S.World → List (S.Caller × S.Ask) → Prop
  | _, [] => True
  | w, (c, a) :: rest => ¬ P.mayKnow w c a who ∧ nobodyMayKnow P step who (step w c a).1 rest

/-- What is true on the first day stays true, whatever is asked, by anybody, in any order. -/
theorem always_sound (k : Kept P step) (h : List (S.Caller × S.Ask)) : P.sound (after step P.start h) := by
  suffices ∀ w, P.sound w → P.sound (after step w h) from this _ k.sound_start
  induction h with
  | nil => exact fun _ s => s
  | cons x rest ih => exact fun w s => ih _ (k.sound_step w x.1 x.2 s)

/-- However many requests somebody makes, and however cleverly: without permission they learn nothing about `who`. -/
theorem never_learns (k : Kept P step) (who : S.Person) (h : List (S.Caller × S.Ask)) (w v : S.World)
    (same : P.without who w = P.without who v) (no : nobodyMayKnow P step who w h) : answers step w h = answers step v h := by
  induction h generalizing w v with
  | nil => rfl
  | cons x rest ih =>
    simp only [answers]
    rw [k.secret w v x.1 x.2 who no.1 same, ih _ _ (k.contained w v x.1 x.2 who same) no.2]

/-- Not even the whole log, read from the first line to the last, says anything personal about anybody. -/
theorem log_never_tells (k : Kept P step) (who : S.Person) (h : List (S.Caller × S.Ask)) (w v : S.World)
    (same : P.without who w = P.without who v) : logged step w h = logged step v h := by
  induction h generalizing w v with
  | nil => rfl
  | cons x rest ih =>
    simp only [logged]
    rw [k.silent w v x.1 x.2 x.2 who rfl same, ih _ _ (k.contained w v x.1 x.2 who same)]

end
end Boundary
