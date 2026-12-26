"""Demo: move, clone, Copy, and Drop in the ownership simulation."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rust_ownership_checker.core import OwnershipTracker, UseAfterMoveError


def main() -> None:
    t = OwnershipTracker()
    t.declare("s1", "String", "hello")
    t.move("s1", "s2")
    print("after move, s2 =", t.use("s2"))
    try:
        t.use("s1")
    except UseAfterMoveError as exc:
        print("use-after-move correctly rejected:", exc)
    t.clone("s2", "s3")
    print("after clone, s2 =", t.use("s2"), "| s3 =", t.use("s3"))
    t.declare("x", "i32", 5)
    t.assign("x", "y")
    print("Copy type: x =", t.use("x"), "| y =", t.use("y"))
    print("scope exit drops:", t.exit_scope())


if __name__ == "__main__":
    main()
