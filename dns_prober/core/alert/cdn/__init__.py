
from .connect_fail import CDNConnectFailRule
from .http5xx import CDN5xxRule
from .slow import CDNSlowRule
from .timeout import CDNTimeoutRule

__all__ = ["CDNConnectFailRule", "CDN5xxRule", "CDNSlowRule", "CDNTimeoutRule"]