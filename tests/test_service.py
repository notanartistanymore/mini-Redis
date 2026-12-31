from concurrent.futures import ThreadPoolExecutor

import grpc
import pytest

import kvstore_pb2 as pb
import kvstore_pb2_grpc as rpc
import storage
from main import create_server


@pytest.fixture
def stub():
    server = create_server()
    port = server.add_insecure_port("127.0.0.1:0")
    server.start()
    try:
        with grpc.insecure_channel(f"127.0.0.1:{port}") as channel:
            yield rpc.KeyValueStoreStub(channel)
    finally:
        server.stop(0).wait()


def test_rpc_crud(stub):
    stub.Put(pb.PutRequest(key="a:1", value="hello"), timeout=3)
    stub.Put(pb.PutRequest(key="b:1", value="other"), timeout=3)
    assert stub.Get(pb.GetRequest(key="a:1"), timeout=3).value == "hello"
    result = stub.List(pb.ListRequest(prefix="a:"), timeout=3)
    assert [(item.key, item.value) for item in result.items] == [("a:1", "hello")]
    stub.Delete(pb.DeleteRequest(key="a:1"), timeout=3)
    with pytest.raises(grpc.RpcError) as exc:
        stub.Get(pb.GetRequest(key="a:1"), timeout=3)
    assert exc.value.code() == grpc.StatusCode.NOT_FOUND


def test_rpc_ttl(stub, monkeypatch):
    now = [100.0]
    monkeypatch.setattr(storage, "monotonic", lambda: now[0])
    stub.Put(pb.PutRequest(key="a", value="v", ttl_seconds=1), timeout=3)
    now[0] += 1
    assert not stub.List(pb.ListRequest(), timeout=3).items
    with pytest.raises(grpc.RpcError) as exc:
        stub.Get(pb.GetRequest(key="a"), timeout=3)
    assert exc.value.code() == grpc.StatusCode.NOT_FOUND


def test_rpc_invalid_ttl(stub):
    with pytest.raises(grpc.RpcError) as exc:
        stub.Put(pb.PutRequest(key="a", ttl_seconds=-1), timeout=3)
    assert exc.value.code() == grpc.StatusCode.INVALID_ARGUMENT


def test_parallel_rpc(stub):
    def put(i):
        stub.Put(pb.PutRequest(key=str(i), value=str(i)), timeout=5)
    with ThreadPoolExecutor(max_workers=16) as pool:
        list(pool.map(put, range(100)))
    result = stub.List(pb.ListRequest(), timeout=3)
    assert len(result.items) == 10
    assert all(item.key == item.value for item in result.items)
