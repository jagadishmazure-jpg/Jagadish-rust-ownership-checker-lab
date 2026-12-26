import pytest

from rust_ownership_checker.core import (
    DoubleDropError, NotCopyError, OwnershipError, OwnershipTracker,
    UnknownBindingError, UseAfterMoveError,
)


def tracker():
    t = OwnershipTracker()
    t.declare("s1", "String", "hello")
    return t


def test_declare_and_use():
    assert tracker().use("s1") == "hello"


def test_move_transfers_ownership():
    t = tracker(); t.move("s1", "s2")
    assert t.use("s2") == "hello" and not t.is_alive("s1")


def test_use_after_move_is_rejected():
    t = tracker(); t.move("s1", "s2")
    with pytest.raises(UseAfterMoveError):
        t.use("s1")


def test_use_after_move_error_names_new_owner():
    t = tracker(); t.move("s1", "s2")
    with pytest.raises(UseAfterMoveError, match="s2"):
        t.use("s1")


def test_assign_moves_string():
    t = tracker(); t.assign("s1", "s2")
    assert t.use("s2") == "hello"
    with pytest.raises(UseAfterMoveError):
        t.use("s1")


def test_assign_copies_integer():
    t = OwnershipTracker(); t.declare("x", "i32", 5); t.assign("x", "y")
    assert t.use("x") == 5 and t.use("y") == 5


def test_copy_integer_keeps_both_alive():
    t = OwnershipTracker(); t.declare("x", "bool", True); t.copy("x", "y")
    assert t.is_alive("x") and t.is_alive("y")


def test_copy_string_is_rejected():
    t = tracker()
    with pytest.raises(NotCopyError):
        t.copy("s1", "s2")


def test_clone_string_keeps_both_alive():
    t = tracker(); t.clone("s1", "s2")
    assert t.use("s1") == "hello" and t.use("s2") == "hello"


def test_clone_vec_is_independent():
    t = OwnershipTracker(); t.declare("v1", "Vec", [1, 2]); t.clone("v1", "v2")
    t.use("v2").append(3)
    assert t.use("v1") == [1, 2]


def test_move_copy_type_is_rejected():
    t = OwnershipTracker(); t.declare("x", "i64", 7)
    with pytest.raises(OwnershipError):
        t.move("x", "y")


def test_pass_to_function_moves_string():
    t = tracker()
    assert t.pass_to_function("s1", "param") == "hello"
    with pytest.raises(UseAfterMoveError):
        t.use("s1")


def test_pass_to_function_copies_integer():
    t = OwnershipTracker(); t.declare("x", "u32", 9)
    assert t.pass_to_function("x") == 9 and t.use("x") == 9


def test_return_value_moves_back():
    t = tracker(); t.move("s1", "inside"); t.return_value("inside", "result")
    assert t.use("result") == "hello" and not t.is_alive("inside")


def test_drop_frees_value():
    t = tracker(); t.drop("s1")
    with pytest.raises(UseAfterMoveError):
        t.use("s1")


def test_double_drop_is_rejected():
    t = tracker(); t.drop("s1")
    with pytest.raises(DoubleDropError):
        t.drop("s1")


def test_drop_moved_value_is_rejected():
    t = tracker(); t.move("s1", "s2")
    with pytest.raises(OwnershipError):
        t.drop("s1")


def test_exit_scope_drops_in_reverse_order():
    t = OwnershipTracker()
    t.declare("a", "String", "a"); t.declare("b", "String", "b"); t.declare("c", "i32", 1)
    assert t.exit_scope() == ["c", "b", "a"]


def test_exit_scope_skips_moved_bindings():
    t = tracker(); t.declare("keep", "String", "k"); t.move("s1", "s2")
    dropped = t.exit_scope(["s1", "keep"])
    assert dropped == ["keep"] and t.is_alive("s2")


def test_unknown_binding_and_redeclare():
    t = tracker()
    with pytest.raises(UnknownBindingError):
        t.use("nope")
    with pytest.raises(OwnershipError):
        t.declare("s1", "String", "again")
