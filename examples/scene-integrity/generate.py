"""Generate an original private test pack and matching semantic traces."""
import hashlib
import json
from pathlib import Path
import sys

root = Path(sys.argv[1])
root.mkdir(parents=True, exist_ok=False)
payload = b"CL02" + bytes(range(16))
(root/"floor.bin").write_bytes(payload)
contract = {"schema":1,"pack_abi":"demo-v2","formats":{"collision":{"format":"grid","versions":[2],"magic_hex":"434c3032"}},"required":{"room.floor":"collision"}}
manifest = {"schema":1,"pack_abi":"demo-v2","assets":{"room.floor":{"path":"floor.bin","role":"collision","format":"grid","version":2,"size":len(payload),"sha256":hashlib.sha256(payload).hexdigest()}}}
trace = {"schema":1,"scenario":"entry","events":[{"id":"entry","at_ms":0,"value":True},{"id":"grounded","at_ms":25,"value":True},{"id":"audio.start","at_ms":50,"value":"cue-a"}]}
for name, data in (("contract",contract),("manifest",manifest),("reference",trace),("candidate",trace)):
    (root/(name+".json")).write_text(json.dumps(data,indent=2)+"\n",encoding="utf8")
