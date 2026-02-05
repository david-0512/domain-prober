class BaseRule:
    type = ""
    level = "WARNING"
    category = "generic"   # dns / cdn / http

    def __init__(self, cfg):
        self.cfg = cfg

    def check(self, result, state):
        raise NotImplementedError