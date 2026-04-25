from ui.dashboard import format_endpoint, format_speed, parse_query, traffic_label


def test_parse_query_splits_plain_and_structured_terms():
    plain, structured = parse_query("msedge port:443 status:ESTABLISHED 95.100")

    assert plain == ["msedge", "95.100"]
    assert structured == [("port", "443"), ("status", "ESTABLISHED")]


def test_format_endpoint_handles_missing_port():
    assert format_endpoint("192.168.1.10", 0) == "192.168.1.10"
    assert format_endpoint("20.44.10.122", 443) == "20.44.10.122:443"
    assert format_endpoint("N/A", 0) == "N/A"


def test_traffic_label_explains_common_ports():
    assert traffic_label(443) == "HTTPS - TCP 443"
    assert traffic_label(8883) == "MQTT over TLS - TCP 8883"
    assert traffic_label(34567) == "TCP 34567"


def test_format_speed_uses_human_units():
    assert format_speed(512) == "512.0 B/s"
    assert format_speed(2048) == "2.0 KB/s"
    assert format_speed(2 * 1024 * 1024) == "2.0 MB/s"
