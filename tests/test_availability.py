"""What an entity reports while the inverter is silent.

A micro-inverter is powered by its panels, so it goes dark after sunset. The
counters do not become wrong then, they simply stop being refreshed, and the
overview cards read them as numbers. Before 1.5.17 every counter went
``unavailable`` the moment the stream dropped, which turned the whole overview
into dashes while only the history-backed peak tile survived.

These tests pin the line the integration now holds:

* a counter that only moves forward keeps its last value,
* an instantaneous value (power, voltage, temperature) is unavailable, because
  a stale reading would be a lie.
"""

from __future__ import annotations

from datetime import datetime, timezone

from tests._loader import load

sensor = load("sensor")


class _Coordinator:
    """The smallest surface the sensor classes touch."""

    def __init__(self, data: dict | None = None) -> None:
        self.data = data if data is not None else {}
        self.connected = True
        self.last_update_success = True
        self.sn = "30864808"
        self.price = 0.3
        self.power_limit: int | None = 2000
        self.data_revision = 0
        self.async_add_listener = lambda callback: (lambda: None)

    def packet(self, update: dict) -> None:
        """One received stream packet, as ``_handle_data`` would apply it."""
        self.data_revision += 1
        self.data.update(update)

    def go_offline(self) -> None:
        self.connected = False


def _description(module: str, key: str):
    for description in getattr(sensor, module):
        if description.key == key:
            return description
    raise AssertionError(f"no description {key} in {module}")


def test_lifetime_energy_survives_a_quiet_inverter() -> None:
    coordinator = _Coordinator({"total_energy": 123.4})
    entity = sensor.InverterSensor(
        coordinator, _description("SENSOR_TYPES_SINGLE", "total_energy")
    )

    assert entity.native_value == 123.4
    assert entity.available

    coordinator.go_offline()
    assert entity.native_value == 123.4
    assert entity.available, "a counter that did not change must not vanish"


def test_panel_energy_survives_but_panel_power_does_not() -> None:
    coordinator = _Coordinator({"0_energy": 12.5, "0_power": 210.0})
    energy = sensor.InverterSensor(
        coordinator, _description("SENSOR_TYPES", "energy"), module_index=0
    )
    power = sensor.InverterSensor(
        coordinator, _description("SENSOR_TYPES", "power"), module_index=0
    )

    assert energy.available and power.available

    coordinator.go_offline()
    assert energy.native_value == 12.5
    assert energy.available
    assert not power.available, "watts are a lie once the inverter stopped reporting"


def test_a_counter_never_seen_stays_unavailable() -> None:
    """Without a first value there is nothing to keep, so it cannot be held."""
    coordinator = _Coordinator()
    entity = sensor.InverterSensor(
        coordinator, _description("SENSOR_TYPES_SINGLE", "total_energy")
    )
    # Connected but no frame yet: the entity reports unknown rather than a guess.
    assert entity.native_value is None

    coordinator.go_offline()
    assert not entity.available, "a counter that was never read has nothing to keep"


def test_period_energy_keeps_the_day_and_the_offset() -> None:
    coordinator = _Coordinator({"total_energy": 500.0})
    entity = sensor.InverterPeriodEnergySensor(
        coordinator, _description("SENSOR_TYPES_SINGLE", "energy_daily")
    )
    assert entity.native_value == 0.0

    coordinator.packet({"total_energy": 503.2})
    assert entity.native_value == 3.2

    coordinator.go_offline()
    assert entity.native_value == 3.2
    assert entity.available
    # The offset belongs to the day, not to the connection.
    assert entity.extra_state_attributes["offset"] == 500.0


def test_period_energy_does_not_reanchor_on_a_stale_sample() -> None:
    """A re-read of the same packet must not move the rollback streak.

    ``native_value`` is read by Home Assistant more than once per update (state
    machine, recorder, frontends). Counting a low sample per read instead of per
    packet would confirm a counter reset after three reads of one sample.
    """
    coordinator = _Coordinator({"total_energy": 500.0})
    entity = sensor.InverterPeriodEnergySensor(
        coordinator, _description("SENSOR_TYPES_SINGLE", "energy_daily")
    )
    assert entity.native_value == 0.0

    coordinator.packet({"total_energy": 503.2})
    for _ in range(5):
        assert entity.native_value == 3.2
    assert entity._low_reads == 0

    coordinator.packet({"total_energy": 499.0})
    assert entity.native_value == 3.2, "one dip is not a reset"
    assert entity._low_reads == 1
    for _ in range(5):
        assert entity.native_value == 3.2
    assert entity._low_reads == 1, "the same dip must not be counted twice"

    coordinator.packet({"total_energy": 499.0})
    assert entity.native_value == 3.2
    coordinator.packet({"total_energy": 499.0})
    assert entity.native_value == 0.0, "the third dip in a row is a real reset"
    assert entity._low_reads == 0


def test_period_energy_recovers_after_the_night() -> None:
    coordinator = _Coordinator({"total_energy": 500.0})
    entity = sensor.InverterPeriodEnergySensor(
        coordinator, _description("SENSOR_TYPES_SINGLE", "energy_daily")
    )
    assert entity.native_value == 0.0
    coordinator.packet({"total_energy": 503.2})
    assert entity.native_value == 3.2

    coordinator.go_offline()
    assert entity.native_value == 3.2

    coordinator.connected = True
    coordinator.packet({"total_energy": 508.0})
    assert entity.native_value == 8.0


def test_earnings_follow_the_counter_and_the_price() -> None:
    coordinator = _Coordinator({"total_energy": 500.0})
    total = sensor.InverterEarningsSensor(
        coordinator, _description("EARNINGS_TYPES", "earnings_total")
    )
    today = sensor.InverterEarningsSensor(
        coordinator, _description("EARNINGS_TYPES", "earnings_today")
    )

    assert total.native_value is not None
    assert today.native_value == 0.0

    coordinator.packet({"total_energy": 510.0})
    assert total.native_value is not None
    assert today.native_value is not None

    coordinator.go_offline()
    before_total, before_today = total.native_value, today.native_value
    assert total.available and today.available
    assert total.native_value == before_total
    assert today.native_value == before_today


def test_peak_and_power_are_unavailable_while_offline() -> None:
    """Only counters are held; everything that is a snapshot is not."""
    coordinator = _Coordinator({"total_energy": 500.0, "total_power": 1500.0})
    peak = sensor.InverterPeakPowerSensor(coordinator)
    assert peak.native_value == 1500.0

    coordinator.go_offline()
    assert not peak.available, "the peak is a today figure, not a stored total"


def test_utilisation_is_unavailable_but_the_limit_is_not() -> None:
    coordinator = _Coordinator({"total_power": 600.0})
    limit = sensor.InverterLimitSensor(
        coordinator, _description("LIMIT_TYPES", "max_power")
    )
    share = sensor.InverterLimitSensor(
        coordinator, _description("LIMIT_TYPES", "power_percentage")
    )
    assert limit.native_value == 2000.0
    assert share.native_value == 30.0

    coordinator.go_offline()
    assert limit.available, "the cap is a property of the device, not of the stream"
    assert not share.available


def test_cumulative_check_only_accepts_forward_counters() -> None:
    assert sensor._is_cumulative(_description("SENSOR_TYPES_SINGLE", "total_energy"))
    assert sensor._is_cumulative(_description("EARNINGS_TYPES", "earnings_total"))
    assert not sensor._is_cumulative(_description("SENSOR_TYPES_SINGLE", "total_power"))
    assert not sensor._is_cumulative(_description("SENSOR_TYPES", "temperature"))
    assert not sensor._is_cumulative(_description("LIMIT_TYPES", "power_percentage"))


def test_diagnostics_stay_unavailable_without_a_frame() -> None:
    """Header flags are read from live data, so a silent inverter has no answer."""
    coordinator = _Coordinator({"emeter_type": 1})
    entity = sensor.InverterDiagnosticSensor(
        coordinator, _description("DIAGNOSTIC_TYPES", "emeter_type")
    )
    assert entity.native_value == "single_phase"
    coordinator.go_offline()
    assert not entity.available


def test_a_held_day_value_never_becomes_yesterdays(monkeypatch) -> None:
    """Holding a counter across midnight would otherwise show yesterday.

    The inverter is dark after sunset and the day sensor keeps its last figure.
    When the clock crosses into the next day that figure belongs to the day
    before, so the entity must answer 0 rather than a number from yesterday.
    """
    from datetime import datetime, timedelta

    base = datetime(2026, 11, 29, 18, 30, tzinfo=timezone.utc)
    clock = {"now": base}
    monkeypatch.setattr(sensor.dt_util, "now", lambda: clock["now"])

    coordinator = _Coordinator({"total_energy": 500.0})
    entity = sensor.InverterPeriodEnergySensor(
        coordinator, _description("SENSOR_TYPES_SINGLE", "energy_daily")
    )
    assert entity.native_value == 0.0
    coordinator.packet({"total_energy": 503.2})
    assert entity.native_value == 3.2

    coordinator.go_offline()
    assert entity.native_value == 3.2

    clock["now"] = base + timedelta(days=1)
    assert entity.native_value == 0.0, "yesterday's day figure is not today's"


def test_new_price_applies_while_nothing_arrives() -> None:
    coordinator = _Coordinator({"total_energy": 100.0})
    entity = sensor.InverterEarningsSensor(
        coordinator, _description("EARNINGS_TYPES", "earnings_today")
    )
    assert entity.native_value == 0.0
    coordinator.packet({"total_energy": 105.0})
    assert entity.native_value == 1.5
    coordinator.go_offline()
    coordinator.price = 1.0
    assert entity.native_value == 5.0


def test_earnings_use_a_state_class_monetary_allows() -> None:
    """Issue #28: monetary only allows ``total``; today's sum needs its reset."""
    for description in sensor.EARNINGS_TYPES:
        assert description.state_class == sensor.SensorStateClass.TOTAL
    coordinator = _Coordinator({"total_energy": 100.0})
    for key, resets in (("earnings_total", False), ("earnings_today", True)):
        entity = sensor.InverterEarningsSensor(
            coordinator, _description("EARNINGS_TYPES", key)
        )
        assert entity.native_value is not None
        assert (entity.last_reset is not None) is resets


def test_peak_is_stored_apart_from_the_unavailable_state() -> None:
    coordinator = _Coordinator({"total_power": 812.0})
    entity = sensor.InverterPeakPowerSensor(coordinator)
    assert entity.native_value == 812.0
    coordinator.go_offline()
    assert not entity.available
    assert entity.extra_restore_state_data.as_dict()["peak"] == 812.0
