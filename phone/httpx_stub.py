"""On the phone the browser does the downloading. Code that would call out by itself gets a clear 'not available here'."""


class HTTPError(Exception):
    pass


class Response:
    pass


class Client:
    def __init__(self, *a, **k):
        pass

    def get(self, *a, **k):
        raise HTTPError("not available in the iPhone app")
    post = get


get = post = Client().get
