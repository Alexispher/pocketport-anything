"""Create an explicitly tagged block for the portable native streaming cache."""
import hashlib
import struct
from pathlib import Path


def encode_asset(source,output):
    import lz4.block
    p=Path(source)
    if p.is_symlink() or not p.is_file() or not 0<p.stat().st_size<=32*1024*1024:
        raise ValueError("Expected regular resource of 1..32 MiB")
    raw=p.read_bytes()
    if not 0<len(raw)<=32*1024*1024:
        raise ValueError("Resource size changed")
    encoded=b"PPL4"+struct.pack("<I",len(raw))+lz4.block.compress(raw,store_size=False)
    if len(encoded)>32*1024*1024:
        raise ValueError("Encoded pack member exceeds maximum size")
    with Path(output).open("xb") as f:
        f.write(encoded)
    return {"status":"lz4-block-created","bytes":len(raw),"encoded_bytes":len(encoded),
            "sha256":hashlib.sha256(encoded).hexdigest(),"input_sha256":hashlib.sha256(raw).hexdigest()}
