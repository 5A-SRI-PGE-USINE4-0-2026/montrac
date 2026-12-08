"""Conversions explicites vers les messages publics ; aucune requête Modbus."""
import math
import time
from uuid import UUID

from diagnostic_msgs.msg import DiagnosticArray, DiagnosticStatus, KeyValue
from montrac_interfaces.msg import (CommandKey, CommandStatus, ConnectionState, StateHeader,
                                    SwitchState, SwitchStateArray)


def age_ms(age):
    return 0xFFFFFFFF if not math.isfinite(age) else min(0xFFFFFFFF, max(0, int(age * 1000)))


def header(stamp_ns, quality, age):
    result = StateHeader(source=StateHeader.FAKE, quality=quality, age_ms=age_ms(age))
    result.stamp.sec = max(0, int(stamp_ns)) // 1_000_000_000
    result.stamp.nanosec = max(0, int(stamp_ns)) % 1_000_000_000
    return result


def quality(view, settings):
    if view.snapshot is None:
        return StateHeader.UNKNOWN
    if view.invalid:
        return StateHeader.INVALID
    return StateHeader.VALID if view.fresh(settings.stale_timeout) else StateHeader.STALE


def switch_states(view, settings, stamp_ns):
    state_quality = quality(view, settings)
    result = SwitchStateArray(state=header(stamp_ns, state_quality, view.age()))
    positions = view.snapshot.positions if view.snapshot else None
    for slot, identity in enumerate((1, 2, 11, 12)):
        if identity != 1:
            position, item_quality = SwitchState.UNAVAILABLE, StateHeader.UNAVAILABLE
        else:
            name = positions[slot].name if positions else "UNKNOWN"
            position = getattr(SwitchState, name)
            item_quality = state_quality
            if state_quality == StateHeader.VALID and position == SwitchState.UNKNOWN:
                item_quality = StateHeader.UNKNOWN
            elif position == SwitchState.CONTRADICTORY:
                item_quality = StateHeader.INVALID
        result.switches.append(SwitchState(switch_id=identity, position=position,
                                          quality=item_quality, lock_confirmed=False))
    return result


def connection_state(view, settings, stamp_ns):
    fresh = view.fresh(settings.stale_timeout)
    fault = bool(view.snapshot and (view.snapshot.plc_fault or view.snapshot.command_error))
    connection = (ConnectionState.DISCONNECTED if not view.connected else
                  ConnectionState.DEGRADED if not fresh or view.unresolved or fault else ConnectionState.READY)
    return ConnectionState(
        state=header(stamp_ns, quality(view, settings), view.age()), connection=connection,
        tcp_connected=view.connected, plc_live=view.live and fresh,
        command_enabled=view.available and fresh, unresolved_command=view.unresolved, reason=view.reason,
    )


def command_status(status, view, settings, stamp_ns):
    observed_age = time.monotonic() - status.observed_at if status.observed_at else math.inf
    fresh = bool(status.observation_fresh and view.fresh(settings.stale_timeout)
                 and observed_age <= settings.stale_timeout and status.command
                 and view.snapshot.matches(status.command))
    message = CommandStatus(
        state=header(stamp_ns, StateHeader.VALID if fresh else
                     StateHeader.STALE if status.command else StateHeader.UNKNOWN, observed_age),
        key_valid=status.command is not None, command_type=CommandStatus.SWITCH_COMMAND,
        equipment_id=1 if status.request_id else 0, target=status.target,
        acceptance=getattr(CommandStatus, status.acceptance), phase=getattr(CommandStatus, status.phase),
        outcome=getattr(CommandStatus, status.outcome), evidence=getattr(CommandStatus, status.evidence),
        plc_error=status.plc_error, driver_error=getattr(CommandStatus, status.driver_error),
        unresolved=status.unresolved, observation_fresh=fresh, detail=status.detail,
    )
    if status.request_id:
        message.request_id.uuid = list(UUID(status.request_id).bytes)
    if status.command:
        message.key = CommandKey(boot_id=status.command.boot_id, command_id=status.command.command_id)
    return message


def diagnostics(view, settings, stamp_ns, node_name):
    connection = connection_state(view, settings, stamp_ns)
    if connection.connection == ConnectionState.READY:
        level = DiagnosticStatus.OK
    elif view.snapshot is None and not view.unresolved and not view.invalid:
        level = DiagnosticStatus.WARN
    else:
        level = DiagnosticStatus.ERROR
    diagnostic = DiagnosticStatus(level=level, name=f"{node_name}/connection", hardware_id="mock_A1",
                                  message=view.reason)
    diagnostic.values = [KeyValue(key="source", value="FAKE"),
                         KeyValue(key="data_age_ms", value=str(connection.state.age_ms)),
                         KeyValue(key="unresolved", value=str(view.unresolved)),
                         KeyValue(key="command_outcome", value=view.status.outcome)]
    result = DiagnosticArray(status=[diagnostic])
    result.header.stamp = connection.state.stamp
    return result
