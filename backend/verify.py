"""Chạy kiểm thử HTTP với một schema PostgreSQL riêng cho từng lượt."""

import json
import socket
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Thread

import httpx
import uvicorn
from sqlalchemy import create_engine

BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import main  # noqa: E402
from db import session as db_session  # noqa: E402


def verify(client):
    def get(path):
        r = client.get(path)
        r.raise_for_status()
        return r.json()

    def post(path, status, data=None):
        r = client.post(path, json=data)
        assert r.status_code == status, (path, r.status_code, r.text)
        return r.json()

    def order(items):
        return post("orders", 201, {"customer": "Khách thử", "items": items})["id"]

    def stock():
        return {p["code"]: p["stock"] for p in get("products")}

    oid = order([{"code": "SP01", "qty": 3}])
    path = f"orders/{oid}"
    assert stock()["SP01"] == 10
    early = post(path + "/invoice", 409)
    print("PASS Chặn lập hóa đơn trước khi xuất:", early)
    with ThreadPoolExecutor(2) as workers:
        statuses = sorted(workers.map(lambda _: client.post(path + "/delivery").status_code, range(2)))
    assert statuses == [201, 409] and stock()["SP01"] == 7
    iid = post(path + "/invoice", 201)["id"]
    post(path + "/invoice", 409)
    invoice = get(path)
    assert invoice["invoice"]["amount"] == 450000 and invoice["payment"] is None
    print("PASS Xuất đồng thời, lập hóa đơn một lần:", json.dumps(invoice, ensure_ascii=False))
    pay = f"invoices/{iid}/payments"
    post(pay, 409, {"reference": "GD-001", "amount": 400000})
    post("invoices/99999/payments", 404, {"reference": "GD-001", "amount": 450000})
    assert get(path)["payment"] is None
    print("PASS Sai tiền, sai hóa đơn: chưa thanh toán")
    receipt = {"reference": "GD-001", "amount": 450000}
    post(pay, 201, receipt)
    post(pay, 409, receipt)
    assert get(path)["payment"] == "GD-001"
    print("PASS Thu đủ và gửi lặp:", get(path)["payment"])
    bad = order([{"code": "SP01", "qty": 8}])
    post(f"orders/{bad}/delivery", 409)
    multi = order([{"code": "SP01", "qty": 1}, {"code": "SP02", "qty": 7}])
    post(f"orders/{multi}/delivery", 409)
    assert stock() == {"SP01": 7, "SP02": 6}
    for n in [multi, bad]:
        assert get(f"orders/{n}")["delivery"] is None and get(f"orders/{n}")["invoice"] is None
    print("PASS Thiếu hàng và hoàn tác đơn nhiều dòng:", stock())


if __name__ == "__main__":
    schema = "verify_" + uuid.uuid4().hex
    original = db_session.engine
    with original.begin() as db:
        db.exec_driver_sql(f"CREATE SCHEMA {schema}")
    url = original.url.update_query_dict({"options": "-csearch_path=" + schema})
    db_session.engine = create_engine(url)
    try:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
            server = uvicorn.Server(uvicorn.Config(main.app, log_level="warning"))
            thread = Thread(target=server.run, kwargs={"sockets": [sock]})
            thread.start()
            try:
                for _ in range(150):
                    if server.started or not thread.is_alive():
                        break
                    time.sleep(0.1)
                assert server.started, "API chưa sẵn sàng"
                with httpx.Client(base_url=f"http://127.0.0.1:{port}/api/", trust_env=False) as client:
                    verify(client)
            finally:
                server.should_exit = True
                thread.join()
    finally:
        db_session.engine.dispose()
        db_session.engine = original
        with original.begin() as db:
            db.exec_driver_sql(f"DROP SCHEMA {schema} CASCADE")
