from switch_algebra import (
    Flit,
    Scenario,
    Stimulus,
    SwitchConfig,
    SwitchSimulator,
    assert_safe,
    run_scenario,
)


def test_packet_ownership_prevents_interleaving_on_shared_downstream_vc():
    config = SwitchConfig.square(2, queue_capacity=4, credit_capacity=4,
                                departure_delay=1, credit_delay=1)
    packet_a_head = Flit("a0", 0, 1, 0, packet_id="A", tail=False)
    packet_a_tail = Flit("a1", 0, 1, 0, packet_id="A", tail=True)
    packet_b = Flit("b0", 1, 1, 0, packet_id="B", tail=True)
    stimulus = Stimulus.from_cycles([[packet_a_head, packet_b], [packet_a_tail], [], []])
    result = run_scenario(Scenario(SwitchSimulator(config), stimulus))
    assert result.traces[1].grants == {(0, 1, 0)}
    assert result.traces[1].candidates == {(0, 1, 0), (1, 1, 0)}
    assert result.traces[2].candidates == {(0, 1, 0)}
    assert result.traces[2].grants == {(0, 1, 0)}
    assert result.traces[2].ownership_released == (((1, 0), (0, "A")),)
    assert result.traces[3].grants == {(1, 1, 0)}
    assert_safe(result)


def test_non_tail_without_packet_identity_is_invalid():
    config = SwitchConfig.square(1)
    flit = Flit("head", 0, 0, 0, tail=False)
    try:
        SwitchSimulator(config).step([flit])
    except ValueError as error:
        assert "packet_id" in str(error)
    else:
        raise AssertionError("anonymous multi-flit packet was accepted")
