from __future__ import annotations
from typing import (
    Any, Generic, Iterable, Iterator, List, MutableMapping, Optional,
    Tuple, TypeVar, Union, overload, cast, Callable
)

V = TypeVar("V")
IndexOrKey = Union[int, str]
_KV = Tuple[str, V]
_SENTINEL = object()


class MyOrderedDict(Generic[V]):
    """
    Ordered mapping powered by:
      - _dict: {key -> value}
      - _key_list: [key0, key1, ...] for order
    Does NOT inherit from dict.
    """

    __slots__ = ("_dict", "_key_list")

    # ---------- init ----------
    def __init__(
        self,
        init: Optional[Union[MutableMapping[str, V], Iterable[Tuple[str, V]]]] = None,
        **kwargs: V
    ) -> None:
        self._dict: dict[str, V] = {}
        self._key_list: List[str] = []
        if init is not None:
            self.update(init)
        if kwargs:
            self.update(kwargs)

    # ---------- dunder / basic ----------
    def __len__(self) -> int:
        return len(self._key_list)

    def __repr__(self) -> str:
        body = ", ".join(f"{k!r}: {self._dict[k]!r}" for k in self._key_list)
        return f"MyOrderedDict({{{body}}})"

    def __iter__(self) -> Iterator[str]:
        """Iterate keys in order."""
        return iter(self._key_list)

    def __contains__(self, key: str) -> bool:
        """Enable `key in obj`."""
        return key in self._dict

    def __getitem__(self, k: IndexOrKey) -> V:
        if isinstance(k, int):
            return self._dict[self._key_at(k)]
        if isinstance(k, str):
            return self._dict[k]
        raise TypeError("expects int or str")

    def __setitem__(self, k: IndexOrKey, v: V) -> None:
        self.set(k, v)

    def __delitem__(self, k: IndexOrKey) -> None:
        self.pop(k)

    # ---------- internal helpers ----------
    def _key_at(self, index: int) -> str:
        n = len(self._key_list)
        if index < 0:
            index += n
        if not (0 <= index < n):
            raise IndexError(index)
        return self._key_list[index]

    def _ensure_key_exists(self, key: str) -> None:
        if key not in self._dict:
            raise KeyError(key)

    # ---------- public API: get / set / update / insert / pop ----------
    @overload
    def get(self, k: IndexOrKey) -> Optional[V]: ...
    @overload
    def get(self, k: IndexOrKey, default: V) -> V: ...
    def get(self, k: IndexOrKey, default: Any = _SENTINEL) -> Any:
        if isinstance(k, int):
            try:
                key = self._key_at(k)
            except IndexError:
                if default is _SENTINEL:
                    return None
                return default
        elif isinstance(k, str):
            key = k
        else:
            raise TypeError("get() expects int or str")

        if default is _SENTINEL:
            return self._dict.get(key)
        return cast(V, self._dict.get(key, default))

    def set(self, k: IndexOrKey, value: V) -> None:
        """
        - k is int: set value of the k-th item.
        - k is str: set/update key; new keys append to the end.
        """
        if isinstance(k, int):
            key = self._key_at(k)
            self._dict[key] = value
        elif isinstance(k, str):
            is_new = k not in self._dict
            self._dict[k] = value
            if is_new:
                self._key_list.append(k)
        else:
            raise TypeError("set() expects int or str")

    def update(
        self,
        other: Optional[Union[MutableMapping[str, V], Iterable[Tuple[str, V]]]] = None,
        **kwargs: V
    ) -> None:
        """
        Dict-like semantics: existing keys keep position, only value updated;
        new keys appended at the end. Order follows the iterable.
        """
        if other is not None:
            if hasattr(other, "items"):
                iterator = cast(MutableMapping[str, V], other).items()
            else:
                iterator = cast(Iterable[Tuple[str, V]], other)
            for k, v in iterator:
                self.set(k, v)
        if kwargs:
            for k, v in kwargs.items():
                self.set(k, v)

    def insert(self, index: int, key: str, value: V) -> None:
        """
        Insert (key, value) at position index.
        - If key exists: update value and move to the new index.
        - index behaves like list.insert (supports negatives; clamps to [0, len]).
        """
        if not isinstance(key, str):
            raise TypeError("key must be str")
        n = len(self._key_list)
        if index < 0:
            index += n
        if index < 0:
            index = 0
        if index > n:
            index = n

        if key in self._dict:
            old = self._key_list.index(key)
            if old != index:
                self._key_list.pop(old)
                if old < index:
                    index -= 1
                self._key_list.insert(index, key)
            self._dict[key] = value
        else:
            self._dict[key] = value
            self._key_list.insert(index, key)

    @overload
    def pop(self, k: IndexOrKey) -> V: ...
    @overload
    def pop(self, k: IndexOrKey, default: V) -> V: ...
    def pop(self, k: IndexOrKey, default: Any = _SENTINEL) -> Any:
        if isinstance(k, int):
            try:
                key = self._key_at(k)
            except IndexError:
                if default is _SENTINEL:
                    raise
                return cast(V, default)
        elif isinstance(k, str):
            key = k
        else:
            raise TypeError("pop() expects int or str")

        if key in self._dict:
            self._key_list.remove(key)
            return self._dict.pop(key)

        if default is _SENTINEL:
            raise KeyError(key)
        return cast(V, default)

    # ---------- views ----------
    def keys(self) -> List[str]:
        return list(self._key_list)

    def values(self) -> List[V]:
        return [self._dict[k] for k in self._key_list]

    def items(self) -> List[Tuple[str, V]]:
        return [(k, self._dict[k]) for k in self._key_list]

    # ---------- utilities ----------
    def clear(self) -> None:
        self._dict.clear()
        self._key_list.clear()

    def move(self, old_index, new_index: int) -> None:
        """Move item from old_index to new_index."""
        key = self._key_at(old_index)
        self._key_list.pop(old_index)
        n = len(self._key_list)
        if new_index < 0:
            new_index += n
        if new_index < 0:
            new_index = 0
        if new_index > n:
            new_index = n
        self._key_list.insert(new_index, key)

    def move_to_end(self, key: str, last: bool = True) -> None:
        self._ensure_key_exists(key)
        self._key_list.remove(key)
        if last:
            self._key_list.append(key)
        else:
            self._key_list.insert(0, key)

    def index(self, key: str) -> int:
        self._ensure_key_exists(key)
        return self._key_list.index(key)

    def get_key(self, index: int) -> str:
        return self._key_at(index)

    def set_key(self, index: int, new_key: str) -> None:
        if new_key in self._dict:
            raise KeyError(f"new_key already exists: {new_key}")
        old = self._key_at(index)
        self._dict[new_key] = self._dict.pop(old)
        self._key_list[index] = new_key

    def to_dict(self) -> dict[str, V]:
        return {k: self._dict[k] for k in self._key_list}

    def copy(self) -> "MyOrderedDict[V]":
        new = MyOrderedDict[V]()
        new._dict = self._dict.copy()
        new._key_list = self._key_list.copy()
        return new

    def sort(self, key_func: Optional[Callable[[str], Any]] = None, reverse: bool = False) -> None:
        self._key_list.sort(key=key_func, reverse=reverse)

    def reverse(self) -> None:
        self._key_list.reverse()

    # ---------- optional extras ----------
    def slice(self, start: Optional[int] = None, stop: Optional[int] = None, step: Optional[int] = None) -> "MyOrderedDict[V]":
        """Return a sliced shallow copy (by order indices)."""
        sub = MyOrderedDict[V]()
        for k in self._key_list[slice(start, stop, step)]:
            sub._dict[k] = self._dict[k]
            sub._key_list.append(k)
        return sub

    def insert_many(self, index: int, pairs: Iterable[Tuple[str, V]]) -> None:
        """Batch insert pairs at index (stable order)."""
        items = list(pairs)
        # normalize index once
        n = len(self._key_list)
        if index < 0:
            index += n
        if index < 0:
            index = 0
        if index > n:
            index = n
        for i, (k, v) in enumerate(items):
            self.insert(index + i, k, v)
