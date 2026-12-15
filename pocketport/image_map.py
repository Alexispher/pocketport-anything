"""Read-only executable maps and explicit file-backed code extraction.

No relocation, decryption, decompression, loading or execution is performed.
Addresses in 3DSX are segment-relative because the loader chooses placement.
"""
from pathlib import Path
import os
import hashlib
import struct

MAX_SEGMENTS=4096
MAX_SLICE=1024*1024

def _read(f, off, count, length):
    if off<0 or count<0 or off>length or count>length-off:
        raise ValueError("Executable field outside file")
    f.seek(off)
    b=f.read(count)
    if len(b)!=count:
        raise ValueError("Truncated executable field")
    return b

def _map(f,n):
    def read(off,count): return _read(f,off,count,n)
    h=read(0,min(n,64))
    segments=[]
    def seg(name,off,fs,va,ms,permissions,bits):
        if fs<0 or ms<fs or off<0 or off>n or fs>n-off or va<0 or va+ms>1<<bits:
            raise ValueError("Invalid segment extent")
        if ms:
            segments.append({"name":name,"offset":off,"file_bytes":fs,"address":va,
                             "memory_bytes":ms,"permissions":permissions})
    def result(fmt,arch,entry,kind):
        return {"format":fmt,"architecture":arch,"entry":entry,"address_kind":kind,
                "file_bytes":n,"segments":segments,"status":"mapped-not-loaded"}
    if h[:4]==b"\x7fELF":
        if len(h)<16 or h[4] not in (1,2) or h[5] not in (1,2) or h[6]!=1:
            raise ValueError("Invalid ELF identification")
        bits=32 if h[4]==1 else 64
        e="<" if h[5]==1 else ">"
        eh=struct.Struct(e+("HHIIIIIHHHHHH" if bits==32 else "HHIQQQIHHHHHH"))
        typ,machine,ver,entry,phoff,shoff,flags,ehsize,phsize,phnum,*_=eh.unpack(read(16,eh.size))
        ph=struct.Struct(e+("8I" if bits==32 else "II6Q"))
        if ver!=1 or typ not in (2,3) or ehsize<16+eh.size or not 1<=phnum<=MAX_SEGMENTS or phsize<ph.size or phoff<ehsize or phoff+phsize*phnum>n:
            raise ValueError("Unsupported or invalid ELF program table")
        for i in range(phnum):
            v=ph.unpack(read(phoff+i*phsize,ph.size))
            if bits==32: kind,off,va,pa,fs,ms,fl,align=v
            else: kind,fl,off,va,pa,fs,ms,align=v
            if kind!=1: continue
            if align>1 and (align&(align-1) or (va-off)%align):
                raise ValueError("Invalid ELF load alignment")
            seg("load-"+str(i),off,fs,va,ms,"".join(c for bit,c in ((4,"r"),(2,"w"),(1,"x")) if fl&bit),bits)
        if not segments: raise ValueError("ELF has no loadable segments")
        arch={3:"x86",8:"mips",20:"ppc32",21:"ppc64",40:"arm32",62:"x86-64",183:"arm64"}.get(machine,"unknown")
        return result("ELF",arch,entry,"virtual-address-before-relocation")
    if h[:2]==b"MZ":
        pe=struct.unpack("<I",read(60,4))[0]
        if read(pe,4)!=b"PE\0\0": raise ValueError("Invalid PE signature")
        machine,count,_,_,_,optsize,_=struct.unpack("<HHIIIHH",read(pe+4,20))
        if not 1<=count<=MAX_SEGMENTS or optsize<32: raise ValueError("Invalid PE section table")
        opt=read(pe+24,optsize)
        magic=struct.unpack_from("<H",opt)[0]
        if magic not in (0x10b,0x20b): raise ValueError("Unknown PE optional header")
        bits=32 if magic==0x10b else 64
        if optsize<(96 if bits==32 else 112): raise ValueError("Truncated PE optional header")
        entry=struct.unpack_from("<I",opt,16)[0]
        imagebase=struct.unpack_from("<I" if bits==32 else "<Q",opt,28 if bits==32 else 24)[0]
        table=pe+24+optsize
        if table+40*count>n: raise ValueError("Truncated PE section table")
        for i in range(count):
            v=read(table+40*i,40)
            name=v[:8].split(b"\0")[0].decode("ascii","replace")
            ms,va,fs,off=struct.unpack_from("<4I",v,8)
            fl=struct.unpack_from("<I",v,36)[0]
            seg(name,off if fs else 0,fs,imagebase+va,max(ms,fs),"".join(c for bit,c in ((0x40000000,"r"),(0x80000000,"w"),(0x20000000,"x")) if fl&bit),bits)
        return result("PE",{0x14c:"x86",0x8664:"x86-64",0x1c0:"arm32",0x1c4:"thumb",0xaa64:"arm64"}.get(machine,"unknown"),imagebase+entry,"virtual-address-before-relocation")
    if h[:4]==b"3DSX":
        hs,rs,ver,flags,code,ro,data,bss=struct.unpack("<HH6I",read(4,28))
        if hs<32 or rs<8 or rs%4 or data<bss or not code or hs+3*rs>n:
            raise ValueError("Invalid 3DSX header")
        off=hs+3*rs
        for name,fs,ms,perm in (("code",code,code,"rx"),("rodata",ro,ro,"r"),("data",data-bss,data,"rw")):
            seg(name,off,fs,0,ms,perm,32)
            off+=fs
        return result("3DSX","arm32",None,"segment-relative-unrelocated")
    if getattr(f,"name","").lower().endswith(".dol"):
        h=read(0,256)
        offsets=struct.unpack_from(">18I",h,0)
        addresses=struct.unpack_from(">18I",h,0x48)
        sizes=struct.unpack_from(">18I",h,0x90)
        bss,bs,entry=struct.unpack_from(">3I",h,0xd8)
        for i,(off,va,size) in enumerate(zip(offsets,addresses,sizes)):
            if size:
                if off<256: raise ValueError("Invalid DOL section offset")
                seg(("text-" if i<7 else "data-")+str(i),off,size,va,size,"rx" if i<7 else "rw",32)
        if not any("x" in s["permissions"] and s["address"]<=entry<s["address"]+s["file_bytes"] for s in segments):
            raise ValueError("Invalid DOL entry")
        if bs: seg("bss",0,0,bss,bs,"rw",32)
        return result("DOL","ppc32",entry,"virtual-address-before-relocation")
    raise ValueError("Executable mapping not implemented for this format")

def _open(path):
    p=Path(path)
    if p.is_symlink() or not p.is_file(): raise ValueError("Expected a regular executable")
    return p.open("rb")

def image_map(path):
    with _open(path) as f: return _map(f,os.fstat(f.fileno()).st_size)

def extract_code(path, dest, segment, offset, count):
    """Extract an explicitly named executable segment range, not BSS or relocations."""
    if type(offset) is not int or type(count) is not int or offset<0 or not 1<=count<=MAX_SLICE:
        raise ValueError("Invalid code slice range")
    with _open(path) as f:
        n=os.fstat(f.fileno()).st_size
        m=_map(f,n)
        found=[s for s in m["segments"] if s["name"]==segment and "x" in s["permissions"]]
        if len(found)!=1: raise ValueError("Expected one uniquely named executable segment")
        s=found[0]
        if offset+count>s["file_bytes"]: raise ValueError("Code slice outside file-backed segment")
        payload=_read(f,s["offset"]+offset,count,n)
    with Path(dest).open("xb") as f: f.write(payload)
    return {"status":"unrelocated-code-slice","format":m["format"],"architecture":m["architecture"],
            "segment":segment,"offset":offset,"bytes":count,"sha256":hashlib.sha256(payload).hexdigest()}
