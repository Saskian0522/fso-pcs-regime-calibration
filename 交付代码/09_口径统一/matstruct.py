# -*- coding: utf-8 -*-
"""扩展 mat5：解析 MATLAB struct / cell / char（v5/v7 压缩）。"""
import struct
import zlib
import numpy as np

DT = {1: np.int8, 2: np.uint8, 3: np.int16, 4: np.uint16, 5: np.int32,
      6: np.uint32, 7: np.float32, 9: np.float64, 12: np.int64, 13: np.uint64}
MI_MATRIX, MI_COMPRESSED = 14, 15


def _pad(n):
    return (8 - n % 8) % 8


def _next(buf, pos):
    b = buf[pos:pos + 8]
    if b[2] != 0 or b[3] != 0:  # small data element
        typ = b[0] | (b[1] << 8)
        size = b[2] | (b[3] << 8)
        return typ, buf[pos + 4:pos + 4 + size], pos + 8
    typ, size = struct.unpack_from('<II', buf, pos)
    body = pos + 8
    return typ, buf[body:body + size], body + size + _pad(size)


def _shape(dims):
    return tuple(struct.unpack('<%di' % (len(dims) // 4), dims))


def _matrix_body(buf):
    """解析一个 miMATRIX 的数据体，返回 (name, value)。"""
    pos = 0
    typ, flags, pos = _next(buf, pos)
    cls = struct.unpack_from('<I', flags, 0)[0] & 0xFF
    typ, dims, pos = _next(buf, pos)
    shape = _shape(dims)
    typ, name, pos = _next(buf, pos)
    nm = name.decode('latin1').strip('\x00')

    if cls == 1:  # cell
        vals = []
        for _ in range(int(np.prod(shape)) if shape else 0):
            typ, data, pos = _next(buf, pos)
            assert typ == MI_MATRIX, 'cell element not matrix'
            _, v = _matrix_body(data)
            vals.append(v)
        arr = np.empty(len(vals), dtype=object)
        for i, v in enumerate(vals):
            arr[i] = v
        return nm, arr.reshape(shape, order='F') if shape else arr

    if cls == 2:  # struct
        typ, fnl, pos = _next(buf, pos)
        flen = struct.unpack('<i', fnl)[0]
        typ, fnames, pos = _next(buf, pos)
        nf = len(fnames) // flen if flen else 0
        names = []
        for i in range(nf):
            names.append(fnames[i * flen:(i + 1) * flen].split(b'\x00')[0].decode('latin1'))
        d = {}
        for f in names:
            typ, data, pos = _next(buf, pos)
            assert typ == MI_MATRIX, 'struct field not matrix: ' + f
            _, v = _matrix_body(data)
            d[f] = v
        return nm, d

    if cls == 4:  # char
        typ, data, pos = _next(buf, pos)
        return nm, data.decode('latin1')

    # numeric
    typ, data, pos = _next(buf, pos)
    if typ not in DT:
        return nm, None
    arr = np.frombuffer(data, dtype=DT[typ]).astype(np.float64)
    return nm, arr.reshape(shape, order='F') if shape else arr


def _stream(buf, out):
    pos = 0
    while pos + 8 <= len(buf):
        typ, data, nxt = _next(buf, pos)
        if typ == MI_MATRIX:
            nm, v = _matrix_body(data)
            if nm:
                out[nm] = v
        elif typ == MI_COMPRESSED:
            _stream(zlib.decompress(data), out)
            pos = pos + 8 + len(data)
            continue
        pos = nxt


def loadmat(path):
    with open(path, 'rb') as f:
        buf = f.read()
    assert buf[:6] == b'MATLAB', 'not a MAT file: ' + path
    out = {}
    _stream(buf[128:], out)
    return out
