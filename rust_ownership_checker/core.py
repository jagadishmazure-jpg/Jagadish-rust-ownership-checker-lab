"""Offline Python simulation of Rust ownership: move, clone, Copy, and Drop.

This is a teaching model only. It is not compiled Rust and it does not run
the Rust borrow checker. It mirrors the rules in small, testable Python so a
learner can see *why* use-after-move is rejected before writing real Rust.
"""
from __future__ import annotations

from dataclasses import dataclass, field


class OwnershipError(Exception):
    """Base error for every ownership rule violation in this simulation."""


class UseAfterMoveError(OwnershipError):
    """Raised when a moved-from or dropped binding is used again."""


class UnknownBindingError(OwnershipError):
    """Raised when a name was never declared (or already left scope)."""


class NotCopyError(OwnershipError):
    """Raised when copy semantics are requested for a non-Copy type."""


class DoubleDropError(OwnershipError):
    """Raised when Drop would run twice for the same value."""


# Types that are Copy in Rust: small, plain-data values with no heap ownership.
COPY_TYPES = frozenset({"i32", "i64", "u32", "u64", "f64", "bool", "char", "usize"})
# Types that own heap data and therefore move by default.
MOVE_TYPES = frozenset({"String", "Vec", "Box", "HashMap"})


@dataclass
class Binding:
    name: str
    type_name: str
    payload: object
    alive: bool = True
    moved_to: str | None = None
    dropped: bool = False

    @property
    def is_copy(self) -> bool:
        return self.type_name in COPY_TYPES


@dataclass
class OwnershipTracker:
    """Track bindings the way the Rust compiler tracks owners.

    One value, one owner at a time. Assigning a heap-owning value moves it;
    the old binding becomes unusable. Copy types duplicate instead. Clone
    makes an explicit deep copy. Drop frees the value exactly once, at the
    end of its scope, in reverse declaration order.
    """

    bindings: dict[str, Binding] = field(default_factory=dict)
    declaration_order: list[str] = field(default_factory=list)
    drop_log: list[str] = field(default_factory=list)

    # -- declaration -----------------------------------------------------
    def declare(self, name: str, type_name: str, payload: object) -> Binding:
        if name in self.bindings and self.bindings[name].alive:
            raise OwnershipError(f"{name!r} is already declared and alive; shadow or rename it")
        if type_name not in COPY_TYPES and type_name not in MOVE_TYPES:
            raise OwnershipError(f"unknown simulated type {type_name!r}")
        binding = Binding(name=name, type_name=type_name, payload=payload)
        self.bindings[name] = binding
        self.declaration_order.append(name)
        return binding

    def _get(self, name: str) -> Binding:
        try:
            return self.bindings[name]
        except KeyError:
            raise UnknownBindingError(f"{name!r} was never declared") from None

    def _require_alive(self, name: str) -> Binding:
        binding = self._get(name)
        if binding.dropped:
            raise UseAfterMoveError(f"{name!r} was dropped; the value no longer exists")
        if not binding.alive:
            raise UseAfterMoveError(
                f"{name!r} was moved to {binding.moved_to!r}; use {binding.moved_to!r} instead"
            )
        return binding

    # -- use -------------------------------------------------------------
    def use(self, name: str) -> object:
        """Read a binding. This is where use-after-move is caught."""
        return self._require_alive(name).payload

    def is_alive(self, name: str) -> bool:
        binding = self.bindings.get(name)
        return bool(binding and binding.alive and not binding.dropped)

    # -- move / copy / clone --------------------------------------------
    def assign(self, src: str, dst: str) -> Binding:
        """Rust `let dst = src;` — moves heap types, copies Copy types."""
        binding = self._require_alive(src)
        if binding.is_copy:
            return self.declare(dst, binding.type_name, binding.payload)
        return self.move(src, dst)

    def move(self, src: str, dst: str) -> Binding:
        binding = self._require_alive(src)
        if binding.is_copy:
            raise OwnershipError(f"{src!r} is Copy ({binding.type_name}); assignment copies it, it cannot move")
        payload, type_name = binding.payload, binding.type_name
        binding.alive = False
        binding.moved_to = dst
        binding.payload = None
        return self.declare(dst, type_name, payload)

    def copy(self, src: str, dst: str) -> Binding:
        binding = self._require_alive(src)
        if not binding.is_copy:
            raise NotCopyError(
                f"{src!r} is {binding.type_name}, which owns heap data and is not Copy; "
                "use clone() for an explicit deep copy or move it"
            )
        return self.declare(dst, binding.type_name, binding.payload)

    def clone(self, src: str, dst: str) -> Binding:
        """Rust `let dst = src.clone();` — explicit, possibly expensive, deep copy."""
        binding = self._require_alive(src)
        payload = binding.payload
        if isinstance(payload, list):
            payload = list(payload)
        elif isinstance(payload, dict):
            payload = dict(payload)
        return self.declare(dst, binding.type_name, payload)

    def pass_to_function(self, src: str, parameter: str = "parameter") -> object:
        """Passing by value moves heap types into the function, like assignment."""
        binding = self._require_alive(src)
        if binding.is_copy:
            return binding.payload
        moved = self.move(src, parameter)
        return moved.payload

    def return_value(self, src: str, dst: str) -> Binding:
        """Returning a value moves ownership back to the caller."""
        return self.move(src, dst)

    # -- drop / scope -----------------------------------------------------
    def drop(self, name: str) -> None:
        binding = self._get(name)
        if binding.dropped:
            raise DoubleDropError(f"{name!r} was already dropped; Drop runs exactly once")
        if not binding.alive:
            raise OwnershipError(f"{name!r} was moved to {binding.moved_to!r}; the new owner drops it")
        binding.alive = False
        binding.dropped = True
        binding.payload = None
        self.drop_log.append(name)

    def exit_scope(self, names: list[str] | None = None) -> list[str]:
        """Drop still-alive bindings in reverse declaration order, as Rust does."""
        scope = names if names is not None else list(self.declaration_order)
        dropped_now: list[str] = []
        for name in reversed(scope):
            if self.is_alive(name):
                self.drop(name)
                dropped_now.append(name)
        return dropped_now
