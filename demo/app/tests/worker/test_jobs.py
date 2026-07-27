from worker.jobs import enqueue_receipt_email


def test_enqueue_receipt_email_returns_a_payload():
    job = enqueue_receipt_email({"total": "2640.00"})
    assert job == {"job": "receipt_email", "total": "2640.00"}
