"""
Signal noise filter: packet-inspection for an incoming IoT data stream.

The filter performs cheap, deterministic validation and drops malformed
packets before they reach downstream consumers. It does not attempt any
semantic interpretation of packet payloads.

A "packet" is any mapping that contains at least the keys declared in
``REQUIRED_FIELDS``. Additional fields are preserved unchanged.
"""

from __future__ import annotations

import logging
from typing import Any, Iterable, Iterator, Mapping

from .constants import MAX_PACKET_BYTES

logger = logging.getLogger(__name__)

REQUIRED_FIELDS: tuple[str, ...] = ("device_id", "timestamp", "payload")


class PacketValidationError(ValueError):
    """Raised when a packet fails structural validation."""


class SignalNoiseFilter:
    """Drop malformed packets from an IoT stream.

    Parameters
    ----------
    max_packet_bytes:
        Maximum accepted size of the serialised payload in bytes. Packets
        whose ``payload`` exceeds this size are dropped.
    required_fields:
        Iterable of field names that must be present and non-empty in every
        packet. Defaults to :data:`REQUIRED_FIELDS`.
    """

    def __init__(
        self,
        max_packet_bytes: int = MAX_PACKET_BYTES,
        required_fields: Iterable[str] = REQUIRED_FIELDS,
    ) -> None:
        if max_packet_bytes <= 0:
            raise ValueError("max_packet_bytes must be positive")
        self.max_packet_bytes = max_packet_bytes
        self.required_fields = tuple(required_fields)
        self.dropped_count = 0
        self.accepted_count = 0

    def validate(self, packet: Any) -> None:
        """Validate a single packet. Raises :class:`PacketValidationError`.

        The packet must be a mapping with all required fields present and
        with a payload no larger than ``max_packet_bytes`` bytes when
        encoded as UTF-8.
        """
        if not isinstance(packet, Mapping):
            raise PacketValidationError(
                f"expected mapping, got {type(packet).__name__}"
            )

        for field in self.required_fields:
            if field not in packet:
                raise PacketValidationError(f"missing required field: {field!r}")
            value = packet[field]
            if value is None or (isinstance(value, str) and not value):
                raise PacketValidationError(f"field {field!r} is empty")

        payload = packet["payload"]
        try:
            encoded = (
                payload
                if isinstance(payload, (bytes, bytearray))
                else str(payload).encode("utf-8")
            )
        except (UnicodeEncodeError, TypeError) as exc:
            raise PacketValidationError(f"payload not encodable: {exc}") from exc

        if len(encoded) > self.max_packet_bytes:
            raise PacketValidationError(
                f"payload size {len(encoded)} exceeds max {self.max_packet_bytes}"
            )

    def is_valid(self, packet: Any) -> bool:
        """Return ``True`` if the packet passes validation, otherwise ``False``."""
        try:
            self.validate(packet)
        except PacketValidationError:
            return False
        return True

    def filter_stream(self, packets: Iterable[Any]) -> Iterator[Mapping[str, Any]]:
        """Yield only the valid packets from ``packets``.

        Invalid packets are logged at ``DEBUG`` level and counted in
        :attr:`dropped_count`.
        """
        for packet in packets:
            try:
                self.validate(packet)
            except PacketValidationError as exc:
                self.dropped_count += 1
                logger.debug("dropping malformed packet: %s", exc)
                continue
            self.accepted_count += 1
            yield packet
