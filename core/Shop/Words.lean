import Boundary
import Lean.Data.Json
/-! The words of the shop: what is stored, who can ask for what, and what can come back.
Personal data has one type, `Details`, and one place, `World.people`. An order holds a customer number, never a name. -/
namespace Shop
open Lean (ToJson FromJson)

/-- Personal data. Nothing else in the shop may hold text about a person. -/
structure Details where
  name : String
  email : String
  address : String
  deriving DecidableEq, Repr, ToJson, FromJson

/-- Amounts in cents, days counted from the shop's first day. -/
structure Order where
  number : Nat
  buyer : Nat
  total : Nat
  placed : Nat
  delivered : Option Nat
  deriving DecidableEq, Repr, ToJson, FromJson

structure World where
  people : List (Nat × Details)
  orders : List Order
  next : Nat
  deriving DecidableEq, Repr, ToJson, FromJson

inductive Caller
  | customer (number : Nat)
  | warehouse
  deriving DecidableEq, Repr, ToJson, FromJson

inductive Want
  | register (details : Details)
  | order (total : Nat)
  | see (order : Nat)
  | myData
  | label (order : Nat)
  | delivered (order : Nat)
  deriving DecidableEq, Repr, ToJson, FromJson

structure Ask where
  day : Nat
  want : Want
  deriving DecidableEq, Repr, ToJson, FromJson

inductive Why
  | noAddress | unknown | notForYou
  deriving DecidableEq, Repr, ToJson, FromJson

inductive Answer
  | done
  | placed (order : Nat)
  | order (order : Order)
  | myData (details : Option Details) (orders : List Order)
  | label (name address : String)
  | refused (why : Why)
  deriving DecidableEq, Repr, ToJson, FromJson

inductive What
  | registered | placed | exported | labelled | delivered | refused
  deriving DecidableEq, Repr, ToJson, FromJson

/-- A log line has no field that could hold text, or a customer. -/
structure Line where
  day : Nat
  what : What
  order : Option Nat
  deriving DecidableEq, Repr, ToJson, FromJson

abbrev shape : Boundary.Shape := ⟨World, Caller, Ask, Answer, Line, Nat⟩

/-! ## Looking things up -/

def detailsOf (p : Nat) : List (Nat × Details) → Option Details
  | [] => none
  | (q, d) :: rest => if q = p then some d else detailsOf p rest

def orderNo (n : Nat) : List Order → Option Order
  | [] => none
  | o :: rest => if o.number = n then some o else orderNo n rest

end Shop
