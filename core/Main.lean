import Shop.Core
/-! The core as a program: one request per line in, one result per line out, both JSON. It opens no file and no connection. -/
open Lean Shop

structure Call where
  world : World
  caller : Caller
  ask : Ask
  deriving FromJson

def reply (line : String) : Json :=
  match Json.parse line >>= fromJson? (α := Call) with
  | .error _ => Json.mkObj [("error", "the core didn't understand the request")]      -- never the text itself: it may be personal
  | .ok c =>
    let (world, answer, log) := step c.world c.caller c.ask
    Json.mkObj [("world", toJson world), ("answer", toJson answer), ("log", toJson log)]

partial def main : IO Unit := do
  let stdin ← IO.getStdin
  let stdout ← IO.getStdout
  let rec loop : IO Unit := do
    let line ← stdin.getLine
    if line.isEmpty then return
    stdout.putStrLn (reply line).compress
    stdout.flush
    loop
  loop
