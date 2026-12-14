from pathlib import Path
import socket, sys, time
sys.path.insert(0,'src')
from sni_spoofing_plus.rotation import Rotation, LOCAL, pick
from sni_spoofing_plus.tls import sni_span
r = Rotation(Path('rotation.example.json'))
for seconds, indices in [(0,(0,0,0)),(59,(0,0,0)),(60,(0,0,1)),(120,(1,0,2)),(180,(1,1,3)),(360,(1,0,0))]:
    for k,i in zip(('ip','sni','utls'),indices):
        section = r.config[k]
        assert pick(section,seconds)==section['values'][i]
        assert pick(dict(section,enabled=False),seconds)==section['values'][0]
print('Independent timers OK')
if '--xray' in sys.argv:
    with socket.create_server((LOCAL,0)) as listener, r.running(listener.getsockname()[1]):
        listener.settimeout(3)
        for i,p in enumerate(r.profiles):
            r.start=time.monotonic()-60*i
            with socket.create_connection((LOCAL,10808),3) as c:
                c.sendall(bytes([5,1,0]))
                assert c.recv(2)==bytes([5,0])
                c.sendall(bytes([5,1,0,1,192,0,2,1,1,187]))
                with listener.accept()[0] as peer:
                    peer.settimeout(3)
                    buf=peer.recv(8192)
                    span=sni_span(buf)
                    assert span and buf[slice(*span)]==b'example.org'
                    print(p,len(buf))
