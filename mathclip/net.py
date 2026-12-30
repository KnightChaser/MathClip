"""HTTPS helper avoiding stale Windows intermediate CA certificates."""

import ssl
import sys
from urllib.request import urlopen

_SERVER_AUTH_OID = "1.3.6.1.5.5.7.3.1"


def create_https_context() -> ssl.SSLContext:
    """Build a strict TLS client context using trusted root certificates.

    On Windows, Python's default SSLContext loads both the ``ROOT`` and ``CA``
    (intermediate) stores into OpenSSL. Expired cross-signed intermediates
    lingering in the ``CA`` store can cause OpenSSL to reject valid chains such
    as Let's Encrypt. Loading only server-auth certificates from ``ROOT`` lets
    OpenSSL verify against the fresh intermediates sent by the peer.
    """
    if sys.platform != "win32" or not hasattr(ssl, "enum_certificates"):
        return ssl.create_default_context()

    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = True
    context.verify_mode = ssl.CERT_REQUIRED
    context.minimum_version = ssl.TLSVersion.TLSv1_2

    for cert, encoding, trust in ssl.enum_certificates("ROOT"):
        if encoding != "x509_asn":
            continue
        if trust is not True and _SERVER_AUTH_OID not in trust:
            continue
        try:
            context.load_verify_locations(cadata=cert)
        except ssl.SSLError:
            continue

    if context.cert_store_stats().get("x509_ca", 0) == 0:
        context.load_default_certs()
    return context


def open_https(request_or_url, *, timeout: float = 10.0):
    """Open an HTTPS URL or Request with the verified MathClip TLS context."""
    return urlopen(request_or_url, timeout=timeout, context=create_https_context())
