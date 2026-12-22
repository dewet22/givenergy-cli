import logging
from datetime import UTC, datetime, timedelta

import pytest
from givenergy_modbus.client.client import Client
from givenergy_modbus.exceptions import InvalidPduState, RefreshPartiallySucceeded
from givenergy_modbus.model.inverter import Model
from givenergy_modbus.model.plant import PlantCapabilities
from givenergy_modbus.pdu import (
    ReadHoldingRegistersResponse,
    WriteHoldingRegisterResponse,
)
from typer.testing import CliRunner

import givenergy_cli.__main__ as cli
from givenergy_cli import export_limit

_HOST = "192.0.2.42"
_SERIAL = "CE2231G123"
_RUNNER = CliRunner()


class _Client(Client):
    def __init__(self):
        super().__init__(host=_HOST, port=8899)
        self.caps = PlantCapabilities(
            device_type=Model.HYBRID_GEN3, inverter_address=0x11
        )
        self.original = 3600
        self.original_serial = _SERIAL
        self.readback = 5000
        self.readback_serial = _SERIAL
        self.dtc = 0x2001
        self.arm = 303
        self.partial = False
        self.write_error = None
        self.reject_write = False
        self.close_error = None
        self.submissions = []
        self.sent = []
        self.loads = 0
        self.closed = False
        self.start = datetime.now(UTC)

    async def connect(self):
        pass

    async def detect(self):
        self.plant.capabilities = self.caps
        return self.caps

    async def load_config(self, **kwargs):
        self.loads += 1
        watts, serial = (
            (self.original, self.original_serial)
            if self.loads == 1
            else (self.readback, self.readback_serial)
        )
        bank = [0] * 60
        if watts is not None:
            bank[0] = self.dtc
            bank[13:18] = [
                int.from_bytes(serial[i : i + 2].encode()) for i in range(0, 10, 2)
            ]
            bank[19], bank[21], bank[26], bank[50] = 100, self.arm, watts, 100
        self.plant.update(
            ReadHoldingRegistersResponse(
                base_register=0,
                register_count=60,
                register_values=bank,
                device_address=0x11,
                inverter_serial_number=serial,
            ),
            received_at=self.start + timedelta(milliseconds=self.loads),
        )
        if self.partial:
            raise RefreshPartiallySucceeded(
                "Other bank failed",
                self.plant,
                [],
                ExceptionGroup("read", [TimeoutError()]),
            )
        return self.plant

    async def installer_command(self, requests, **kwargs):
        self.submissions.append((requests, kwargs))
        if self.reject_write:
            raise InvalidPduState(f"local rejection for {_HOST}", requests[0])
        await super().installer_command(requests, **kwargs)

    async def execute(self, requests, **kwargs):
        self.sent.extend(requests)
        if self.write_error:
            logging.getLogger("givenergy_modbus.client.client").error(
                "peer %s serial %s", _HOST, _SERIAL
            )
            raise self.write_error
        [req] = requests
        self.plant.update(
            WriteHoldingRegisterResponse(
                req.register,
                req.value,
                device_address=0x11,
                inverter_serial_number=_SERIAL,
            )
        )

    async def close(self):
        self.closed = True
        if self.close_error:
            raise self.close_error


@pytest.fixture
def client(monkeypatch):
    client = _Client()
    monkeypatch.setattr(export_limit, "Client", lambda **kwargs: client)
    monkeypatch.setattr(cli, "confirm_serial", lambda: _SERIAL)
    return client


def _invoke(*args, host=True, **env):
    root = ["--host", _HOST] if host else []
    return _RUNNER.invoke(
        cli.app, [*root, "set-export-limit", *args], env={"COLUMNS": "200", **env}
    )


def _write(watts="5000"):
    return _invoke(watts, "--i-accept-the-risk")


@pytest.mark.parametrize(
    "args", [("5000",), ("--check", "5000"), ("--check", "--dry-run"), ()]
)
def test_invalid_arguments_abort_before_connection(monkeypatch, args):
    monkeypatch.setattr(
        export_limit, "Client", lambda **kwargs: pytest.fail("connected")
    )
    result = _invoke(*args)
    assert result.exit_code != 0
    if args == ("5000",):
        assert "may not survive reboot" in result.output
        assert "--i-accept-the-risk" in result.output


def test_live_write_refuses_environment_target(monkeypatch):
    monkeypatch.setattr(
        export_limit, "Client", lambda **kwargs: pytest.fail("connected")
    )
    assert (
        "explicit --host"
        in _invoke(
            "5000", "--i-accept-the-risk", host=False, GIVENERGY_HOST=_HOST
        ).output
    )
    assert (
        "Specify --port explicitly"
        in _invoke("5000", "--i-accept-the-risk", GIVENERGY_PORT="1234").output
    )


def test_check_reads_without_prompt_or_installer_call(client, monkeypatch):
    monkeypatch.setattr(cli, "confirm_serial", lambda: pytest.fail("prompted"))
    result = _invoke("--check", host=False, GIVENERGY_HOST=_HOST)
    assert result.exit_code == 0, result.output
    assert "Current HR26: 3600 W" in result.output
    assert not client.submissions and not client.sent and client.closed
    assert _HOST not in result.output and _SERIAL not in result.output


def test_dry_run_uses_real_installer_validation_without_sending(client, monkeypatch):
    monkeypatch.setattr(cli, "confirm_serial", lambda: pytest.fail("prompted"))
    result = _invoke("5000", "--i-accept-the-risk", "--dry-run")
    assert result.exit_code == 0, result.output
    assert "Dry run validated" in result.output
    assert [opts for _, opts in client.submissions] == [{"dry_run": True, "retries": 0}]
    assert not client.sent and client.closed


@pytest.mark.parametrize("partial", [False, True])
def test_write_sends_once_and_verifies_a_fresh_bank(client, partial):
    client.partial = partial
    result = _write()
    assert result.exit_code == 0, result.output
    assert "Fresh HR26 readback: 5000 W (was 3600 W)" in result.output
    assert ("other configuration reads failed" in result.output) is partial
    [(requests, opts)] = client.submissions
    [request] = requests
    assert (
        request.register,
        request.value,
        request.device_address,
        request.installer,
    ) == (26, 5000, 0x11, True)
    assert opts == {"dry_run": False, "retries": 0}
    assert client.sent == [request] and client.loads == 2 and client.closed


@pytest.mark.parametrize("changed", [None, 3600, "different inverter"])
def test_write_does_not_treat_echo_or_wrong_inverter_as_success(client, changed):
    if changed == "different inverter":
        client.readback_serial = "CE2231G999"
    else:
        client.readback = changed
    result = _write()
    assert result.exit_code != 0
    assert "Write not verified" in result.output and "--check" in result.output
    assert "Current HR26: 3600 W" in result.output
    assert len(client.sent) == 1 and client.closed
    assert "Register value verified" not in result.output
    if changed is None:
        # The real Plant rejected an all-zero bank, leaving the write echo in its cache.
        assert client.plant.inverter.grid_port_max_power_output == 5000


@pytest.mark.parametrize("error", [TimeoutError, ConnectionError, OSError])
def test_unknown_write_outcome_omits_raw_error_and_logs(client, error):
    client.write_error = error(f"peer {_HOST} serial {_SERIAL}")
    result = _write()
    assert result.exit_code != 0
    assert "Current HR26: 3600 W" in result.stdout
    assert "Write not verified" in result.stderr
    assert _HOST not in result.output and _SERIAL not in result.output
    assert len(client.sent) == 1 and client.loads == 1 and client.closed


def test_local_installer_rejection_reports_no_write(client):
    client.reject_write = True
    result = _write()
    assert result.exit_code != 0
    assert "rejected the installer request locally. No write sent." in result.stderr
    assert _HOST not in result.output and not client.sent and client.closed


def test_cleanup_error_is_redacted_after_verified_write(client):
    client.close_error = OSError(f"closing {_HOST} serial {_SERIAL}")
    result = _write()
    assert result.exit_code == 0
    assert "Register value verified" in result.stdout
    assert "connection did not close cleanly" in result.stderr
    assert _HOST not in result.output and _SERIAL not in result.output
    assert client.closed


@pytest.mark.parametrize(
    ("field", "value", "watts", "message"),
    [
        (
            "caps",
            PlantCapabilities(device_type=Model.HYBRID_HV_GEN3, inverter_address=0x11),
            "5000",
            "detected single-phase",
        ),
        (
            "caps",
            PlantCapabilities(device_type=Model.HYBRID_GEN3, inverter_address=0x32),
            "5000",
            "address 0x11",
        ),
        ("arm", 0, "5000", "fresh configuration did not identify"),
        (
            "dtc",
            0x2020,
            "5000",
            "Could not read the firmware, inverter rating, or HR26 value",
        ),
        ("original", 0, "5000", "outside the trial range"),
        ("original", 65535, "5000", "outside the trial range"),
        ("original_serial", "0000000000", "5000", "Could not read the inverter serial"),
        ("original", 3600, "0", "Requested limit must be"),
        ("original", 3600, "5001", "Requested limit must be"),
        ("original", 3600, "3600", "already set"),
    ],
)
def test_preflight_sends_no_write(client, field, value, watts, message):
    setattr(client, field, value)
    result = _write(watts)
    assert message in result.output
    assert (result.exit_code == 0) is (watts == "3600")
    assert not client.submissions and not client.sent and client.closed


def test_serial_must_match(client, monkeypatch):
    monkeypatch.setattr(cli, "confirm_serial", lambda: "CE2231G999")
    result = _write()
    assert result.exit_code != 0
    assert "serial does not match" in result.stderr
    assert not client.submissions and not client.sent and client.closed


def test_live_write_needs_a_terminal(monkeypatch):
    monkeypatch.setattr(
        export_limit, "Client", lambda **kwargs: pytest.fail("connected")
    )
    result = _write()
    assert result.exit_code != 0
    assert "requires an interactive terminal" in result.stderr
