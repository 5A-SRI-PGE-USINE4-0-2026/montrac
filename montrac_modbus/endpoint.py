"""Validation commune des seules destinations autorisées dans D1."""


def local_endpoint(host, port, *, allow_ephemeral=False):
    if host != "127.0.0.1":
        raise ValueError("Ce démonstrateur accepte uniquement 127.0.0.1")
    if type(port) is not int or (not (allow_ephemeral and port == 0) and not 1024 <= port <= 65535):
        raise ValueError("Port local non privilégié requis")
    return host, port
