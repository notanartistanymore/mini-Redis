import grpc

import kvstore_pb2 as pb
import kvstore_pb2_grpc as rpc
from storage import Storage


class KeyValueStoreService(rpc.KeyValueStoreServicer):
    def __init__(self, storage: Storage) -> None:
        self._storage = storage

    def Put(self, request, context):
        try:
            self._storage.put(request.key, request.value, request.ttl_seconds)
        except ValueError as exc:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, str(exc))
        return pb.PutResponse()

    def Get(self, request, context):
        try:
            value = self._storage.get(request.key)
        except KeyError:
            context.abort(grpc.StatusCode.NOT_FOUND, "Key not found")
        return pb.GetResponse(value=value)

    def Delete(self, request, context):
        self._storage.delete(request.key)
        return pb.DeleteResponse()

    def List(self, request, context):
        return pb.ListResponse(items=[
            pb.KeyValue(key=key, value=value)
            for key, value in self._storage.list(request.prefix)
        ])
