# Rust Ownership Checker Lab

By Aventure Cloud

An offline Python simulation of Rust ownership: move semantics, `clone()`,
the `Copy` trait for small plain-data types, `Drop` at scope exit, and
use-after-move detection with compiler-style error messages.

## Honest limits

- This is a Python simulation of Rust concepts, not compiled Rust. No Rust
  toolchain is used and no Rust code is compiled or run.
- The model covers one owner per value, move/clone/Copy/Drop, and
  pass-by-value. Borrowing (`&` / `&mut`) lives in the companion
  borrow-rules lab; lifetimes, traits, and generics are out of scope here.
- All data is fictional and offline. Standard library only.

## Run

```bash
python3 scripts/demo.py
python3 scripts/eval_gate.py
python3 -m pytest -q
```

## What to notice

- Assigning a `String` moves it; the old name becomes unusable.
- Assigning an `i32` copies it; both names stay usable.
- `clone()` is the explicit, visible deep copy.
- Scope exit drops values in reverse declaration order, exactly once.
