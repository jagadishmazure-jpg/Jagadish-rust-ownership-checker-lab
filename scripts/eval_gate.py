"""Eval gate: assert the key ownership behaviours, print PASS."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rust_ownership_checker.core import (
    DoubleDropError, NotCopyError, OwnershipTracker, UseAfterMoveError,
)


def main() -> None:
    t = OwnershipTracker()
    t.declare("s1", "String", "hello")
    t.move("s1", "s2")
    assert t.use("s2") == "hello" and not t.is_alive("s1")
    try:
        t.use("s1"); raise AssertionError("use-after-move was not rejected")
    except UseAfterMoveError:
        pass
    try:
        t.copy("s2", "s3"); raise AssertionError("String copy was not rejected")
    except NotCopyError:
        pass
    t.clone("s2", "s3")
    assert t.is_alive("s2") and t.is_alive("s3")
    t.declare("x", "i32", 5); t.assign("x", "y")
    assert t.use("x") == 5 and t.use("y") == 5
    t.drop("s3")
    try:
        t.drop("s3"); raise AssertionError("double drop was not rejected")
    except DoubleDropError:
        pass
    print("PASS ownership-checker eval gate")


if __name__ == "__main__":
    main()
