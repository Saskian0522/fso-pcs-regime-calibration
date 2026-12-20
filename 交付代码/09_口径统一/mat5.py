# -*- coding: utf-8 -*-
"""极简 MAT v5/v7 读取器（numeric 数组）。用于读本工程的 .mat 产物。"""
import struct
import zlib
import numpy as np

DT = {1: np.int8, 2: np.uint8, 3: np.int16, 4: np.uint16, 5: np.int32,
      6: np.uint32, 7: np.float32, 9: np.float64, 12: np.int64, 13: np.uint64}
MI_MATRIX, MI_COMPRESSED = 14, 15


def _pad(n):
    return (8 - n % 8) % 8


def _next(buf, pos):
    """返回 (type, data_bytes, next_pos)，处理 small-data-element。"""
    b = buf[pos:pos + 8]
    if b[2] != 0 or b[3] != 0:                 # small data element
        typ = b[0] | (b[1] << 8)
        size = b[2] | (b[3] << 8)
        return typ, buf[pos + 4:pos + 4 + size], pos + 8
    typ, size = struct.unpack_from('<II', buf, pos)
    body = pos + 8
    return typ, buf[body:body + size], body + size + _pad(size)


def _matrix(buf):
    """解析一个 miMATRIX 元素的数据体，返回 (name, ndarray)。"""
    pos = 0
    typ, flags, pos = _next(buf, pos)
    cls = struct.unpack_from('<I', flags, 0)[0] & 0xFF
    typ, dims, pos = _next(buf, pos)
    shape = tuple(struct.unpack('<%di' % (len(dims) // 4), dims))
    typ, name, pos = _next(buf, pos)
    nm = name.decode('latin1')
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
            nm, arr = _matrix(data)
            if nm is not None and arr is not None:
                out[nm] = arr
        elif typ == MI_COMPRESSED:
            _stream(zlib.decompress(data), out)
            # miCOMPRESSED 元素按实测不补齐到 8 字节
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


if __name__ == '__main__':
    import sys
    d = loadmat(sys.argv[1])
    for k, v in d.items():
        print(f'{k:16s} {str(v.shape):14s} {v.dtype}')
