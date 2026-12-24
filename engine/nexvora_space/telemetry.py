"""Small, lossless telemetry tools and transparent threshold anomaly flags."""
import zlib,lzma,struct
import numpy as np

def compress_lossless(values):
    a=np.asarray(values,dtype='<f8'); raw=a.tobytes(); z=zlib.compress(raw,level=9); x=lzma.compress(raw,preset=6)
    zr=np.frombuffer(zlib.decompress(z),dtype='<f8').copy(); xr=np.frombuffer(lzma.decompress(x),dtype='<f8').copy()
    if not np.array_equal(a,zr) or not np.array_equal(a,xr): raise RuntimeError("lossless round-trip failed")
    return {"raw_bytes":len(raw),"zlib_bytes":len(z),"lzma_bytes":len(x),"zlib_ratio":len(raw)/max(1,len(z)),"lzma_ratio":len(raw)/max(1,len(x)),"restored":zr}

def encode_packet(sequence,timestamp_s,values):
    v=np.asarray(values,dtype='<f4')
    if not 0<=sequence<2**32 or not np.isfinite(timestamp_s) or not np.all(np.isfinite(v)): raise ValueError("packet fields must be finite and sequence fit uint32")
    body=struct.pack('<IdH',int(sequence),float(timestamp_s),len(v))+v.tobytes()
    return body+struct.pack('<I',zlib.crc32(body)&0xffffffff)

def decode_packet(packet):
    raw=bytes(packet)
    if len(raw)<18: raise ValueError("packet is truncated")
    body,crc=raw[:-4],struct.unpack('<I',raw[-4:])[0]
    if (zlib.crc32(body)&0xffffffff)!=crc: raise ValueError("CRC32 integrity check failed")
    seq,ts,n=struct.unpack('<IdH',body[:14])
    if len(body)!=14+4*n: raise ValueError("payload length does not match header")
    return {"sequence":seq,"timestamp_s":ts,"values":np.frombuffer(body[14:],dtype='<f4').copy()}

def inspect_stream(packets):
    decoded=[decode_packet(p) for p in packets]; seq=np.array([r['sequence'] for r in decoded],dtype=np.int64); ts=np.array([r['timestamp_s'] for r in decoded])
    missing=int(np.sum(np.maximum(np.diff(seq)-1,0))) if len(seq)>1 else 0
    return {"packets":len(decoded),"sequence_gaps":missing,"sequence_monotonic":bool(len(seq)<2 or np.all(np.diff(seq)>0)),"time_monotonic":bool(len(ts)<2 or np.all(np.diff(ts)>0)),"values":decoded}

def robust_anomalies(values, threshold=6.0):
    x=np.asarray(values,float); med=np.median(x); mad=np.median(np.abs(x-med)); scale=1.4826*mad
    if scale==0: return np.flatnonzero(x!=med)
    return np.flatnonzero(np.abs(x-med)/scale>threshold)

def simulate_sensor_actuator(n=1000,seed=9,noise_std=.02,fault_at=None):
    rng=np.random.default_rng(seed); command=np.sin(np.arange(n)*.025); measured=command+rng.normal(0,noise_std,n)
    if fault_at is not None and 0<=fault_at<n: measured[fault_at:]+=0.5
    return command,measured
