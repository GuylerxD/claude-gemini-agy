from src.splitbill import split_bill


def test_single_person_no_tip():
    assert split_bill([{"name": "soup", "price_cents": 500, "shared_by": []}], ["Ann"]) == {"Ann": 500}
