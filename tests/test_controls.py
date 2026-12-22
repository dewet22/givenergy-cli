"""Controls view: phase-aware dispatch units + a Pilot test that a control
change emits the right command, and that --allow-writes gates writes."""

import asyncio
from datetime import time as dt_time
from pathlib import Path

import pytest
from givenergy_modbus.model.plant import PlantCapabilities
from textual.widgets import Switch

import givenergy_cli.app as app_mod
from givenergy_cli import controls
from givenergy_cli.registers import load_plant

# A plant with a real inverter model (so the panel builds) but no capabilities
# of its own — we inject the topology under test.
_FIXTURE = load_plant(Path("tests/fixtures/two_batteries.json"))


def _caps(device_type="HYBRID") -> PlantCapabilities:
    return PlantCapabilities.from_dict(
        {
            "schema_version": 1,
            "device_type": device_type,
            "inverter_address": "0x32",
            "meter_addresses": [],
            "lv_battery_addresses": ["0x32"],
            "bcu_stacks": [],
            "aio_battery_module_addresses": [],
        }
    )


# --- dispatch ----------------------------------------------------------------


def test_parse_soc_bounds():
    assert controls.parse_soc("80") == 80
    for bad in ("3", "101", "abc", ""):
        with pytest.raises(ValueError):
            controls.parse_soc(bad)


def test_parse_hhmm():
    assert controls.parse_hhmm("23:30") == dt_time(23, 30)
    assert controls.parse_hhmm("") is None  # clears the endpoint
    for bad in ("24:00", "12:60", "nope"):
        with pytest.raises(ValueError):
            controls.parse_hhmm(bad)


def test_charge_target_single_phase_builds_command():
    reqs = controls.charge_target_cmd(80, _caps())
    assert isinstance(reqs, list) and reqs  # non-empty request list


def test_charge_target_unsupported_on_ems():
    with pytest.raises(controls.UnsupportedControl):
        controls.charge_target_cmd(80, _caps("EMS"))


def test_single_phase_has_two_slots():
    assert controls.slot_count(_caps()) == 2


def test_is_supported_single_phase_only():
    # Only the single-phase write path is implemented (and hardware-tested);
    # other topologies use different registers/APIs and must be gated out.
    assert controls.is_supported(_caps("HYBRID"))
    for unsupported in ("HYBRID_3PH", "EMS", "GATEWAY"):
        assert not controls.is_supported(_caps(unsupported))


# --- panel via Pilot ---------------------------------------------------------


class FakeClient:
    def __init__(self, host, port):
        self.host = host
        self.port = port
        self.plant = _FIXTURE
        self.plant.capabilities = _caps()
        self.connected = True
        self.commands = []  # recorded one_shot_command request-lists

    async def connect(self):
        pass

    async def detect(self, *, prior=None, **kw):
        return _caps()

    async def load_config(self, **kw):
        pass

    async def refresh(self, **kw):
        pass

    async def one_shot_command(self, requests, **kw):
        self.commands.append(requests)

    async def close(self):
        pass


def test_toggle_emits_command_when_allowed(monkeypatch):
    monkeypatch.setattr(app_mod, "Client", FakeClient)

    async def go():
        app = app_mod.GivEnergyApp(
            host="127.0.0.1", refresh_interval=3600, allow_writes=True
        )
        async with app.run_test() as pilot:
            await pilot.pause(0.1)
            # Force the panel to build its rows from the plant, then let the
            # mounts settle (the periodic _update_panels timer would do this at
            # t=1s, but we don't want to wait).
            app.query_one(controls.ControlsPanel).refresh_from(app.client.plant)
            await pilot.pause(0.2)
            switch = app.query_one("#enable-charge", Switch)
            switch.value = not switch.value  # user toggles
            await pilot.pause(0.2)
            assert app.client.commands, "a write should have been sent"

    asyncio.run(go())


def test_reads_back_current_state(monkeypatch):
    """The panel reflects the inverter's current values (a second refresh syncs,
    once the dynamically-built widgets are queryable)."""
    monkeypatch.setattr(app_mod, "Client", FakeClient)

    async def go():
        app = app_mod.GivEnergyApp(
            host="127.0.0.1", refresh_interval=3600, allow_writes=True
        )
        async with app.run_test() as pilot:
            await pilot.pause(0.1)
            panel = app.query_one(controls.ControlsPanel)
            panel.refresh_from(app.client.plant)  # builds
            await pilot.pause(0.2)
            panel.refresh_from(app.client.plant)  # syncs values
            await pilot.pause(0.2)
            inv = app.client.plant.inverter
            assert app.query_one("#enable-charge", Switch).value == bool(
                inv.enable_charge
            )
            assert app.query_one("#charge-target").value == str(inv.charge_target_soc)
            assert app.query_one(
                "#cs1-start"
            ).value == inv.charge_slot_1.start.strftime("%H:%M")

    asyncio.run(go())


def test_readonly_blocks_writes(monkeypatch):
    monkeypatch.setattr(app_mod, "Client", FakeClient)

    async def go():
        app = app_mod.GivEnergyApp(
            host="127.0.0.1", refresh_interval=3600, allow_writes=False
        )
        async with app.run_test() as pilot:
            await pilot.pause(0.1)
            panel = app.query_one(controls.ControlsPanel)
            panel.refresh_from(app.client.plant)
            await pilot.pause(0.2)
            # Even if an Apply message is posted, the app must not send when
            # writes are disabled.
            panel.post_message(
                controls.ControlsPanel.Apply([object()], "x", "enable-charge")
            )
            await pilot.pause(0.2)
            assert app.client.commands == []
            # Controls render disabled in read-only mode.
            assert app.query_one("#enable-charge", Switch).disabled

    asyncio.run(go())


def test_frozen_control_holds_optimistic_value(monkeypatch):
    """A control with a write in flight isn't flipped back by the read-back
    sync; once unfrozen it re-syncs to the real state."""
    monkeypatch.setattr(app_mod, "Client", FakeClient)

    async def go():
        app = app_mod.GivEnergyApp(
            host="127.0.0.1", refresh_interval=3600, allow_writes=True
        )
        async with app.run_test() as pilot:
            await pilot.pause(0.1)
            panel = app.query_one(controls.ControlsPanel)
            panel.refresh_from(app.client.plant)
            await pilot.pause(0.2)
            panel.refresh_from(app.client.plant)  # sync to fixture (enable_charge True)
            await pilot.pause(0.1)
            switch = app.query_one("#enable-charge", Switch)
            assert switch.value is True

            # Optimistic value without going through the (async) write path:
            # mark the echo so it isn't treated as a user toggle, then flip.
            panel._programmatic.add("enable-charge")
            switch.value = False
            await pilot.pause(0.05)
            panel.freeze("enable-charge")
            # A read-back must NOT flip it back to the inverter's True.
            panel.refresh_from(app.client.plant)
            await pilot.pause(0.1)
            assert switch.value is False
            assert switch.has_class("-pending")  # frozen, but not disabled
            assert not switch.disabled  # so focus isn't stolen

            # Once the write resolves, unfreeze and re-sync to real state.
            panel.unfreeze("enable-charge")
            panel.refresh_from(app.client.plant)
            await pilot.pause(0.1)
            assert switch.value is True
            assert not switch.has_class("-pending")

    asyncio.run(go())


def test_commit_on_blur_and_dedup(monkeypatch):
    """A changed input value commits when it loses focus (HA-style); an
    unchanged value (e.g. tabbing through, or blur after Enter) sends nothing."""
    from givenergy_cli.controls import _CommitInput

    monkeypatch.setattr(app_mod, "Client", FakeClient)

    async def go():
        app = app_mod.GivEnergyApp(
            host="127.0.0.1", refresh_interval=3600, allow_writes=True
        )
        async with app.run_test() as pilot:
            await pilot.pause(0.1)
            panel = app.query_one(controls.ControlsPanel)
            panel.refresh_from(app.client.plant)
            await pilot.pause(0.2)
            panel.refresh_from(app.client.plant)  # _last_value now = fixture
            await pilot.pause(0.1)

            inp = app.query_one("#charge-target", _CommitInput)
            # Blur with the unchanged value → no write.
            inp.focus()
            await pilot.pause(0.05)
            app.query_one("#soc-reserve").focus()  # blur charge-target
            await pilot.pause(0.1)
            assert app.client.commands == [], "unchanged blur must not write"

            # Change the value and blur → commits.
            inp.value = "55"
            inp.focus()
            await pilot.pause(0.05)
            app.query_one("#soc-reserve").focus()
            await pilot.pause(0.2)
            assert app.client.commands, "changed blur should write"

    asyncio.run(go())


def test_ctrl_pagedown_cycles_tabs(monkeypatch):
    """The modifier cycle switches views even with a text input focused."""
    from textual.widgets import TabbedContent

    monkeypatch.setattr(app_mod, "Client", FakeClient)

    async def go():
        app = app_mod.GivEnergyApp(
            host="127.0.0.1", refresh_interval=3600, allow_writes=True
        )
        async with app.run_test() as pilot:
            await pilot.pause(0.1)
            panel = app.query_one(controls.ControlsPanel)
            panel.refresh_from(app.client.plant)
            await pilot.pause(0.2)
            tabs = app.query_one(TabbedContent)
            await pilot.press("4")
            assert tabs.active == "controls-tab"
            app.query_one("#charge-target").focus()  # an input now has focus
            await pilot.pause(0.05)
            await pilot.press("ctrl+pagedown")  # wraps to glance
            assert tabs.active == "glance-tab"
            await pilot.press("ctrl+pageup")  # back to controls
            assert tabs.active == "controls-tab"

    asyncio.run(go())


def test_write_result_flashes_control(monkeypatch):
    """A resolved write flashes the control green (ok) or red (fail) and clears
    the in-flight tint."""
    monkeypatch.setattr(app_mod, "Client", FakeClient)

    async def go():
        app = app_mod.GivEnergyApp(
            host="127.0.0.1", refresh_interval=3600, allow_writes=True
        )
        async with app.run_test() as pilot:
            await pilot.pause(0.1)
            panel = app.query_one(controls.ControlsPanel)
            panel.refresh_from(app.client.plant)
            await pilot.pause(0.2)
            sw = app.query_one("#enable-charge", Switch)

            panel.freeze("enable-charge")
            assert sw.has_class("-pending")
            panel.write_finished("enable-charge", ok=True)
            assert not sw.has_class("-pending")
            assert sw.has_class("-write-ok")
            assert not sw.has_class("-write-fail")

            panel.freeze("enable-charge")
            panel.write_finished("enable-charge", ok=False)
            assert sw.has_class("-write-fail")

    asyncio.run(go())


def test_unsupported_topology_shows_notice_not_controls(monkeypatch):
    """On a topology the dispatch can't drive (EMS here), the panel must show a
    notice instead of controls — and the read-back sync must not touch the
    single-phase-only inverter fields (it would AttributeError every tick)."""
    monkeypatch.setattr(app_mod, "Client", FakeClient)

    async def go():
        app = app_mod.GivEnergyApp(
            host="127.0.0.1", refresh_interval=3600, allow_writes=True
        )
        async with app.run_test() as pilot:
            await pilot.pause(0.1)
            app.client.plant.capabilities = _caps("EMS")
            panel = app.query_one(controls.ControlsPanel)
            panel.refresh_from(app.client.plant)  # builds the notice
            await pilot.pause(0.2)
            panel.refresh_from(app.client.plant)  # must be a no-op, not a sync
            await pilot.pause(0.1)
            assert app.query("#unsupported-note")
            assert not app.query(Switch), "no write controls on unsupported models"

    asyncio.run(go())


def test_readback_does_not_emit_write(monkeypatch):
    """Syncing a switch from the plant (e.g. external state change) must not be
    mistaken for a user toggle and emit a spurious write-back."""
    monkeypatch.setattr(app_mod, "Client", FakeClient)

    async def go():
        app = app_mod.GivEnergyApp(
            host="127.0.0.1", refresh_interval=3600, allow_writes=True
        )
        async with app.run_test() as pilot:
            await pilot.pause(0.1)
            panel = app.query_one(controls.ControlsPanel)
            panel.refresh_from(app.client.plant)  # builds (switch defaults False)
            await pilot.pause(0.2)
            panel.refresh_from(app.client.plant)  # syncs False -> True (fixture)
            await pilot.pause(0.2)
            # The sync changed the switch value, but it must not be mistaken for
            # a user toggle and emit a write.
            assert app.query_one("#enable-charge", Switch).value is True
            assert app.client.commands == [], "read-back must not emit a write"

    asyncio.run(go())


# --- write gate: no controls until the topology is confirmed (#98) -------------


def _warm_client(confirm):
    """A FakeClient on the warm-start path whose hinted re-detect (detect with a
    prior) runs *confirm*: return caps, or raise to simulate a failed check."""

    class _Client(FakeClient):
        detect_priors: list = []
        refresh_calls = 0

        async def refresh(self, **kw):
            type(self).refresh_calls += 1

        async def detect(self, *, prior=None, **kw):
            if prior is not None:
                type(self).detect_priors.append(prior)
                return await confirm(self, prior)
            return _caps()

    return _Client


async def _times_out(client, prior):
    raise TimeoutError


async def _confirms(client, prior):
    return prior


def _seed_cache(caps):
    from givenergy_cli import capabilities_cache

    capabilities_cache.save("127.0.0.1", 8899, caps)


def test_warm_start_holds_controls_until_topology_confirmed(monkeypatch):
    """With writes enabled, a cached topology alone never builds the controls
    or lets a write through: the hinted re-detect has to confirm it first."""
    _seed_cache(_caps())
    monkeypatch.setattr(app_mod, "Client", _warm_client(_times_out))

    async def go():
        app = app_mod.GivEnergyApp(
            host="127.0.0.1", refresh_interval=3600, allow_writes=True
        )
        async with app.run_test() as pilot:
            await pilot.pause(0.1)
            app._update_panels()
            await pilot.pause(0.2)
            assert not app.query("#enable-charge")
            assert app.query("#confirming-hint")
            panel = app.query_one(controls.ControlsPanel)
            panel.post_message(
                controls.ControlsPanel.Apply([object()], "x", "enable-charge")
            )
            await pilot.pause(0.2)
            assert app.client.commands == []

    asyncio.run(go())


def test_warm_start_releases_controls_once_confirmed(monkeypatch):
    _seed_cache(_caps())
    monkeypatch.setattr(app_mod, "Client", _warm_client(_confirms))

    async def go():
        app = app_mod.GivEnergyApp(
            host="127.0.0.1", refresh_interval=3600, allow_writes=True
        )
        async with app.run_test() as pilot:
            await pilot.pause(0.1)
            app._update_panels()
            await pilot.pause(0.2)
            switch = app.query_one("#enable-charge", Switch)
            assert not switch.disabled
            assert not app.query("#confirming-hint")

    asyncio.run(go())


def test_failed_confirm_is_retried_by_the_periodic_refresh(monkeypatch):
    """A confirm that fails at startup is retried on the next refresh tick, and
    the controls appear once it succeeds."""
    _seed_cache(_caps())
    attempts = []

    async def fails_then_confirms(client, prior):
        attempts.append(prior)
        if len(attempts) == 1:
            raise TimeoutError
        return prior

    monkeypatch.setattr(app_mod, "Client", _warm_client(fails_then_confirms))

    async def go():
        app = app_mod.GivEnergyApp(
            host="127.0.0.1", refresh_interval=3600, allow_writes=True
        )
        async with app.run_test() as pilot:
            await pilot.pause(0.1)
            app._update_panels()
            await pilot.pause(0.1)
            assert not app.query("#enable-charge")
            app._periodic_refresh()
            await pilot.pause(0.2)
            app._update_panels()
            await pilot.pause(0.2)
            assert len(attempts) == 2
            assert app.query("#enable-charge")

    asyncio.run(go())


def test_partial_config_at_warm_start_still_confirms(monkeypatch):
    """A partial load_config on the warm path must not skip the topology
    confirm (it used to abort startup before _confirm_topology ran)."""
    from givenergy_modbus.exceptions import RefreshPartiallySucceeded

    _seed_cache(_caps())
    base = _warm_client(_confirms)

    class _Client(base):
        async def load_config(self, **kw):
            raise RefreshPartiallySucceeded(
                "1 read failed",
                plant=self.plant,
                failures=[],
                cause=ExceptionGroup("r", [TimeoutError()]),
            )

    monkeypatch.setattr(app_mod, "Client", _Client)

    async def go():
        app = app_mod.GivEnergyApp(
            host="127.0.0.1", refresh_interval=3600, allow_writes=True
        )
        async with app.run_test() as pilot:
            await pilot.pause(0.2)
            assert base.detect_priors == [_caps()]
            app._update_panels()
            await pilot.pause(0.2)
            assert app.query("#enable-charge")

    asyncio.run(go())


def test_changed_topology_builds_controls_from_the_confirmed_layout(monkeypatch):
    """The reviewer's scenario: the cache says single-phase but the inverter at
    that address is now three-phase. Panels paint while the confirm is still in
    flight, and the controls must wait for it, so no single-phase write surface
    ever appears."""
    from givenergy_modbus.exceptions import PlantTopologyMismatch

    _seed_cache(_caps("HYBRID"))
    actual = _caps("HYBRID_3PH")
    release = asyncio.Event()

    async def mismatches_later(client, prior):
        await release.wait()
        client.plant.capabilities = None
        raise PlantTopologyMismatch("changed", prior=prior, actual=actual)

    monkeypatch.setattr(app_mod, "Client", _warm_client(mismatches_later))

    async def go():
        app = app_mod.GivEnergyApp(
            host="127.0.0.1", refresh_interval=3600, allow_writes=True
        )
        async with app.run_test() as pilot:
            await pilot.pause(0.1)
            app._update_panels()  # a paint tick lands mid-confirm
            await pilot.pause(0.2)
            assert not app.query("#enable-charge")
            release.set()
            await pilot.pause(0.2)
            app._update_panels()
            await pilot.pause(0.2)
            assert not app.query("#enable-charge")
            assert app.query("#unsupported-note")

    asyncio.run(go())


def test_readonly_warm_start_still_paints_controls_from_cache(monkeypatch):
    """Read-only sessions can't write, so they keep painting from the cache
    straight away even while the confirm is outstanding."""
    _seed_cache(_caps())
    monkeypatch.setattr(app_mod, "Client", _warm_client(_times_out))

    async def go():
        app = app_mod.GivEnergyApp(
            host="127.0.0.1", refresh_interval=3600, allow_writes=False
        )
        async with app.run_test() as pilot:
            await pilot.pause(0.1)
            app._update_panels()
            await pilot.pause(0.2)
            assert app.query_one("#enable-charge", Switch).disabled

    asyncio.run(go())


def test_manual_refresh_during_startup_confirm_is_skipped(monkeypatch):
    """A refresh requested while startup is still confirming must not issue a
    second, overlapping hinted re-detect (the client cancels the first one,
    which used to abort startup before the polling timers were installed)."""
    _seed_cache(_caps())
    release = asyncio.Event()

    async def slow_confirm(client, prior):
        await release.wait()
        return prior

    client_cls = _warm_client(slow_confirm)
    monkeypatch.setattr(app_mod, "Client", client_cls)

    async def go():
        app = app_mod.GivEnergyApp(
            host="127.0.0.1", refresh_interval=3600, allow_writes=True
        )
        async with app.run_test() as pilot:
            await pilot.pause(0.1)
            app._periodic_refresh()  # operator presses `r` mid-confirm
            await pilot.pause(0.2)
            assert len(client_cls.detect_priors) == 1
            release.set()
            await pilot.pause(0.2)
            assert app._unconfirmed_topology is None
            assert app._refreshing_since is None

    asyncio.run(go())


def test_unrecognised_model_on_confirm_retry_keeps_tui_running(monkeypatch):
    """detect() raises ValueError for an unknown model code. On the periodic
    retry that must not kill the worker (and the app); writes stay held."""
    _seed_cache(_caps())

    async def unknown_model(client, prior):
        raise ValueError("unknown model code 0xf123")

    monkeypatch.setattr(app_mod, "Client", _warm_client(unknown_model))

    async def go():
        app = app_mod.GivEnergyApp(
            host="127.0.0.1", refresh_interval=3600, allow_writes=True
        )
        async with app.run_test() as pilot:
            await pilot.pause(0.1)
            app._periodic_refresh()
            await pilot.pause(0.2)
            app._update_panels()
            await pilot.pause(0.1)
            assert app.is_running
            assert app._unconfirmed_topology is not None
            assert not app.query("#enable-charge")

    asyncio.run(go())


def test_confirm_retry_that_drops_the_link_ends_the_tick(monkeypatch):
    """A confirm that times out and leaves the client disconnected must not go
    on to poll the closed connection in the same tick."""
    _seed_cache(_caps())

    async def drops_link(client, prior):
        client.connected = False
        raise TimeoutError

    client_cls = _warm_client(drops_link)
    monkeypatch.setattr(app_mod, "Client", client_cls)

    async def go():
        app = app_mod.GivEnergyApp(
            host="127.0.0.1", refresh_interval=3600, allow_writes=True
        )
        async with app.run_test() as pilot:
            await pilot.pause(0.2)
            app.client.connected = True  # the reconnect at the top of the tick
            before = client_cls.refresh_calls
            app._periodic_refresh()
            await pilot.pause(0.2)
            assert client_cls.refresh_calls == before

    asyncio.run(go())


def test_adopted_mismatch_on_retry_refreshes_once(monkeypatch):
    """Adopting a changed topology already reloads and refreshes; the tick
    mustn't run a second telemetry sweep on top."""
    from givenergy_modbus.exceptions import PlantTopologyMismatch

    _seed_cache(_caps())
    attempts = []

    async def fails_then_mismatches(client, prior):
        attempts.append(prior)
        if len(attempts) == 1:
            raise TimeoutError
        raise PlantTopologyMismatch("changed", prior=prior, actual=_caps("HYBRID_3PH"))

    client_cls = _warm_client(fails_then_mismatches)
    monkeypatch.setattr(app_mod, "Client", client_cls)

    async def go():
        app = app_mod.GivEnergyApp(
            host="127.0.0.1", refresh_interval=3600, allow_writes=True
        )
        async with app.run_test() as pilot:
            await pilot.pause(0.2)
            before = client_cls.refresh_calls
            app._periodic_refresh()
            await pilot.pause(0.2)
            assert app._unconfirmed_topology is None
            assert client_cls.refresh_calls == before + 1

    asyncio.run(go())


def test_dangerous_actions_are_refused_until_confirmed(monkeypatch):
    """Reboot/recalibrate go through the Dangerous path; it is gated too."""
    _seed_cache(_caps())
    monkeypatch.setattr(app_mod, "Client", _warm_client(_times_out))

    async def go():
        app = app_mod.GivEnergyApp(
            host="127.0.0.1", refresh_interval=3600, allow_writes=True
        )
        async with app.run_test() as pilot:
            await pilot.pause(0.1)
            panel = app.query_one(controls.ControlsPanel)
            panel.post_message(
                controls.ControlsPanel.Dangerous([object()], "reboot", "REBOOT", "?")
            )
            await pilot.pause(0.2)
            assert len(app.screen_stack) == 1  # no confirmation modal
            assert app.client.commands == []

    asyncio.run(go())


def test_readonly_session_does_not_retry_the_confirm(monkeypatch):
    """Only write-enabled sessions need a confirmed topology, so read-only
    ones keep the old single attempt at startup."""
    _seed_cache(_caps())
    client_cls = _warm_client(_times_out)
    monkeypatch.setattr(app_mod, "Client", client_cls)

    async def go():
        app = app_mod.GivEnergyApp(
            host="127.0.0.1", refresh_interval=3600, allow_writes=False
        )
        async with app.run_test() as pilot:
            await pilot.pause(0.2)
            app._periodic_refresh()
            await pilot.pause(0.2)
            assert len(client_cls.detect_priors) == 1

    asyncio.run(go())


def test_failing_confirm_warns_once_when_writes_enabled(monkeypatch, caplog):
    """A confirm that keeps failing leaves the controls hidden; say so once at
    WARNING rather than staying silent (or repeating every tick)."""
    import logging

    _seed_cache(_caps())
    monkeypatch.setattr(app_mod, "Client", _warm_client(_times_out))

    async def go():
        app = app_mod.GivEnergyApp(
            host="127.0.0.1", refresh_interval=3600, allow_writes=True
        )
        async with app.run_test() as pilot:
            await pilot.pause(0.2)
            app._periodic_refresh()
            await pilot.pause(0.2)
            app._periodic_refresh()
            await pilot.pause(0.2)

    with caplog.at_level(logging.WARNING, logger="givenergy_modbus"):
        asyncio.run(go())
    warnings = [r for r in caplog.records if "controls stay disabled" in r.message]
    assert len(warnings) == 1


def test_unrecognised_model_warns_once(monkeypatch, caplog):
    import logging

    _seed_cache(_caps())

    async def unknown_model(client, prior):
        raise ValueError("unknown model code 0xf123")

    monkeypatch.setattr(app_mod, "Client", _warm_client(unknown_model))

    async def go():
        app = app_mod.GivEnergyApp(
            host="127.0.0.1", refresh_interval=3600, allow_writes=True
        )
        async with app.run_test() as pilot:
            await pilot.pause(0.2)
            app._periodic_refresh()
            await pilot.pause(0.2)
            app._periodic_refresh()
            await pilot.pause(0.2)

    with caplog.at_level(logging.WARNING, logger="givenergy_modbus"):
        asyncio.run(go())
    warnings = [r for r in caplog.records if "controls stay disabled" in r.message]
    assert len(warnings) == 1
