"""Hooks related to states."""

from collections.abc import Callable, Iterator, Sequence
from typing import Generic, Self, TypeVar, override

import solara

T = TypeVar("T")


class Reactive(Generic[T]):
    """Reactive object."""

    @override
    def __init__(
        self,
        type_: type,
        seq: solara.Reactive[Sequence[T]],
        index: solara.Reactive[int],
        on_change: Callable[[Sequence[T]], None] | None = None,
    ) -> None:
        self._type = type_
        self._seq = seq
        self._index = index
        self._on_change = on_change

    def is_empty(self) -> bool:
        """Check if the sequence is empty.

        :return: True if the sequence is empty, False otherwise
        """
        return len(self) == 0

    def get(self) -> Sequence[T]:
        """Get the sequence.

        :return: The sequence
        """
        return tuple(self._seq.value)

    @property
    def value(self) -> Sequence[T]:
        """Get the sequence.

        :return: The sequence
        """
        return self.get()

    def set(self, value: Sequence[T]) -> None:
        """Set the sequence.

        :param value: New sequence
        """
        if len(value) > 0 and not isinstance(value[0], self._type):
            raise TypeError(
                f"It must be a sequence of {self._type}, not {type(value[0])}"
            )

        self._seq.value = list(value)

    @value.setter
    def value(self, value: Sequence[T]) -> None:
        """Set the sequence.

        :param value: New sequence
        """
        self.set(value)

    def clear(self) -> None:
        """Clear the sequence."""
        self.set([])
        self.index = 0

    @property
    def index(self) -> int:
        """Get the current index of the sequence.

        :return: Current index of the sequence
        """
        return self._index.value

    @index.setter
    def index(self, value: int) -> None:
        """Set the current index of the sequence.

        :param value: New index of the sequence
        :raises TypeError: If the index is not an integer
        :raises ValueError: If the index is negative
        """
        if not isinstance(value, int):
            raise TypeError("Index must be an integer")

        if value < 0:
            raise ValueError("Index must be non-negative")

        self._index.value = value

    def refresh(self) -> None:
        """Refresh the component."""
        if self._on_change:
            self._on_change(self.get())

        self._seq.value = [*self._seq.value]

    @property
    def item(self) -> T:
        """Get the current item of the sequence.

        :return: Current item of the sequence
        """
        if self.is_empty():
            raise IndexError("Sequence is empty")

        if self.index >= len(self):
            raise IndexError(
                f"Index {self.index} out of range for sequence of length {len(self)}"
            )

        return self.get()[self.index]

    @item.setter
    def item(self, value: T) -> None:
        """Set the current item of the sequence.

        :param value: New item of the sequence
        """
        if not isinstance(value, self._type):
            raise TypeError(f"Item must be a {self._type}, not {type(value)}")

        self._seq.value[self.index] = value
        self.refresh()

    def append(self, value: T) -> None:
        """Append an item to the sequence.

        :param value: Item to append
        """
        if not isinstance(value, self._type):
            raise TypeError(f"Value must be a {self._type}, not {type(value)}")

        self._seq.value = [*self._seq.value, value]

    def extend(self, values: Sequence[T]) -> None:
        """Extend the sequence with a sequence of items.

        :param values: Sequence of items to extend
        """
        if not isinstance(values[0], self._type):
            raise TypeError(
                f"Values must be a sequence of {self._type}, not {type(values[0])}"
            )

        self._seq.value = [*self._seq.value, *values]

    def copy(self) -> Self:
        """Create a copy of this object.

        :return: A copy of this object
        """
        return type(self)(self._type, [*self._seq], self._index, self._on_change)

    def remove(self) -> None:
        """Remove the current item of the sequence."""
        self._seq.value = [
            *self._seq.value[: self.index],
            *self._seq.value[self.index + 1 :],
        ]

    @override
    def __len__(self) -> int:
        return len(self._seq.value)

    @override
    def __str__(self) -> str:
        return str(self._seq.value)

    @override
    def __bool__(self) -> bool:
        return bool(self._seq.value)

    @override
    def __getitem__(self, index: int) -> T:
        return self._seq.value[index]

    @override
    def __setitem__(self, index: int, value: T) -> None:
        self._seq.value[index] = value

    @override
    def __iter__(self) -> Iterator[T]:
        return iter(self._seq.value)

    @override
    def __contains__(self, item: T) -> bool:
        return item in self._seq.value


def use_reactive_seq(
    type_or_sequence: type[T] | Sequence[T],
    on_change: Callable[[Sequence[T]], None] | None = None,
) -> Reactive[T]:
    """Reactive hook for sequences.

    :param type_or_sequence: Type of the items in the sequence or the initial sequence
    :param on_change: Function to call when the sequence changes.
    :return: Object to interact with the sequence.
    """
    if not isinstance(type_or_sequence, Sequence | type):
        raise TypeError("value must be a sequence or a type")

    type_ = (
        type_or_sequence
        if isinstance(type_or_sequence, type)
        else type(type_or_sequence[0])
    )

    seq = solara.use_reactive(
        [] if isinstance(type_or_sequence, type) else list(type_or_sequence),
    )
    index = solara.use_reactive(0)

    return Reactive(type_, seq, index, on_change)


def reactive_seq(
    type_or_sequence: type[T] | Sequence[T],
    on_change: Callable[[Sequence[T]], None] | None = None,
) -> Reactive[T]:
    """Reactive hook for sequences.

    :param type_or_sequence: Type of the items in the sequence or the initial sequence
    :param on_change: Function to call when the sequence changes.
    :return: Object to interact with the sequence.
    """
    if not isinstance(type_or_sequence, Sequence | type):
        raise TypeError("value must be a sequence or a type")

    if isinstance(type_or_sequence, Sequence) and len(type_or_sequence) == 0:
        raise ValueError("Sequence must not be empty")

    type_ = (
        type_or_sequence
        if isinstance(type_or_sequence, type)
        else type(type_or_sequence[0])
    )

    seq = solara.reactive(
        [] if isinstance(type_or_sequence, type) else list(type_or_sequence),
    )
    index = solara.reactive(0)

    return Reactive(type_, seq, index, on_change)
