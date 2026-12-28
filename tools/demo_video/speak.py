import sys,json,re,wave,numpy as np; sys.stdout.reconfigure(encoding='utf-8')
from kokoro_onnx import Kokoro
from script import LINES
k=Kokoro("kokoro-v1.0.onnx","voices-v1.0.bin"); SPEED=float(sys.argv[1]) if len(sys.argv)>1 else 1.0
SAY={"lakh":"lɑːk","Bharti":"bˈɑːɹti","Airtel":"ˈɛɹtˌɛl"}
out={}
for id,sub,say in LINES:
    text=(say or sub).replace("|","").replace("  "," ")
    ph=k.tokenizer.phonemize(text,"en-us")
    for w,p in SAY.items():
        if w in text: ph=ph.replace(k.tokenizer.phonemize(w,"en-us").strip(),p)
    x,sr=k.create(ph,voice="am_onyx",speed=SPEED,is_phonemes=True)
    loud=np.where(np.abs(x)>.012)[0]; x=x[max(0,loud[0]-600):loud[-1]+1800]
    w=wave.open(f"{id}.wav","wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(x,-1,1)*32000).astype('<i2').tobytes()); w.close()
    out[id]=len(x)/sr; print(id,round(out[id],2),ph if any(s in text for s in ("lakh","Bharti","Fivefold","A.I.","Delivery")) else "")
json.dump(out,open("lengths.json","w")); print("speech",round(sum(out.values()),1))
