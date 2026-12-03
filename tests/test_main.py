from nosewatch.__main__ import acquire_single_instance


def test_second_instance_is_refused():
    first = acquire_single_instance("Nosewatch-Test")
    assert first is not None and acquire_single_instance("Nosewatch-Test") is None
