"""One-shot, installer-tier HR26 validation on a single-phase Gen 3."""

import asyncio
import getpass
import logging
import sys
import warnings
from dataclasses import dataclass

import typer
from givenergy_modbus.client.client import Client
from givenergy_modbus.client.commands import set_grid_port_max_power_output
from givenergy_modbus.exceptions import InvalidPduState, RefreshPartiallySucceeded
from givenergy_modbus.model.inverter import Model, SinglePhaseInverter
from givenergy_modbus.model.register import is_valid_serial

from givenergy_cli.registers import _silence_shutdown_noise

_INVERTER_ADDRESS = 0x11
_CONFIG_BANK = (_INVERTER_ADDRESS, "HR", 0, 60)
_MIN_TRIAL_LIMIT = 1_000
_UNKNOWN_OUTCOME = (
    "Write not verified. Run --check in a fresh session before another write."
)


class ExportLimitError(Exception):
    """A diagnostic safe to include in a shareable command transcript."""


@dataclass(frozen=True)
class _Reading:
    firmware: str
    serial: str | None
    rated_power: int
    watts: int
    active_power_rate: int | None


def confirm_serial() -> str:
    if not sys.stdin.isatty():
        raise ExportLimitError(
            "A live write requires an interactive terminal to confirm the inverter serial."
        )
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            serial = (
                getpass.getpass("Enter the full serial from the inverter label: ")
                .strip()
                .upper()
            )
    except EOFError, KeyboardInterrupt, OSError, getpass.GetPassWarning:
        raise ExportLimitError(
            "Inverter serial confirmation was cancelled or unavailable."
        ) from None
    return serial


async def _read_config(client: Client) -> _Reading:
    plant = client.plant
    previous_stamp = plant.register_block_updated_at.get(_CONFIG_BANK)
    partial = False
    try:
        await client.load_config(timeout=3.0, retries=1)
    except RefreshPartiallySucceeded:
        partial = True

    stamp = plant.register_block_updated_at.get(_CONFIG_BANK)
    if stamp is None or stamp == previous_stamp:
        raise ExportLimitError("No fresh HR26 reading was accepted from the inverter.")
    if partial:
        typer.echo(
            "Some other configuration reads failed. HR26 was refreshed.", err=True
        )

    inverter = plant.inverter
    if (
        not isinstance(inverter, SinglePhaseInverter)
        or inverter.resolved_model is not Model.HYBRID_GEN3
    ):
        raise ExportLimitError(
            "The fresh configuration did not identify a single-phase Gen 3."
        )
    firmware = inverter.firmware_version
    rated_power = inverter.inverter_max_power
    watts = inverter.grid_port_max_power_output
    if (
        not firmware
        or not inverter.arm_firmware_version
        or rated_power is None
        or rated_power <= 0
        or watts is None
    ):
        raise ExportLimitError(
            "Could not read the firmware, inverter rating, or HR26 value."
        )
    return _Reading(
        firmware, inverter.serial_number, rated_power, watts, inverter.active_power_rate
    )


async def _update_limit(
    host: str, port: int, watts: int | None, *, dry_run: bool, serial: str | None
) -> None:
    client = Client(host=host, port=port)
    try:
        await client.connect()
        caps = await client.detect()
        if (
            caps.device_type is not Model.HYBRID_GEN3
            or caps.inverter_address != _INVERTER_ADDRESS
        ):
            raise ExportLimitError(
                "This command requires a detected single-phase Gen 3 inverter at address 0x11."
            )

        original = await _read_config(client)
        typer.echo(f"Single-phase Gen 3 firmware {original.firmware}")
        typer.echo(f"Rated inverter power: {original.rated_power} W")
        typer.echo(f"Current HR26: {original.watts} W")
        rate = original.active_power_rate
        typer.echo(
            f"Active power rate: {rate}%"
            if rate is not None and 0 <= rate <= 100
            else "Active power rate: unavailable"
        )
        if watts is None:
            return

        if not dry_run:
            if original.serial == "0000000000" or not is_valid_serial(original.serial):
                raise ExportLimitError(
                    "Could not read the inverter serial. No write sent."
                )
            if serial != original.serial:
                raise ExportLimitError(
                    "The entered serial does not match the detected inverter. No write sent."
                )
        rated_power = original.rated_power
        if not _MIN_TRIAL_LIMIT <= original.watts <= rated_power:
            raise ExportLimitError(
                f"Current HR26 is outside the trial range of {_MIN_TRIAL_LIMIT}–{rated_power} W."
            )
        if not _MIN_TRIAL_LIMIT <= watts <= rated_power:
            raise ExportLimitError(
                f"Requested limit must be {_MIN_TRIAL_LIMIT}–{rated_power} W."
            )
        if watts == original.watts:
            typer.echo("HR26 is already set to the requested value. No write sent.")
            return

        typer.echo(
            f"Proposed HR26: {original.watts} W → {watts} W. Stay within your site's grid-connection approval."
        )
        request = set_grid_port_max_power_output(watts, rated_power)
        # Preserve the original value even if the operation is interrupted.
        sys.stdout.flush()
        try:
            await client.installer_command(request, dry_run=dry_run, retries=0)
        except InvalidPduState:
            raise ExportLimitError(
                "Modbus rejected the installer request locally. No write sent."
            ) from None
        except Exception, asyncio.CancelledError:  # noqa: BLE001
            message = (
                "Dry-run validation failed. No write sent."
                if dry_run
                else _UNKNOWN_OUTCOME
            )
            raise ExportLimitError(message) from None
        if dry_run:
            typer.echo("Dry run validated. No write was sent or verified.")
            return

        try:
            observed = await _read_config(client)
        except Exception, asyncio.CancelledError:  # noqa: BLE001
            raise ExportLimitError(_UNKNOWN_OUTCOME) from None
        if (observed.serial, observed.firmware, observed.rated_power) != (
            original.serial,
            original.firmware,
            rated_power,
        ):
            raise ExportLimitError(_UNKNOWN_OUTCOME)
        typer.echo(f"Fresh HR26 readback: {observed.watts} W (was {original.watts} W)")
        if observed.watts != watts:
            raise ExportLimitError(
                "HR26 did not read back the requested value. The write may still take effect. "
                + _UNKNOWN_OUTCOME
            )
        typer.echo(
            "Register value verified. Actual export and reboot persistence still need checking."
        )
    finally:
        try:
            await client.close()
        except Exception:  # noqa: BLE001
            typer.echo(
                "Warning: the Modbus connection did not close cleanly.", err=True
            )


def run_export_limit(
    host: str, port: int, watts: int | None, *, dry_run: bool, serial: str | None
) -> None:
    # Modbus and asyncio diagnostics can contain serials, addresses and frames.
    previous_level = logging.root.manager.disable
    logging.disable(max(previous_level, logging.CRITICAL))
    try:
        with _silence_shutdown_noise():
            asyncio.run(
                _update_limit(host, port, watts, dry_run=dry_run, serial=serial)
            )
    except ExportLimitError:
        raise
    except Exception, KeyboardInterrupt:  # noqa: BLE001
        message = "Could not complete the export-limit command."
        if watts is not None and not dry_run:
            message += " Run --check in a fresh session before another write."
        raise ExportLimitError(message) from None
    finally:
        logging.disable(previous_level)
