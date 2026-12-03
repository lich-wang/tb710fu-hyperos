"""Loaded by every Python child process the kit starts (edl through edl_launch.py, avbtool): kit.py points
PYTHONPATH here. The kit's own process runs with -E and does not load it.

1. libusb: edlclient asks pyusb for "libusb-1.0.so" on macOS and for the default lookup on Windows; use the copy
   shipped in the kit instead ($TBKIT_LIBUSB).
2. Windows: AOSP avbtool writes a NamedTemporaryFile and hands its name to `openssl` while the file is still open.
   On Windows such a file is opened with O_TEMPORARY, which no other process can open ("Error generating DER
   file"). delete_on_close=False (Python 3.12+) opens it normally; it is still removed when the `with` ends.
"""
import os

_lib = os.environ.get('TBKIT_LIBUSB')
if _lib:
    try:
        import usb.backend.libusb1 as _libusb1
    except ImportError:         # not the kit's runtime: leave pyusb alone
        _libusb1 = None
    if _libusb1 is not None:
        _get_backend = _libusb1.get_backend

        def get_backend(find_library=None):
            return _get_backend(find_library=lambda _name: _lib)

        _libusb1.get_backend = get_backend

if os.name == 'nt':
    import tempfile

    _named = tempfile.NamedTemporaryFile

    def NamedTemporaryFile(*args, **kwargs):
        kwargs.setdefault('delete_on_close', False)
        return _named(*args, **kwargs)

    tempfile.NamedTemporaryFile = NamedTemporaryFile
