from concurrent.futures import ThreadPoolExecutor

import grpc

from kvstore_pb2_grpc import add_KeyValueStoreServicer_to_server
from service import KeyValueStoreService
from storage import Storage


def create_server() -> grpc.Server:
    server = grpc.server(ThreadPoolExecutor(max_workers=10))
    add_KeyValueStoreServicer_to_server(KeyValueStoreService(Storage()), server)
    return server


def serve() -> None:
    server = create_server()
    server.add_insecure_port("[::]:8000")
    server.start()
    print("gRPC server listening on port 8000", flush=True)
    try:
        server.wait_for_termination()
    except KeyboardInterrupt:
        server.stop(grace=5).wait()


if __name__ == "__main__":
    serve()
